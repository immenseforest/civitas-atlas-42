"""Exercise the browser-facing REST routes in process, with isolated evidence stores.

CIVITAS_LIVE=1 enables the public-provider checks. Offline tests replace only
the transport boundary, leaving routing, parsing, validation and replay intact.
"""

import asyncio
import hashlib
import os
import re
from collections import OrderedDict
from urllib.parse import urlsplit

import httpx
import pytest

from atlas import law, sources, store
from atlas import uk as uk_evidence
from atlas.app import app

ORIGIN = "http://127.0.0.1"
PLAN = {
    "x": "NY.GDP.PCAP.KD",
    "y": "v41693271",
    "countries": ["CAN"],
    "start": 2020,
    "end": 2024,
}
OHIO = "scotus-23A349"
PUBLIC_HOSTS = {
    "api.worldbank.org",
    "www150.statcan.gc.ca",
    "open.canada.ca",
    "www.supremecourt.gov",
}
LIVE = pytest.mark.skipif(
    os.getenv("CIVITAS_LIVE") != "1",
    reason="Set CIVITAS_LIVE=1 to request official public sources",
)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "CACHE", tmp_path / "atlas")
    monkeypatch.setattr(sources, "_cache", OrderedDict())
    for attr in ("_index_cache", "_rules", "_delay"):
        monkeypatch.setattr(law, attr, {})
    store.bundled.cache_clear()

    def blocked(*args, **kwargs):
        pytest.fail("Unexpected network access from an offline test")

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", blocked)
    if os.getenv("CIVITAS_LIVE") != "1":
        monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked)
    else:
        send = httpx.HTTPTransport.handle_request

        def official_only(transport, request):
            assert request.url.scheme == "https" and request.url.host in PUBLIC_HOSTS
            return send(transport, request)

        monkeypatch.setattr(httpx.HTTPTransport, "handle_request", official_only)
    yield
    store.bundled.cache_clear()


def call(route, payload=None, expected=200):
    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url=ORIGIN, headers={"Origin": ORIGIN}
        ) as client:
            path = "/api/v1/" + route
            if payload is None:
                return await client.get(path)
            return await client.post(path, json=payload)

    response = asyncio.run(run())
    assert response.status_code == expected, response.content[:300]
    assert response.headers["cache-control"] == "no-store"
    return response


def test_catalog_and_local_legal_research():
    catalog = call("catalog").json()
    assert (catalog["start"], catalog["end"]) == (2000, 2024)
    assert catalog["count"] == 7525 and catalog["missing"] == 518
    assert re.fullmatch("[0-9a-f]{64}", catalog["snapshot"])
    assert {"CAN", "AUS", "USA"} <= set(catalog["countries"])
    assert {PLAN["x"], PLAN["y"]} <= {s["id"] for s in catalog["series"]}
    assert {"wdi", "statcan", "ckan", "scotus"} <= {
        r["id"] for r in catalog["registry"]
    }
    assert call("law").json() == catalog["laws"]
    [record] = call("law?q=23A349").json()
    assert record["id"] == OHIO and record["citation"] == "603 U.S. 279"
    assert record["url"].endswith("#page=6") and record["quote"]
    assert call("law?q=noResultsXYZ").json() == []
    assert call("law?q=" + "x" * 121, expected=422).json()["detail"]
    rejected = call("law/pdf", {"query": "unknown-record"}, expected=422)
    assert "pinned" in rejected.json()["detail"]


def test_outages_leave_pinned_analysis_and_records_intact(monkeypatch):
    attempts = []

    def unavailable(transport, request):
        attempts.append(request.url.host)
        raise httpx.ConnectError("simulated offline", request=request)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", unavailable)
    body = {"plan": PLAN, "event": OHIO}
    before = call("analyze", body).json()
    assert before["manifest"]["origin"] == "bundled"
    assert before["result"]["summary"]["n"] == 5
    assert attempts == []
    calls = [
        ("refresh", body),
        ("refresh", {"plan": {**PLAN, "x": PLAN["y"], "y": PLAN["x"]}}),
        ("discover/canada", {"query": "population"}),
        ("discover/scotus", {"query": "Ohio"}),
        ("law/pdf", {"query": OHIO}),
    ]
    for route, request in calls:
        failure = call(route, request, expected=422).json()
        assert set(failure) == {"detail"} and failure["detail"]
        assert "simulated offline" not in failure["detail"]
    assert set(attempts) == PUBLIC_HOSTS
    assert call("analyze", body).json() == before
    assert call("law?q=23A349").json()[0] == before["manifest"]["event"]
    assert len(list((store.CACHE / "snapshots").glob("*.parquet"))) == 1
    assert len(list((store.CACHE / "runs").glob("*.json"))) == 1


def test_changed_pdf_is_never_returned(monkeypatch):
    def different_file(transport, request):
        assert request.url.host == "www.supremecourt.gov"
        if request.url.path == "/robots.txt":
            return httpx.Response(200, content=b"User-agent: *\nAllow: /")
        return httpx.Response(200, content=b"%PDF-1.7\nchanged version")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", different_file)
    response = call("law/pdf", {"query": OHIO}, expected=422)
    assert "differs" in response.json()["detail"]
    assert "content-disposition" not in response.headers


@LIVE
def test_live_refresh_persists_both_providers_and_replays_without_network(monkeypatch):
    pinned = call("catalog").json()["snapshot"]
    body = {"plan": PLAN}
    report = call("refresh", body).json()
    manifest = report["manifest"]
    assert manifest["origin"] == "live" and manifest["snapshot"] != pinned
    assert manifest["row_count"] == 10
    assert report["result"]["summary"]["n"] == 5
    assert {urlsplit(r["url"]).hostname for r in manifest["sources"]} == {
        "api.worldbank.org",
        "www150.statcan.gc.ca",
    }
    for record in manifest["sources"]:
        for key in ("sha256", "metadata_sha256"):
            sha = record[key]
            raw = (store.CACHE / "raw" / sha).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == sha

    def no_refetch(*args, **kwargs):
        pytest.fail("Replaying the saved snapshot made an unexpected network call")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", no_refetch)
    assert call("analyze", {**body, "snapshot": manifest["snapshot"]}).json() == report
    assert call("catalog").json()["snapshot"] == pinned


@LIVE
def test_live_canadian_catalog():
    hits = call("discover/canada", {"query": "population"}).json()
    assert 0 < len(hits) <= 10
    for hit in hits:
        assert hit["title"] and hit["url"].startswith(
            "https://open.canada.ca/data/en/dataset/"
        )
        assert set(hit) == {"title", "url", "description"}


@LIVE
def test_live_opinion_search_and_pinned_document():
    [pinned] = call("law?q=23A349").json()
    hits = call("discover/scotus", {"query": "Ohio"}).json()
    entry = next(r for r in hits if r["docket"] == pinned["docket"])
    assert entry["citation"] == pinned["citation"] and entry["date"] == pinned["date"]
    assert entry["url"].split("#")[0] == pinned["url"].split("#")[0]
    assert entry["index_sha256"] and not entry["sha256"] and not entry["quote"]
    pdf = call("law/pdf", {"query": pinned["id"]})
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.headers["content-disposition"].startswith("attachment;")
    assert pdf.content.startswith(b"%PDF-")
    assert hashlib.sha256(pdf.content).hexdigest() == pinned["sha256"]


def test_pinned_quality_manifest_and_scopes():
    prefix = "quality?series=SI.POV.GINI&countries=CAN,AUS,USA,NZL&start=2000&end=2024"
    result = call(prefix)
    assert result.content == call(prefix).content
    q = result.json()
    assert q["snapshot"] == call("catalog").json()["snapshot"]
    assert q["totals"] == {"expected": 100, "reported": 57, "missing": 43}
    assert [c["reported"] for c in q["countries"]] == [23, 9, 25, 0]
    nz = q["countries"][-1]
    assert nz["latest"] is nz["value"] is None
    assert nz["gaps"] == list(range(2000, 2025))
    assert q["countries"][0]["value"] == 31.5 and q["countries"][0]["latest"] == 2022
    raw = call("quality/manifest?sha256=" + q["manifest_sha256"])
    assert hashlib.sha256(raw.content).hexdigest() == q["manifest_sha256"]
    assert q["source_entry"] in raw.json()
    call("quality/manifest?sha256=" + "0" * 64, expected=422)
    for part, wrong in [
        ("2000", "1999"),
        ("NZL", "CAN"),
        ("SI.POV.GINI", "ilc_lvho07a"),
    ]:
        call(prefix.replace(part, wrong), expected=422)
    cpi = call(
        prefix.replace("SI.POV.GINI", sources.CPI).replace("2000", "2022")
    ).json()
    assert cpi["excluded"] == ["AUS", "USA", "NZL"]
    assert cpi["totals"] == {"expected": 3, "reported": 3, "missing": 0}
    assert cpi["countries"][0]["native"] == {"security=0, status=0, symbol=0": 3}
    outside = call(
        prefix.replace("SI.POV.GINI", sources.CPI).replace("CAN,", "")
    ).json()
    assert outside["totals"] == {"expected": 0, "reported": 0, "missing": 0}


def test_event_time_verified_official_marker_and_export(tmp_path):
    import io
    import json
    import subprocess
    import sys
    import zipfile

    plan = {
        "focal": "USA",
        "peers": ["CAN"],
        "outcome": "NY.GDP.PCAP.KD",
        "marker": "govinfo-117publ58",
        "before": 3,
        "after": 2,
    }
    data = call("event-time", plan).json()
    m, r = data["manifest"], data["result"]
    assert (
        m["marker"]["date_kind"] == "Enactment" and m["marker"]["date"] == "2021-11-15"
    )
    assert m["marker"]["url"].startswith("https://www.govinfo.gov/")
    assert m["marker"]["effective_date"] is None
    assert m["snapshot"] == store.bundled()
    assert r["gap"]["change"] == pytest.approx(3297.055163024099)
    assert r["before_years"] == [2018, 2019, 2020] and r["after_years"] == [2022, 2023]
    route = "event-time/export?study_id=" + m["id"]
    raw = call(route, plan).content
    assert raw == call(route, plan).content
    call(route, plan | {"after": 1}, expected=422)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        assert json.loads(archive.read("manifest.json")) == m
        archive.extractall(tmp_path)
    replay = [sys.executable, "replay.py"]
    subprocess.run(replay, cwd=tmp_path, check=True)
    (tmp_path / "annual.csv").write_text("changed")
    assert (
        subprocess.run(
            replay, cwd=tmp_path, capture_output=True, check=False
        ).returncode
        != 0
    )
    edge = call(
        "event-time", plan | {"marker": "scotus-22-1008", "focal": "JPN"}
    ).json()
    assert edge["manifest"]["marker"]["country"] == "USA"
    assert edge["result"]["after_years"] == []
    assert edge["result"]["bins"][-1]["status"] == "outside release"
    assert edge["result"]["gap"]["change"] is None


def test_uk_evidence_and_scope():
    if not all((uk_evidence.DATA / (key + ".xml")).is_file() for key in uk_evidence.PINS):
        pytest.skip("Install reviewed UK evidence with scripts/fetch_uk_evidence.py")
    uk = call("law?jurisdiction=GBR").json()
    assert len(uk) == 2 and len(call("law?jurisdiction=all").json()) == 10
    assert len(call("law").json()) == 8
    assert call("law?jurisdiction=GBR&record=scotus-22-1008").json() == []
    assert call("law?jurisdiction=GBR&q=carbon&record=" + uk[1]["id"]).json() == [uk[1]]
    call("law?jurisdiction=ZZZ", expected=422)
    call("law/uk/unknown", expected=422)
    for item in uk:
        r = call("law/uk/" + item["id"])
        assert "attachment" in r.headers["content-disposition"]
        assert hashlib.sha256(r.content).hexdigest() == item["sha256"]
        call("law/pdf", {"query": item["id"]}, expected=422)



def test_uk_not_installed_is_explicit_and_us_still_works(tmp_path, monkeypatch):
    monkeypatch.setattr(uk_evidence, "DATA", tmp_path)
    assert len(call("law").json()) == 8
    for scope in ("GBR", "all"):
        response = call("law?jurisdiction=" + scope, expected=422)
        assert "fetch_uk_evidence.py" in response.json()["detail"]
    response = call("law/uk/ukpga-2008-27-s1", expected=422)
    assert "fetch_uk_evidence.py" in response.json()["detail"]
