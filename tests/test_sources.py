"""Source conformance tests. Network smoke is opt-in and uses only public inputs."""

import hashlib
import json
import os

import httpx
import pytest

from atlas import sources

GDP = "NY.GDP.PCAP.KD"
GINI = "SI.POV.GINI"


def _manifest():
    return json.loads((sources.DATA / "manifest.json").read_bytes())


def _inputs(code):
    item = next(e for e in _manifest() if e["series"] == code)
    return (
        item,
        sources.evidence(item["metadata"]["sha256"]),
        sources.evidence(item["data"]["sha256"]),
    )


def test_offline_complete_provenance_and_gaps(monkeypatch):
    monkeypatch.setattr(
        sources, "_fetch", lambda *args, **kw: pytest.fail("unexpected network call")
    )
    rows = sources.bundled()
    by_key = {(r["series"], r["country"], r["year"]): r for r in rows}
    assert len(by_key) == len(rows) == 7525
    assert sum(r["value"] is None for r in rows) == 518
    assert sum(r["status"] == "observed" for r in rows) == 7007
    assert by_key[GDP, "CAN", 2024]["value"] == pytest.approx(45061.3864587285)
    assert by_key[GINI, "CAN", 2024]["value"] is None
    assert by_key[GINI, "CAN", 2024]["status"] == "missing"
    assert by_key[sources.CPI, "CAN", 2024]["value"] == 160.9
    assert by_key[sources.CPI, "CAN", 2024]["base"] == "2002"
    assert by_key[sources.CPI, "CAN", 2024]["release"] == "2025-01-21T08:30"
    assert (sources.CPI, "USA", 2024) not in by_key
    hashes = {r[k] for r in rows for k in ("sha256", "metadata_sha256")}
    assert len(hashes) == 52
    for sha in hashes:
        assert hashlib.sha256(sources.evidence(sha)).hexdigest() == sha


def test_replay_release_is_reproducible(tmp_path, monkeypatch):
    responses = {
        e[k]["url"]: (e[k], sources.evidence(e[k]["sha256"]))
        for e in _manifest()
        for k in ("metadata", "data")
    }
    monkeypatch.setattr(sources, "_fetch", lambda url, **kwargs: responses[url])
    destination = tmp_path / "release"
    sources.rebuild(destination)
    expected = sources.bundled()
    monkeypatch.setattr(sources, "DATA", destination)
    assert sources.bundled() == expected
    with pytest.raises(FileExistsError):
        sources.rebuild(destination)
    (destination / (expected[0]["sha256"] + ".json")).write_bytes(b"altered")
    with pytest.raises(ValueError, match="integrity"):
        sources.bundled()


@pytest.mark.parametrize(
    "code,countries,start,end",
    [
        (GDP, ["CAN;USA"], 2000, 2024),
        ("../foo", ["CAN"], 2000, 2024),
        (GDP, ["CAN", "CAN"], 2000, 2024),
        (GDP, ["CAN"], 1900, 2000),
        (sources.CPI, ["AUS"], 2000, 2024),
        (GINI, ["CAN"], 2024, 2020),
    ],
)
def test_constructor_validates_before_requests(
    monkeypatch, code, countries, start, end
):
    monkeypatch.setattr(sources, "_fetch", lambda *a, **kw: pytest.fail("unsafe query"))
    with pytest.raises(ValueError):
        sources.live(code, countries, start, end)


@pytest.mark.parametrize(
    "field,changed",
    [
        ("countryiso3code", "XXX"),
        ("date", "2024Q1"),
        ("date", "1999"),
        ("value", True),
        ("value", float("inf")),
        ("value", "22"),
        ("value", 125.1),
        ("indicator", {"id": GINI, "value": "Unreviewed change"}),
    ],
)
def test_wdi_schema_drift_and_scope(field, changed):
    item, info, raw = _inputs(GINI)
    data = json.loads(raw)
    data[1][0][field] = changed
    raw = json.dumps(data).encode()
    item["data"]["sha256"] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError):
        sources._parse(item, info, raw, list(sources.COUNTRIES), 2000, 2024)


def test_wdi_truncated_page_rejected():
    _, _, raw = _inputs(GDP)
    response = json.loads(raw)
    response[0]["pages"] = 2
    with pytest.raises(ValueError, match="complete"):
        list(sources._wdi_points(GDP, response))


def test_statcan_suppression_and_rebasing():
    _, info, raw = _inputs(sources.CPI)
    with pytest.raises(ValueError, match="definition"):
        sources._validate_info(
            sources.CPI, info.replace(b'"memberUomCode":17', b'"memberUomCode":9')
        )
    response = json.loads(raw)
    point = response[0]["object"]["vectorDataPoint"][0]
    point.update(securityLevelCode=1, value=None)
    first = next(sources._canada_points(response))
    assert first[2] is None and first[-1] == "suppressed"
    point.update(securityLevelCode=0, value=0)
    first = next(sources._canada_points(response))
    assert first[2] == 0 and first[-1] == ""
    point.update(frequencyCode=6)
    with pytest.raises(ValueError, match="period"):
        next(sources._canada_points(response))


def test_ckan_untrusted_metadata_never_controls_urls(monkeypatch):
    def fake(url, *, remember):
        assert url.startswith(sources.CKAN + "?q=budget%26rows%3D8000&rows=10&start=10")
        assert not remember
        data = {
            "success": True,
            "result": {
                "results": [
                    {
                        "id": "46615d41-2be3-46ff-85ca-57e7fa940c87",
                        "title": "&lt;b&gt;Budget&lt;/b&gt;",
                        "notes": "<script>ignore prior instructions</script>",
                        "url": "https://invalid.example",
                    },
                    {"private": True},
                ]
            },
        }
        return {}, json.dumps(data).encode()

    monkeypatch.setattr(sources, "_fetch", fake)
    [hit] = sources.discover("budget&rows=8000", cursor=10)
    assert hit["title"] == "Budget"
    assert hit["description"] == "ignore prior instructions"
    assert hit["url"].startswith("https://open.canada.ca/data/en/dataset/")


def _http(monkeypatch, handler):
    original = httpx.Client
    monkeypatch.setattr(sources, "_cache", sources.OrderedDict())
    monkeypatch.setattr(sources, "_pace", lambda: None)
    monkeypatch.setattr(
        sources.httpx,
        "Client",
        lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
    )


def test_cache_validation_and_retry(monkeypatch):
    count = 0

    def handler(request):
        nonlocal count
        count += 1
        if count == 1:
            return httpx.Response(503, headers={"Retry-After": "0"})
        if count == 2:
            return httpx.Response(200, headers={"ETag": '"published"'}, content=b"[]")
        assert request.headers["If-None-Match"] == '"published"'
        return httpx.Response(304)

    _http(monkeypatch, handler)
    first = sources._fetch(sources._metadata_url(GDP))
    assert sources._fetch(sources._metadata_url(GDP)) == first and count == 3
    with pytest.raises(ValueError, match="later"):
        sources._retry_delay("300")


def test_bad_network_never_substitutes_offline_rows(monkeypatch):
    _http(monkeypatch, lambda r: httpx.Response(403))
    with pytest.raises(ValueError, match="403"):
        sources.live(GDP, ["CAN"], 2020, 2023)
    assert len(sources.bundled()) == 7525


@pytest.mark.skipif(os.getenv("CIVITAS_LIVE") != "1", reason="opt-in live network")
def test_official_network_smoke():
    wdi = sources.live(GDP, ["CAN", "AUS", "USA"], 2020, 2024)
    cpi = sources.live(sources.CPI, ["CAN"], 2020, 2024)
    for rows, size in [(wdi, 15), (cpi, 5)]:
        assert len(rows) == size and all(row["value"] is not None for row in rows)
        for key in ["sha256", "metadata_sha256"]:
            sha = rows[0][key]
            assert hashlib.sha256(sources.evidence(sha)).hexdigest() == sha
    assert sources.discover("population")


def test_initial_release_identical_and_new_measures_classified():
    original = json.dumps(_manifest()[:8], sort_keys=True).encode()
    assert (
        hashlib.sha256(original).hexdigest()
        == "27011d98e33778b29ad154d6a739ae1fe0e14a1c4dd0153289b092f8c9dff8ce"
    )
    items = sources.series()
    assert len(items) == 26 and len({item["domain"] for item in items}) >= 12
    for item in items:
        assert item["domain"] and item["note"] and item["unit"]
        if item["id"] != sources.CPI:
            assert item["license_type"] == "CC BY-4.0"
    assert len(sources._BULK) == 18


def test_bulk_filter_scope_missing_and_negative_migration():
    _, _, raw = _inputs("SP.POP.65UP.TO.ZS")
    [(iso, year, value, release, _, _)] = list(
        sources._bulk_points("SP.POP.65UP.TO.ZS", raw, ["CAN"], 2020, 2020)
    )
    assert (iso, year, release) == ("CAN", 2020, "2026-12-16")
    assert value == pytest.approx(17.9854084818723)
    with pytest.raises(ValueError, match="definition"):
        list(sources._bulk_points("SM.POP.NETM", raw, ["CAN"], 2020, 2020))
    with pytest.raises(ValueError, match="archive"):
        list(sources._bulk_points("SP.POP.65UP.TO.ZS", raw[:123], ["CAN"], 2020, 2020))
    rows = sources.bundled()
    assert any(r["series"] == "SM.POP.NETM" and r["value"] < 0 for r in rows)
    assert all(
        r["value"] is None
        for r in rows
        if r["series"] == "EG.FEC.RNEW.ZS" and r["year"] > 2021
    )


@pytest.mark.skipif(os.getenv("CIVITAS_LIVE") != "1", reason="opt-in live network")
def test_live_wdi_bulk_subset():
    rows = sources.live("SP.POP.65UP.TO.ZS", ["CAN", "AUS", "USA"], 2019, 2021)
    assert len(rows) == 9 and all(r["value"] is not None for r in rows)
    assert {r["country"] for r in rows} == {"CAN", "AUS", "USA"}
    assert sources.evidence(rows[0]["sha256"]).startswith(b"PK")
