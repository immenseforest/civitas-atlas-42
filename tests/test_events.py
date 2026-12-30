"""Independent references for equal-country, equal-year descriptive comparisons."""

import itertools

import numpy as np
import pytest
from pydantic import ValidationError

from atlas import event_math, events

BASE = {
    "focal": "USA",
    "peers": ["CAN", "AUS"],
    "outcome": "NY.GDP.PCAP.KD",
    "marker": "govinfo-117publ58",
    "before": 5,
    "after": 3,
}


def fixture():
    # Pre gaps 0,2,4,6,8. Post gap jumps to 20. Deliberate marker-year outlier.
    rows = []
    for year, country in itertools.product(range(2016, 2025), ["USA", "CAN", "AUS"]):
        k = year - 2021
        v = {
            "CAN": 0,
            "AUS": 10,
            "USA": (5 + 2 * (k + 5) if k < 0 else 1e6 if k == 0 else 25),
        }[country]
        rows.append(
            {
                "year": year,
                "country": country,
                "series": BASE["outcome"],
                "value": v,
                "unit": "USD",
                "source": "World Bank WDI",
                "frequency": "annual",
                "base": "2015",
                "scale": 1,
                "currency": "USD",
                "sha256": "test",
                "metadata_sha256": "test",
                "release": "test",
                "dimensions": "national",
                "geo_vintage": "as reported",
                "status": "observed",
            }
        )
    return rows


def drop(rows, country, year):
    r = next(r for r in rows if r["country"] == country and r["year"] == year)
    r.update(value=None, status="missing")


def study(rows):
    return event_math.compare(rows, BASE, 2021, "USD")


def test_known_step_zero_reference_and_placebo():
    result = study(fixture())
    assert result["gap"] == {"before": 4, "after": 20, "change": 16}
    assert result["focal"]["change"] == 16 and result["peers"]["change"] == 0
    assert result["pre_slope"] == 2
    assert result["placebo"]["gap_change"] == 6
    assert result["baseline_gap"] == 8
    assert result["bins"][4]["relative_gap"] == 0
    assert result["bins"][6]["relative_gap"] == 12
    assert result["bins"][0]["values"]["CAN"] == 0
    event = result["bins"][5]
    assert event["values"]["USA"] == 1e6
    assert (
        event["status"] == "marker year" and event["gap"] is event["peer_mean"] is None
    )
    assert not event["included"] and event["relative_gap"] is None


def test_unequal_support_calendar_slope_and_no_replacement_baseline():
    rows = fixture()
    drop(rows, "CAN", 2017)
    drop(rows, "AUS", 2020)
    drop(rows, "USA", 2023)
    result = study(rows)
    assert result["before_years"] == [2016, 2018, 2019]
    assert result["after_years"] == [2022, 2024]
    assert result["bins"][1]["peer_mean"] is None
    assert result["baseline_gap"] is result["placebo"] is None
    assert all(b["relative_gap"] is None for b in result["bins"])
    assert result["pre_slope"] == pytest.approx(
        np.polyfit([2016, 2018, 2019], [0, 4, 6], 1)[0]
    )
    assert result["gap"]["change"] == pytest.approx(20 - np.mean([0, 4, 6]))
    drop(rows, "USA", 2016)
    assert study(rows)["pre_slope"] is None
    drop(rows, "USA", 2022)
    drop(rows, "CAN", 2024)
    assert study(rows)["gap"]["change"] is None


@pytest.mark.parametrize(
    "bad",
    [
        {"unit": "PPP"},
        {"base": "2017"},
        {"sha256": "other"},
        {"frequency": "month"},
        {"status": "suppressed"},
    ],
)
def test_unsupported_input(bad):
    rows = fixture()
    rows[-1].update(bad)
    with pytest.raises(ValueError):
        study(rows)


@pytest.mark.parametrize(
    "bad",
    [
        {"peers": ["USA"]},
        {"peers": []},
        {"peers": ["CAN", "CAN"]},
        {"peers": ["CAN", "AUS", "SWE", "FRA", "GBR"]},
        {"focal": "ABC"},
        {"outcome": "v41693271"},
        {"marker": None},
        {"marker": "fake"},
        {"hypothetical": "2019-10-15"},
        {"marker": None, "hypothetical": "2021-02-29"},
        {"marker": None, "hypothetical": "2025-01-01"},
        {"before": 0},
        {"after": 7},
        {"before": True},
        {"sql": "select 1"},
    ],
)
def test_bounded_plan(bad):
    with pytest.raises(ValidationError):
        events.EventPlan(**(BASE | bad))


def test_date_kind():
    scenario = events.EventPlan(
        **(BASE | {"marker": None, "hypothetical": "2020-02-29"})
    )
    assert scenario.record() == {
        "title": "Hypothetical date",
        "date_kind": "Hypothetical",
        "date": "2020-02-29",
    }
    assert (
        events.EventPlan(**(BASE | {"marker": "scotus-22-1008"})).record()["date_kind"]
        == "Decision"
    )
