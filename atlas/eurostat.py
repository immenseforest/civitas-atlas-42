"""One independent Eurostat EU-SILC slice. No changes to the main catalogue."""

from __future__ import annotations

import hashlib
import json
import re
import threading
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

from . import sources

DATA = Path(__file__).resolve().parents[1] / "data" / "eurostat"
DATASET = "ilc_lvho07a"
TITLE = "Housing cost overburden rate by age, sex and poverty status"
GEO = {
    "DE": ("DEU", "Germany"),
    "FR": ("FRA", "France"),
    "NL": ("NLD", "Netherlands"),
    "SE": ("SWE", "Sweden"),
}
YEARS = tuple(range(2015, 2025))
FILTERS = {"freq": "A", "unit": "PC", "rskpovth": "TOTAL", "age": "TOTAL", "sex": "T"}
QUERY = (
    f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{DATASET}?"
    + urlencode({"lang": "en", **FILTERS, "geo": list(GEO), "time": YEARS}, doseq=True)
)
DOI = "https://doi.org/10.2908/ILC_LVHO07A"
TABLE = (
    f"https://ec.europa.eu/eurostat/databrowser/view/{DATASET}/default/table?lang=en"
)
LICENSE = "https://ec.europa.eu/eurostat/help/copyright-notice"
METHOD = "https://ec.europa.eu/eurostat/cache/metadata/en/ilc_sieusilc.htm"
GLOSSARY = "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Housing_cost_overburden_rate"
FLAGS = {
    "b": "break in time series",
    "d": "definition differs",
    "e": "estimated",
    "f": "forecast",
    "i": "imputed by the provider",
    "m": "missing or not applicable",
    "n": "not significant",
    "p": "provisional",
    "u": "low reliability",
    "C": "confidential",
    "N": "not for publication",
    "P": "restricted by secrecy arrangements",
}
COUNT = len(GEO) * len(YEARS)
_recent: OrderedDict[str, bytes] = OrderedDict()
_lock = threading.Lock()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate field in Eurostat response.")
        result[key] = value
    return result


def _cells(data, default=None):
    """JSON-stat may omit unreported cells or send a full array of values."""
    if isinstance(data, list) and len(data) == COUNT:
        return data
    if not isinstance(data, dict) or not set(data) <= {str(i) for i in range(COUNT)}:
        raise ValueError("Eurostat cell index outside the requested slice.")
    return [data.get(str(i), default) for i in range(COUNT)]


def _indices(data):
    expected = {k: {v} for k, v in FILTERS.items()}
    expected.update(geo=set(GEO), time={str(y) for y in YEARS})
    if (
        data["id"] != list(expected)
        or set(data["dimension"]) != set(expected)
        or any(type(n) is not int for n in data["size"])
        or data["size"] != [len(v) for v in expected.values()]
    ):
        raise ValueError("Changed Eurostat dimensions. Review the source.")
    labels = {
        "freq": {"A": "Annual"},
        "unit": {"PC": "Percentage"},
        "sex": {"T": "Total"},
        "rskpovth": {"TOTAL": "Total"},
        "age": {"TOTAL": "Total"},
        "geo": {geo: name for geo, (_, name) in GEO.items()},
        "time": {str(year): str(year) for year in YEARS},
    }
    indices = {}
    for field, codes in expected.items():
        category = data["dimension"][field]["category"]
        index = category["index"]
        if (
            category["label"] != labels[field]
            or not isinstance(index, dict)
            or set(index) != codes
            or any(type(i) is not int for i in index.values())
            or sorted(index.values()) != list(range(len(codes)))
        ):
            raise ValueError("Unexpected category or coordinate in Eurostat data.")
        indices[field] = index
    return indices


def _decode(raw, manifest, origin):
    if (
        manifest["url"] != QUERY
        or hashlib.sha256(raw).hexdigest() != manifest["sha256"]
    ):
        raise ValueError("Eurostat snapshot digest or source query mismatch.")
    data = json.loads(raw, object_pairs_hook=_unique)
    if (
        data["version"] != "2.0"
        or data["class"] != "dataset"
        or data["source"] != "ESTAT"
        or data["extension"]["id"] != DATASET.upper()
        or data["label"] != TITLE
    ):
        raise ValueError("Unexpected Eurostat dataset or definition.")
    idx = _indices(data)
    release = data["updated"]
    retrieved = manifest["retrieved"]
    if any(datetime.fromisoformat(t).tzinfo is None for t in (release, retrieved)):
        raise ValueError("Unrecognized Eurostat timestamp.")
    values = _cells(data["value"])
    statuses = _cells(data.get("status", {}), "")
    records = []
    for geo, (iso, name) in GEO.items():
        for year in YEARS:
            # Last dimension varies fastest. Never depend on JSON object insertion order.
            position = idx["geo"][geo] * len(YEARS) + idx["time"][str(year)]
            value = values[position]
            flag = statuses[position] if statuses[position] is not None else ""
            if (
                not isinstance(flag, str)
                or len(set(flag)) != len(flag)
                or not set(flag) <= FLAGS.keys()
            ):
                raise ValueError(
                    "Unknown Eurostat flag. Review its meaning before import."
                )
            restricted = bool(set(flag) & set("CNP"))
            if value is not None and (
                type(value) not in (int, float)
                or not 0 <= value <= 100
                or restricted
                or "m" in flag
            ):
                raise ValueError("Invalid or restricted Eurostat percentage.")
            records.append(
                {
                    "country": iso,
                    "geo": geo,
                    "name": name,
                    "year": year,
                    "value": value,
                    "status": "suppressed"
                    if restricted
                    else "missing"
                    if value is None
                    else "observed",
                    "flag": flag,
                    "flag_label": ", ".join(FLAGS[k] for k in flag),
                }
            )
    missing = sum(row["value"] is None for row in records)
    if missing == COUNT:
        raise ValueError("No published values in the Eurostat response.")
    metadata = {
        "source": "Eurostat",
        "dataset": DATASET,
        "title": TITLE,
        "unit": "% of population",
        "dimensions": dict(FILTERS),
        "countries": dict(GEO.values()),
        "start": YEARS[0],
        "end": YEARS[-1],
        "count": COUNT,
        "missing": missing,
        "flagged": sum(bool(r["flag"]) for r in records),
        "definition": "Share of people in private households where housing costs exceed 40% of disposable household income. Both amounts exclude housing allowances.",
        "note": "EU-SILC covers all ages, sexes and poverty groups in private households. Income generally refers to the previous calendar year. A b flag indicates a break in the series. Compare across breaks with caution.",
        "origin": origin,
        "release": release,
        "retrieved": retrieved,
        "sha256": manifest["sha256"],
        "url": QUERY,
        "metadata_url": METHOD,
        "doi": DOI,
        "table_url": TABLE,
        "glossary_url": GLOSSARY,
        "license": LICENSE,
        "attribution": f"Source: Eurostat, {DOI}, accessed {retrieved[:10]}. Selected countries and years, reformatted. Original table {TABLE}",
    }
    return {"metadata": metadata, "rows": records}


def _parse(raw: bytes, manifest: dict, origin: str) -> dict:
    try:
        return _decode(raw, manifest, origin)
    except (
        TypeError,
        AttributeError,
        KeyError,
        IndexError,
        json.JSONDecodeError,
        UnicodeDecodeError,
        RecursionError,
    ):
        raise ValueError("Malformed Eurostat response. Review the source.") from None


def _bundled_raw(sha256: str) -> bytes:
    if not re.fullmatch("[0-9a-f]{64}", sha256):
        raise ValueError("Invalid Eurostat digest.")
    try:
        raw = (DATA / (sha256 + ".json")).read_bytes()
    except OSError:
        raise ValueError("Eurostat source file unavailable.") from None
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError("Eurostat source file failed the digest check.")
    return raw


def evidence(sha256: str) -> bytes:
    """Official response bytes for a bundled or recent verified live digest."""
    with _lock:
        raw = _recent.get(sha256)
    return raw if raw is not None else _bundled_raw(sha256)


def rows() -> dict:
    """Read only the pinned source and its manifest. Never fall back to HTTP."""
    try:
        manifest = json.loads(
            (DATA / "manifest.json").read_bytes(), object_pairs_hook=_unique
        )
        return _parse(_bundled_raw(manifest["sha256"]), manifest, "bundled")
    except (OSError, KeyError, TypeError, json.JSONDecodeError):
        raise ValueError("Missing or invalid Eurostat manifest.") from None


def live() -> dict:
    """Refresh the exact official query. A failure never replaces the bundled release."""
    manifest, raw = sources._fetch(QUERY, remember=False)
    result = _parse(raw, manifest, "live")
    with _lock:
        _recent[manifest["sha256"]] = raw
        _recent.move_to_end(manifest["sha256"])
        if len(_recent) > 4:
            _recent.popitem(last=False)
    return result
