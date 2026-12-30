import { eventActions,eventPage } from "./event_time.js";
import { qualityAction } from "./quality.js";
import { housingActions } from "./housing.js";
import { initHelp } from './help.js';
import { context,storyView } from './context.js';
import { mountWorkbench,studying } from './workbench.js';
import { draw, clear, num } from "./charts.js";
import {
  $,
  esc,
  icon,
  btn,
  link,
  sidebar,
  studio,
  table,
  lawList, reader, recordOptions,
  library,
  discover,
  reports,
  nav,
} from "./views.js";

const KEY = "civitas.views.v1";
const s = {
  page: "studio",
  chart: "trend",
  axis: "x",
  growth: false,
  tab: "Overview",
  year: 2024,
  hidden: new Set(),
  saved: [],
  lawq: "",
  law: "",
  matches: null,
  catalog: null,
  response: null,
  req: null,
};
const past = [],
  future = [];
let pending = null,
  seq = 0,
  toastTimer,
  drag,
  wantedRange,
  timer;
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
async function fetchAPI(path, payload, file = false) {
  const r = await fetch(
    "/api/v1/" + path,
    payload
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      : {},
  );
  if (!r.ok) {
    const j = await r.json().catch(() => ({}));
    throw Error(
      typeof j.detail === "string"
        ? j.detail
        : "Request failed. Check the filters and source availability.",
    );
  }
  return file ? r.blob() : r.json();
}
const measures = () => s.req.plan;
const state = () => ({
  req: structuredClone(s.req),
  chart: s.chart,
  year: s.year,
  axis: s.axis,
  growth: s.growth,
});
const currentPages = () => s.page === "studio" || s.page === "map";
const applyView = (v) => {
  s.chart = v.chart;
  s.axis = v.axis;
  s.year = v.year;
  s.growth = v.growth;
};
function render() {
  if (!s.response) return;
  const old = document.activeElement;
  const previous = old?.dataset?.action;
  clear();
  sidebar(s);
  const eventMode = s.page === "event-time";
  for (const control of document.querySelectorAll(".top [data-action=save],.top [data-action=export],.top [data-action=copilot]")) control.hidden=eventMode;
  $("#main").innerHTML = eventMode ? eventPage(s) : context(s)+(studying(s)?storyView(s):currentPages()
    ? studio(s)
    : s.page === "law"
      ? library(s)
      : s.page === "reports"
        ? reports(s)
        : discover(s, s.page === "sources"));
  if(s.page==="reports"){
   const list = s.stories.map((v,i)=>`<article class="panel"><h3>${esc(v.name)}</h3><p class="note">${esc(v.plan.countries.map(c=>s.catalog.countries[c]).join(" · "))} · ${esc(v.plan.start)}–${esc(v.plan.end)}</p><p class="note">${esc(v.detail)}</p><code>${esc(v.id.slice(0,14))}</code><div class="spread">${btn("restore-study","Open story","book-open","btnx",i)}${btn("forget-story","Remove","trash-2","plain",i)}</div></article>`).join("");
   $("#main").insertAdjacentHTML("beforeend",`<div class="stack rule"><h2>Data stories</h2><div class="cards">${list||'<p class="note">Find patterns or mix two series and choose Add to story.</p>'}</div></div>`);
  }
  if(studying(s)&&s.backStudies?.length) $(".draft .window").insertAdjacentHTML("beforeend",btn("study-undo","Previous scan","undo-2","plain"));
  for (const el of document.querySelectorAll(".top [data-action=save],.top [data-action=export]")) {
    const text=el.dataset.action==="save"?"Save":"Export";
    el.setAttribute("aria-label",text+(studying(s)?" study":""));el.querySelector("span").textContent=text+(studying(s)?" study":"");
  }
  for (const [action, list] of [
    ["undo", past],
    ["redo", future],
  ]) {
    const el = $('[data-action="' + action + '"]');
    if (el) el.disabled = !list.length;
  }
  icons();
  if (previous && !old.isConnected) {
    const match = [...document.querySelectorAll("button[data-action]")].find(
      (b) =>
        b.dataset.action === previous && b.dataset.value === old.dataset.value,
    );
    (match || $("#main")).focus({ preventScroll: true });
  }
  if (currentPages()) {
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
function cancelBase(){
  pending=null; clearTimeout(timer); busy('');
}
function navTo(page) {
  s.cancelStudy?.();cancelBase();
  if(["patterns","mix"].includes(page))return actions[page]();
  close();
  s.page = page;
  $("#rail").classList.remove("open");
  if (page === "map") {
    s.chart = "map";
    syncYear();
  } else if (page === "studio" && s.chart === "map") s.chart = "trend";
  render();
  window.scrollTo(0, 0);
}
function syncYear() {
  const r = s.response.result.pairs.map((q) =>
    s.axis === "x" ? q.year : q.y_year,
  );
  if (!r.includes(s.year)) s.year = Math.max(...r);
}
function deliver({ seq: id, data, error }) {
  if (!pending || pending.seq !== id) return;
  const task = pending;
  pending = null;
  clearTimeout(timer);
  busy("");
  if (error) {
    if (!s.response)
      $("#main").innerHTML =
        `<div class="boot">${esc(error)}<br>${btn("retry", "Retry", "refresh-cw")}</div>`;
    toast(error + (task.live ? " Your previous results are unchanged." : ""));
    return;
  }
  if (task.history === "undo") {
    future.push(state());
    past.pop();
  } else if (task.history === "redo") {
    past.push(state());
    future.pop();
  } else if (s.response) {
    past.push(state());
    if (past.length > 35) past.shift();
    future.length = 0;
  }
  s.response = data;
  s.req = {
    plan: data.manifest.plan,
    snapshot: data.manifest.snapshot,
    event: data.manifest.event?.id || null,
    planner: data.manifest.planner,
  };
  $("#rail").classList.remove("open");
  if(s.req.plan.countries.length===1)s.single=structuredClone(s.req.plan);else s.group=structuredClone(s.req.plan);
  if (task.view) applyView(task.view);
  if (task.axis) s.axis = task.axis;
  if (!currentPages() || task.view)
    s.page = s.chart === "map" ? "map" : "studio";
  if(task.toStudio&&!currentPages())s.page="studio";
  if (task.trend) {
    s.page = "studio";
    s.chart = "trend";
    s.growth = false;
  }
  if (task.live) toast("Live data verified and snapshotted locally.");
  s.hidden.clear();
  syncYear();
  close();
  render();
}
async function run(req, options = {}) {
  s.cancelStudy?.(); cancelBase();
  const id = ++seq;
  pending = { ...options, seq: id };
  busy(
    options.live
      ? "Fetching and validating official data…"
      : "Running analysis…",
  );
  const rest = async () => {
    try {
      deliver({
        seq: id,
        data: await fetchAPI(options.live ? "refresh" : "analyze", req),
      });
    } catch (e) {
      deliver({ seq: id, error: e.message });
    }
  };
  if (!options.live && window.Shiny?.shinyapp?.isConnected()) {
    timer = setTimeout(() => {
      if (pending?.seq === id) rest();
    }, 5000);
    Shiny.setInputValue(
      "analysis_request",
      { seq: id, request: req },
      { priority: "event" },
    );
  } else await rest();
}
function change(patch, opts = {}, planner = "manual") {
  const plan = { ...measures(), ...patch };
  if (!plan.countries.length) return toast("Choose at least one country.");
  if (
    !Number.isInteger(plan.lag) ||
    Math.abs(plan.lag) > 10 ||
    plan.end - plan.start < Math.abs(plan.lag) ||
    plan.start < s.catalog.start ||
    plan.end > s.catalog.end
  )
    return toast("Choose years in the snapshot range with room for the lag.");
  const restricted = [plan.x, plan.y].some(
    (k) => s.byId[k]?.countries.length === 1,
  );
  if (restricted && !plan.countries.includes("CAN"))
    return toast("Canada CPI requires Canada in the selection.");
  if (s.response.manifest.origin === "live")
    toast(
      "Updated filters use the full pinned release. Fetch live to refresh this selection.",
    );
  run({ plan, planner, snapshot: "bundled", event: s.req.event }, opts);
}
function chooseMeasure(axis, id) {
  const fields = { [axis]: id };
  if (s.byId[id].countries.length === 1) fields.countries = ["CAN"];
  if (measures()[axis === "x" ? "y" : "x"] === id)
    fields[axis === "x" ? "y" : "x"] = measures()[axis];
  change(fields, { trend: true, axis });
}
function search(q = "") {
  const group = (name, entries) =>
    entries.length
      ? `<div class="section">${name}</div>${entries.slice(0, 9).join("")}`
      : "";
  const match = (...a) => a.join(" ").toLowerCase().includes(q.toLowerCase());
  const results =
    group(
      "Workspace",
      nav
        .filter((a) => match(a[1]))
        .map(([k, t, i]) => btn("nav", t, i, "choice", k)),
    ) +
    group(
      "Set X measure",
      s.catalog.series
        .filter((a) => match(a.label, a.source, a.id, a.unit))
        .map((a) =>
          btn("setx", a.label + " · " + a.unit, "chart-line", "rowlink", a.id),
        ),
    ) +
    group(
      "Law Library",
      s.catalog.laws
        .filter((a) => match(a.title, a.tags, a.citation, a.docket))
        .map((a) => btn("law", a.title, "scale", "rowlink", a.id)),
    ) +
    group(
      "Sources",
      s.catalog.registry
        .filter((a) => match(a.name, a.domain, a.region))
        .map((a) => btn("source", a.name, "database", "rowlink", a.name)),
    );
  $("#hits").innerHTML =
    results || '<p class="note">No results. Try GDP, education, or EPA.</p>';
  icons();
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
function showStats() {
  modal(
    "Descriptive statistics",
    s.response.result.by_country
      .map(
        (c) =>
          `<div><h3>${esc(s.catalog.countries[c.country])}</h3>${table(
            ["Axis", "n", "Mean", "Median", "SD", "Min", "Max"],
            ["x", "y"].map((a) => [
              a.toUpperCase(),
              c[a].n,
              ...["mean", "median", "sd", "min", "max"].map((k) =>
                num(c[a][k]),
              ),
            ]),
          )}</div>`,
      )
      .join(""),
  );
}
function downloads() {
  modal(
    "Export research",
    `<p>Download a reproducible ZIP for the active run. It includes source links and hashes, a brief, CSV pairs, Parquet data, SQL, Python code, a notebook and an R script.</p>
    <div class="notice">For local research. Review the source terms before redistributing data. Saved names, prompts and private notes are excluded.</div>
    <div class="wrap">${s.response.manifest.series
      .map((m) => link(m.license, m.source))
      .filter((a, i, x) => x.indexOf(a) === i)
      .join(" ")}</div>
    ${btn("download", "Download ZIP", "download", "btnx primary")}`,
  );
}
async function download(path, payload, name) {
  busy("Preparing verified file…");
  try {
    const data = await fetchAPI(path, payload, true);
    const a = document.createElement("a");
    a.href = URL.createObjectURL(data);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    close();
  } finally {
    busy("");
  }
}
function saveList(items) {
  localStorage.setItem(KEY, JSON.stringify(items));
  s.saved = items;
  close();
  render();
}
function save() {
  const name = $("#viewname").value.trim();
  if (!name) return toast("Enter a name.");
  const r = s.response;
  saveList([
    {
      ...state(),
      name,
      format: 1,
      id: r.id,
      event: r.manifest.event,
      n: r.result.summary.n,
      r: r.result.summary.pearson,
    },
    ...s.saved,
  ]);
  toast("View saved in this browser.");
}
function copilot() {
  modal(
    "Research copilot",
    `<p class="note">Rules by default. Enter one X measure or X vs Y, countries and years. No legal, causal or ranking answers. The built-in parser keeps any unspecified filters. Check the proposed plan before applying it.</p>
    <input id="question" maxlength="360" aria-label="Research question" placeholder="GDP per capita vs Gini in Canada, 2005–2022">
    ${btn("example", "Try education spending vs population, Canada 2005–2021", "sparkles", "choice")}
    ${s.catalog.model ? '<label class="check"><input type="checkbox" id="localmodel">Use configured local inference on port 8080</label>' : "<small>Rule-based mode · No model configured. Nothing leaves the studio.</small>"}
    ${btn("plan", "Preview filters", "scan-search", "btnx primary")}<div id="proposal" aria-live="polite"></div>`,
  );
}
let proposed, previewId=0;
function invalidateProposal(){
  previewId++;
  proposed=null;
  $("#proposal")?.replaceChildren();
}
document.addEventListener("input",e=>{
  if(e.target.matches("#question,#localmodel")) invalidateProposal();
});
async function plan() {
  invalidateProposal();
  const ticket=previewId, target=$("#proposal");
  $("#proposal").innerHTML = "<small>Preparing plan…</small>";
  try {
    const result = await fetchAPI("plan", {
      text: $("#question").value,
      base: measures(),
      local: !!$("#localmodel")?.checked,
    });
    if (ticket!==previewId || target!==$("#proposal")) return;
    proposed = result;
    const p = result.plan;
    $("#proposal").innerHTML =
      `<div class="panel inset stack"><small>Preview · ${result.planner==="rules"?"Rules":"Local model"}</small><h3>${esc(s.byId[p.x].label)} × ${esc(s.byId[p.y].label)}</h3>
      <p>${p.countries.join(", ")} · ${p.start}–${p.end} · lag ${p.lag} · ${p.strict ? "common years" : "all available"}</p>
      ${btn("applyplan", "Run on pinned data", "play", "btnx primary")}</div>`;
    icons();
  } catch (e) {
    if (ticket!==previewId || target!==$("#proposal")) return;
    target.replaceChildren();
    throw e;
  }
}
function remote(kind) {
  const court = kind === "court";
  modal(
    court ? "Supreme Court · 2023 term" : "Open Government Canada",
    `<p class="note">${court ? "Fetch the official opinion index and filter locally. These links are discovery results without verified excerpts." : "Only the catalogue keywords below go to the Canadian government API. Use public topics only. Resources open at the source."}</p>
    <input id="remoteq" maxlength="120" aria-label="Public catalog keywords" placeholder="${court ? "Corner Post" : "Population"}">
    ${btn("remotego", "Search official index", "search", "btnx primary", kind)}<div id="external"></div>`,
  );
}
async function remoteGo(kind) {
  const court = kind === "court",
    target = $("#external"),
    query = $("#remoteq").value.trim();
  if (!query && !court) return toast("Enter a public topic.");
  target.textContent = "Searching official records…";
  try {
    const rows = await fetchAPI("discover/" + (court ? "scotus" : "canada"), {
      query,
    });
    target.innerHTML = `<div class="stack results">${rows.map((r) => `<div>${link(r.url, r.title)}<p class="note">${esc((r.description || r.citation || r.date || "").slice(0, 160))}</p></div>`).join("") || "No records matched."}</div>`;
  } catch (e) {
    target.textContent = "";
    throw e;
  }
}
const STORY_KEY="civitas42.story.1";
function addStory(){
  const {manifest:m,result:r,id}=s.study;
  const name=s.catalog.countries[m.plan.a]+" · "+s.byId[m.plan.x].label+" × "+s.catalog.countries[m.plan.b]+" · "+s.byId[m.plan.y].label;
  const rec={name,detail:r.chosen.observation,id,plan:{...m.plan,snapshot:m.snapshot}};
  s.stories=[rec,...s.stories.filter(v=>v.id!==id)];
  localStorage.setItem(STORY_KEY,JSON.stringify(s.stories));
  toast('Saved in Reports → Data stories.');
}
function exportStory(){
 const paid={...s.study.manifest.plan,snapshot:s.study.manifest.snapshot};
 return download("study/export",paid,"civitas-atlas-42-study-"+s.study.id.slice(0,10)+".zip");
}
const actions = {
  ...eventActions(s,{fetchAPI,navTo,download,icons}),
  quality: qualityAction(s, modal, fetchAPI),
  ...housingActions({modal,fetchAPI,toast}),
  menu: () => $("#rail").classList.toggle("open"),
  nav: navTo,
  retry: () => location.reload(),
  search: () => {
    modal(
      "Search workspace",
      '<input id="globalq" aria-label="Workspace search" placeholder="Indicators, opinions, catalogues…"><div id="hits" class="results"></div>',
    );
    search();
  },
  measure: (a) =>
    modal(
      "Choose measure " + a.toUpperCase(),
      s.catalog.series
        .map(
          (m) =>
            `<button data-help="measure" class="rowlink ${m.id === measures()[a] ? "active" : ""}" data-action="set${a}" data-value="${esc(m.id)}">${esc(m.label)}<small>${esc(m.unit)} · ${esc(m.domain||m.source)}</small><small>${esc(m.note)}</small></button>`,
        )
        .join(""),
    ),
  setx: (id) => chooseMeasure("x", id),
  sety: (id) => chooseMeasure("y", id),
  source: (name) => {
    navTo("sources");
    $("#filter").value = name;
    filter(name);
  },
  swap: () => change({ x: measures().y, y: measures().x }),
  dates,
  stats: showStats,
  applydates: () =>
    change({
      start: +$("#start").value,
      end: +$("#end").value,
      lag: $("#lag").valueAsNumber,
      strict: $("#strict").checked,
    }),
  undo: () =>
    past.length && run(past.at(-1).req, { view: past.at(-1), history: "undo" }),
  redo: () =>
    future.length &&
    run(future.at(-1).req, { view: future.at(-1), history: "redo" }),
  inspect: (tab) => {
    s.tab = tab;
    render();
  },
  chart: (t) => {
    s.chart = t;
    s.page = t === "map" ? "map" : "studio";
    syncYear();
    render();
  },
  axis: (a) => {
    s.axis = a;
    syncYear();
    render();
  },
  legend: (c) => {
    if (s.hidden.has(c)) s.hidden.delete(c);
    else if (s.hidden.size === measures().countries.length - 1)
      return toast("At least one country must stay visible.");
    else s.hidden.add(c);
    render();
  },
  growth: () => {
    s.growth = !s.growth;
    render();
  },
  brush: () => change({ start: wantedRange[0], end: wantedRange[1] }),
  overlay: () =>
    modal(
      "Add a US event",
      `<p class="note">Mark a decision or enactment on the time axis. This supplies context only. It does not identify a causal effect.</p>
    ${s.req.event ? btn("pin", "Remove event", "x", "btnx") : ""}<div class="results">${s.catalog.laws.map((e) => `<button class="rowlink" data-action="pin" data-value="${esc(e.id)}"><small>${esc(e.date)} · ${esc(e.type)}</small>${esc(e.title)}</button>`).join("")}</div>`,
    ),
  pin: (id) => run({ ...s.req, event: id || null }, { trend: true }),
  law: (id) => {
    if(!(s.matches??s.catalog.laws).some(r=>r.id===id)){
      s.matches=null;s.lawScope="USA";s.lawq="";s.lawRecord="";s.lawOptions=null;
    }
    s.law = id;
    navTo("law");
  },
  pdf: (id) => download("law/pdf", { query: id }, "official-record.pdf"),
  canada: () => remote("canada"),
  court: () => remote("court"),
  remotego: remoteGo,
  refresh: () =>
    modal(
      "Fetch live data",
      `<p>The studio will request the selected indicators, countries and dates from their official providers and save verified responses locally. The release stays available if a request fails.</p>
    <small>Changing filters after refresh returns to the full pinned release. Saved views can reopen the live snapshot.</small>
    ${btn("fetchlive", "Fetch official data", "refresh-cw", "btnx primary")}`,
    ),
  fetchlive: () => {
    close();
    run(s.req, { live: true });
  },
  lineage: () =>
    modal(
      "Run manifest",
      `<small>Run SHA-256</small><code>${s.response.id}</code><pre>${esc(JSON.stringify(s.response.manifest, null, 2))}</pre>`,
    ),
  save: () => studying(s)?addStory():modal(
      "Save investigation",
      `<label>View name<input id="viewname" maxlength="70" value="${esc(s.byId[measures().x].label + " × " + s.byId[measures().y].label)}"></label>
    <p class="note">Stored only in this browser with the snapshot, chart, paired metrics and selected law. Data files remain on this computer.</p>${btn("savego", "Save view", "bookmark", "btnx primary")}`,
    ),
  savego: save,
  restore: (i) => run(s.saved[i].req, { view: s.saved[i] }),
  remove: (i) =>
    modal(
      "Remove saved view",
      `<p>Remove “${esc(s.saved[i].name)}” from this browser? Source snapshots are preserved.</p>${btn("confirmremove", "Remove view", "trash-2", "btnx", i)}`,
    ),
  confirmremove: (i) => saveList(s.saved.filter((_, j) => j !== Number(i))),
  export: ()=>studying(s)?exportStory():downloads(),
  "story-export":exportStory,
  "add-story":addStory,
  "forget-story":i=>{s.stories.splice(Number(i),1);localStorage.setItem(STORY_KEY,JSON.stringify(s.stories));render();},
  reset:()=>{s.single=null;s.lastStudies={};s.backStudies=[];s.tab="Overview";s.axis="x";
   return run({plan:{x:'NY.GDP.PCAP.KD',y:'SI.POV.GINI',countries:['CAN','AUS','USA'],start:s.catalog.start,end:s.catalog.end,lag:0,strict:false},snapshot:'bundled',event:null,planner:'manual'},{trend:true});},
  download: () =>
    download("export", s.req, "civitas-" + s.response.id.slice(0, 10) + ".zip"),
  copilot,
  plan,
  example: () => {
    invalidateProposal();
    $("#question").value = "Education spending vs population, Canada 2005–2021";
  },
  applyplan: () =>
    proposed && change(proposed.plan, { trend: true }, proposed.planner),
  about: () =>
    modal(
      "Studio guide",
      `<p><b>1. Choose two measures.</b> Use the X and Y selectors or drag a field onto the other to swap. Choose a country group and a date window.</p>
    <p><b>2. Explore.</b> Switch the trend to Y, inspect the scatter or view the paired table. Click a legend label to hide a line. Apply a time zoom to recalculate.</p>
    <p><b>3. Check sources.</b> Open Evidence for units and hashes. Compare all pairs with common years. Pin a legal record to add historical context.</p>
    <p><b>4. Save or export.</b> Use Ctrl/⌘ K for search. Everything works offline except live requests and external links. No data is sent for inference by default.</p>
    <small>Pinned release · ${s.catalog.start}–${s.catalog.end} · ${num(s.catalog.count)} rows including ${s.catalog.missing} gaps. Made with Natural Earth. Maps are illustrative and do not imply recognition of disputed borders.</small>`,
    ),
};
Object.assign(actions,mountWorkbench(s,{render,modal,close,toast,change,busy,cancelBase,study:plan=>fetchAPI("study",plan)}));
function filter(q) {
  const cards = [...document.querySelectorAll(".cards article")];
  for (const el of cards)
    el.hidden = !el.textContent.toLowerCase().includes(q.toLowerCase());
  $("#nomatch").hidden = cards.some((el) => !el.hidden);
}
document.addEventListener("click", async (e) => {
  if (
    $("#rail").classList.contains("open") &&
    !e.target.closest(".rail,.mobilemenu")
  ) {
    $("#rail").classList.remove("open");
    return;
  }
  const button = e.target.closest("[data-action]");
  if (!button || (!s.response && button.dataset.action !== "retry")) return;
  try {
    await actions[button.dataset.action]?.(button.dataset.value || "");
  } catch (err) {
    toast(err.message);
  }
});
let lawSeq = 0;
document.addEventListener("input", async (e) => {
  const { id, value } = e.target;
  if (id === "globalq") search(value);
  if (id === "filter") filter(value);
  if (id === "mapyear") {
    s.year = +value;
    render();
  }
  if (["lawq","law-scope","law-record"].includes(id)) {
    const ticket=++lawSeq, list=$("#lawlist"),scope=$("#law-scope").value;
    if(id==="law-scope") $("#law-record").value="";
    const record=$("#law-record").value,q=$("#lawq").value;
    list.textContent="Searching pinned evidence…";
    $("#reader").textContent="";
    try{
      const [rows,opts]=await Promise.all([fetchAPI("law?"+new URLSearchParams({q,jurisdiction:scope,record})),scope!==(s.lawScope||"USA")?fetchAPI("law?jurisdiction="+scope):s.lawOptions]);
      if(ticket!==lawSeq||!list.isConnected)return;
      Object.assign(s,{lawScope:scope,lawRecord:record,lawOptions:opts,lawq:q,matches:rows,law:rows[0]?.id||""});
      $("#law-record").innerHTML=recordOptions(s);
      list.innerHTML=lawList(rows);
      $("#reader").innerHTML=reader(rows,s.law);
      icons();
    }catch(e){if(ticket===lawSeq&&list.isConnected)list.textContent=e.message||"Search unavailable. Check pinned evidence integrity.";}
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") $("#rail").classList.remove("open");
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && s.response) {
    e.preventDefault();
    actions.search();
  }
  if (
    e.key === "Enter" &&
    e.target.tagName === "INPUT" &&
    e.target.type !== "checkbox"
  ) {
    const go = {
      globalq: "#hits button",
      remoteq: '[data-action="remotego"]',
      viewname: '[data-action="savego"]',
      question: '[data-action="plan"]',
    }[e.target.id];
    if (go) {
      e.preventDefault();
      $(go)?.click();
    }
  }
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
  if (drag && axis && drag !== axis) {
    e.preventDefault();
    actions.swap();
  }
  drag = null;
});
document.addEventListener("dragend", () => (drag = null));
async function init() {
  initHelp();
  s.stories=[];
  try{s.stories=JSON.parse(localStorage.getItem(STORY_KEY)||'[]').filter(r=>r.id&&r.name&&r.plan);}catch{}
  icons();
  if (window.Shiny) Shiny.addCustomMessageHandler("atlas_result", deliver);
  try {
    s.saved = JSON.parse(localStorage.getItem(KEY) || "[]").filter(
      (v) => v.format === 1,
    );
  } catch {
    s.saved = [];
  }
  s.catalog = await fetchAPI("catalog");
  s.byId = Object.fromEntries(s.catalog.series.map((v) => [v.id, v]));
  $("#node").textContent = num(s.catalog.count) + " source rows";
  const plan = {
    x: "NY.GDP.PCAP.KD",
    y: "SI.POV.GINI",
    countries: ["CAN", "AUS", "USA"],
    start: s.catalog.start,
    end: s.catalog.end,
    lag: 0,
    strict: false,
  };
  s.group = structuredClone(plan);
  await run({ plan, snapshot: "bundled", event: null, planner: "manual" });
}
init().catch((e) => {
  $("#main").innerHTML =
    `<section class="boot">${esc(e.message)} ${btn("retry", "Retry", "refresh-cw")}</section>`;
  console.error(e);
});
