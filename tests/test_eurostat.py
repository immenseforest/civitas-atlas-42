"""Offline JSON-stat replay and explicit official endpoint verification."""

import hashlib
import json
import os
from collections import OrderedDict

import httpx
import pytest

from atlas import eurostat as eu

SHA = "6e6996a50bfa81fbf9022ec5befeb2695cd5ecb383aae825a93a70cda050df1b"


@pytest.fixture
def snapshot():
    return json.loads(eu.evidence(SHA))


def decode(data):
    raw = json.dumps(data).encode()
    manifest = json.loads((eu.DATA / "manifest.json").read_bytes())
    return eu._parse(
        raw, manifest | {"sha256": hashlib.sha256(raw).hexdigest()}, "bundled"
    )


def test_pinned_release_offline_replay(monkeypatch):
    def block(*a, **kw):
        pytest.fail("Offline replay attempted HTTP")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", block)
    payload = eu.rows()
    m = payload["metadata"]
    assert m["origin"] == "bundled" and m["dataset"] == "ilc_lvho07a"
    assert m["release"] == "2026-12-08T23:00:00+0100"
    assert hashlib.sha256(eu.evidence(m["sha256"])).hexdigest() == SHA
    assert (
        m["url"] == eu.QUERY
        and m["doi"] in m["attribution"]
        and m["license"] == eu.LICENSE
    )
    assert m["count"] == 40 and m["missing"] == 1 and m["flagged"] == 5
    assert m["dimensions"] == {
        "freq": "A",
        "unit": "PC",
        "rskpovth": "TOTAL",
        "age": "TOTAL",
        "sex": "T",
    }
    index = {(r["country"], r["year"]): r for r in payload["rows"]}
    assert len(index) == len(payload["rows"]) == 40
    assert (
        index["FRA", 2021]["value"] is None
        and index["FRA", 2021]["status"] == "missing"
    )
    assert {key for key, v in index.items() if v["flag"] == "b"} == {
        ("DEU", 2020),
        ("DEU", 2023),
        ("FRA", 2020),
        ("FRA", 2022),
        ("NLD", 2016),
    }
    assert index["DEU", 2020]["flag_label"] == "break in time series"
    assert {k: v["value"] for (k, y), v in index.items() if y == 2024} == {
        "DEU": 12.0,
        "FRA": 7.0,
        "NLD": 6.9,
        "SWE": 10.6,
    }
    assert eu.rows() == payload


def test_dense_and_sparse_coordinates_match(snapshot):
    # Reverse the order of the numerical coordinates and the corresponding arrays.
    snapshot["dimension"]["geo"]["category"]["index"] = {
        "DE": 3,
        "FR": 2,
        "NL": 1,
        "SE": 0,
    }
    snapshot["dimension"]["time"]["category"]["index"] = {
        str(y): 2024 - y for y in eu.YEARS
    }
    for field in ["value", "status"]:
        snapshot[field] = [snapshot[field].get(str(i)) for i in reversed(range(40))]
    assert decode(snapshot)["rows"] == eu.rows()["rows"]


def test_zero_and_confidentiality(snapshot):
    snapshot["value"]["0"] = 0
    snapshot["status"]["16"] = "C"
    rows = decode(snapshot)["rows"]
    assert rows[0]["value"] == 0 and rows[0]["status"] == "observed"
    assert rows[16]["value"] is None and rows[16]["status"] == "suppressed"


@pytest.mark.parametrize(
    ("path", "replacement"),
    [
        (("extension", "id"), "UNKNOWN"),
        (("source",), "other"),
        (("class",), "error"),
        (("dimension", "unit", "category", "label", "PC"), "Persons"),
        (("dimension", "rskpovth", "category", "index"), {"B_60": 0}),
        (("dimension", "geo", "category", "index", "FR"), 0),
        (("dimension", "time", "category", "index", "2017"), 10),
        (("status", "1"), "unknown"),
        (("status", "1"), "C"),
        (("status", "1"), "m"),
        (("value", "1"), False),
        (("value", "1"), -1),
        (("value", "1"), 101),
        (("value", "1"), "17"),
        (("value", "1"), float("nan")),
        (("value", "40"), 1),
        (("value",), []),
        (("value",), {}),
    ],
)
def test_drift_rejected(snapshot, path, replacement):
    branch = snapshot
    for key in path[:-1]:
        branch = branch[key]
    branch[path[-1]] = replacement
    with pytest.raises(ValueError):
        decode(snapshot)


def test_invalid_source_and_duplicate_key_guard(tmp_path, monkeypatch):
    original = eu.evidence(SHA)
    manifest = json.loads((eu.DATA / "manifest.json").read_bytes())
    with pytest.raises(ValueError, match="query"):
        eu._parse(original, manifest | {"url": "https://example.org/"}, "bundled")
    altered = original.replace(b'"0":15.6', b'"0":15.6,"0":11')
    with pytest.raises(ValueError, match="Duplicate"):
        eu._parse(
            altered,
            manifest | {"sha256": hashlib.sha256(altered).hexdigest()},
            "bundled",
        )
    monkeypatch.setattr(eu, "DATA", tmp_path)
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    (tmp_path / (SHA + ".json")).write_bytes(altered)
    with pytest.raises(ValueError, match="digest"):
        eu.rows()
    with pytest.raises(ValueError, match="digest"):
        eu.evidence("../manifest")


def test_live_revision_and_failure_leave_bundle_intact(monkeypatch, snapshot):
    before = eu.rows()
    monkeypatch.setattr(eu, "_recent", OrderedDict())
    snapshot["value"]["0"] = 11
    revised = json.dumps(snapshot).encode()
    answers = iter([httpx.Response(200, content=revised), httpx.Response(403)])

    def send(transport, request):
        assert str(request.url) == eu.QUERY and request.method == "GET"
        return next(answers)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    result = eu.live()
    assert result["rows"][0]["value"] == 11
    assert result["metadata"]["origin"] == "live"
    assert eu.evidence(result["metadata"]["sha256"]) == revised
    with pytest.raises(ValueError, match="403"):
        eu.live()
    assert before == eu.rows()


@pytest.mark.skipif(
    os.getenv("CIVITAS_LIVE") != "1", reason="opt-in public Eurostat request"
)
def test_live_official_response():
    result = eu.live()
    m = result["metadata"]
    assert m["origin"] == "live" and m["count"] == 40 and m["missing"] < 40
    assert hashlib.sha256(eu.evidence(m["sha256"])).hexdigest() == m["sha256"]
    assert eu.rows()["metadata"]["sha256"] == SHA
