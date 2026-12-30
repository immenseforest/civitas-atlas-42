// Portable browser implementation of atlas/discovery.py. No I/O or dependencies.
export function analyzeDiscovery(rows, plan) {
  const { mode, a, b, x, y, countries, fields, start, end, lag, strict } = plan;
  const patterns = mode === "patterns";
  if (
    !["mix", "patterns"].includes(mode) ||
    ![start, end, lag].every(Number.isSafeInteger) ||
    end < start ||
    end - start > 80 ||
    Math.abs(lag) > 10 ||
    typeof strict !== "boolean"
  )
    throw Error("Invalid comparison window or mode.");
  for (const [items, axisItems, pattern, max] of [
    [countries, [a, b], /^[A-Z]{3}$/, 16],
    [fields, [x, y], /^[A-Za-z0-9_.-]{1,60}$/, 6],
  ]) {
    if (
      !Array.isArray(items) ||
      items.length > max ||
      new Set(items).size !== items.length ||
      (patterns && !items.length) ||
      [...items, ...axisItems].some(
        (v) => typeof v !== "string" || !pattern.test(v),
      )
    )
      throw Error("Invalid country or indicator selection.");
  }
  const years = Array.from({ length: end - start + 1 }, (_, i) => start + i);
  const key = (c, f) => c + "|" + f;
  const axes = new Set([key(a, x), key(b, y)]),
    wanted = new Set([x, y]);
  if (patterns)
    for (const c of countries)
      for (const f of fields) {
        axes.add(key(c, f));
        wanted.add(f);
      }
  const values = new Map(),
    definitions = new Map(),
    units = new Map(),
    vintages = new Map();
  const sig = [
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
  ];
  for (const row of rows) {
    const { country: c, series: f, year: t, unit } = row;
    if (!wanted.has(f)) continue;
    if (unit && !units.has(f)) units.set(f, unit);
    const k = key(c, f);
    if (!axes.has(k) || t < start || t > end) continue;
    const kt = k + "|" + t;
    if (values.has(kt))
      throw Error("Duplicate observation. Select one slice and release.");
    if (
      !Number.isInteger(t) ||
      !["annual", "a", "y", "yearly"].includes(
        String(row.frequency ?? "annual").toLowerCase(),
      )
    )
      throw Error("Annual observations required.");
    if (typeof unit !== "string" || !unit.trim()) throw Error("Missing unit.");
    const signature = JSON.stringify(sig.map((field) => row[field]));
    if (definitions.has(f) && definitions.get(f) !== signature)
      throw Error("Conflicting units or definitions within " + f + ".");
    definitions.set(f, signature);
    units.set(f, unit);
    const vintage = row.geo_vintage ?? row.geographic_vintage;
    if (vintage && vintages.has(c) && vintages.get(c) !== vintage)
      throw Error("Geographic vintage mismatch.");
    if (vintage) vintages.set(c, vintage);
    const status = String(row.status).toLowerCase();
    let value = row.value,
      flag = "observed";
    if (
      row.suppressed ||
      ["suppressed", "withheld", "confidential"].includes(status)
    ) {
      value = null;
      flag = "suppressed";
    } else if (row.missing || status === "missing" || value === null) {
      value = null;
      flag = "missing";
    } else if (!Number.isFinite(value) || Math.abs(value) > 1e100)
      throw Error("Expected a finite numeric value or null.");
    if (f === "SI.POV.GINI" && value !== null && (value < 0 || value > 100))
      throw Error("World Bank Gini observations must be on the 0–100 scale.");
    values.set(kt, [value, flag]);
  }
  const get = (c, f, t) => values.get(key(c, f) + "|" + t) ?? [null, "absent"];
  const common =
    patterns && strict
      ? new Set(
          years.filter((t) =>
            [...axes].every((k) => values.get(k + "|" + t)?.[0] != null),
          ),
        )
      : null;
  function pct(base, current) {
    if (base == null || base <= 0 || current == null) return null;
    const v = 100 * (current / base - 1);
    return Number.isFinite(v) ? v : null;
  }
  function ranks(xs) {
    const order = xs.map((_, i) => i).sort((i, j) => xs[i] - xs[j]),
      result = [];
    for (let i = 0; i < order.length;) {
      let j = i + 1;
      while (j < order.length && xs[order[j]] === xs[order[i]]) j++;
      const rank = (i + j + 1) / 2;
      while (i < j) result[order[i++]] = rank;
    }
    return result;
  }
  function sum(xs) {
    let total = 0,
      error = 0;
    for (const v of xs) {
      const next = total + v;
      error +=
        Math.abs(total) >= Math.abs(v) ? total - next + v : v - next + total;
      total = next;
    }
    return total + error;
  }
  function corr(points, ranked = false) {
    if (points.length < 3) return null;
    const series = [];
    for (let i = 0; i < 2; i++) {
      let data = points.map((p) => p[i]);
      const scale = Math.max(...data.map(Math.abs));
      if (Math.max(...data) - Math.min(...data) <= 1e-13 * scale) return null;
      data = ranked ? ranks(data) : data.map((v) => v / scale);
      const mean = sum(data) / data.length;
      series.push(data.map((v) => v - mean));
    }
    const [xs, ys] = series;
    const dot = (a, b) => sum(a.map((v, i) => v * b[i]));
    const r = dot(xs, ys) / Math.sqrt(dot(xs, xs) * dot(ys, ys));
    return Math.abs(r) >= 1 - 1e-14
      ? Math.sign(r)
      : Math.abs(r) < 1e-14
        ? 0
        : r;
  }
  function describe(item) {
    const {
      a,
      b,
      x,
      y,
      lag,
      pearson: r,
      spearman: rho,
      diff_pearson: delta,
    } = item;
    const subject = a + " " + x + " and " + b + " " + y;
    const timing =
      lag === 0
        ? "same year"
        : (lag > 0 ? "X" : "Y") + " leads by " + Math.abs(lag) + " year(s)";
    let observation =
      subject + " (" + timing + ") · " + item.n + "/" + item.total + " pairs.";
    observation +=
      r == null
        ? " Correlation needs at least three pairs with variation on each axis."
        : " Pearson r = " +
          r.toFixed(3) +
          ", Spearman ρ = " +
          rho.toFixed(3) +
          ".";
    if (delta != null)
      observation +=
        " Annual changes give r = " +
        delta.toFixed(3) +
        " across " +
        item.diff_n +
        " transitions.";
    if (item.reversal)
      observation +=
        " The direction reverses across periods or after differencing.";
    if (item.score == null) observation += " " + item.support;
    let hypothesis =
      r == null
        ? "Is there enough comparable annual variation to test " +
          subject +
          " (" +
          timing +
          ")?"
        : "Would " +
          subject +
          " show a similar association (" +
          timing +
          ") in a separate time window?";
    const alternatives = [
      "Shared trends or a common shock could explain co-movement.",
      "Survey timing, rebasing or changing coverage could alter the observed relationship.",
    ];
    if (x === y && a !== b)
      alternatives.push(
        "A shared regional or global trend could explain similar national trajectories.",
      );
    if (x === y && a === b) {
      if (!lag) {
        observation += " These axes repeat the same observations.";
        hypothesis =
          "Select different series, countries or years for an informative comparison.";
      } else
        alternatives.push(
          "Persistence in the same series can generate a lag association.",
        );
    }
    const needed = [
      "Reserve fresh years and pre-specify one comparison and lag before testing it.",
      "Check definitions, release revisions, survey dates and plausible common causes.",
    ];
    if (item.missing)
      needed.push(
        "Check excluded years and obtain comparable measurements for gaps.",
      );
    return { observation, hypothesis, alternatives, needed };
  }
  function assess(a, b, x, y, lag) {
    const pairs = [];
    for (const t of years) {
      const u = t + lag;
      if (u < start || u > end) continue;
      const [xv, x_status] = get(a, x, t),
        [yv, y_status] = get(b, y, u);
      const paired = xv !== null && yv !== null;
      const included = paired && (!common || (common.has(t) && common.has(u)));
      const compare = included && x === y;
      pairs.push({
        year: t,
        y_year: u,
        x: xv,
        y: yv,
        x_status,
        y_status,
        paired,
        included,
        difference: compare ? yv - xv : null,
        pct_difference: compare ? pct(xv, yv) : null,
      });
    }
    const keep = pairs.filter((p) => p.included),
      total = pairs.length,
      n = keep.length,
      available = pairs.filter((p) => p.paired).length;
    const coverage = total ? n / total : 0,
      xy = (p) => [p.x, p.y],
      points = keep.map(xy),
      r = corr(points),
      rho = corr(points, true);
    let ci_low = null,
      ci_high = null;
    if (r !== null && n > 3 && Math.abs(r) < 1 - 1e-12) {
      const z = Math.atanh(r),
        margin = 1.959963984540054 / Math.sqrt(n - 3);
      ci_low = Math.tanh(z - margin);
      ci_high = Math.tanh(z + margin);
    }
    const cutoff = total
      ? Math.floor((pairs[0].year + pairs[total - 1].year) / 2)
      : null;
    const early = keep.filter((p) => p.year <= cutoff).map(xy),
      late = keep.filter((p) => p.year > cutoff).map(xy);
    const left = corr(early),
      right = corr(late);
    const split = {
      early_r: left,
      late_r: right,
      early_n: early.length,
      late_n: late.length,
      cutoff,
    };
    let score = null,
      stability = null,
      support = "Scored";
    if (a === b && x === y && !lag) support = "Identical axes are unscored.";
    else if (n < 8 || Math.min(early.length, late.length) < 4)
      support = "Need eight pairs and four per half.";
    else if ([left, right, r].includes(null))
      support = "Insufficient variation in levels or one half.";
    else {
      stability =
        left * r > 0 && right * r > 0
          ? Math.min(Math.abs(left), Math.abs(right))
          : 0;
      score = Math.abs(r) * coverage * stability;
    }
    const changes = [];
    for (let i = 1; i < keep.length; i++) {
      const p = keep[i - 1],
        q = keep[i];
      if (q.year === p.year + 1) changes.push([q.x - p.x, q.y - p.y]);
    }
    const delta = corr(changes);
    const signs = [left, right, r].filter((v) => v !== null);
    const split_reversal =
      signs.some((v) => v > 1e-12) && signs.some((v) => v < -1e-12);
    const diff_reversal =
      r !== null &&
      delta !== null &&
      r * delta < 0 &&
      Math.min(Math.abs(r), Math.abs(delta)) > 1e-12;
    const detail = {
      a,
      b,
      x,
      y,
      x_unit: units.get(x) ?? "unknown",
      y_unit: units.get(y) ?? "unknown",
      lag,
      n,
      total,
      available,
      missing: total - n,
      excluded: available - n,
      coverage,
      years: keep.map((p) => p.year),
      y_years: keep.map((p) => p.y_year),
      pearson: r,
      spearman: rho,
      ci_low,
      ci_high,
      diff_n: changes.length,
      diff_pearson: delta,
      reversal: split_reversal || diff_reversal,
      split_reversal,
      diff_reversal,
      score,
      stability,
      support,
      split,
    };
    return [{ ...detail, ...describe(detail) }, pairs];
  }

  const [chosen, pairs] = assess(a, b, x, y, lag);
  const matrix = [],
    lags = [],
    peers = [],
    warnings = [];
  if (patterns) {
    for (const c of countries)
      for (let i = 0; i < fields.length; i++)
        for (const fy of fields.slice(i + 1)) {
          matrix.push(assess(c, c, fields[i], fy, 0)[0]);
        }
    matrix.sort((a, b) => {
      const order =
        Number(a.score === null) - Number(b.score === null) ||
        (b.score ?? 0) - (a.score ?? 0);
      if (order) return order;
      for (const k of ["a", "x", "y"])
        if (a[k] !== b[k]) return a[k] < b[k] ? -1 : 1;
      return 0;
    });
    for (let t = -3; t <= 3; t++) lags.push(assess(a, b, x, y, t)[0]);
    for (const field of fields) {
      const dates = years.filter(
        (t) =>
          (!common || common.has(t)) &&
          countries.every((c) => get(c, field, t)[0] !== null),
      );
      const from = dates.length >= 2 ? dates[0] : null,
        to = dates.length >= 2 ? dates.at(-1) : null;
      const changes = countries.map((c) =>
        pct(get(c, field, from)[0], get(c, field, to)[0]),
      );
      const fmt = (v) => (v >= 0 ? "+" : "") + v.toFixed(2);
      countries.forEach((country, i) => {
        const others = changes
          .filter((v, j) => i !== j && v !== null)
          .sort((v, w) => v - w);
        const n = others.length,
          mid = Math.floor(n / 2);
        const peer =
          n >= 2
            ? n % 2
              ? others[mid]
              : (others[mid - 1] + others[mid]) / 2
            : null;
        const gap =
          changes[i] !== null && peer !== null ? changes[i] - peer : null;
        let note;
        if (from === null)
          note = "Fewer than two years observed for all selected countries.";
        else if (changes[i] === null)
          note = "Cannot compute relative change from the " + from + " base.";
        else if (gap === null)
          note =
            from +
            "–" +
            to +
            " change " +
            fmt(changes[i]) +
            "%. Need two other valid countries.";
        else
          note =
            from +
            "–" +
            to +
            " change " +
            fmt(changes[i]) +
            "% versus the median of " +
            n +
            " other countries (" +
            fmt(peer) +
            "%), a " +
            fmt(gap) +
            " point gap.";
        peers.push({
          country,
          field,
          unit: units.get(field) ?? "unknown",
          start: from,
          end: to,
          first: get(country, field, from)[0],
          last: get(country, field, to)[0],
          denominator:
            "Own positive starting value in the shared baseline year",
          change_pct: changes[i],
          peer_pct: peer,
          peer_n: n,
          peer_min: n >= 2 ? others[0] : null,
          peer_max: n >= 2 ? others.at(-1) : null,
          divergence_pp: gap,
          observation: country + " " + field + " · " + note,
        });
      });
    }
    warnings.push(
      "Exploratory scan of " +
        matrix.length +
        " field pairs and seven lags. A high score can occur by chance. No significance tests are reported.",
    );
    if (common)
      warnings.push(
        "Strict coverage leaves " +
          common.size +
          " common years before lag alignment.",
      );
    const flips = matrix.filter((i) => i.reversal).length;
    if (flips)
      warnings.push(
        flips +
          " matrix comparisons reverse direction across periods or after differencing.",
      );
  }
  if (chosen.reversal)
    warnings.push(
      "The chosen association changes direction across periods or after differencing.",
    );
  if (chosen.missing)
    warnings.push(
      chosen.missing +
        " selected year pairs omitted, including " +
        chosen.excluded +
        " complete pairs outside common coverage.",
    );
  if (chosen.score === null) warnings.push(chosen.support);
  if (wanted.has("SI.POV.GINI"))
    warnings.push(
      "WDI Gini uses a 0–100 scale. Check income, consumption, taxes and survey definitions.",
    );
  warnings.push(
    "Trends and repeated observations can distort correlations. These country-level comparisons do not establish causality or individual effects.",
  );
  const methods = [
    "X at t aligns to Y at t + lag. Both dates must be in range. Positive lag means X leads Y.",
    common
      ? "Strict coverage requires every selected country and field at both dates."
      : "Only complete pairs enter each comparison. Mix mode needs both axes under either coverage setting.",
    "Differences use Y minus X for the same indicator only. Relative differences divide by positive X.",
    "Equal annual weights. Pearson measures linear association. Spearman averages tied ranks. Pearson 95% Fisher intervals assume independent pairs and can be too narrow.",
    "Correlations need three varying pairs. First differences use consecutive included years only.",
    "Score = |Pearson r| × included fraction × stability. Require eight pairs and four per calendar half. Stability is the weaker absolute half correlation, zero for disagreement with the full sign.",
  ];
  if (patterns)
    methods.push(
      "Peers share first and last observed years per indicator. Compare percent change from each positive starting level to the median of at least two other countries.",
    );
  return { mode, chosen, pairs, matrix, lags, peers, warnings, methods };
}
