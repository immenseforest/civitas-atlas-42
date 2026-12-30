"""Read-only quality contract over one pinned annual series."""

import json
from collections import Counter
from math import isfinite

from . import discovery, sources, store


def profile(rows, spec, countries, start, end):
    expected = set(range(start, end + 1))
    by_country = {c: {} for c in countries if c in spec["countries"]}
    for r in rows:
        c, y, v, status = r["country"], r["year"], r["value"], r["status"]
        if (
            c not in by_country
            or y not in expected
            or y in by_country[c]
            or r["unit"] != spec["unit"]
            or r["frequency"] != "annual"
            or r["series"] != spec["id"]
            or r["source"] != spec["source"]
            or status not in {"observed", "missing", "withheld", "suppressed"}
            or (status == "observed") != (v is not None)
            or (v is not None and (type(v) not in (int, float) or not isfinite(v)))
        ):
            raise ValueError(
                "Annual contract failed. Check scope, duplicates, units and flags."
            )
        discovery._value(r)
        by_country[c][y] = r
    result = []
    for c, points in by_country.items():
        if set(points) != expected:
            raise ValueError(
                "Annual record absent. Check the release before interpreting gaps."
            )
        gaps = sorted(y for y, r in points.items() if r["value"] is None)
        last = max(expected.difference(gaps), default=None)
        result.append(
            {
                "country": c,
                "expected": len(expected),
                "reported": len(expected) - len(gaps),
                "missing": len(gaps),
                "gaps": gaps,
                "latest": last,
                "value": points[last]["value"] if last else None,
                "flags": dict(Counter(r["status"] for r in points.values())),
                "native": dict(
                    Counter(
                        r["status_native"]
                        for r in points.values()
                        if r["status_native"]
                    )
                ),
            }
        )
    totals = {k: sum(r[k] for r in result) for k in ["expected", "reported", "missing"]}
    return {
        "totals": totals,
        "countries": result,
        "excluded": [c for c in countries if c not in by_country],
    }


def inspect(code, countries, start, end):
    spec = store.measures().get(code)
    if (
        not spec
        or not 2000 <= start <= end <= 2024
        or not countries
        or len(set(countries)) != len(countries)
        or not set(countries) <= sources.COUNTRIES.keys()
    ):
        raise ValueError(
            "Select one catalogue field, distinct countries and years within 2000–2024."
        )
    key = store.bundled()
    manifest = (sources.DATA / "manifest.json").read_bytes()
    entry = next(e for e in json.loads(manifest) if e["series"] == code)
    meta = entry["metadata"]["sha256"]
    raw = entry["data"]["sha256"]
    definition = json.loads(sources.evidence(meta))
    sources.evidence(raw)
    allowed = [c for c in countries if c in spec["countries"]]
    rows = []
    if allowed:
        plan = store.Plan(x=code, y=code, countries=allowed, start=start, end=end)
        table, _ = store.query(plan, key)
        rows = table.to_pylist()
        if any(r["sha256"] != raw or r["metadata_sha256"] != meta for r in rows):
            raise ValueError("Evidence does not match the selected release.")
    cpi = code == sources.CPI
    origin = (
        definition[0]["object"]["SeriesTitleEn"]
        if cpi
        else definition[1][0].get("sourceNote")
    )
    return dict(
        **profile(rows, spec, countries, start, end),
        snapshot=key,
        manifest_sha256=store.digest(manifest),
        source_entry=entry,
        selection={"series": code, "countries": countries, "start": start, "end": end},
        indicator=spec,
        definition=origin or spec["native_label"],
        attribution=(
            f"Adapted from Statistics Canada, Consumer Price Index, annual average, not seasonally adjusted, {start}–{end}. This does not constitute an endorsement by Statistics Canada of this product."
            if cpi
            else rows[0]["attribution"]
        ),
        releases=sorted({r["release"] for r in rows if r["release"]}),
        contract="Annual national CPI · table 18-10-0005-01"
        if cpi
        else "Annual national indicators · WDI source 2",
    )
