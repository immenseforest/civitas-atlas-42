"""Portable exploratory comparisons. Python 3.12+ standard library only."""

from __future__ import annotations

import math
import re
from itertools import combinations, pairwise
from statistics import correlation, median

# These fields identify a comparable series. Geography and time have separate keys.
_DEFINITION = (
    "unit",
    "scale",
    "base",
    "base_year",
    "currency",
    "ppp_vintage",
    "price_basis",
    "denominator",
    "source",
    "dimensions",
    "welfare_concept",
    "survey_method",
)


def _validate(plan):
    if plan["mode"] not in ("mix", "patterns"):
        raise ValueError("Choose mix or patterns.")
    for key, pattern, limit in (
        ("countries", "[A-Z]{3}", 16),
        ("fields", "[A-Za-z0-9_.-]{1,60}", 6),
    ):
        items = plan[key]
        if (
            not isinstance(items, list)
            or len(items) > limit
            or len(items) != len(set(items))
        ):
            raise ValueError(f"Choose at most {limit} distinct {key}.")
        if plan["mode"] == "patterns" and not items:
            raise ValueError(f"Choose {key} for pattern discovery.")
        axes = ("a", "b") if key == "countries" else ("x", "y")
        if any(
            not isinstance(i, str) or not re.fullmatch(pattern, i)
            for i in items + [plan[k] for k in axes]
        ):
            raise ValueError(f"Invalid {key}.")
    if (
        any(type(plan[k]) is not int for k in ("start", "end", "lag"))
        or type(plan["strict"]) is not bool
    ):
        raise ValueError("Years and lag must be integers and strict must be boolean.")
    if not 0 <= plan["end"] - plan["start"] <= 80 or abs(plan["lag"]) > 10:
        raise ValueError("Choose up to 81 years and a lag within ±10 years.")


def _value(row):
    status = str(row.get("status", "")).lower()
    if row.get("suppressed") or status in {"suppressed", "withheld", "confidential"}:
        return None, "suppressed"
    value = row["value"]
    if row.get("missing") or status == "missing" or value is None:
        return None, "missing"
    if type(value) not in (int, float) or not -1e100 <= value <= 1e100:
        raise ValueError("Expected a finite numeric value or null.")
    if row["series"] == "SI.POV.GINI" and not 0 <= value <= 100:
        raise ValueError("World Bank Gini observations must be on the 0–100 scale.")
    return float(value), "observed"


def _index(rows, axes, years):
    values, definitions, vintages, units = {}, {}, {}, {}
    wanted = {field for _, field in axes}
    for row in rows:
        c, f, t = row["country"], row["series"], row["year"]
        if f not in wanted:
            continue
        # Preserve labels even if the selected country has no observations.
        if row.get("unit"):
            units.setdefault(f, row["unit"])
        if (c, f) not in axes or t not in years:
            continue
        key = (c, f, t)
        if key in values:
            raise ValueError(f"Duplicate {c}, {f}, {t}. Select one slice and release.")
        if type(t) is not int or str(row.get("frequency", "annual")).lower() not in {
            "annual",
            "a",
            "y",
            "yearly",
        }:
            raise ValueError("Only annual observations are supported.")
        if not isinstance(row.get("unit"), str) or not row["unit"].strip():
            raise ValueError(f"Missing unit for {f}.")
        signature = tuple(row.get(k) for k in _DEFINITION)
        if definitions.setdefault(f, signature) != signature:
            raise ValueError(f"Conflicting units or definitions within {f}.")
        vintage = row.get("geo_vintage", row.get("geographic_vintage"))
        if vintage and vintages.setdefault(c, vintage) != vintage:
            raise ValueError(f"Geographic vintage mismatch for {c}.")
        units[f] = row["unit"]
        values[key] = _value(row)
    return values, units


def _pct(base, current):
    if base is None or base <= 0 or current is None:
        return None
    v = 100 * (current / base - 1)
    return v if math.isfinite(v) else None


def _align(values, years, common, a, b, x, y, lag):
    pairs = []
    for t in years:
        u = t + lag
        if u not in years:
            continue
        xv, xs = values.get((a, x, t), (None, "absent"))
        yv, ys = values.get((b, y, u), (None, "absent"))
        paired = xv is not None and yv is not None
        included = paired and (common is None or (t in common and u in common))
        compare = included and x == y
        pairs.append(
            {
                "year": t,
                "y_year": u,
                "x": xv,
                "y": yv,
                "x_status": xs,
                "y_status": ys,
                "paired": paired,
                "included": included,
                "difference": yv - xv if compare else None,
                "pct_difference": _pct(xv, yv) if compare else None,
            }
        )
    return pairs


def _r(points, *, ranked=False):
    if len(points) < 3:
        return None
    xs, ys = zip(*points, strict=True)
    for values in (xs, ys):
        if max(values) - min(values) <= 1e-13 * max(map(abs, values)):
            return None
    if ranked:
        r = correlation(xs, ys, method="ranked")
    else:
        sx, sy = max(map(abs, xs)), max(map(abs, ys))
        r = correlation([v / sx for v in xs], [v / sy for v in ys])
    if abs(r) >= 1 - 1e-14:
        return math.copysign(1.0, r)
    return 0.0 if abs(r) < 1e-14 else r


def _score(points, years, r, coverage, mid):
    early = [p for t, p in zip(years, points, strict=True) if t <= mid]
    late = [p for t, p in zip(years, points, strict=True) if t > mid]
    left, right = _r(early), _r(late)
    split = {
        "early_r": left,
        "late_r": right,
        "early_n": len(early),
        "late_n": len(late),
        "cutoff": mid,
    }
    if len(points) < 8 or min(len(early), len(late)) < 4:
        return split, None, None, "Need eight pairs and four per half."
    if None in (left, right, r):
        return split, None, None, "Insufficient variation in levels or one half."
    stability = min(abs(left), abs(right)) if left * r > 0 and right * r > 0 else 0.0
    return split, stability, abs(r) * coverage * stability, "Scored"


def _describe(item):
    a, b, x, y, lag = (item[k] for k in ("a", "b", "x", "y", "lag"))
    subject = f"{a} {x} and {b} {y}"
    timing = (
        "same year"
        if not lag
        else f"{'X' if lag > 0 else 'Y'} leads by {abs(lag)} year(s)"
    )
    r = item["pearson"]
    note = f"{subject} ({timing}) · {item['n']}/{item['total']} pairs."
    if r is None:
        note += " Correlation needs at least three pairs with variation on each axis."
    else:
        note += f" Pearson r = {r:.3f}, Spearman ρ = {item['spearman']:.3f}."
    if item["diff_pearson"] is not None:
        note += f" Annual changes give r = {item['diff_pearson']:.3f} across {item['diff_n']} transitions."
    if item["reversal"]:
        note += " The direction reverses across periods or after differencing."
    if item["score"] is None:
        note += f" {item['support']}"
    hypothesis = f"Would {subject} show a similar association ({timing}) in a separate time window?"
    if r is None:
        hypothesis = (
            f"Is there enough comparable annual variation to test {subject} ({timing})?"
        )
    alternatives = [
        "Shared trends or a common shock could explain co-movement.",
        "Survey timing, rebasing or changing coverage could alter the observed relationship.",
    ]
    if x == y and a != b:
        alternatives.append(
            "A shared regional or global trend could explain similar national trajectories."
        )
    if a == b and x == y:
        if lag == 0:
            note += " These axes repeat the same observations."
            hypothesis = "Select different series, countries or years for an informative comparison."
        else:
            alternatives.append(
                "Persistence in the same series can generate a lag association."
            )
    needed = [
        "Reserve fresh years and pre-specify one comparison and lag before testing it.",
        "Check definitions, release revisions, survey dates and plausible common causes.",
    ]
    if item["missing"]:
        needed.append(
            "Check excluded years and obtain comparable measurements for gaps."
        )
    return {
        "observation": note,
        "hypothesis": hypothesis,
        "alternatives": alternatives,
        "needed": needed,
    }


def _candidate(pairs, units, a, b, x, y, lag):
    keep = [p for p in pairs if p["included"]]
    years = [p["year"] for p in keep]
    points = [(p["x"], p["y"]) for p in keep]
    n, total = len(points), len(pairs)
    available = sum(p["paired"] for p in pairs)
    coverage = n / total if total else 0.0
    r, rho = _r(points), _r(points, ranked=True)
    lo = hi = None
    if r is not None and n > 3 and abs(r) < 1 - 1e-12:
        z, margin = math.atanh(r), 1.959963984540054 / math.sqrt(n - 3)
        lo, hi = math.tanh(z - margin), math.tanh(z + margin)
    mid = (pairs[0]["year"] + pairs[-1]["year"]) // 2 if pairs else None
    split, stability, score, support = _score(points, years, r, coverage, mid)
    if a == b and x == y and not lag:
        stability = score = None
        support = "Identical axes are unscored."
    changes = [
        (q["x"] - p["x"], q["y"] - p["y"])
        for p, q in pairwise(keep)
        if q["year"] == p["year"] + 1
    ]
    delta = _r(changes)
    level_signs = [v for v in (r, split["early_r"], split["late_r"]) if v is not None]
    split_flip = any(z > 1e-12 for z in level_signs) and any(
        z < -1e-12 for z in level_signs
    )
    diff_flip = (
        r is not None
        and delta is not None
        and r * delta < 0
        and min(abs(r), abs(delta)) > 1e-12
    )
    detail = {
        "a": a,
        "b": b,
        "x": x,
        "y": y,
        "x_unit": units.get(x, "unknown"),
        "y_unit": units.get(y, "unknown"),
        "lag": lag,
        "n": n,
        "total": total,
        "available": available,
        "missing": total - n,
        "excluded": available - n,
        "coverage": coverage,
        "years": years,
        "y_years": [p["y_year"] for p in keep],
        "pearson": r,
        "spearman": rho,
        "ci_low": lo,
        "ci_high": hi,
        "diff_n": len(changes),
        "diff_pearson": delta,
        "reversal": split_flip or diff_flip,
        "split_reversal": split_flip,
        "diff_reversal": diff_flip,
        "score": score,
        "stability": stability,
        "support": support,
        "split": split,
    }
    return detail | _describe(detail)


def _peers(values, units, countries, fields, years, common):
    """All members of an indicator group use the same observed endpoint years."""
    peers = []
    for field in fields:
        shared = [
            t
            for t in years
            if (common is None or t in common)
            and all(
                values.get((c, field, t), (None,))[0] is not None for c in countries
            )
        ]
        start, end = (shared[0], shared[-1]) if len(shared) >= 2 else (None, None)
        first = {
            c: values[c, field, start][0] if start is not None else None
            for c in countries
        }
        last = {
            c: values[c, field, end][0] if end is not None else None for c in countries
        }
        change = {c: _pct(first[c], last[c]) for c in countries}
        for c in countries:
            others = [v for k, v in change.items() if k != c and v is not None]
            peer = median(others) if len(others) >= 2 else None
            gap = (
                change[c] - peer if change[c] is not None and peer is not None else None
            )
            if start is None:
                note = "Fewer than two years observed for all selected countries."
            elif change[c] is None:
                note = f"Cannot compute relative change from the {start} base."
            elif gap is None:
                note = f"{start}–{end} change {change[c]:+.2f}%. Need two other valid countries."
            else:
                note = (
                    f"{start}–{end} change {change[c]:+.2f}% versus the median of "
                    f"{len(others)} other countries ({peer:+.2f}%), a {gap:+.2f} point gap."
                )
            peers.append(
                {
                    "country": c,
                    "field": field,
                    "unit": units.get(field, "unknown"),
                    "start": start,
                    "end": end,
                    "first": first[c],
                    "last": last[c],
                    "denominator": "Own positive starting value in the shared baseline year",
                    "change_pct": change[c],
                    "peer_pct": peer,
                    "peer_n": len(others),
                    "peer_min": min(others) if peer is not None else None,
                    "peer_max": max(others) if peer is not None else None,
                    "divergence_pp": gap,
                    "observation": f"{c} {field} · {note}",
                }
            )
    return peers


def run(rows: list[dict], plan: dict) -> dict:
    """Return an exploratory comparison of allowlisted national series, without I/O."""
    _validate(plan)
    a, b, x, y = (plan[k] for k in ("a", "b", "x", "y"))
    countries, fields = plan["countries"], plan["fields"]
    years = range(plan["start"], plan["end"] + 1)
    patterns = plan["mode"] == "patterns"
    scope = {(c, f) for c in countries for f in fields} if patterns else set()
    axes = scope | {(a, x), (b, y)}
    values, units = _index(rows, axes, years)
    common = None
    if patterns and plan["strict"]:
        common = {
            t
            for t in years
            if all(values.get((c, f, t), (None,))[0] is not None for c, f in axes)
        }

    def assess(left, right, fx, fy, lag):
        pair_rows = _align(values, years, common, left, right, fx, fy, lag)
        return _candidate(pair_rows, units, left, right, fx, fy, lag), pair_rows

    chosen, pairs = assess(a, b, x, y, plan["lag"])
    matrix, lags, peers = [], [], []
    warnings = []
    if patterns:
        matrix = [
            assess(c, c, fx, fy, 0)[0]
            for c in countries
            for fx, fy in combinations(fields, 2)
        ]
        matrix.sort(
            key=lambda row: (
                row["score"] is None,
                -(row["score"] or 0),
                row["a"],
                row["x"],
                row["y"],
            )
        )
        lags = [assess(a, b, x, y, lag)[0] for lag in range(-3, 4)]
        peers = _peers(values, units, countries, fields, years, common)
        warnings.append(
            f"Exploratory scan of {len(matrix)} field pairs and seven lags. "
            "A high score can occur by chance. No significance tests are reported."
        )
        if common is not None:
            warnings.append(
                f"Strict coverage leaves {len(common)} common years before lag alignment."
            )
        flips = sum(item["reversal"] for item in matrix)
        if flips:
            warnings.append(
                f"{flips} matrix comparisons reverse direction across periods or after differencing."
            )
    if chosen["reversal"]:
        warnings.append(
            "The chosen association changes direction across periods or after differencing."
        )
    if chosen["missing"]:
        warnings.append(
            f"{chosen['missing']} selected year pairs omitted, including "
            f"{chosen['excluded']} complete pairs outside common coverage."
        )
    if chosen["score"] is None:
        warnings.append(chosen["support"])
    if "SI.POV.GINI" in {f for _, f in axes}:
        warnings.append(
            "WDI Gini uses a 0–100 scale. Check income, consumption, taxes and survey definitions."
        )
    warnings.append(
        "Trends and repeated observations can distort correlations. "
        "These country-level comparisons do not establish causality or individual effects."
    )
    methods = [
        "X at t aligns to Y at t + lag. Both dates must be in range. Positive lag means X leads Y.",
        (
            "Strict coverage requires every selected country and field at both dates."
            if common is not None
            else "Only complete pairs enter each comparison. Mix mode needs both axes under either coverage setting."
        ),
        "Differences use Y minus X for the same indicator only. Relative differences divide by positive X.",
        (
            "Equal annual weights. Pearson measures linear association. Spearman averages tied ranks. "
            "Pearson 95% Fisher intervals assume independent pairs and can be too narrow."
        ),
        "Correlations need three varying pairs. First differences use consecutive included years only.",
        (
            "Score = |Pearson r| × included fraction × stability. Require eight pairs and four per calendar half. "
            "Stability is the weaker absolute half correlation, zero for disagreement with the full sign."
        ),
    ]
    if patterns:
        methods.append(
            "Peers share first and last observed years per indicator. Compare percent change "
            "from each positive starting level to the median of at least two other countries."
        )
    return {
        "mode": plan["mode"],
        "chosen": chosen,
        "pairs": pairs,
        "matrix": matrix,
        "lags": lags,
        "peers": peers,
        "warnings": warnings,
        "methods": methods,
    }
