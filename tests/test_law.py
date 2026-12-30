"""Court metadata, locked evidence and opt-in verification against official PDFs."""

import hashlib
import json
import os
import re
import subprocess
from urllib.parse import urlsplit

import httpx
import pytest

from atlas import law

_CASE = b"""
<table><tr><td>52</td><td>6/27/24</td><td>23A349</td>
<td><a href="/opinions/23pdf/603us1r52_2co3.pdf">Ohio v. Environmental Protection Agency</a></td>
<td>NG</td><td><span>603 U.S. 279</span></td></tr></table>"""


def test_offline_search(monkeypatch):
    monkeypatch.setattr(
        law, "_read", lambda *_: pytest.fail("unexpected network request")
    )
    assert len(law.search("")) == 8
    assert law.search("census")[0]["id"] == "scotus-18-966"
    assert law.search("20-1530")[0]["title"] == "West Virginia v. EPA"
    assert len(law.search("clean air")) == 2
    assert law.search("GDP 2009")[0]["docket"] == "Pub. L. 111-5"
    assert law.search("603 U.S. 279")[0]["page"] == "6"
    assert not law.search("'); DROP TABLE docs; --")
    assert not law.search("EPA OR census")
    assert not law.search('*** "" +')
    assert law.search("Ohio")[0]["docket"] == "23A349"


def test_curated_attribution():
    docs = law.search()
    assert len({r["id"] for r in docs}) == 8
    for r in docs:
        url = urlsplit(r["url"])
        assert url.scheme == "https" and url.hostname in (
            "www.supremecourt.gov",
            "www.govinfo.gov",
        )
        assert url.fragment == "page=" + r["page"] and int(r["page"]) > 0
        assert (
            r["citation"] in r["attribution"] and r["printed_page"] in r["attribution"]
        )
        assert re.fullmatch("[0-9a-f]{64}", r["sha256"])
        assert 4 <= len(r["quote"].split()) <= 25 and r["license"].startswith(
            "https://"
        )
        assert r["date"] < r["retrieved"][:10] and r["version"]
        if r["type"] == "Opinion":
            assert r["section"] == "Opinion of the Court"
            assert r["date_kind"] == "Decision" and "preliminary" in r["version"]
        else:
            assert r["date_kind"] == "Enactment" and r["effective_date"] is None


def test_lookup_only_transmits_term(monkeypatch):
    sent = []
    monkeypatch.setattr(law, "_index_cache", {})
    monkeypatch.setattr(law, "_read", lambda url, _: sent.append(url) or _CASE)
    row = law.discover("Ohio")[0]
    assert row["date"] == "2024-06-27" and row["citation"] == "603 U.S. 279"
    assert not row["quote"] and not row["sha256"] and not row["page"]
    assert row["index_sha256"] == hashlib.sha256(_CASE).hexdigest()
    row["title"] = "replacement"
    assert law.discover("Ohio")[0]["title"].startswith("Ohio")
    assert not law.discover("a private search")
    assert sent == ["https://www.supremecourt.gov/opinions/slipopinion/23"]
    with pytest.raises(ValueError):
        law.discover("x", term=1900)


@pytest.mark.parametrize(
    "content",
    [
        b"<html>Access unavailable</html>",
        _CASE.replace(b"/opinions", b"https://example.org/opinions"),
        _CASE.replace(b"/opinions", b"//example.org/opinions"),
        _CASE.replace(b"/opinions", b"/opinions/../opinions"),
        _CASE.replace(b"6/27/24", b"13/27/24"),
    ],
)
def test_untrusted_or_unrecognized_index(content):
    with pytest.raises(ValueError, match="No recognized opinion rows"):
        law._parse_index(
            content, 2023, "https://www.supremecourt.gov/opinions/slipopinion/23"
        )


def test_pinned_retrieval_and_revision_guard(monkeypatch):
    with pytest.raises(ValueError, match="Only pinned"):
        law.retrieve("https://example.org")
    body = b"%PDF-synthetic test bytes"
    record = law.search("Texas")[0]
    record["sha256"] = hashlib.sha256(body).hexdigest()
    monkeypatch.setattr(law, "search", lambda: [record])
    monkeypatch.setattr(law, "_read", lambda url, limit: body)
    assert law.retrieve(record["id"]) == body
    monkeypatch.setattr(law, "_read", lambda url, limit: body + b" changed")
    with pytest.raises(ValueError, match="differs"):
        law.retrieve(record["id"])
    record["url"] = "https://example.org/opinions/23pdf/x.pdf"
    with pytest.raises(ValueError, match="Unknown document host"):
        law.retrieve(record["id"])


def test_robots_and_throttling(monkeypatch):
    monkeypatch.setattr(law, "_rules", {})
    monkeypatch.setattr(law, "_delay", {})
    sent = []
    real_client = httpx.Client

    def simulate(req):
        sent.append(req.url.path)
        if req.url.path == "/robots.txt":
            return httpx.Response(200, content=b"User-agent: *\nDisallow: /opinions/")
        return httpx.Response(429, headers={"Retry-After": "300"})

    monkeypatch.setattr(
        law.httpx,
        "Client",
        lambda **kw: real_client(transport=httpx.MockTransport(simulate), **kw),
    )
    with pytest.raises(ValueError, match="disallowed"):
        law.retrieve("scotus-23A349")
    assert sent == ["/robots.txt"]
    with real_client(transport=httpx.MockTransport(simulate)) as client:
        url = "https://www.govinfo.gov/content/pkg/"
        with pytest.raises(httpx.HTTPStatusError):
            law._download(client, url, 20)
        with pytest.raises(ValueError, match="longer pause"):
            law._download(client, url, 20)
    assert len(sent) == 2


def test_providers_have_usage_boundaries():
    rows = json.loads((law._RECORDS.parents[1] / "registry.json").read_text())
    assert len({r["id"] for r in rows}) == len(rows)
    assert {"wdi", "statcan", "ckan", "scotus", "govinfo", "scc", "fcl"} <= {
        r["id"] for r in rows
    }
    for r in rows:
        assert r["url"].startswith("https://") and r["terms"].startswith("https://")
        assert r["coverage"] and r["permissions"] and r["quota"] and r["auth"]
        if r["status"] == "Link-out":
            assert not (r["cache"] or r["index"] or r["ai"])


@pytest.mark.skipif(
    os.getenv("CIVITAS_LAW_LIVE") != "1", reason="explicit public network check"
)
def test_verify_official_excerpts():
    # Requires Poppler pdftotext. No PDF is retained or executed by the app.
    for r in law.search():
        if r["type"] == "Opinion":
            match = next(
                c for c in law.discover(term=r["term"]) if c["docket"] == r["docket"]
            )
            assert match["date"] == r["date"] and match["citation"] == r["citation"]
            assert match["url"].split("#")[0] == r["url"].split("#")[0]
        pdf = law.retrieve(r["id"])
        result = subprocess.run(
            ["pdftotext", "-f", r["page"], "-l", r["page"], "-", "-"],
            input=pdf,
            capture_output=True,
            timeout=20,
            check=True,
        )
        text = " ".join(result.stdout.decode().split())
        assert r["quote"] in text and r["printed_page"] in text[:115]
        if r["type"] == "Opinion":
            assert r["section"] in text[:120]
