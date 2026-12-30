"""All fixtures here are synthetic, used only to check the analysis engine."""

import json

import numpy as np
import pytest
from scipy.stats import pearsonr, spearmanr

from atlas.analysis import analyze


def series(values, key="x", country="CAN", **kwargs):
    return [
        {
            "series": key,
            "country": country,
            "year": t,
            "value": v,
            "unit": key,
            **kwargs,
        }
        for t, v in enumerate(values, 2000)
    ]


def run(xs, ys, **kwargs):
    return analyze(
        series(xs) + series(ys, "y"),
        "x",
        "y",
        ["CAN"],
        2000,
        1999 + max(len(xs), len(ys)),
        **kwargs,
    )


def test_scipy_parity_ties_fisher_and_reproducible_bootstrap():
    xs = [2, 4, 7, 5, 7, 8, 8, 8, 10, 10, 12, 11]
    ys = [4, 1, 8, 9, 5, 8, 5, 4, 11, 4, 13, 15]
    result = run(xs, ys)
    summary = result["summary"]
    pearson = pearsonr(xs, ys)
    assert summary["pearson"] == pytest.approx(pearson.statistic, abs=1e-12)
    assert summary["spearman"] == pytest.approx(spearmanr(xs, ys).statistic, abs=1e-12)
    assert (summary["ci_low"], summary["ci_high"]) == pytest.approx(
        tuple(pearson.confidence_interval(0.95)), abs=1e-12
    )
    assert -1 <= summary["spearman_ci_low"] < summary["spearman_ci_high"] <= 1
    assert summary["x"]["sd"] == pytest.approx(np.std(xs, ddof=1))
    assert summary["x"]["median"] == np.median(xs)
    assert summary["x"]["mean"] == np.mean(xs)
    assert summary["x"]["change_pct"] == pytest.approx(450)
    assert result == run(xs, ys)
    json.dumps(result, allow_nan=False)


def test_missing_absent_withheld_and_zero_are_distinct():
    rows = series([1, 0, None, 20, 31, 12, 15]) + series([4] * 6, "y")
    rows[3]["status"] = "withheld"
    rows[4]["suppressed"] = True
    result = analyze(rows, "x", "y", ["CAN"], 2000, 2006)
    p = result["pairs"]
    assert p[1]["x"] == 0 and p[1]["x_growth"] == -100
    assert p[2]["x"] is None and p[2]["x_status"] == "missing"
    assert p[3]["x"] is None and p[3]["x_status"] == "suppressed"
    assert p[4]["x"] is None and p[5]["x_growth"] is None
    assert p[6]["y_status"] == "absent" and p[6]["x_growth"] == pytest.approx(25)
    assert result["summary"]["n"] == 3
    assert result["summary"]["x"]["n"] == 4
    assert result["summary"]["y"]["n"] == 6
    assert result["summary"]["coverage"] == pytest.approx(3 / 7)


def test_growth_no_division_by_zero_or_across_gaps():
    values = run([0, 9, None, 15, 18], [5, 8, 6, 4, 10])
    assert [p["x_growth"] for p in values["pairs"]] == [None] * 4 + [pytest.approx(20)]
    assert values["summary"]["x"]["change_pct"] is None
    assert values["summary"]["y"]["change_pct"] == pytest.approx(100)


def test_common_coverage_keeps_full_grid_and_marks_exclusions():
    rows = (
        series([1, 2, 3, 4])
        + series([4, 3, 2, 1], "y")
        + series([None, 10, 20, 30], country="USA")
        + series([99, 10, None, 30], "y", "USA")
    )

    def query(strict):
        return analyze(rows, "x", "y", ["CAN", "USA"], 2000, 2003, strict=strict)

    full, common = query(False), query(True)
    assert full["summary"]["n"] == 6
    assert full["summary"]["x"]["change_pct"] is None
    s = common["summary"]
    assert (s["available"], s["n"], s["total"], s["coverage"]) == (6, 4, 8, 0.5)
    assert [p["year"] for p in common["pairs"] if p["included"]] == [2001, 2003] * 2
    assert common["pairs"][0]["paired"] and not common["pairs"][0]["included"]
    assert common["pairs"][3]["x_growth"] is None
    assert [c["x"]["n"] for c in common["by_country"]] == [2, 2]
    assert s["x"]["first"] == 6 and s["x"]["last"] == 17
    assert [c["n"] for c in common["sensitivity"]] == [2, 2]
    assert full["sensitivity"][1]["pearson"] == pytest.approx(-1)


@pytest.mark.parametrize(
    "lag,expected",
    [
        (1, [(2000, 2001, 1, 5), (2001, 2002, 2, 6)]),
        (-1, [(2001, 2000, 2, 4), (2002, 2001, 3, 5)]),
        (2, [(2000, 2002, 1, 6)]),
    ],
)
def test_lag_stays_inside_window(lag, expected):
    result = run([1, 2, 3], [4, 5, 6], lag=lag)
    assert [
        (p["year"], p["y_year"], p["x"], p["y"]) for p in result["pairs"]
    ] == expected
    assert result["summary"]["pearson"] is None


@pytest.mark.parametrize(
    "xs,ys",
    [
        ([1, 1, 1], [3, 4, 5]),
        ([1, 2, 3], [2, None, 3]),
        ([None] * 4, [None] * 4),
    ],
)
def test_insufficient_overlap_or_no_variation_is_unavailable(xs, ys):
    result = run(xs, ys)
    for field in (
        "pearson",
        "spearman",
        "ci_low",
        "ci_high",
        "spearman_ci_low",
        "spearman_ci_high",
    ):
        assert result["summary"][field] is None
    assert result["model"] is None
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize(
    "field,replacement",
    [
        ("base", "2017 PPP"),
        ("currency", "EUR"),
        ("unit", "USD"),
        ("scale", 1000),
        ("ppp_vintage", "2021"),
        ("dimensions", "rural"),
        ("frequency", "monthly"),
        ("geo_vintage", "2021"),
        ("year", "2001"),
        ("value", 1e200),
        ("value", float("nan")),
        ("value", float("inf")),
        ("value", "12"),
        ("value", False),
    ],
)
def test_incompatible_or_invalid_observations_fail_closed(field, replacement):
    rows = series([1, 2], geo_vintage="2020")
    rows[1][field] = replacement
    with pytest.raises(ValueError):
        analyze(rows, "x", "y", ["CAN"], 2000, 2001)


def test_repeated_keys_and_geography_mismatches_fail_before_pairing():
    rows = series([5], geo_vintage="2020")
    with pytest.raises(ValueError, match="Duplicate"):
        analyze(rows + rows, "x", "y", ["CAN"], 2000, 2001)
    with pytest.raises(ValueError, match="vintage"):
        analyze(
            rows + series([8], "y", geo_vintage="2021"), "x", "y", ["CAN"], 2000, 2001
        )
    with pytest.raises(ValueError, match="Duplicate"):
        analyze(rows, "x", "y", ["CAN", "CAN"], 2000, 2001)
    with pytest.raises(ValueError, match="year range"):
        analyze(rows, "x", "y", ["CAN"], 2000, 2001, lag=2)


def test_known_gini_scale_and_self_comparison_warning():
    s = "SI.POV.GINI"
    result = analyze(series([5, 10, 20], s), s, s, ["CAN"], 2000, 2002)
    assert result["summary"]["pearson"] == pytest.approx(1)
    assert any("0–100" in w for w in result["warnings"])
    assert any("self-comparison" in w for w in result["warnings"])
    assert result["model"] is None
    with pytest.raises(ValueError, match="Gini"):
        analyze(series([101], s), s, "y", ["CAN"], 2000, 2001)


def test_panel_recovers_known_slope_on_unbalanced_data():
    countries = ["CAN", "USA", "AUS"]
    rows = []
    for i, country in enumerate(countries):
        xs = [float((i + 1) * j**2) for j in range(7)]
        ys = [3.5 * v - 50 * i + 25 * j for j, v in enumerate(xs)]
        if i == 1:
            ys[3] = None
        rows += series(xs, country=country) + series(ys, "y", country)
    report = analyze(rows, "x", "y", countries, 2000, 2006)
    assert report == analyze(rows[::-1], "x", "y", countries, 2000, 2006)
    model = report["model"]
    assert model["n"] == 20 and model["df_resid"] == 10
    assert model["slope"] == pytest.approx(3.5, abs=1e-12)
    assert model["partial_r2"] == pytest.approx(1, abs=1e-12)


def test_year_only_predictor_has_no_identifiable_panel_slope():
    rows = []
    for i, country in enumerate(["CAN", "USA"]):
        rows += series(range(8), country=country) + series(
            [j * (i + 1) for j in range(8)], "y", country
        )
    assert analyze(rows, "x", "y", ["CAN", "USA"], 2000, 2007)["model"] is None


def test_reordering_countries_preserves_bootstrap_intervals():
    rows = series([1, 2, 3, 4, 5, 6]) + series([2, 1, 3, 5, 4, 6], "y")
    rows += series([9, 8, 7, 6, 5, 4], country="USA") + series(
        [3, 4, 2, 1, 8, 4], "y", "USA"
    )
    first = analyze(rows, "x", "y", ["USA", "CAN"], 2000, 2005)["summary"]
    second = analyze(rows, "x", "y", ["CAN", "USA"], 2000, 2005)["summary"]
    assert first["spearman_ci_low"] == second["spearman_ci_low"]
    assert first["spearman_ci_high"] == second["spearman_ci_high"]
