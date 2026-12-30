import { $, esc, link, table, btn } from "./common.js";

export function qualityAction(s, modal, fetchAPI) {
  return async series => {
    const { countries, start, end, x, y, strict, lag } = s.req.plan;
    const query = new URLSearchParams({series, countries:countries.join(","), start, end});
    modal("Coverage & lineage", '<p id="coverage-check" role="status">Checking the pinned release…</p>');
    const panel = $("#coverage-check");
    let q;
    try {
      q = await fetchAPI("quality?" + query);
    } catch {
      if(panel.isConnected) panel.textContent="Coverage could not be verified. Check the selection and installed release before interpreting gaps.";
      return;
    }
    if(!panel.isConnected || !$("#modal").open) return;
    const {indicator:f,totals:t,source_entry:e}=q;
    const country=c=>esc(s.catalog.countries[c]);
    const flags=obj=>Object.entries(obj).map(([k,n])=>esc(k)+" × "+n).join(" · ");
    const rows=q.countries.map(r=>[country(r.country),r.expected,r.reported,r.missing,
      r.latest==null?"None":r.latest+" · "+esc(r.value)]);
    const current=s.response.manifest.snapshot===q.snapshot && [x,y].includes(series);
    const pairs=s.response.result.summary;
    const releases=q.releases.map(esc);
    modal("Coverage & lineage",`
      <div id="quality-summary" class="stack">
        <div><span class="tag gold">Curated · pinned</span> ${esc(f.source)} · ${start}–${end}</div>
        <h3>${esc(f.label)} · ${esc(f.unit)}</h3>
        <b>${t.reported} / ${t.expected} reported · ${t.missing} missing</b>
        ${q.excluded.length?`<p class="notice">Outside provider scope · ${q.excluded.map(country).join(", ")}. Excluded from expected counts.</p>`:""}
        ${rows.length?table(["Country","Expected","Reported","Missing","Latest · "+f.unit],rows):"No eligible countries in this selection."}
        <p class="note">Each eligible country contributes one slot per year. Zero counts as reported. A blank can reflect survey timing. The source may give no reason for a gap.</p>
        <details><summary>Missing years and provider flags</summary>
        ${q.countries.map(r=>`<p><b>${country(r.country)}</b> · ${flags(r.flags)}<br>Gaps · ${r.gaps.join(", ")||"None"}<br>Native codes · ${flags(r.native)||"None supplied"}</p>`).join("")}
        <p>Withheld or suppressed values count as missing. Scope, unit, duplicate, status and integrity checks must pass before this profile appears.</p></details>
        <h3>From source to chart</h3>
        <p>${esc(q.contract)} → checked annual records → pinned Parquet snapshot → DuckDB country and year filters.</p>
        <p>${current?`Current ${series===x?"X":"Y"} axis · ${pairs.n} paired rows · ${strict?"common years":"available pairs"} · lag ${lag}. ${btn("lineage","Open current run manifest","fingerprint","plain blue")}`:"This is a pinned preview. Select Use as X or Use as Y to run it. Canada CPI selects Canada alone."}</p>
        <p class="note">The profile counts one field before pairing. The studio aligns X in year t with Y in t + lag for each country. Common years require every country. Export the research bundle to check inclusion in pairs.csv and trace the plan, snapshot and source hashes in manifest.json.</p>
        <details><summary>Provider definition and attribution</summary>
        <p>${esc(q.definition)}</p><p>${esc(f.note)}</p><p>${esc(q.attribution)}</p>
        ${link(f.url,"Official indicator")} · ${link(f.license,"Reuse terms")}</details>
        <details><summary>Release and content hashes</summary>
        <p>${esc(series)} · ${esc(f.native_label)}</p>
        <p>Release dates · ${releases.join(", ")||"Unavailable for this scope"}</p>
        <p>Retrieved ${esc(e.data.retrieved)} · ${link(e.data.url,"Provider data")} · ${link(e.metadata.url,"Metadata")}</p>
        Data SHA-256<code>${esc(e.data.sha256)}</code>
        Definition SHA-256<code>${esc(e.metadata.sha256)}</code>
        Snapshot ID<code>${esc(q.snapshot)}</code>
        Manifest SHA-256<code>${esc(q.manifest_sha256)}</code></details>
        <div class="wrap"><a id="pinned-source" href="/api/v1/quality/manifest?sha256=${q.manifest_sha256}" download="manifest.json">Pinned source manifest</a>
        <a href="/api/v1/quality?${esc(query)}" download="coverage.json">Coverage JSON</a></div>
      </div>`);
  };
}
