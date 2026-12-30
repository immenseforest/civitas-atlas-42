import { $, btn, esc, link, table, title } from "./common.js";
import { num } from "./charts.js";

const show = (v) =>
  v == null
    ? "—"
    : v !== 0 && Math.abs(v) < 0.005
      ? v.toPrecision(3)
      : num(v, 2);
const signed = (v) => (v > 0 ? "+" + show(v) : show(v));
const options = (pairs, current) =>
  pairs
    .map(
      ([k, label]) =>
        `<option value="${esc(k)}" ${current === k ? "selected" : ""}>${esc(label)}</option>`,
    )
    .join("");
const lengths = Array.from({ length: 6 }, (_, i) => [
  i + 1,
  i + 1 + (i ? " years" : " year"),
]);
const conditions =
  "Every included year needs a value for the focal country and every selected peer. The marker year is excluded because annual values can mix months before and after the date.";

export function eventPage(s) {
  const catalog = s.catalog;
  const p = (s.eventDraft ??= {
    marker: s.req.event || "govinfo-117publ58",
    hypothetical: null,
    focal: "USA",
    peers: ["CAN", "AUS"],
    outcome: "NY.GDP.PCAP.KD",
    before: 5,
    after: 3,
  });
  const choices = catalog.laws.map((d) => [
    d.id,
    d.date + " · US " + d.date_kind + " · " + d.title,
  ]);
  choices.push(["", "Hypothetical date…"]);
  const indicators = catalog.series
    .filter((d) => d.source === "World Bank WDI")
    .map((d) => [d.id, d.label + " · " + d.unit]);
  const peers = Object.entries(catalog.countries)
    .map(
      ([c, name]) =>
        `<label class="check"><input name="event-peer" type="checkbox" value="${esc(c)}" ${p.peers.includes(c) ? "checked" : ""} ${c === p.focal ? "disabled" : ""}>${esc(name)}</label>`,
    )
    .join("");
  return (
    title(
      "Event time",
      "Compare one annual indicator around a dated marker. These settings are independent of Data Studio.",
    ) +
    `<div class="stack event-time">
 <section id="event-input" class="panel inset stack" aria-label="Event settings">
 <div class="spread wrap"><h2>Choose a window</h2><span class="tag gold">Pinned WDI · 2000–2024</span></div>
 <div class="event-controls">
 <label class="event-wide">Calendar marker<select id="event-marker">${options(choices, p.marker || "")}</select></label>
 <label id="scenario" ${p.marker ? "hidden" : ""}>Hypothetical date<input type="date" id="event-date" min="2000-01-01" max="2024-12-31" value="${esc(p.hypothetical)}"></label>
 <label class="event-wide">Outcome<select id="event-outcome">${options(indicators, p.outcome)}</select></label>
 <label>Focal country<select id="event-focal">${options(Object.entries(catalog.countries), p.focal)}</select></label>
 <label>Before<select id="event-before">${options(lengths, p.before)}</select></label>
 <label>After<select id="event-after">${options(lengths, p.after)}</select></label>
 </div>
 <small id="event-draft-label">${esc(choices.find(([k]) => k === (p.marker || ""))[1])} · ${esc(indicators.find(([k]) => k === p.outcome)[1])}</small>
 <fieldset><legend>Comparison countries · choose 1–4</legend><div class="event-peers">${peers}</div></fieldset>
 <p class="note">${conditions} A US enactment or decision supplies a calendar date only. Effective dates and exposure are unknown.</p>
 <div class="wrap">${btn("event-run", "Compare years", "play", "btnx primary")}<span role="status" class="note" id="event-state">${stateText(s)}</span></div>
 </section>
 <div id="event-result" class="stack">${s.eventResult ? results(s.eventResult) : ""}</div>
 </div>`
  );
}
function stateText(s) {
  if (!s.eventResult) return "Descriptive only · No causal effect inferred.";
  return JSON.stringify(s.eventDraft) === JSON.stringify(s.eventApplied)
    ? "Applied · Export uses this run."
    : "Unapplied changes · The results and export below still use the previous run.";
}

function resultPlot(bins) {
  const range = Math.max(...bins.map((b) => Math.abs(b.gap ?? 0))) || 1;
  return bins
    .map((b) => {
      const size = (Math.abs(b.gap ?? 0) * 50) / range;
      return `<div class="event-bar">
  <span>${b.year} <span class="muted">(${signed(b.bin)})</span></span>
  <div aria-hidden="true" class="event-track">${b.included ? `<i style="width:${size}%;left:${b.gap < 0 ? 50 - size : 50}%;background:${b.bin < 0 ? "#8799D6" : "#E4AF61"}"></i>` : ""}</div>
  <span class="${b.included ? "" : "muted"}">${b.included ? signed(b.gap) : esc(b.status)}</span></div>`;
    })
    .join("");
}

function results({ manifest: m, result: r }) {
  const { plan: p, indicator: f, source: d, marker: e, countries: c } = m;
  const y = Number(e.date.slice(0, 4)),
    unit = esc(f.unit);
  const name = (k) => esc(c[k]);
  const series = [p.focal, ...p.peers];
  const stats = [
    [name(p.focal), r.focal],
    ["Peer mean", r.peers],
    ["Gap", r.gap],
  ].map(([label, v]) => [
    label,
    show(v.before),
    show(v.after),
    signed(v.change),
  ]);
  const raw = r.bins.map((b) => [
    b.year,
    signed(b.bin),
    ...series.map((k) => show(b.values[k])),
    show(b.peer_mean),
    signed(b.gap),
    signed(b.relative_gap),
    esc(b.status),
  ]);
  const evidence = e.url
    ? `<p>US ${esc(e.date_kind)} · ${esc(e.date)} · ${esc(e.citation)} · ${link(e.url, "Official PDF · page " + e.page)}</p>
 <p>${esc(e.version)}. ${esc(e.note)}</p><code>Document SHA-256 · ${esc(e.sha256)}</code>`
    : "<p>Hypothetical date supplied for exploration. No official event is asserted.</p>";
  return `<section id="event-summary" tabindex="-1" class="panel inset stack">
 <div class="spread wrap"><span class="eyebrow">Applied · ${y - p.before}–${y + p.after} · ${e.url ? "US " : ""}${esc(e.date_kind)} · ${esc(e.date)}</span>${btn("event-export", "Export applied ZIP", "download", "btnx primary")}</div>
 <h2>${esc(e.title)}</h2>
 <p><b>${esc(f.label)} · ${unit}</b><br>${name(p.focal)} versus ${p.peers.length > 1 ? "the equal-weight mean of " : ""}${p.peers.map(name).join(", ")}</p>
 <div class="notice">Descriptive only · No causal effect inferred. ${e.url ? "This US date does not establish when or where exposure occurred." : "This is a hypothetical date."} The comparison countries are reference series. Prior trends, other shocks and missing years can shift the gap.</div>
 <p id="event-sample"><b>${r.before_years.length} / ${p.before} before · ${r.after_years.length} / ${p.after} after</b> · Excluded ${y}. ${r.gap.change == null ? "No common years on at least one side. Change is unavailable." : `The mean gap changed by <strong>${signed(r.gap.change)} ${unit}</strong>.`}</p>
 <small class="event-scroll">Swipe tables sideways or focus them and use the arrow keys to see all columns.</small>
 <div class="event-analysis">
 <div class="stack"><h3>Annual gap · ${unit}</h3><small>Focal minus peer mean. Left of zero means lower. Numbers in parentheses count years from the marker.</small>
 <div>${resultPlot(r.bins)}</div></div>
 <div class="stack"><h3>Period means · ${unit}</h3>${table(["Series", "Before", "After", "Change"], stats)}
 <small>Change = after mean − before mean. Each included year has equal weight. Dashes mean unavailable.</small>
 <p><b>Pretrend</b> · ${r.pre_slope == null ? "Need at least three complete pre-years." : `The gap slope was ${signed(r.pre_slope)} ${unit} per year over ${r.before_years.length} pre-years.`} A flat slope cannot establish parallel trends.</p>
 <p><b>Placebo check</b> · ${r.placebo ? `Using ${r.placebo.year} as a pretend marker, the gap changed by ${signed(r.placebo.gap_change)} ${unit} from ${r.placebo.before.join("–")} to ${r.placebo.after.join("–")}. This checks earlier movement only.` : "Requires complete years −5, −4, −2 and −1. Try a longer pre-period."}</p></div></div>
 </section>
 <section class="panel inset stack"><h2>Annual evidence · ${unit}</h2>
 <p class="note">Bin = year − ${y}. ${conditions} Raw values remain visible. A dash indicates missing or excluded data. Zero is observed.</p>
 <p id="event-baseline">${r.baseline_gap == null ? "No complete year −1. Rebased gaps are unavailable." : `Rebased gap = annual gap − the gap in ${y - 1} (${signed(r.baseline_gap)} ${unit}).`}</p>
 <small class="event-scroll">Scroll sideways for peer values, gaps and status.</small><div id="event-table">${table(["Year", "Bin", ...series.map(name), "Peer mean", "Gap", "Rebased gap", "Status"], raw)}</div>
 <details><summary>Sources, method and reproducibility</summary><div class="stack">
 ${evidence}
 <p>${link(f.url, "WDI · " + f.id)} · ${link(d.metadata_url, "Definition")} · ${link(d.license, "Reuse terms")}</p>
 <p>${esc(f.note)} ${esc(d.attribution)}</p><p>Release ${esc(d.release)} · Retrieved ${esc(d.retrieved)}</p>
 <code>Data SHA-256 · ${esc(d.sha256)}</code><code>Snapshot · ${esc(m.snapshot)}</code><code>Study · ${esc(m.id)}</code>
 ${m.methods.map((v) => `<p class="note">${esc(v)}</p>`).join("")}
 <p>Extract the ZIP and run <code>python replay.py</code> in its folder. annual.csv retains full precision. Review source terms before sharing.</p>
 </div></details></section>`;
}

export function eventActions(s, { fetchAPI, navTo, download, icons }) {
  let ticket = 0;
  function read() {
    const focal = $("#event-focal").value;
    for (const box of document.querySelectorAll("[name=event-peer]")) {
      box.disabled = box.value === focal;
      if (box.disabled) box.checked = false;
    }
    const marker = $("#event-marker").value || null;
    $("#scenario").hidden = !!marker;
    $("#event-draft-label").textContent = ["#event-marker", "#event-outcome"]
      .map((id) => $(id).selectedOptions[0].textContent)
      .join(" · ");
    return {
      marker,
      hypothetical: marker ? null : $("#event-date").value,
      focal,
      peers: [...document.querySelectorAll("[name=event-peer]:checked")].map(
        (b) => b.value,
      ),
      outcome: $("#event-outcome").value,
      before: +$("#event-before").value,
      after: +$("#event-after").value,
    };
  }
  document.addEventListener("input", (e) => {
    if (!e.target.closest("#event-input")) return;
    ++ticket;
    s.eventDraft = read();
    $("#event-state").textContent = stateText(s);
  });
  return {
    "event-use": (id) => {
      if (!s.eventDraft)
        s.eventDraft = {
          focal: "USA",
          peers: ["CAN", "AUS"],
          outcome: "NY.GDP.PCAP.KD",
          before: 5,
          after: 3,
        };
      s.eventDraft = { ...s.eventDraft, marker: id, hypothetical: null };
      navTo("event-time");
    },
    "event-run": async () => {
      const current = ++ticket,
        notice = $("#event-state");
      const plan = (s.eventDraft = read());
      const fail = (message) =>
        (notice.textContent =
          message +
          (s.eventResult ? " Previous results and export are unchanged." : ""));
      if (!plan.marker && !plan.hypothetical)
        return fail("Choose a valid hypothetical date.");
      if (!plan.marker && !$("#event-date").checkValidity())
        return fail("Choose a date in 2000–2024.");
      if (!plan.peers.length || plan.peers.length > 4)
        return fail("Choose one to four peers.");
      notice.textContent = "Checking annual coverage…";
      try {
        const data = await fetchAPI("event-time", plan);
        if (current !== ticket || !notice.isConnected) return;
        s.eventApplied = structuredClone(plan);
        s.eventResult = data;
        $("#event-result").innerHTML = results(data);
        icons();
        notice.textContent = stateText(s);
        $("#event-summary").focus();
        $("#event-summary").scrollIntoView({ block: "start" });
      } catch (e) {
        if (current === ticket && notice.isConnected) fail(e.message);
      }
    },
    "event-export": () => {
      const m = s.eventResult.manifest;
      return download(
        "event-time/export?study_id=" + m.id,
        m.plan,
        "civitas-event-" + m.id.slice(0, 12) + ".zip",
      );
    },
  };
}
