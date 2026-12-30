"""Small synthetic checks plus a pinned release example."""

import json

import pytest

from atlas.discovery import run
from atlas.sources import bundled

BASE = {
    "mode": "patterns",
    "a": "CAN",
    "b": "AUS",
    "x": "x",
    "y": "y",
    "countries": ["CAN", "AUS", "USA"],
    "fields": ["x", "y"],
    "start": 2000,
    "end": 2009,
    "strict": False,
    "lag": 0,
}


def series(vals, c="CAN", f="x", unit=None):
    return [
        {"country": c, "series": f, "year": 2000 + i, "unit": unit or f, "value": v}
        for i, v in enumerate(vals)
    ]


def test_mix_lag_orientation_and_missing():
    x = [1, 5, 2, 7, 6, 8, 9, 4, 3]
    rows = series(x) + series([None] + x, "AUS", "y")
    report = run(rows, BASE | {"mode": "mix", "lag": 1})
    item = report["chosen"]
    assert item["n"] == 9 and item["pearson"] == pytest.approx(1)
    assert item["years"] == list(range(2000, 2009))
    assert item["y_years"] == list(range(2001, 2010))
    assert report["pairs"][0]["x"] == report["pairs"][0]["y"] == 1
    assert item["x_unit"] == "x" and item["y_unit"] == "y"
    assert all(p["difference"] is None for p in report["pairs"])
    assert not report["matrix"] and not report["peers"] and not report["lags"]
    assert [i["lag"] for i in run(rows, BASE)["lags"]] == list(range(-3, 4))
    opposite = run(rows, BASE | {"a": "AUS", "b": "CAN", "x": "y", "y": "x", "lag": -1})
    assert opposite["chosen"]["years"] == item["y_years"]
    assert opposite["lags"][2]["pearson"] == pytest.approx(1)


def test_same_field_only_and_zero_base():
    rows = series([0, 10, None, 30]) + series([5, 15, 20, 10], "AUS")
    rows[3]["status"] = "withheld"
    p = run(rows, BASE | {"y": "x", "mode": "mix"})["pairs"]
    assert p[0]["difference"] == 5 and p[0]["pct_difference"] is None
    assert p[1]["difference"] == 5 and p[1]["pct_difference"] == pytest.approx(50)
    assert [i["x_status"] for i in p[2:5]] == ["missing", "suppressed", "absent"]
    rows = series([1], unit="kg") + series([2], "AUS", "y", "kg")
    assert run(rows, BASE)["pairs"][0]["difference"] is None


def test_disjoint_constant_and_short_samples_visible():
    rows = (
        series([None] * 5 + [1] * 5)
        + series(range(5), "CAN", "y")
        + series([2] * 10, "AUS", "y")
    )
    out = run(rows, BASE)
    assert len(out["matrix"]) == 3
    assert all(i["n"] == 0 and i["score"] is None for i in out["matrix"])
    assert out["chosen"]["pearson"] is None
    assert out["chosen"]["spearman"] is None
    assert out["chosen"]["n"] == 5
    assert all(i["score"] is None for i in out["lags"])
    assert out["chosen"]["needed"] and out["chosen"]["alternatives"]
    short = run([], BASE | {"end": 2000})
    assert short["lags"][0]["total"] == 0 and not short["lags"][0]["years"]
    json.dumps(short, allow_nan=False)


def test_coverage_stability_and_reversals():
    rows = series(range(10)) + series([10, 9, 8, 7, 6, 5, 4, 3, 2, None], "CAN", "y")
    out = run(rows, BASE | {"b": "CAN"})
    first = out["matrix"][0]
    assert first["pearson"] == pytest.approx(-1) and first["score"] == pytest.approx(
        0.9
    )
    assert first["split"]["early_n"] == 5 and first["split"]["late_n"] == 4
    assert first["diff_n"] == 8 and first["diff_pearson"] is None
    assert out["chosen"] == out["lags"][3] == first
    flip = run(
        series(range(10)) + series([1, 2, 3, 4, 5, 12, 11, 10, 9, 8], "AUS", "y"), BASE
    )["chosen"]
    assert flip["split_reversal"] and flip["reversal"] and flip["score"] == 0
    sparse = run(
        series(range(10)) + series([1, 2, 3, 4, 5, 6, 7, 8], "AUS", "y"), BASE
    )["chosen"]
    assert sparse["n"] == 8 and sparse["score"] is None
    assert sparse["split"]["late_n"] == 3


def test_strict_applies_to_every_field_and_both_dates():
    plan = BASE | {"countries": ["CAN", "AUS"], "lag": 1, "strict": True}
    rows = [
        r
        for c in plan["countries"]
        for f in plan["fields"]
        for r in series(range(10), c, f)
    ]
    rows[12]["value"] = None
    out = run(rows, plan)
    assert out["chosen"]["years"] == [2000] + list(range(2003, 2009))
    assert out["chosen"]["excluded"] == 2 and out["chosen"]["missing"] == 2
    assert out["chosen"]["diff_n"] == 5
    assert all(r["n"] == 9 for r in out["matrix"])
    assert out == run(rows[::-1], plan)


def test_peers_have_shared_endpoints_and_exclude_self():
    rows = (
        series([20, 10, 15, 17])
        + series([None, 10, 11], "AUS")
        + series([2, 5, 7, 9], "USA")
    )
    plan = BASE | {"fields": ["x"], "y": "x"}
    first = run(rows, plan)["peers"][0]
    assert (first["start"], first["end"]) == (2001, 2002)
    assert first["change_pct"] == pytest.approx(50)
    assert first["peer_min"] == pytest.approx(10) and first[
        "peer_max"
    ] == pytest.approx(40)
    assert first["peer_n"] == 2 and first["peer_pct"] == pytest.approx(25)
    assert first["divergence_pp"] == pytest.approx(25)
    rows[1]["value"] = 0
    peers = run(rows, plan)["peers"]
    assert peers[0]["change_pct"] is None and peers[0]["divergence_pp"] is None
    assert peers[1]["peer_n"] == 1 and peers[1]["peer_pct"] is None
    rows[2]["value"] = None
    assert all(r["start"] is None for r in run(rows, plan)["peers"])


def test_fail_closed_on_duplicates_unit_changes_or_large_scan():
    rows = series([1])
    with pytest.raises(ValueError, match="Duplicate"):
        run(rows + rows, BASE)
    with pytest.raises(ValueError, match="units"):
        run(rows + series([1], "AUS", "x", "other"), BASE)
    with pytest.raises(ValueError):
        run(rows, BASE | {"fields": list("abcdefg")})


def test_real_shared_trend_and_differences_disagree():
    plan = BASE | {
        "a": "AUS",
        "x": "NY.GDP.PCAP.KD",
        "y": "SP.POP.TOTL",
        "fields": ["NY.GDP.PCAP.KD", "SP.POP.TOTL", "SI.POV.GINI"],
        "end": 2024,
    }
    out = run(bundled(), plan)
    c = out["chosen"]
    assert c["pearson"] == pytest.approx(0.97605424474)
    assert c["diff_pearson"] == pytest.approx(-0.38678088618)
    assert c["diff_n"] == 24 and c["diff_reversal"] and c["reversal"]
    assert c["score"] == pytest.approx(0.93162152668)
    assert "reverses" in c["observation"]
    json.dumps(out, allow_nan=False)
