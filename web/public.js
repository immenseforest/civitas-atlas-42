import { color, num, fixed, draw, clear } from "./charts.js";
import { $, esc, icon, btn, ib, link, dot, title, table } from "./common.js";
import { helpButton as tip, initHelp } from "./help.js";
import { context, storyView } from "./context.js";
import { mountWorkbench, studying } from "./workbench.js";
import { analyzeDiscovery } from "./publicmath.js";
const plots = [
  ["trend", "Trend", "chart-line"],
  ["scatter", "Scatter", "chart-scatter"],
  ["bars", "Bars", "chart-column"],
  ["heat", "Heatmap", "grid-3x3"],
  ["table", "Table", "table-2"],
];
const s = {
  public: true,
  page: "studio",
  axis: "x",
  chart: "trend",
  tab: "Overview",
  hidden: new Set(),
  growth: false,
};
const measures = () => s.req.plan;
let data, toastTimer, wantedRange, drag;
const defaultPlan = () => ({
  x: "NY.GDP.PCAP.KD",
  y: "SI.POV.GINI",
  countries: ["CAN", "AUS", "USA"],
  start: s.catalog.start,
  end: s.catalog.end,
  lag: 0,
  strict: false,
});

const icons = () => lucide.createIcons();
function toast(text) {
  const target = $("#modal").open ? $("#moderror") : $("#toast");
  target.textContent = text;
  target.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (target.hidden = true), 5400);
}
function busy(t) {
  $("#status").textContent = t;
}
function close() {
  $("#modal").close();
}
function modal(title, html) {
  $("#modtitle").textContent = title;
  $("#modbody").innerHTML =
    `<div class="stack">${html}<div role="alert" class="notice" id="moderror" hidden></div></div>`;
  icons();
  if (!$("#modal").open) $("#modal").showModal();
  $("#modbody input:not([type=checkbox])")?.focus();
}

function dates() {
  const p = measures();
  const yr = (name, label, v) =>
    `<label>${label}<select id="${name}">${Array.from(
      { length: s.catalog.end - s.catalog.start + 1 },
      (_, i) => i + s.catalog.start,
    )
      .map((y) => `<option ${y === v ? "selected" : ""}>${y}</option>`)
      .join("")}</select></label>`;
  modal(
    "Years & pairing",
    `<div class="dialogrow">${yr("start", "From", p.start)}${yr("end", "Through", p.end)}</div>
    <label>Y lag in years (−10 to 10)<input type="number" min="-10" max="10" id="lag" value="${p.lag}"></label>
    <p class="note">A positive lag pairs X in year t with Y in a later year. Both years stay within this window.</p>
    <label class="check"><input type="checkbox" id="strict" ${p.strict ? "checked" : ""}>Only years with both values in every country</label>
    <p class="note">Otherwise charts show each reported value. Correlations always use complete pairs. Missing values stay blank.</p>
    ${btn("applydates", "Apply filters", "check", "btnx primary")}`,
  );
}
function inspector(s) {
  const { summary: q, methods, warnings } = s.response.result;
  const p = s.req.plan,
    m = s.response.manifest;
  const tabs = ["Overview", "Evidence", "Methods"]
    .map((t) => btn("inspect", t, "", s.tab === t ? "selected" : "", t))
    .join("");
  const head = `<aside class="panel"><div class="tabs">${tabs}</div><div class="stack inset">`;
  let body = "";
  if (s.tab === "Evidence") {
    body =
      `<div><div class="eyebrow">Snapshot · ${m.origin}</div><code>${m.snapshot.slice(0, 20)}…</code></div>` +
      m.sources
        .map(
          (e) => `<div class="rule note"><h3>${esc(s.byId[e.series].label)}</h3>
      <p>${esc(e.source)} · ${esc(e.unit)}</p><p>${esc(s.byId[e.series].note)}</p>
      <p>Retrieved ${esc(e.retrieved.slice(0, 10))}<br>${link(e.url, "Source query")} · ${link(e.license, "Terms")}</p>
      <details><summary>Provenance</summary>${esc(e.attribution)}<p>SHA-256</p><code>${esc(e.sha256)}</code><p>${link(e.metadata_url, "Definition")}</p><code>${esc(e.metadata_sha256)}</code></details></div>`,
        )
        .join("") +
      btn("lineage", "Inspect run manifest", "fingerprint");
  } else if (s.tab === "Methods") {
    body = `<div class="eyebrow">Pairing and inference</div><div class="note">${methods.map((x) => `<p>${esc(x)}</p>`).join("")}</div>
    <div class="notice">${warnings.map(esc).join(" ")}</div>${btn("lineage", "Inspect plan", "code-xml")}`;
  } else {
    body = `<div><div class="spread"><span class="eyebrow">${p.countries.length > 1 ? "Pooled" : "Across years"} · Pearson r</span>${ib("inspect", "How correlation is calculated", "info", "Methods")}</div>
      <div class="spread"><div class="kpi">${q.pearson > 0 ? "+" : ""}${fixed(q.pearson, 3)}</div><span class="tag">n = ${q.n}</span></div>
      <small>Illustrative 95% CI ${tip("CI", "Confidence interval")} &nbsp; [${fixed(q.ci_low, 3)}, ${fixed(q.ci_high, 3)}]</small></div>
      <div class="rule"><div class="spread"><h3>${esc(s.byId[p.x].label)} × ${esc(s.byId[p.y].label)}</h3>${ib("chart", "Open scatter plot", "expand", "scatter")}</div>
      ${q.n ? '<div id="mini"></div>' : '<p class="note">No complete pairs.</p>'}
      <div class="spread small muted"><span>Spearman ρ</span><b>${fixed(q.spearman, 3)}</b></div></div>
      <div class="rule"><div class="spread"><h3>Pair coverage</h3><b class="good">${num(q.coverage * 100, 1)}%</b></div><div class="track"><div style="width:${q.coverage * 100}%"></div></div>
      <p class="note">${q.n} of ${q.total} country-years included</p>${p.countries.length > 1 ? btn("use-split", "Compare within countries", "split", "plain blue") : ""}
      ${s.response.result.by_country.map((r) => `<div class="spread small" style="margin-top:9px"><span class="flex">${dot(color(p, r.country))}${esc(s.catalog.countries[r.country])}</span><span class="muted">${r.n} / ${r.total}</span></div>`).join("")}</div>
      <div class="notice"><div class="flex"><b>${q.n < q.total ? "Coverage note" : "Interpret with care"}</b></div>${esc(warnings[0])}${warnings.length > 1 ? " Association alone cannot establish causality." : ""}</div>
      <details class="note"><summary>Why does this matter?</summary>${esc(s.byId[p.x].note)} ${esc(s.byId[p.y].note)} Pooled results can reflect differences between countries. Check country-specific estimates and common years.</details>`;
  }
  return head + body + "</div></aside>";
}

function shelf(s, a) {
  const f = s.byId[s.req.plan[a]];
  return `<div draggable="true" data-axis="${a}" class="shelf ${a === "y" ? "alt" : ""}">${icon("grip-vertical")}<span class="axis">${a.toUpperCase()}</span>
    <button data-action="measure" data-value="${a}" aria-label="Change ${a.toUpperCase()} measure, ${esc(f.label)}"><span>${esc(f.label)}<small>${esc(f.unit)}</small></span><span class="grow"></span>${icon("chevron-down")}</button></div>`;
}
function studio(s) {
  const {
    catalog: C,
    response: { result: r },
    req: { plan: p },
    chart: t,
  } = s;
  const x = s.byId[p.x],
    y = s.byId[p.y],
    sel = s.byId[p[s.axis]];
  const picker = `<section class="panel filtergroup"><div class="shelves">${shelf(s, "x")}${ib("swap", "Swap X and Y", "arrow-right-left").replace('class="icon', 'class="icon swap')}${shelf(s, "y")}</div>
    <div class="filters">${btn("dates", p.strict ? "Common years" : "All available", "list-filter")}${p.lag ? btn("dates", "Lag " + p.lag, "timer") : ""}
    <div class="grow"></div>${btn("inspect", "Sources & terms", "database", "plain blue", "Evidence")}</div></section>`;
  const visual = `<div class="switch" aria-label="Chart type">${plots.map(([id, label, i]) => ib("chart", label, i, id, id === t)).join("")}</div>`;
  const axisControls = `<div class="switch">${["x", "y"].map((a) => btn("axis", a.toUpperCase(), "", a === s.axis ? "active" : "", a)).join("")}</div>`;
  const label =
    t === "scatter"
      ? x.label + " × " + y.label
      : t === "table"
        ? "Paired observations"
        : sel.label + (s.growth ? " · growth" : "");
  const description =
    t === "scatter"
      ? "X · " + x.unit + "   /   Y · " + y.unit
      : t === "table"
        ? "Includes gaps and exclusions"
        : (s.growth ? "Year-over-year change, %" : sel.unit) + " · Annual";
  const isPair = ["table", "scatter"].includes(t);
  const leg = `<div class="legend">${p.countries.map((c) => `<button data-action="legend" aria-label="Toggle ${esc(C.countries[c])} in chart" data-value="${c}" class="${s.hidden.has(c) ? "off" : ""}" aria-pressed="${!s.hidden.has(c)}">${dot(color(p, c))}${esc(C.countries[c])}</button>`).join("")}
    <div class="grow"></div>${isPair ? "" : btn("growth", s.growth ? "Show levels" : "YoY growth", "trending-up", "plain")}</div>`;
  const tab = () =>
    table(
      [
        "Country",
        "X year",
        "X",
        "X status",
        "Y year",
        "Y",
        "Y status",
        "Included",
      ],
      r.pairs.map((q) => [
        q.country,
        q.year,
        q.x == null ? "—" : String(q.x),
        q.x_status,
        q.y_year,
        q.y == null ? "—" : String(q.y),
        q.y_status,
        q.included ? "Yes" : "No",
      ]),
    );
  const caption = `<span>${t === "scatter" ? "Complete pairs · X(t) and Y(t" + (p.lag >= 0 ? "+" : "") + p.lag + ")" : t === "heat" ? "Violet to amber = low to high. Blank = no data." : t === "table" ? "X · " + esc(x.label) + " / Y · " + esc(y.label) : "Drag the time slider to zoom."}${s.hidden.size ? " Hidden countries remain in statistics." : ""}</span><button data-action="brush" id="brush" hidden>Apply range</button>${btn("inspect", isPair ? "Data sources" : sel.source, "database", "plain", "Evidence")}`;
  const graph = `<section class="panel"><div class="charthead"><div class="chartname"><h2>${esc(label)}</h2><small>${esc(description)}</small></div>
      <div class="flex">${isPair ? "" : axisControls}${visual}</div></div>
      ${t === "table" ? tab() : leg + '<div id="plot" class="' + t + '"></div>'}
      <div class="caption">${caption}</div></section>`;
  const stats = `<section class="panel"><div class="barhead"><h2>${p.countries.length === 1 ? "Country profile" : "Country comparison"}</h2>${btn("stats", "Descriptive statistics", "sigma", "plain")}</div>${table(
    [
      "Country",
      x.label + " · latest",
      y.label + " · latest",
      "Pairs",
      "Pearson r",
    ],
    r.by_country.map((b) => [
      dot(color(p, b.country)) + esc(C.countries[b.country]),
      ...[b.x, b.y].map(
        (v) =>
          num(v.last) + (v.last_year ? ` <small>${v.last_year}</small>` : ""),
      ),
      b.n,
      fixed(b.pearson, 3),
    ]),
  )}</section>`;
  return `<div class="cols"><div class="stack">${picker}${graph}${r.by_country.some((b) => b.pearson * r.summary.pearson < 0) ? `<div class="notice spread wrap"><span>Aggregate and country-specific correlations differ in direction. Coverage varies.</span>${btn("use-split", "Inspect split", "split", "plain gold")}</div>` : ""}${stats}</div>${inspector(s)}</div>`;
}

function render() {
  if (!s.response) return;
  const old = document.activeElement;
  const previous = old?.dataset?.action;
  clear();
  const reading = studying(s);
  const label = reading
    ? s.page === "mix"
      ? "Mix & match"
      : "Find patterns"
    : "Data Studio";
  const tools = reading
    ? btn("close-study", "Back to charts", "arrow-left")
    : btn("measure", "Browse indicators", "search", "btnx", "x");
  $("#main").innerHTML =
    title(
      label,
      "World Development Indicators · " +
        s.catalog.series.length +
        " measures · " +
        Object.keys(s.catalog.countries).length +
        " countries",
      tools,
    ) +
    context(s) +
    (reading ? storyView(s) : studio(s));
  icons();
  if (previous && !old.isConnected) {
    const match = [...document.querySelectorAll("button[data-action]")].find(
      (b) =>
        b.dataset.action === previous && b.dataset.value === old.dataset.value,
    );
    (match || $("#main")).focus({ preventScroll: true });
  }
  if (!reading) {
    draw(s, (a, b) => {
      const lag = measures().lag,
        d = s.axis === "x" ? lag : -lag;
      wantedRange = [Math.min(a, a + d), Math.max(b, b + d)];
      const el = $("#brush");
      if (el) {
        el.hidden = false;
        el.textContent = "Apply " + wantedRange.join("–");
      }
    }).catch((e) => {
      console.error(e);
      toast("Chart unavailable. The data table is still available.");
    });
  }
}

// Pair within countries before pooling. The strict mask refers to aligned country-years.
function manifest(plan) {
  const wanted = new Set([...(plan.fields || []), plan.x, plan.y]);
  return {
    origin: "bundled",
    plan,
    snapshot: s.catalog.snapshot,
    sources: data.sources.filter((r) => wanted.has(r.series)),
  };
}
async function study(plan) {
  return {
    result: analyzeDiscovery(data.rows, plan),
    manifest: manifest(plan),
  };
}
function ranks(values) {
  const indexes = values.map((_, i) => i).sort((a, b) => values[a] - values[b]),
    out = [];
  for (let i = 0; i < values.length;) {
    let e = i + 1;
    while (e < values.length && values[indexes[i]] === values[indexes[e]]) e++;
    const rank = (i + e + 1) / 2;
    while (i < e) out[indexes[i++]] = rank;
  }
  return out;
}
const sum = (values) => values.reduce((a, b) => a + b, 0);
function correlation(kept, ranked = false) {
  if (kept.length < 3) return null;
  const centered = [];
  for (const axis of ["x", "y"]) {
    let v = kept.map((p) => p[axis]),
      scale = Math.max(...v.map(Math.abs));
    if (Math.max(...v) - Math.min(...v) <= 1e-13 * scale) return null;
    v = ranked ? ranks(v) : v.map((x) => x / scale);
    const mean = sum(v) / v.length;
    centered.push(v.map((x) => x - mean));
  }
  const dot = (a, b) => sum(a.map((v, i) => v * b[i]));
  const [x, y] = centered;
  return Math.max(
    -1,
    Math.min(1, dot(x, y) / Math.sqrt(dot(x, x) * dot(y, y))),
  );
}
function summary(rows) {
  const kept = rows.filter((p) => p.included),
    n = kept.length,
    total = rows.length;
  const pearson = correlation(kept),
    spearman = correlation(kept, true);
  let ci_low = null,
    ci_high = null;
  if (pearson !== null && n > 3 && Math.abs(pearson) < 1 - 1e-12) {
    const z = Math.atanh(pearson),
      d = 1.959963984540054 / Math.sqrt(n - 3);
    ci_low = Math.tanh(z - d);
    ci_high = Math.tanh(z + d);
  }
  return { n, total, coverage: n / total, pearson, spearman, ci_low, ci_high };
}
function profile(rows, axis, strict) {
  const eligible = rows.filter(
    (r) => r[axis] != null && (!strict || r.included),
  );
  const values = eligible.map((p) => p[axis]),
    n = values.length;
  const mean = n ? sum(values) / n : null;
  return {
    n,
    mean,
    sd:
      n > 1
        ? Math.sqrt(sum(values.map((v) => (v - mean) ** 2)) / (n - 1))
        : null,
    min: n ? Math.min(...values) : null,
    max: n ? Math.max(...values) : null,
    last: values.at(-1) ?? null,
    last_year: eligible.at(-1)?.[axis === "x" ? "year" : "y_year"] ?? null,
  };
}
function analyze(plan) {
  const { countries, x, y, strict } = plan;
  const groups = countries.map(
    (c) =>
      analyzeDiscovery(data.rows, {
        ...plan,
        mode: "mix",
        a: c,
        b: c,
        fields: [...new Set([x, y])],
        countries: [c],
      }).pairs,
  );
  const shared = groups[0].map((_, i) =>
    groups.every((group) => group[i].paired),
  );
  const by_country = groups.map((group, j) => {
    group.forEach((pair, i) => {
      pair.country = countries[j];
      pair.included = pair.paired && (!strict || shared[i]);
      const previous = group[i - 1];
      for (const axis of ["x", "y"]) {
        pair[axis + "_growth"] =
          previous?.[axis] > 0 &&
          pair[axis] != null &&
          (!strict || (pair.included && previous.included))
            ? 100 * (pair[axis] / previous[axis] - 1)
            : null;
      }
    });
    return {
      country: countries[j],
      ...summary(group),
      x: profile(group, "x", strict),
      y: profile(group, "y", strict),
    };
  });
  const pairs = groups.flat(),
    q = summary(pairs);
  const warnings = [];
  if (q.n < q.total)
    warnings.push(
      q.total -
        q.n +
        " country-year pairs omitted. Inspect observed and excluded values in Table.",
    );
  if (q.pearson == null)
    warnings.push(
      "At least three included observations and variation on both axes are needed.",
    );
  if ([x, y].includes("SI.POV.GINI"))
    warnings.push(
      "Check income versus consumption, survey timing and taxes before comparing Gini.",
    );
  warnings.push(
    "Associations may reflect shared trends and cannot establish causality or individual effects.",
  );
  const methods = [
    "Each included country-year has equal weight. Positive lag aligns X with a later Y. Both dates must fit the selected range.",
    strict
      ? "Each active year requires a complete pair in every country."
      : "Compare available pairs. Charts preserve each reported value, including unmatched values.",
    "Pearson measures linear association. Spearman uses average ranks for ties. The approximate 95% Pearson interval uses Fisher z and assumes independent pairs. It can be too narrow for repeat observations.",
    "Year-over-year growth uses consecutive observations with positive bases. Statistics always use levels. Hiding a series affects the chart only.",
  ];
  return {
    result: { summary: q, by_country, pairs, methods, warnings },
    manifest: manifest(plan),
  };
}
function change(patch, opts = {}) {
  s.cancelStudy?.();
  const plan = { ...s.req?.plan, ...patch };
  if (
    plan.end - plan.start < Math.abs(plan.lag) ||
    !Number.isInteger(plan.lag) ||
    Math.abs(plan.lag) > 10
  )
    return toast("Select years that contain the lag, between −10 and 10.");
  const updated = analyze(plan);
  s.req = { plan };
  s.response = updated;
  s.page = "studio";
  s[plan.countries.length === 1 ? "single" : "group"] = structuredClone(plan);
  if (opts.trend) {
    s.chart = "trend";
    s.growth = false;
  }
  if (opts.axis) s.axis = opts.axis;
  s.hidden.clear();
  close();
  render();
}
function reset() {
  s.cancelStudy?.();
  s.lastStudies = {};
  s.backStudies = [];
  s.single = null;
  s.group = null;
  s.tab = "Overview";
  change(defaultPlan(), { trend: true, axis: "x" });
}
function choose(axis, id) {
  const patch = { [axis]: id },
    other = axis === "x" ? "y" : "x";
  if (measures()[other] === id) patch[other] = measures()[axis];
  change(patch, { trend: true, axis });
}

function picker(axis) {
  modal(
    "Choose measure " + axis.toUpperCase(),
    '<input type="search" id="measureq" aria-label="Filter measures" placeholder="Search by indicator, unit or topic">' +
      '<div id="measure-list">' +
      s.catalog.series
        .map(
          (m) =>
            '<button class="rowlink ' +
            (m.id === measures()[axis] ? "active" : "") +
            '" data-action="set' +
            axis +
            '" data-value="' +
            esc(m.id) +
            '">' +
            esc(m.label) +
            "<small>" +
            esc(m.domain) +
            " · " +
            esc(m.unit) +
            "</small></button>",
        )
        .join("") +
      '</div><p id="no-measure" hidden>No measures match this term.</p>',
  );
}
function stats() {
  const groups = s.response.result.by_country;
  const rows = groups.flatMap((b) =>
    ["x", "y"].map((axis) => {
      const item = b[axis];
      return [
        b.country,
        esc(s.byId[measures()[axis]].label),
        item.n,
        ...[item.mean, item.sd, item.min, item.max].map((v) => num(v, 4)),
      ];
    }),
  );
  modal(
    "Descriptive statistics",
    table(
      [
        "Country",
        "Measure",
        "Count",
        "Mean",
        "Sample SD",
        "Minimum",
        "Maximum",
      ],
      rows,
    ) +
      '<p class="note">Statistics use levels. The latest reported years may differ between measures.</p>',
  );
}
const api = { render, modal, close, toast, change, study, busy };
const actions = {
  ...mountWorkbench(s, api),
  dates,
  reset,
  stats,
  about: () =>
    modal(
      "Data guide",
      "<p>Compare two indicators across countries or explore one country over time. Select a field to replace it. Use the chart buttons to switch views.</p><p>Mix &amp; match aligns any two national series. Find patterns checks multiple measures and lags separately for each country. Inspect the matched years and the source definitions before drawing conclusions.</p><p>This browser edition uses a fixed WDI release. Live refresh, saved investigations and file exports are unavailable. Reloading clears selections.</p><p>Data and calculations run in this browser. The sample covers reporting availability and carries no political rating. Missing values stay blank. The World Bank supplies World Development Indicators. This edition filters and reformats the data.</p>" +
        link(
          "https://data.worldbank.org/summary-terms-of-use",
          "Read reuse conditions",
        ),
    ),
  measure: picker,
  setx: (id) => choose("x", id),
  sety: (id) => choose("y", id),
  swap: () => change({ x: measures().y, y: measures().x }),
  applydates: () =>
    change({
      start: +$("#start").value,
      end: +$("#end").value,
      lag: $("#lag").valueAsNumber,
      strict: $("#strict").checked,
    }),
  inspect: (tab) => {
    s.tab = tab;
    render();
    if (innerWidth <= 850) $("#main aside")?.scrollIntoView();
  },
  lineage: () =>
    modal(
      "Run manifest",
      "<pre>" + esc(JSON.stringify(s.response.manifest, null, 2)) + "</pre>",
    ),
  chart: (t) => {
    s.chart = t;
    render();
  },
  axis: (a) => {
    s.axis = a;
    render();
  },
  legend: (c) => {
    if (s.hidden.has(c)) s.hidden.delete(c);
    else if (s.hidden.size === measures().countries.length - 1)
      return toast("Keep at least one country visible.");
    else s.hidden.add(c);
    render();
  },
  growth: () => {
    s.growth = !s.growth;
    render();
  },
  brush: () => change({ start: wantedRange[0], end: wantedRange[1] }),
};
document.addEventListener("click", async (e) => {
  const button = e.target.closest("button[data-action]");
  if (!button || !Object.hasOwn(actions, button.dataset.action)) return;
  try {
    await actions[button.dataset.action](button.dataset.value, button);
  } catch (error) {
    toast(error.message || "Check the selection and try again.");
  }
});
document.addEventListener("input", (e) => {
  if (e.target.id !== "measureq") return;
  const query = e.target.value.trim().toLowerCase();
  const list = [...document.querySelectorAll("#measure-list button")];
  list.forEach(
    (b) =>
      (b.hidden = !(b.textContent + " " + b.dataset.value)
        .toLowerCase()
        .includes(query)),
  );
  $("#no-measure").hidden = list.some((b) => !b.hidden);
});
document.addEventListener("dragstart", (e) => {
  drag = e.target.closest("[data-axis]")?.dataset.axis;
  if (drag) e.dataTransfer.setData("text/plain", drag);
});
document.addEventListener("dragover", (e) => {
  if (drag && e.target.closest("[data-axis]")) e.preventDefault();
});
document.addEventListener("drop", (e) => {
  const axis = e.target.closest("[data-axis]")?.dataset.axis;
  if (!axis || !drag) return;
  e.preventDefault();
  if (axis !== drag) actions.swap();
  drag = null;
});
document.addEventListener("dragend", () => (drag = null));
async function init() {
  initHelp();
  const response = await fetch("./data.json", { credentials: "omit" });
  if (!response.ok) throw Error("Data file unavailable.");
  data = await response.json();
  s.catalog = data.catalog;
  s.byId = Object.fromEntries(s.catalog.series.map((m) => [m.id, m]));
  reset();
}
init().catch((error) => {
  console.error(error);
  $("#main").innerHTML =
    '<div class="boot"><h1>Could not open this release</h1><p>Check that the full web folder is served together, then reload.</p><button class="btnx" data-action="retry">Reload</button></div>';
  actions.retry = () => location.reload();
});
