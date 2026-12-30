import { color, num, fixed } from "./charts.js";
import { $, esc, icon, btn, ib, link, dot, title, table } from './common.js';
export { $, esc, icon, btn, link, table } from './common.js';
import {helpButton as tip} from './help.js';
const plots = [
  ["trend", "Trend", "chart-line"],
  ["scatter", "Scatter", "chart-scatter"],
  ["bars", "Bars", "chart-column"],
  ["heat", "Heatmap", "grid-3x3"],
  ["map", "Map", "map"],
  ["table", "Table", "table-2"],
];
export const nav = [
  ["studio", "Data Studio", "panels-top-left"],
  ["patterns","Find patterns","scan-search"],["mix","Mix & match","columns-2"],["discover","Indicators","compass"],
  ["event-time","Event time","calendar-range"],
  ["law", "Law Library", "scale"],
  ["map", "Atlas", "earth"],
  ["reports", "Reports", "files"],
  ["sources", "Sources", "database"],
];
export function sidebar(s) {
  $("#nav").innerHTML = nav
    .map(([k, t, i]) => btn("nav", t, i, k === s.page ? "active" : "", k))
    .join("");
  $("#nav .active")?.setAttribute("aria-current", "page");
  $("#recent").innerHTML =
    s.saved
      .slice(0, 5)
      .map(
        (r, i) =>
          `<button data-action="restore" data-value="${i}">${icon("bookmark")}<span>${esc(r.name)}</span></button>`,
      )
      .join("") || '<p class="small muted">Save a view to revisit it here.</p>';
}
const asDate = (iso) =>
  new Date(iso + "T12:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
function inspector(s) {
  const {
    summary: q,
    methods,
    warnings,
    model,
    sensitivity,
  } = s.response.result;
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
      (m.event ? lawSnippet(m.event) : "") +
      btn("lineage", "Inspect run manifest", "fingerprint");
  } else if (s.tab === "Methods") {
    body = `<div class="eyebrow">Pairing and inference</div><div class="note">${methods.map((x) => `<p>${esc(x)}</p>`).join("")}</div>
    <div><b>Spearman ρ &nbsp; ${fixed(q.spearman, 3)}</b><p class="note">Bootstrap 95% interval [${fixed(q.spearman_ci_low)}, ${fixed(q.spearman_ci_high)}]</p></div>
    <div class="rule"><b>Two-way fixed effects</b><p class="note">${model ? `${esc(model.formula)}<br>Slope ${num(model.slope, 7)} · partial R² ${fixed(model.partial_r2, 3)}<br>n = ${model.n} · residual df = ${model.df_resid}<br>${esc(model.note)}` : "Insufficient overlap or independent variation."}</p></div>
    ${sensitivity.length ? `<div class="rule"><b>Leave one country out</b>${sensitivity.map((a) => `<p class="note">Omit ${a.omitted} · r = ${fixed(a.pearson, 3)} · n = ${a.n}</p>`).join("")}</div>` : ""}
    <div class="notice">${warnings.map(esc).join(" ")}</div>${btn("lineage", "SQL & run manifest", "code-xml")}`;
  } else {
    body = `<div><div class="spread"><span class="eyebrow">${p.countries.length>1?"Across countries & years":"Across years"} · Pearson r</span>${ib("inspect", "How correlation is calculated", "info", "Methods")}</div>
      <div class="spread"><div class="kpi">${q.pearson > 0 ? "+" : ""}${fixed(q.pearson, 3)}</div><span class="tag">n = ${q.n}</span></div>
      <small>Illustrative 95% CI ${tip("CI","Confidence interval")} &nbsp; [${fixed(q.ci_low, 3)}, ${fixed(q.ci_high, 3)}]</small></div>
      <div class="rule"><div class="spread"><h3>${esc(s.byId[p.x].label)} × ${esc(s.byId[p.y].label)}</h3>${ib("chart", "Open scatter plot", "expand", "scatter")}</div>
      ${q.n ? '<div id="mini"></div>' : '<p class="note">No complete pairs.</p>'}
      <div class="spread small muted"><span>Spearman ρ</span><b>${fixed(q.spearman, 3)}</b></div></div>
      <div class="rule"><div class="spread"><h3>Pair coverage</h3><b class="good">${num(q.coverage * 100, 1)}%</b></div><div class="track"><div style="width:${q.coverage * 100}%"></div></div>
      <p class="note">${q.n} of ${q.total} country-years included</p>${p.countries.length>1?btn("use-split","Compare within countries","split","plain blue"):""}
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
export function studio(s) {
  const {
    catalog: C,
    response: { result: r, manifest: m },
    req: { plan: p },
    chart: t,
  } = s;
  const x = s.byId[p.x],
    y = s.byId[p.y],
    sel = s.byId[p[s.axis]];
  const ctrls = `<span class="tag">${icon("database")}${m.origin === "bundled" ? "Pinned snapshot" : "Live snapshot"}</span>
    ${ib("undo", "Undo selection", "undo-2")}${ib("redo", "Redo selection", "redo-2")}${btn("refresh", "Fetch live", "refresh-cw")}`;
  const intro = title(
    s.page === "map" ? "Atlas" : "Data Studio",
    "Choose two indicators. Compare their profiles or find patterns across fields.",
    ctrls,
  );
  const picker = `<section class="panel filtergroup"><div class="shelves">${shelf(s, "x")}${ib("swap", "Swap X and Y", "arrow-right-left").replace('class="icon', 'class="icon swap')}${shelf(s, "y")}</div>
    <div class="filters">${btn("dates", p.strict ? "Common years" : "All available", "list-filter")}${p.lag ? btn("dates", "Lag " + p.lag, "timer") : ""}
    <div class="grow"></div>${btn("overlay", m.event ? "Event · " + m.event.date.slice(0, 4) : "Add event", "landmark", "plain blue")}</div></section>`;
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
  const leg = `<div class="legend">${p.countries.map((c) => `<button data-action="legend" aria-label="Toggle ${esc(C.countries[c])} in chart" data-value="${c}" class="${s.hidden.has(c) ? "off" : ""}" aria-pressed="${!s.hidden.has(c)}">${t==="map"?"":dot(color(p,c))}${esc(C.countries[c])}</button>`).join("")}
    <div class="grow"></div>${isPair ? "" : btn("growth", s.growth ? "Show levels" : "YoY growth", "trending-up", "plain")}${t === "map" ? `<select style="width:95px" aria-label="Map year" id="mapyear">${[...new Set(r.pairs.map((q) => (s.axis === "x" ? q.year : q.y_year)))].map((yr) => `<option ${yr === s.year ? "selected" : ""}>${yr}</option>`).join("")}</select>` : ""}</div>`;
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
        num(q.x, 4),
        q.x_status,
        q.y_year,
        num(q.y, 4),
        q.y_status,
        q.included ? "Yes" : "No",
      ]),
    );
  const caption = `<span>${t === "map" ? "Boundaries · Natural Earth 1:110m. Violet to amber = low to high. Grey = unselected or missing." : t === "scatter" ? "Complete pairs · X(t) and Y(t" + (p.lag >= 0 ? "+" : "") + p.lag + ")" : t === "heat" ? "Violet to amber = low to high. Blank = no data." : t === "table" ? "X · " + esc(x.label) + " / Y · " + esc(y.label) : "Drag the time slider to zoom."}${s.hidden.size ? " Hidden countries remain in statistics." : ""}</span><button data-action="brush" id="brush" hidden>Apply range</button>${btn("inspect", isPair ? "Data sources" : sel.source, "database", "plain", "Evidence")}`;
  const graph = `<section class="panel"><div class="charthead"><div class="chartname"><h2>${esc(label)}</h2><small>${esc(description)}</small></div>
      <div class="flex">${isPair ? "" : axisControls}${visual}</div></div>
      ${t === "table" ? tab() : leg + '<div id="plot" class="' + t + '"></div>'}
      ${m.event ? `<div class="notice"><button data-action="law" data-value="${esc(m.event.id)}" class="gold">${esc(m.event.title)} ↗</button><p>${m.event.date} · US ${esc(m.event.date_kind)}. ${Number(m.event.date.slice(0, 4)) < p.start || Number(m.event.date.slice(0, 4)) > p.end ? "Outside this window. " : ""}Chronology only. No effect inferred.</p></div>` : ""}
      <div class="caption">${caption}</div></section>`;
  const stats = `<section class="panel"><div class="barhead"><h2>${p.countries.length===1?"Country profile":"Country comparison"}</h2>${btn("stats", "Descriptive statistics", "sigma", "plain")}</div>${table(
    ["Country", x.label+" · latest", y.label+" · latest", "Pairs", "Pearson r"],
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
  return (
    intro +
    `<div class="cols"><div class="stack">${picker}${graph}${r.by_country.some(b=>b.pearson*r.summary.pearson<0)?`<div class="notice spread wrap"><span>Aggregate and country-specific correlations differ in direction. Coverage varies.</span>${btn("use-split","Inspect split","split","plain gold")}</div>`:""}${stats}${m.sources
      .filter((e) => e.source === "Statistics Canada")
      .map((e) => `<small>${esc(e.attribution)}</small>`)
      .join("")}</div>${inspector(s)}</div>`
  );
}
export const lawSnippet = (e) =>
  `<div class="rule stack"><span class="eyebrow">US · ${esc(e.date)} · ${esc(e.type)}</span>${btn("law", e.title, "scale", "cardlink", e.id)}<p class="note">${esc(e.citation)} · ${link(e.url, "PDF p. " + e.page)}</p></div>`;
export function lawList(rows) {
  return (
    rows
      .map(
        (e) =>
          `<button class="rowlink" data-action="law" data-value="${esc(e.id)}"><small>${esc(e.date)} · ${esc(e.type)}</small>${esc(e.title)}</button>`,
      )
      .join("") || '<p class="note inset">No pinned records matched.</p>'
  );
}
export function library(s) {
  const rows=s.matches??s.catalog.laws;
  const scope=s.lawScope||"USA";
  const choose=(k,label,v)=>`<option value="${esc(k)}" ${k===v?"selected":""}>${esc(label)}</option>`;
  return title("Law Library","Eight US records and two original UK provisions · Search pinned excerpts and metadata only.",btn("court","Search US 2023 term","search"))+
   `<div class="split"><section class="panel inset stack">
   <label>Jurisdiction<select id="law-scope">${[["USA","United States"],["GBR","United Kingdom"],["all","Both jurisdictions"]].map(([k,v])=>choose(k,v,scope)).join("")}</select></label>
   <label>Record<select id="law-record">${recordOptions(s)}</select></label>
   <input id="lawq" maxlength="120" placeholder="Search titles, topics, citations…" aria-label="Search law library" value="${esc(s.lawq)}">
   <div id="lawlist" class="results">${lawList(rows)}</div></section><div id="reader">${reader(rows,s.law)}</div></div>`;
}
export function recordOptions(s){
 return '<option value="">All records in scope</option>'+(s.lawOptions||s.catalog.laws).map(e=>`<option value="${esc(e.id)}" ${e.id===s.lawRecord?"selected":""}>${esc(e.title)}</option>`).join("");
}
export function reader(rows,id){
 const e=rows.find(e=>e.id===id)||rows[0];
 if(!e) return '<p class="notice">No matching evidence in this selection. Try fewer keywords or another jurisdiction.</p>';
 if(e.country==="GBR") return `<article class="panel document stack">
 <div class="spread wrap"><span class="tag gold">United Kingdom · As enacted</span><b>Enactment · ${esc(e.date)}</b></div>
 <h2>${esc(e.title)}</h2><p>${esc(e.authority)} · ${esc(e.citation)}</p>
 <div class="notice">Historical wording · ${esc(e.note)} No effective date inferred. For research only.</div>
 <div><div class="eyebrow">Exact excerpt · ${esc(e.section)}</div><blockquote class="quote">“${esc(e.quote)}”</blockquote></div>
 <div class="wrap">${link(e.url,"Official "+e.section)} <a class="btnx" href="/api/v1/law/uk/${esc(e.id)}" download>Download pinned XML</a></div>
 <div class="rule note"><p>${esc(e.version)} · Retrieved ${esc(e.retrieved.slice(0,10))} · ${link(e.xml_url,"Provider XML")}</p>
 <p>SHA-256<br><code>${esc(e.sha256)}</code></p></div>
 <small>${esc(e.rights)} ${link(e.license,"OGL v3.0")}</small></article>`;
 return (`
  <article class="panel document stack"><div class="spread wrap"><span class="tag gold">${esc(e.type)} · ${esc(e.country)}</span><b>${asDate(e.date)}</b></div>
  <h2>${esc(e.title)}</h2><div><p>${esc(e.authority)}</p><p class="muted">${esc([e.citation, e.docket].filter(Boolean).join(" · "))}</p></div>
  <p>${esc(e.note)}</p><div><div class="eyebrow">Verified excerpt · ${esc(e.section)}</div><blockquote class="quote">“${esc(e.quote)}”</blockquote><p>${link(e.url, "Official PDF · page " + e.page)} · Printed page ${esc(e.printed_page)}</p></div>
  <div class="rule note"><h3>${esc(e.version)}</h3><p>${esc(e.date_kind)} · ${esc(e.date)}<br>Retrieved ${esc(e.retrieved.slice(0, 10))} · ${link(e.license, "Reuse terms")}</p><p>SHA-256<br><code>${esc(e.sha256)}</code></p></div>
  <div class="wrap">${btn("pin", "Add to trend", "landmark", "btnx primary", e.id)}${btn("event-use", "Compare years", "calendar-range", "btnx", e.id)}${btn("pdf", "Verify & download PDF", "download", "btnx", e.id)}</div>
  <small>${esc(e.rights)} Later treatment and effective dates have not been assessed. This record is for research only.</small></article></div>`
  );
}
export function discover(s, registry = false) {
  const items = registry ? s.catalog.registry : s.catalog.series;
  return (
    title(
      registry ? "Sources" : "Discover",
      registry
        ? "Live verified indicates a build-time API check. Link-out opens a provider only. See Indicators for pinned coverage."
        : "Check pinned coverage for the selected countries and dates before choosing an axis. Eurostat housing has its own scope.",
      registry ? "" : btn("housing", "Housing costs · Eurostat", "house")+btn("canada", "Search Open Canada", "search"),
    ) +
    `<div class="stack"><input aria-label="Filter catalog" id="filter" placeholder="Filter by name, provider, unit or topic…"><div class="cards">${items
      .map((a) =>
        registry
          ? `<article class="panel"><div class="spread"><span class="tag ${a.status === "Live verified" ? "good" : ""}">${esc(a.status)}</span><small>${esc(a.region)}</small></div><h2>${esc(a.name)}</h2><p class="note">${esc(a.note)}</p><details class="note"><summary>Coverage & access</summary>${[a.coverage, a.access, a.auth, a.quota, a.permissions].map((v) => `<p>${esc(v)}</p>`).join("")}</details><div class="wrap">${link(a.url, "Provider")} ${link(a.terms, "Terms")}</div></article>`
          : `<article class="panel"><small>${esc(a.source)} · ${esc(a.domain)} · ${esc(a.unit)}</small><h2>${esc(a.label)}</h2><code>${esc(a.id)}</code><p class="note">${esc(a.note)}</p><div class="wrap">${btn("quality", "Coverage & lineage", "list-checks", "btnx", a.id)}${btn("setx", "Use as X", "plus", "btnx", a.id)}${btn("sety", "Use as Y", "plus", "btnx", a.id)}${link(a.url, "Source")}</div></article>`,
      )
      .join(
        "",
      )}</div><p id="nomatch" hidden>No matches. Try a shorter term.</p></div>`
  );
}
export function reports(s) {
  const m = s.response.manifest,
    r = s.response.result;
  return (
    title(
      "Reports",
      "Reopen a saved investigation or export the active research bundle.",
      btn("save", "Save current view", "bookmark"),
    ) +
    `<div class="stack"><section class="panel stack inset"><span class="eyebrow">Active analysis · ${s.response.id.slice(0, 12)}</span>
    <h2>${esc(s.byId[m.plan.x].label)} × ${esc(s.byId[m.plan.y].label)}</h2>
    <p>${m.plan.countries.join(", ")} · ${m.plan.start}–${m.plan.end} · ${r.summary.n} paired rows · Pearson r = ${fixed(r.summary.pearson, 3)}</p>
    <p class="note">${r.warnings.map(esc).join(" ")}</p>${m.event ? lawSnippet(m.event) : ""}<div class="wrap">${btn("export", "Research bundle", "download", "btnx primary")}${btn("lineage", "Manifest", "fingerprint")}</div></section>
    <h2>Saved investigations</h2><div class="cards">${
      s.saved
        .map(
          (
            v,
            i,
          ) => `<article class="panel"><h3>${esc(v.name)}</h3><small>${v.req.plan.countries.join(", ")} · ${v.req.plan.start}–${v.req.plan.end}</small>
      <div class="spread"><b>r &nbsp; ${fixed(v.r, 3)}</b><b>n &nbsp; ${v.n}</b></div>${v.event ? lawSnippet(v.event) : ""}
      <div class="spread">${btn("restore", "Reopen", "folder-open", "btnx", i)}${ib("remove", "Remove saved view", "trash-2", i)}</div></article>`,
        )
        .join("") || '<p class="muted">No saved views in this browser yet.</p>'
    }</div></div>`
  );
}
