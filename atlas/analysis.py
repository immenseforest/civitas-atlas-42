"""Deterministic annual panel analysis. Input is data, never source code or SQL."""

from __future__ import annotations

import math
import re
import statistics
from collections import Counter, defaultdict

import numpy as np
from scipy.stats import rankdata

BOOTSTRAP_SEED = 7241
BOOTSTRAP_DRAWS = 999
# Constant within a series. Distinct series may have different units on separate axes.
_SIGNIFICANT_FIELDS = (
    "unit",
    "source",
    "scale",
    "base",
    "base_year",
    "currency",
    "price_basis",
    "ppp_vintage",
    "denominator",
    "welfare_concept",
    "survey_method",
    "dimensions",
)


def _check_request(x, y, countries, start, end, lag, strict):
    if not all(isinstance(s, str) and s.strip() for s in (x, y)):
        raise ValueError("Choose two series identifiers.")
    if not countries or any(
        not isinstance(c, str) or not re.fullmatch("[A-Z]{3}", c) for c in countries
    ):
        raise ValueError("Choose at least one three-letter jurisdiction code.")
    if len(set(countries)) != len(countries):
        raise ValueError("Duplicate jurisdictions would overweight observations.")
    if any(type(v) is not int for v in (start, end, lag)) or type(strict) is not bool:
        raise ValueError("Years and lag must be integers and strict must be boolean.")
    if not 1 <= start <= end <= 9999 or abs(lag) > end - start:
        raise ValueError("Choose a year range long enough for the selected lag.")
    if len(countries) > 250 or len(countries) * (end - start + 1) > 50_000:
        raise ValueError(
            "Reduce the selection to 250 jurisdictions and 50,000 annual cells."
        )


def _observation(row):
    status = str(row.get("status", "")).lower()
    if row.get("suppressed") or status in {"suppressed", "confidential", "withheld"}:
        return None, "suppressed"
    if row.get("missing") or status == "missing":
        return None, "missing"
    if "value" not in row:
        raise ValueError("An observation has no value field.")
    value = row["value"]
    if value is None:
        return None, "missing"
    if type(value) not in (float, int) or not -1e100 <= value <= 1e100:
        raise ValueError("Expected a finite numeric observation or an explicit null.")
    if row["series"] == "SI.POV.GINI" and not 0 <= value <= 100:
        raise ValueError("World Bank Gini observations must be on the 0–100 scale.")
    return float(value), "observed"


def _index(rows, axes, countries, start, end):
    values, metadata, vintages = {}, {}, {}
    for row in rows:
        s, c, t = row.get("series"), row.get("country"), row.get("year")
        if s not in axes or c not in countries:
            continue
        if type(t) is not int:
            raise ValueError("Annual data require integer years.")
        if not start <= t <= end:
            continue
        key = (s, c, t)
        if key in values:
            raise ValueError(
                f"Duplicate {s}, {c}, {t}. Select one release and dimension slice."
            )
        if str(row.get("frequency", "A")).lower() not in {"a", "y", "annual", "yearly"}:
            raise ValueError("Annual analysis requires annual observations.")
        if not isinstance(row.get("unit"), str) or not row["unit"].strip():
            raise ValueError(f"Missing unit for {s}.")
        fields = {k: row.get(k) for k in _SIGNIFICANT_FIELDS}
        original = metadata.setdefault(s, fields)
        for k, v in fields.items():
            if original[k] != v:
                raise ValueError(
                    f"Incompatible {k} within {s}. Filter to one definition."
                )
        vintage = row.get("geo_vintage", row.get("geographic_vintage"))
        if vintage and vintages.setdefault(c, vintage) != vintage:
            raise ValueError(
                f"Geographic vintage mismatch for {c}. Resolve boundaries first."
            )
        values[key] = _observation(row)
    return values


def _change(previous, current):
    if previous is None or previous <= 0 or current is None:
        return None
    percent = 100.0 * (current / previous - 1)
    return percent if math.isfinite(percent) else None


def _align(values, x, y, countries, start, end, lag, strict):
    years = range(max(start, start - lag), min(end, end - lag) + 1)
    complete = Counter()
    pairs = []
    for country in countries:
        for t in years:
            xv, xs = values.get((x, country, t), (None, "absent"))
            yv, ys = values.get((y, country, t + lag), (None, "absent"))
            paired = xv is not None and yv is not None
            complete[t] += int(paired)
            pairs.append(
                {
                    "country": country,
                    "year": t,
                    "y_year": t + lag,
                    "x": xv,
                    "y": yv,
                    "x_status": xs,
                    "y_status": ys,
                    "paired": paired,
                }
            )
    previous = None
    for p in pairs:
        p["included"] = p["paired"] and (
            not strict or complete[p["year"]] == len(countries)
        )
        consecutive = previous and previous["country"] == p["country"]
        eligible = not strict or (p["included"] and previous and previous["included"])
        for axis in ("x", "y"):
            p[axis + "_growth"] = (
                _change(previous[axis], p[axis]) if consecutive and eligible else None
            )
        previous = p
    return pairs


def _profile(pairs, axis, strict):
    time = "year" if axis == "x" else "y_year"
    annual = defaultdict(dict)
    values = []
    for pair in pairs:
        v = pair[axis]
        if v is not None and (pair["included"] or not strict):
            annual[pair[time]][pair["country"]] = v
            values.append(v)
    first_year, last_year = min(annual, default=None), max(annual, default=None)
    first = statistics.fmean(annual[first_year].values()) if values else None
    last = statistics.fmean(annual[last_year].values()) if values else None
    comparable = (
        first_year != last_year
        and annual[first_year].keys() == annual[last_year].keys()
    )
    return {
        "n": len(values),
        "mean": statistics.fmean(values) if values else None,
        "median": statistics.median(values) if values else None,
        "sd": statistics.stdev(values) if len(values) >= 2 else None,
        "min": min(values, default=None),
        "max": max(values, default=None),
        "first": first,
        "last": last,
        "first_year": first_year,
        "last_year": last_year,
        "change_pct": _change(first, last) if comparable else None,
    }


def _association(data):
    # Skip numerically flat series and pairs too small to be interpretable.
    if len(data) < 3 or np.any(
        np.ptp(data, axis=0) <= 1e-13 * np.max(np.abs(data), axis=0)
    ):
        return None
    a, b = (data / np.max(np.abs(data), axis=0)).T
    return float(np.clip(statistics.correlation(a, b), -1, 1))


def _rank_interval(data):
    """Percentile interval from paired resamples. Bound memory and CPU per request."""
    n = len(data)
    if not 10 <= n <= 2_000:
        return None, None
    # Finite Monte Carlo intervals should not depend on the country picker order.
    data = data[np.lexsort((data[:, 1], data[:, 0]))]
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    samples = []
    for offset in range(0, BOOTSTRAP_DRAWS, 64):
        indices = rng.integers(n, size=(min(64, BOOTSTRAP_DRAWS - offset), n))
        ranked = rankdata(data[indices], axis=1) - (n + 1) / 2
        norm = np.linalg.norm(ranked, axis=1).prod(axis=1)
        dot = (ranked[:, :, 0] * ranked[:, :, 1]).sum(axis=1)
        samples.extend(dot[norm > 0] / norm[norm > 0])
    if len(samples) < 0.95 * BOOTSTRAP_DRAWS:
        return None, None
    lo, hi = np.clip(np.quantile(samples, [0.025, 0.975]), -1, 1)
    return (float(lo), float(hi)) if hi - lo > 1e-12 else (None, None)


def _xy(pairs):
    return np.array(
        [(p["x"], p["y"]) for p in pairs if p["included"]], dtype=float
    ).reshape(-1, 2)


def _summary(pairs, strict, *, pooled=False):
    data = _xy(pairs)
    n = len(data)
    r = _association(data)
    rho = _association(rankdata(data, axis=0)) if r is not None else None
    lo = hi = rank_lo = rank_hi = None
    if n > 3 and r is not None and abs(r) < 1 - 1e-12:
        z, margin = math.atanh(r), 1.959963984540054 / math.sqrt(n - 3)
        lo, hi = math.tanh(z - margin), math.tanh(z + margin)
    if pooled and rho is not None and abs(rho) < 1 - 1e-12:
        rank_lo, rank_hi = _rank_interval(data)
    return {
        "n": n,
        "total": len(pairs),
        "available": sum(p["paired"] for p in pairs),
        "coverage": n / len(pairs),
        "pearson": r,
        "spearman": rho,
        "ci_low": lo,
        "ci_high": hi,
        "spearman_ci_low": rank_lo,
        "spearman_ci_high": rank_hi,
        "x": _profile(pairs, "x", strict),
        "y": _profile(pairs, "y", strict),
    }


def _panel(pairs):
    """Project both series on country and year indicators before fitting the slope."""
    rows = [p for p in pairs if p["included"]]
    countries = sorted({p["country"] for p in rows})
    years = sorted({p["year"] for p in rows})
    nc, nt, n = len(countries), len(years), len(rows)
    # One free intercept per country and all but one year. Plus the common slope.
    df = n - nc - nt
    if nc < 2 or nt < 3 or df < 3 or nc + nt > 128 or n > 2_000:
        return None
    design = np.array(
        [
            [p["country"] == c for c in countries] + [p["year"] == t for t in years[1:]]
            for p in rows
        ],
        dtype=float,
    )
    data = _xy(rows)
    scale = np.max(np.abs(data), axis=0)
    if np.any(scale == 0):
        return None
    data /= scale
    centered = data - data.mean(axis=0)
    coef, _, rank, _ = np.linalg.lstsq(design, centered, rcond=None)
    if rank < design.shape[1]:
        return None
    residual = centered - design @ coef
    if np.any(np.linalg.norm(residual, axis=0) <= 1e-10 * np.linalg.norm(data, axis=0)):
        return None
    a, b = residual.T
    slope = float((a @ b) / (a @ a))
    partial_r2 = float(np.clip(slope * ((a @ b) / (b @ b)), 0, 1))
    slope *= float(scale[1]) / float(scale[0])
    if not math.isfinite(slope):
        return None
    return {
        "formula": "y(t + lag) ~ x(t) + country + year",
        "n": n,
        "countries": nc,
        "years": nt,
        "df_resid": df,
        "slope": slope,
        "partial_r2": partial_r2,
        "note": "Unweighted OLS with country and year fixed effects. Slope is in Y units "
        "per unit of X. No causal interpretation or clustered inference.",
    }


def _sensitivity(pairs, countries):
    # Hold the original inclusion rule fixed when removing each jurisdiction.
    if len(countries) < 2 or len(countries) * len(pairs) > 100_000:
        return []
    result = []
    for country in countries:
        remaining = _xy(p for p in pairs if p["country"] != country)
        result.append(
            {
                "omitted": country,
                "n": len(remaining),
                "pearson": _association(remaining),
            }
        )
    return result


def analyze(
    rows: list[dict],
    x: str,
    y: str,
    countries: list[str],
    start: int,
    end: int,
    lag: int = 0,
    strict: bool = False,
) -> dict:
    """Join annual observations on jurisdiction and time. Lag > 0 means X leads Y."""
    _check_request(x, y, countries, start, end, lag, strict)
    values = _index(rows, {x, y}, set(countries), start, end)
    pairs = _align(values, x, y, countries, start, end, lag, strict)
    summary = _summary(pairs, strict, pooled=True)
    groups = defaultdict(list)
    for p in pairs:
        groups[p["country"]].append(p)
    by_country = [dict(country=c, **_summary(groups[c], strict)) for c in countries]
    warnings = []
    missing = summary["total"] - summary["available"]
    excluded = summary["available"] - summary["n"]
    if missing:
        warnings.append(
            f"{missing} country-year pairs lack X or Y. Gaps remain unfilled."
        )
    if excluded:
        warnings.append(
            f"Common coverage excludes {excluded} additional complete pairs."
        )
    if summary["n"] < 3:
        warnings.append("Correlation requires at least three included pairs.")
    elif summary["pearson"] is None:
        warnings.append(
            "A series has too little variation for a meaningful correlation."
        )
    elif summary["n"] < 10:
        warnings.append(
            "Few paired observations. A single year can dominate the result."
        )
    if x == y:
        warnings.append("Both axes use the same series. This is a self-comparison.")
    if "SI.POV.GINI" in {x, y}:
        warnings.append(
            "WDI Gini uses 0–100. Check income versus consumption, tax and transfer "
            "treatment, and survey methods before comparing countries."
        )
    warnings.append(
        "Shared trends and repeated observations can inflate associations. "
        "Country-level patterns cannot establish causality or individual effects."
    )
    methods = [
        f"Pair X in year t with Y in year t{lag:+d}. Both years must be in {start}–{end}.",
        (
            "Only years with complete pairs for every selected country enter summaries."
            if strict
            else "Each series uses its observed values. Associations use complete pairs only."
        ),
        (
            "Each included country-year has equal weight. Endpoint means weight countries equally. "
            "Growth is relative percent change from a positive base."
        ),
        (
            "Pearson measures linear association. Spearman uses average ranks for ties. "
            "95% intervals assume independent pairs and may be too narrow for panel data."
        ),
        (
            "Pearson uses Fisher z. Pooled Spearman uses 999 paired bootstrap samples "
            "with seed 7241 for 10–2,000 observations."
        ),
        "Country codes align annual observations. Undocumented boundary changes remain possible.",
    ]
    return {
        "pairs": pairs,
        "summary": summary,
        "by_country": by_country,
        "methods": methods,
        "warnings": warnings,
        "model": None if x == y and lag == 0 else _panel(pairs),
        "sensitivity": _sensitivity(pairs, countries),
        "seed": BOOTSTRAP_SEED,
    }
