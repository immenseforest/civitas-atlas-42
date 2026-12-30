from collections import Counter

import pytest

from atlas import quality, sources, store


def test_full_release_contract():
    rows = sources.bundled()
    counts = Counter()
    for spec in sources.series():
        subset = [r for r in rows if r["series"] == spec["id"]]
        report = quality.profile(subset, spec, list(sources.COUNTRIES), 2000, 2024)
        counts.update(report["totals"])
        for c in report["countries"]:
            assert c["expected"] == c["missing"] + c["reported"] == 25
            assert c["missing"] == len(c["gaps"])
    assert counts == {"expected": 7525, "missing": 518, "reported": 7007}


def test_zero_suppression_and_contract_failures():
    spec = store.measures()[sources.CPI]
    row = {
        "country": "CAN",
        "year": 2023,
        "source": spec["source"],
        "series": sources.CPI,
        "value": 0,
        "unit": spec["unit"],
        "frequency": "annual",
        "status_native": "",
        "status": "observed",
    }
    gap = dict(row, year=2024, value=None, status="suppressed")

    def run(rows):
        return quality.profile(rows, spec, ["CAN"], 2023, 2024)["countries"][0]

    c = run([row, gap])
    assert c == run([gap, row])
    assert c["latest"] == 2023 and c["value"] == 0 and c["flags"]["suppressed"] == 1
    for bad in [
        [row],
        [row, gap, row],
        [row, dict(gap, value=0)],
        [dict(row, status="unknown"), gap],
        [dict(row, unit="%"), gap],
        [dict(row, frequency="monthly"), gap],
    ]:
        with pytest.raises(ValueError):
            run(bad)
