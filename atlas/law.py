"""Opt-in court index, local FTS5 search, and pinned official document retrieval."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
from contextlib import closing
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.robotparser import RobotFileParser

import httpx

from . import uk

_RECORDS = Path(__file__).resolve().parents[1] / "data" / "law" / "records.json"
_COURT = "https://www.supremecourt.gov"
_AGENT = "CivitasAtlas/1.0"
_TERMS = "https://www.copyright.gov/title17/92chap1.html#105"
# Exact path syntax. Never trust arbitrary URLs, even in official HTML or a local index.
_COURT_PDF = r"/opinions/(?:\d{2}pdf|preliminaryprint|boundvolumes)/[\w-]+\.pdf"
_STATUTE = r"https://www\.govinfo\.gov/content/pkg/(PLAW-\d+publ\d+)/pdf/\1\.pdf"
_lock = threading.Lock()
_rules: dict[str, tuple[float, RobotFileParser]] = {}
_delay: dict[str, float] = {}
_index_cache: dict[int, tuple[float, list[dict]]] = {}


def _match(rows: list[dict], query: str) -> list[dict]:
    """Rank literal token prefixes. Punctuation and FTS operators are never executable."""
    if not query.strip():
        return [dict(r) for r in rows]
    if len(query) > 240:
        raise ValueError("Use at most 240 characters for a legal search.")
    tokens = re.findall(r"[^\W_]+", query)
    if not tokens:
        return []
    terms = " AND ".join(f'"{token}"*' for token in tokens)
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE VIRTUAL TABLE docs USING fts5(title, docket, citation, tags, body)"
        )
        db.executemany(
            "INSERT INTO docs(rowid,title,docket,citation,tags,body) VALUES(?,?,?,?,?,?)",
            (
                (
                    i,
                    r["title"],
                    r["docket"],
                    r["citation"],
                    r.get("tags", ""),
                    " ".join(
                        r.get(k, "")
                        for k in (
                            "id",
                            "date",
                            "type",
                            "source",
                            "country",
                            "authority",
                            "quote",
                            "note",
                        )
                    ),
                )
                for i, r in enumerate(rows, 1)
            ),
        )
        matches = db.execute(
            "SELECT rowid FROM docs WHERE docs MATCH ? ORDER BY bm25(docs, 6, 5, 4, 2, 1), rowid",
            (terms,),
        )
        return [dict(rows[i - 1]) for (i,) in matches]


def search(query: str = "", jurisdiction="USA", record="") -> list[dict]:
    """Search the curated excerpts, topic notes and metadata entirely offline."""
    if jurisdiction not in {"USA", "GBR", "all"}:
        raise ValueError("Unknown legal jurisdiction.")
    rows = (
        json.loads(_RECORDS.read_text(encoding="utf-8"))
        if jurisdiction != "GBR"
        else []
    )
    if jurisdiction != "USA":
        rows.extend(uk.load(key)[0] for key in uk.PINS)
    rows = [r for r in rows if not record or r["id"] == record]
    # An explicit section is a structural constraint. A subsection number
    # elsewhere in the citation cannot satisfy it.
    pinpoint = re.search(
        r"\b(?:section|s)\.?\s*(\d+[a-z]?(?:\([a-z0-9]+\))*)", query, re.IGNORECASE
    )
    if pinpoint and jurisdiction != "USA":
        target = pinpoint[1].lower()
        rows = [
            r
            for r in rows
            if r["country"] != "GBR"
            or re.match(
                re.escape("section " + target) + r"(?:$|\()", r["section"], re.IGNORECASE
            )
        ]
    return _match(rows, query)


def _download(client: httpx.Client, url: str, limit: int) -> bytes:
    host = str(httpx.URL(url).host)
    now = time.monotonic()
    if _delay.get(host, 0) - now > 4:
        raise ValueError("The provider requested a longer pause. Try again later.")
    time.sleep(max(0, _delay.get(host, 0) - now))
    with client.stream("GET", url, follow_redirects=False) as response:
        if response.status_code in (429, 503):
            delay = response.headers.get("Retry-After", "60")
            try:
                wait = (
                    int(delay)
                    if delay.isdecimal()
                    else parsedate_to_datetime(delay).timestamp() - time.time()
                )
            except (ValueError, TypeError, OverflowError):
                wait = 60
            _delay[host] = time.monotonic() + max(wait, 1)
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("Incomplete response from the document provider.")
        payload = bytearray()
        for chunk in response.iter_bytes(chunk_size=65536):
            if len(payload) + len(chunk) > limit:
                raise ValueError("Official document exceeds the local size limit.")
            payload.extend(chunk)
        return bytes(payload)


def _read(url: str, limit: int) -> bytes:
    """Called under _lock, only for validated court and GovInfo addresses."""
    host = str(httpx.URL(url).host)
    with httpx.Client(headers={"User-Agent": _AGENT}, timeout=15) as client:
        if host not in _rules or _rules[host][0] <= time.monotonic():
            robots = _download(client, f"https://{host}/robots.txt", 512_000)
            rules = RobotFileParser()
            rules.parse(robots.decode().splitlines())
            _rules[host] = (time.monotonic() + 3600, rules)
            _delay[host] = time.monotonic() + max(1, rules.crawl_delay(_AGENT) or 0)
        rules = _rules[host][1]
        if not rules.can_fetch(_AGENT, url):
            raise ValueError(
                "Automated access disallowed. Open the official record directly."
            )
        try:
            return _download(client, url, limit)
        finally:
            _delay[host] = max(
                _delay.get(host, 0),
                time.monotonic() + max(1, rules.crawl_delay(_AGENT) or 0),
            )


def retrieve(record_id: str) -> bytes:
    """Retrieve only a curated PDF. Reject revisions instead of silently changing excerpts."""
    record = next((r for r in search() if r["id"] == record_id), None)
    if record is None:
        raise ValueError("Only pinned records support verified PDF retrieval.")
    url = record["url"].split("#")[0]
    if not (
        re.fullmatch(re.escape(_COURT) + _COURT_PDF, url) or re.fullmatch(_STATUTE, url)
    ):
        raise ValueError("Unknown document host or path.")
    with _lock:
        data = _read(url, 12_000_000)
    if (
        not data.startswith(b"%PDF-")
        or hashlib.sha256(data).hexdigest() != record["sha256"]
    ):
        raise ValueError(
            "The official file differs from the pinned version. Recheck its pages before citing."
        )
    return data


class _Table(HTMLParser):
    """Only extract plain-text cells and same-site PDFs from the Court's opinion table."""

    def __init__(self):
        super().__init__()
        self.rows: list[tuple[list[str], str]] = []
        self.cells: list[str] = []
        self.in_cell = False
        self.link = ""

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.cells = []
            self.link = ""
            self.in_cell = False
        elif tag == "td":
            self.cells.append("")
            self.in_cell = True
        elif tag == "a" and self.in_cell and len(self.cells) == 4:
            self.link = dict(attrs).get("href") or ""

    def handle_data(self, data):
        if self.in_cell:
            self.cells[-1] += data

    def handle_endtag(self, tag):
        if tag == "td":
            self.in_cell = False
        elif tag == "tr" and self.link:
            self.rows.append(
                ([" ".join(cell.split()) for cell in self.cells], self.link)
            )


def _parse_index(raw: bytes, term: int, index_url: str) -> list[dict]:
    table = _Table()
    table.feed(raw.decode("utf-8-sig"))
    table.close()
    captured = datetime.now(UTC).isoformat()
    digest = hashlib.sha256(raw).hexdigest()
    results = []
    for cells, link in table.rows:
        match = re.fullmatch(_COURT_PDF + r"(?:#page=([1-9]\d{0,4}))?", link)
        if not match or len(cells) < 5 or any(len(s) > 500 for s in cells):
            continue
        _, date, docket, title, *rest = cells
        try:
            decision = datetime.strptime(date, "%m/%d/%y").date()
        except ValueError:
            continue
        if not title or not docket or decision.year not in (term, term + 1):
            continue
        # A term page links to changing versions. A case's start page is not an excerpt.
        results.append(
            {
                "id": f"term-{term}-{cells[0]}-{docket}",
                "country": "USA",
                "type": "Opinion",
                "source": "scotus",
                "authority": "Supreme Court of the United States",
                "title": title,
                "date": decision.isoformat(),
                "date_kind": "Decision",
                "docket": docket,
                "citation": rest[-1] if len(rest) > 1 else "",
                "version": "Court index · PDF version unchecked",
                "page": match.group(1) or "",
                "url": _COURT + link,
                "quote": "",
                "sha256": "",
                "index_url": index_url,
                "index_sha256": digest,
                "term": term,
                "retrieved": captured,
                "license": _TERMS,
                "attribution": f"Supreme Court of the United States, October Term {term} index",
                "note": "Official index entry only. Verify the version and pinpoint page in the PDF.",
            }
        )
    if not results:
        raise ValueError(
            "No recognized opinion rows. Check the official term index for changes."
        )
    return results


def discover(query: str = "", term: int = 2023) -> list[dict]:
    """Read one public October Term table on request. Apply the user's search locally."""
    if type(term) is not int or not 2018 <= term <= datetime.now(UTC).year:
        raise ValueError("Choose an October Term from 2018 through the current year.")
    with _lock:
        if term not in _index_cache or _index_cache[term][0] <= time.monotonic():
            url = f"{_COURT}/opinions/slipopinion/{term % 100:02d}"
            rows = _parse_index(_read(url, 2_000_000), term, url)
            _index_cache[term] = (time.monotonic() + 600, rows)
        rows = _index_cache[term][1]
    return _match(rows, query)
