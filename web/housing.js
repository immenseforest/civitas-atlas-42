import {$,esc,btn,link,table} from "./common.js";
export function housingActions({modal,fetchAPI,toast}){
 let active;
 const title="Housing cost overburden";
 async function open(live=false){
  if(!live)modal(title,'<p id="house-status" role="status">Reading the Eurostat release…</p>');
  const region=$("#house-status");
  if(!region) return;
  if(live)region.textContent="Checking the official API. The table below still uses the previous release.";
  const origin=live?"Live check":"Pinned release";
  try{
   const next=await fetchAPI("eurostat",live?{}:undefined);
   if(!region.isConnected||!$("#modal").open)return;
   active=next;
   const {metadata:m,rows}=active, years=[...new Set(rows.map(r=>r.year))].sort((a,b)=>b-a);
   const records=years.map(y=>[y,...Object.keys(m.countries).map(c=>{
    const r=rows.find(i=>i.country===c&&i.year===y);
    return (r.value==null?esc(r.status):r.value.toFixed(1)+"%")+(r.flag?" · "+esc(r.flag):"");
   })]);
   modal(title,`<p id="house-status" role="status">${origin} · Eurostat EU-SILC · ${m.start}–${m.end}. Separate from the main study.</p>
   <p>${esc(m.definition)}</p><p class="note">${esc(m.note)}</p>
   <b>${m.count-m.missing} / ${m.count} reported · ${m.flagged} flagged · ${esc(m.unit)}</b>
   ${table(["Year",...Object.values(m.countries)],records)}
   <p class="note">${[...new Set(rows.filter(r=>r.flag).map(r=>esc(r.flag)+" · "+esc(r.flag_label)))].join(" / ")}. Missing values stay blank in calculations.</p>
   <div class="wrap">${btn("housing-live","Check Eurostat API","refresh-cw")}${btn("housing","Pinned table","archive")}${btn("house-json","Export JSON","download")}</div>
   <p>${link(m.table_url,"Official table")} · ${link(m.metadata_url,"Methods")} · ${link(m.glossary_url,"Definition")} · ${link(m.license,"Reuse rules")}</p>
   <details><summary>Source and evidence</summary><p>${esc(m.attribution)}</p><p>Published ${esc(m.release)} · Retrieved ${esc(m.retrieved)}</p><code>${esc(m.sha256)}</code>
   <p><a href="/api/v1/eurostat/evidence?sha256=${esc(m.sha256)}" download>Download verified JSON-stat</a></p>
   <small>Only the four most recent live checks stay in memory. Save the raw file before closing.</small></details>`);
   $("#modbody").parentElement.scrollTop=0;
  }catch(error){
   if(region.isConnected&&$("#modal").open){region.textContent=live?"No change to the displayed release.":"Housing data unavailable.";toast(error.message);}
  }
 }
 return {housing:()=>open(),"housing-live":()=>open(true),"house-json":()=>{
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([JSON.stringify(active)],{type:"application/json"}));
  a.download="housing-"+active.metadata.sha256.slice(0,12)+".json";a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
 }};
}
