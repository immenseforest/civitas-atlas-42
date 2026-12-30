"""Annual event-time arithmetic. Standard library only so exported studies replay offline."""

from math import isfinite
from statistics import fmean


def compare(observations, plan, year, unit):
    focal, peers = plan["focal"], plan["peers"]
    members = [focal, *peers]
    start, end = year - plan["before"], year + plan["after"]
    index = {}
    signature = None
    for row in observations:
        key = (row["country"], row["year"])
        if key in index or key[0] not in members or not start <= key[1] <= end:
            raise ValueError("Duplicate or out-of-scope record.")
        definition = tuple(
            row[k]
            for k in (
                "unit",
                "base",
                "currency",
                "scale",
                "dimensions",
                "geo_vintage",
                "sha256",
                "metadata_sha256",
                "release",
            )
        )
        if (
            row["series"] != plan["outcome"]
            or row["source"] != "World Bank WDI"
            or row["frequency"] != "annual"
            or row["unit"] != unit
            or (signature is not None and signature != definition)
        ):
            raise ValueError("Incompatible outcome, units or source releases.")
        signature = definition
        value = row["value"]
        if row["status"] not in {"observed", "missing", "suppressed", "withheld"} or (
            row["status"] == "observed"
        ) != (value is not None):
            raise ValueError("Value and reporting status disagree.")
        if value is not None:
            if type(value) not in (float, int) or not isfinite(value):
                raise ValueError("Expected a finite annual value.")
            if plan["outcome"] == "SI.POV.GINI" and not 0 <= value <= 100:
                raise ValueError(
                    "World Bank Gini observations must be on the 0–100 scale."
                )
        index[key] = value

    bins = []
    for t in range(start, end + 1):
        outside = not 2000 <= t <= 2024
        if not outside and any((c, t) not in index for c in members):
            raise ValueError("Missing annual record in the pinned snapshot.")
        values = {c: index.get((c, t)) for c in members}
        gaps = [c for c, v in values.items() if v is None]
        why = (
            "marker year"
            if t == year
            else "outside release"
            if outside
            else "missing " + ", ".join(gaps)
            if gaps
            else "included"
        )
        use = why == "included"
        mean = fmean(values[c] for c in peers) if use else None
        bins.append(
            {
                "year": t,
                "bin": t - year,
                "values": values,
                "status": why,
                "included": use,
                "peer_mean": mean,
                "gap": values[focal] - mean if use else None,
            }
        )
    baseline = bins[plan["before"] - 1]["gap"]
    for b in bins:
        b["relative_gap"] = (
            b["gap"] - baseline if baseline is not None and b["included"] else None
        )
    pre = [b for b in bins if b["included"] and b["bin"] < 0]
    post = [b for b in bins if b["included"] and b["bin"] > 0]

    def metrics(read):
        left = fmean(map(read, pre)) if pre else None
        right = fmean(map(read, post)) if post else None
        return {
            "before": left,
            "after": right,
            "change": right - left if pre and post else None,
        }

    slope = None
    if len(pre) >= 3:
        xbar = fmean(b["bin"] for b in pre)
        ybar = fmean(b["gap"] for b in pre)
        slope = sum((b["bin"] - xbar) * (b["gap"] - ybar) for b in pre) / sum(
            (b["bin"] - xbar) ** 2 for b in pre
        )
    # Fixed, fully pre-marker exercise. Never choose the most favorable pseudo-year.
    gaps = {b["bin"]: b["gap"] for b in pre}
    placebo = None
    if all(k in gaps for k in (-5, -4, -2, -1)):
        placebo = {
            "year": year - 3,
            "before": [year - 5, year - 4],
            "after": [year - 2, year - 1],
            "gap_change": fmean([gaps[-2], gaps[-1]]) - fmean([gaps[-5], gaps[-4]]),
        }
    return {
        "bins": bins,
        "before_years": [b["year"] for b in pre],
        "after_years": [b["year"] for b in post],
        "baseline_gap": baseline,
        "pre_slope": slope,
        "placebo": placebo,
        "focal": metrics(lambda b: b["values"][focal]),
        "peers": metrics(lambda b: b["peer_mean"]),
        "gap": metrics(lambda b: b["gap"]),
    }
