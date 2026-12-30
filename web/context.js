
import { $,esc,btn,ib,icon,link,table } from './common.js';
import { helpButton as tip } from './help.js';
import { num, fixed } from './charts.js';

export const recipes=[
  ["Ageing & care",["SP.POP.65UP.TO.ZS","SH.XPD.CHEX.GD.ZS","SP.DYN.LE00.IN"],"Could ageing shift demand for health services?","A spending share can rise when GDP falls. Compare service use by age and real spending per resident."],
  ["School to work",["SL.UEM.NEET.ZS","SL.UEM.1524.ZS","SE.TER.ENRR"],"Do gaps in school-to-work pathways coincide with youth joblessness?","Employment participation can change denominators. Compare age-specific survey coverage and training attendance."],
  ["Energy & air",["EG.FEC.RNEW.ZS","EN.ATM.PM25.MC.M3","NY.GDP.PCAP.KD"],"Might changes in energy supply coincide with changes in particulate exposure?","Wildfires, weather and imported pollution also affect exposure. Check sector emissions and measured concentrations."],
  ["Digital divide",["IT.NET.USER.ZS","SI.POV.GINI","NY.GDP.PCAP.KD"],"Could wider access to online services coincide with changes in inequality?","A time trend, adoption saturation or a survey break can drive the pattern. Check household adoption by income."],
  ["Innovation",["GB.XPD.RSDV.GD.ZS","NY.GDP.PCAP.KD","NV.IND.MANF.ZS"],"Could changes in research intensity precede changes in output per person?","Innovation may respond to growth. Compare research budgets and productivity trends in fresh years."],
  ["Distribution",["NY.GDP.PCAP.KD","SI.POV.GINI","SE.XPD.TOTL.GD.ZS"],"Does the distribution of income change alongside average output?","Survey timing and tax changes can shift inequality. Check comparable post-tax survey definitions."],
];
export const knownRecipes=s=>recipes.filter(r=>r[1].every(k=>s.byId[k]));
export const appliedPlan = s => ['patterns','mix'].includes(s.page) ? s.study.manifest.plan : s.req.plan;
export function context(s){
 const p=appliedPlan(s),c=s.catalog.countries, isStory=['patterns','mix'].includes(s.page);
 const active=isStory?s.page:p.countries.length===1?'focus':'compare';
 const pill=(id,text)=>`<button data-action="${id}" class="${active===id?'active':''}" aria-pressed="${active===id}">${text}</button>`;
 const picks=p.countries.map(k=>`<span class="countrytag">${esc(c[k])}${(p.countries.length>2 || (active==='patterns'&&p.countries.length>1))?ib('remove-country','Remove '+c[k],'x',k):''}</span>`).join('');
 const plan=isStory?s.study?.manifest.plan:null;
 const dates=plan||p;
 return `<section class="panel studybar" aria-label="Study context"><div class="spread wrap"><div class="flex"><span class="eyebrow">Study context</span>${tip('coverage','Source coverage')}</div>
 <div class="modebar" role="group" aria-label="Study mode">${pill('focus','One country')}${pill('compare','Compare countries')}${pill('mix','Mix & match')}${pill('patterns','Find patterns')}</div>
 ${btn('reset','Reset demo','rotate-ccw','plain')}</div>
 <div class="wrap selection">${isStory?'<span class="eyebrow">Applied</span>':''}${active==='mix'&&plan?`<span class="countrytag">A · ${esc(c[plan.a])}</span><span class="countrytag">B · ${esc(c[plan.b])}</span>`:active==='focus'?btn('pickfocus',c[p.countries[0]],'chevron-down'):picks+btn('countries',p.countries.length===1?'Add country':'Edit countries','plus','btnx')}
 ${isStory?`<span class="tag">${dates.start}–${dates.end}</span>`:btn('dates',dates.start+' – '+dates.end,'calendar-range')}
 <div class="grow"></div><span class="muted small">${s.public?'Web · ':''}${!isStory&&s.response.manifest.origin==='live'?'Live snapshot':'Pinned release'} · ${s.catalog.start}–${s.catalog.end}</span>
 </div></section>`;
}
export function countryPicker(s,multi){
 const p=appliedPlan(s);
 const rows=Object.entries(s.catalog.countries).map(([id,label])=>multi?
 `<label class="check"><input type="checkbox" name="country" value="${id}" ${p.countries.includes(id)?'checked':''}>${esc(label)} <small>${id}</small></label>`:
 btn('single',label+' · '+id,'','rowlink'+(p.countries.length===1&&p.countries[0]===id?' active':''),id)).join('');
 return `<p class="note">${multi?(s.page==='patterns'?'Choose one or more countries for this scan. Changes apply together.':'Choose at least two countries. Changes apply together.'):'Choose one country. Your comparison group stays available.'} Availability varies by indicator.</p>
 <input id="countryq" type="search" aria-label="Search countries by name or ISO code" placeholder="Type a country or code">
 ${multi?`<div class="wrap">${btn('group','Original three','','btnx','CAN,AUS,USA')}${btn('group','All countries','','btnx',Object.keys(s.catalog.countries).join(','))}${btn('group','Clear','','plain')}</div>`:''}
 <div id="countryrows" class="${multi?'dialogrow':'countrylist'}">${rows}</div><small id="nonefound" hidden>No matching country.</small>
 ${multi?btn('applycountries','Apply countries','check','btnx primary'):''}`;
}
export function filterCountries(v){
 const options=[...document.querySelectorAll('#countryrows > *')];
 options.forEach(el=>el.hidden=!el.textContent.toLowerCase().includes(v.trim().toLowerCase()));
 $('#nonefound').hidden=options.some(el=>!el.hidden);
}
export function split(s){
 const r=s.response.result;
 const rows=r.by_country.map(b=>[s.catalog.countries[b.country],b.n+' / '+b.total,fixed(b.pearson,3),fixed(b.spearman,3)]);
 return `<p>Across all selected country-years, Pearson r = ${fixed(r.summary.pearson,3)}. Each row below uses only observations from one country.</p>
 ${table(['Country','Pairs','Pearson','Spearman'],rows)}
 <p class="note">Pooling combines between-country differences and changes over time. Unequal coverage gives some countries more weight. Compare common years before drawing conclusions.</p>
 ${btn('patterns','Investigate by country','scan-search','btnx primary')}`;
}
export function defaultStudy(s,mode){
 const p=appliedPlan(s);
 const last=s.lastStudies?.[mode];
 const a=p.countries.find(k=>[p.x,p.y].every(f=>s.byId[f].countries.includes(k)))||p.countries[0],b=mode==='mix'?(p.countries.find(k=>k!==a)||Object.keys(s.catalog.countries).find(c=>c!==a)):a;
 const x=mode==='mix'&&!s.byId[p.x].countries.includes(b)?p.y:p.x,y=mode==='mix'?x:p.x===p.y?s.catalog.series.find(f=>f.id!==x).id:p.y;
 let spec={mode,a,b,x,y,countries:mode==='mix'?[a,b]:p.countries,fields:[...new Set([x,y])],start:p.start,end:p.end,lag:Math.abs(p.lag)<=3?p.lag:0,strict:mode==='patterns'&&p.strict};
 if(last&&s.lastStudies[mode+'From']===JSON.stringify(p))spec=structuredClone(last);
 return spec;
}
const options=(entries,value)=>entries.map(([v,label])=>`<option value="${esc(v)}" ${String(v)===String(value)?'selected':''}>${esc(label)}</option>`).join('');
function controls(s,p){
 const mix=p.mode==='mix', C=s.catalog.countries;
 const list=s.catalog.series.map(m=>[m.id,m.label+' · '+m.unit]);
 const years=Array.from({length:s.catalog.end-s.catalog.start+1},(_,i)=>[i+s.catalog.start,i+s.catalog.start]);
 const select=(key,label,entries)=>`<label>${label}<select id="study-${key}" data-help="${key==='lag'?'lag':key==='start'||key==='end'?'dates':key==='a'||key==='b'?'focus':'measure'}">${options(entries,p[key])}</select></label>`;
 const slots=['a','b'].map((k,i)=>`<div class="slot"><b>${i?'B':'A'}</b>${select(k,'Country '+k.toUpperCase(),Object.entries(C))}${select(i?'y':'x','Measure '+k.toUpperCase(),list)}</div>`).join('');
 const builtins=knownRecipes(s);
 const recipe=builtins.findIndex(a=>a[1].join()===p.fields.join());
 const presets=builtins.map((a,i)=>btn('recipe',a[0],'',recipe===i?'choice active':'choice',i)).join('');
 const picker=mix?`<div class="pairslots">${slots}</div>`:`<div class="wrap recipebar">${presets}</div>
 <div class="wrap"><b>${p.fields.map(k=>esc(s.byId[k].label)).join(' × ')}</b>${btn('custom-fields','Choose 2–6 indicators','list-filter','plain blue')}</div>`;
 return `<section class="panel stack inset draft">${picker}
 <div class="window">${select('start','From',years)}${select('end','Through',years)}${select('lag','B lag · years',[-3,-2,-1,0,1,2,3].map(l=>[l,l>0?'+'+l:l]))}
 ${mix?'':`<label class="pairmode">Coverage<select id="study-strict" data-help="coverage">${options([['false','Available pairs'],['true','All fields & countries']],p.strict)}</select></label>`}
 ${btn('scan',mix?'Align series':'Run scan','play','btnx primary')}</div>
 <p class="note" id="draft-status" role="status">Applied · ${mix?'A and B share a calendar. Values stay in their original units.':'Each country is analysed separately. Select a recipe to run it.'} Positive lag pairs A now with B later.</p></section>`;
}
export function readStudy(s){
 const p=structuredClone(s.study.manifest.plan);
 for(const k of ['start','end','lag'])p[k]=+$('#study-'+k).value;
 if(p.mode==='mix'){
  for(const k of ['a','b','x','y'])p[k]=$('#study-'+k).value;
  p.countries=[...new Set([p.a,p.b])];p.fields=[...new Set([p.x,p.y])];
 }else p.strict=$('#study-strict').value==='true';
 return p;
}
export function fieldPicker(s){
 const f=s.study.manifest.plan.fields;
 return `<p class="note">Choose 2–6 fields. The first two selected in catalogue order start the story. Each pair remains available for inspection.</p>
 <div class="fieldlist">${s.catalog.series.map(m=>`<label class="check"><input type="checkbox" value="${esc(m.id)}" name="pattern-field" ${f.includes(m.id)?'checked':''}>${esc(m.label)} · ${esc(m.domain||m.unit)}</label>`).join('')}</div>${btn('apply-fields','Scan these indicators','check','btnx primary')}`;
}
export function fieldPlan(s,fields){
 if(fields.length<2||fields.length>6)throw Error('Choose between two and six distinct indicators.');
 const p=readStudy(s);return {...p,x:fields[0],y:fields[1],fields,lag:0};
}
export function drill(s,row){
 const p=s.study.manifest.plan;
 return {...p,a:row.a,b:row.b,x:row.x,y:row.y,lag:row.lag};
}
function seriesFigure(s,axis){
 const {result:r}=s.study,c=r.chosen;
 const included=r.pairs.filter(b=>b.included);
 const group=axis==='x'?'a':'b',year=axis==='x'?'year':'y_year';
 const pts=r.pairs.map(b=>[b[year],b.included?b[axis]:null]);
 const values=included.map(b=>b[axis]), low=Math.min(...values),high=Math.max(...values);
 const meta=s.byId[c[axis]],label=s.catalog.countries[c[group]]+' · '+meta.label;
 const last=included.at(-1);
 if(!included.length)return `<div class="slotfigure"><h3>${esc(label)}</h3><small>${esc(meta.unit)} · No aligned values</small></div>`;
 const color=axis==='x'?'#a3b0fb':'#efb461';
 const x=i=>12+316*i/Math.max(1,pts.length-1),y=v=>high===low?53:94-83*(v-low)/(high-low);
 const line=pts.map((a,i)=>a[1]==null?'':(i&&pts[i-1][1]!=null?'L':'M')+x(i)+','+y(a[1])).join(' ');
 return `<article class="slotfigure"><h3>${group.toUpperCase()} · ${esc(label)}</h3>
 <div class="spread wrap"><span class="latest">${num(last[axis],3)} <small>${esc(meta.unit)}</small></span><span class="chip">${last[year]}</span></div>
 <svg viewBox="0 0 340 110" role="img" aria-label="${esc(label)} in shared years, range ${num(low)} to ${num(high)}"><path d="M12 11H328 M12 53H328 M12 94H328" stroke="#33405a" stroke-dasharray="3 4"/><path d="${line}" fill="none" stroke="${color}" stroke-width="2.5"/>
 ${pts.map(([yr,v],i)=>v==null?'':`<circle cx="${x(i)}" cy="${y(v)}" r="3" fill="${color}"><title>${yr} · ${num(v,4)}</title></circle>`).join('')}</svg>
 <div class="spread small muted"><span>${pts[0][0]}</span><span>Range ${num(low)} – ${num(high)}</span><span>${pts.at(-1)[0]}</span></div></article>`;
}
function inspectMatrix(s){
 const r=s.study.result,p=s.study.manifest.plan;
 const label=f=>esc(s.byId[f].label), country=c=>esc(s.catalog.countries[c]);
 const button=(row,i)=>btn('candidate','Inspect '+(i+1),'','plain blue',i);
 const rows=r.matrix.map((d,i)=>[button(d,i),country(d.a),label(d.x),label(d.y),fixed(d.pearson,3),fixed(d.spearman,3),d.n+'/'+d.total,d.missing,fixed(d.diff_pearson,3),fixed(d.score,3),d.reversal?'Reversal':esc(d.support)]);
 const lagrows=r.lags.map((d,i)=>[btn('lead',d.lag===0?'Same year':(d.lag>0?'+':'')+d.lag,'','plain blue',i),d.n+'/'+d.total,d.missing,fixed(d.pearson,3),fixed(d.spearman,3),d.years.length?d.years[0]+'–'+d.years.at(-1):'—']);
 const peers=r.peers.filter(d=>d.field===p.x||d.field===p.y).map(d=>[country(d.country),label(d.field),d.start?d.start+'–'+d.end:'—',num(d.change_pct),d.peer_n,num(d.peer_pct),num(d.divergence_pp),num(d.peer_min)+' … '+num(d.peer_max)]);
 const top=r.matrix[0];
 return `<section class="panel"><div class="barhead"><h2>Pattern candidates ${tip('rank','Ranking method')}</h2><span class="tag">${rows.length} pairs · ${p.countries.length} countries</span></div>
 <div class="inset note">Explore strong, weak and negative relationships. Score = |r| × coverage × split-period stability. A minimum of 8 pairs and 4 per half is required. Missing scores stay blank. These are leads for investigation, never significance tests.</div>
 ${top&&top.score!=null?`<div class="shortlist spread wrap"><div><b>${country(top.a)} · ${label(top.x)} × ${label(top.y)}</b><p class="note">r = ${fixed(top.pearson,3)} with ${top.n} pairs. ${top.reversal?'Direction changes under sensitivity checks.':''}</p></div>${btn('candidate','Inspect first lead','arrow-down','btnx',0)}</div>`:''}
 ${table(['Open','Country','A','B','Pearson r','Spearman ρ','n / years','Omitted','Δ r¹','Score','Support'],rows)}
 <div class="foot">¹ Pearson correlation of consecutive annual changes. A dash means unavailable.</div>
 <details class="inset"><summary data-help="matrix">Correlation matrix by country</summary>${tip("matrix","About the matrix")}
 ${p.countries.map(c=>`<h3>${country(c)}</h3>${table(['Pearson / Spearman',...p.fields.map(f=>s.byId[f].label)],p.fields.map(f=>[label(f),...p.fields.map(g=>{
 if(f===g)return '—';
 const i=r.matrix.findIndex(d=>d.a===c&&[d.x,d.y].includes(f)&&[d.x,d.y].includes(g));const d=r.matrix[i];
 return d?btn('candidate',fixed(d.pearson)+' / '+fixed(d.spearman)+' · n '+d.n+' · '+d.missing+' omitted','','choice '+(d.pearson<0?'gold':'blue'),i):'—';
 })]))}`).join('')}</details></section>
 <div class="storygrid"><section class="panel"><div class="barhead"><h2>Lag explorer ${tip('lag','Lag direction')}</h2></div><p class="note inset">${country(p.a)} · ${label(p.x)} (A) leads ${label(p.y)} (B) at positive lags. Inspect any lag. Samples can change.</p>${table(['Lag','n / years','Omitted','r','ρ','A dates'],lagrows)}</section>
 <section class="panel"><div class="barhead"><h2>Peer trajectories ${tip('peer','Peer baseline')}</h2></div><p class="note inset">Change as a percentage of each country’s positive shared-year baseline. Gap in percentage points versus the median of at least two other countries. Range shows peer changes. ${p.countries.length<3?'Add at least one more peer to see the median and gap.':''}</p>${table(['Country','Field','Dates','Change %','Peers','Median %','Gap pp','Range %'],peers)}</section></div>`;
}
function evidence(s){
 const {manifest:m,result:r}=s.study,c=r.chosen;
 const rows=r.pairs.map(q=>[q.year,num(q.x,5),q.x_status,q.y_year,num(q.y,5),q.y_status,q.included?'Yes':'No',num(q.difference,5),num(q.pct_difference)]);
 return `<details class="panel inset" id="study-evidence"><summary>Aligned data, exclusions & evidence · ${c.n} of ${c.total} years included</summary>
 <p class="note">Difference is B − A for the same indicator only. Relative difference uses a positive A denominator. Unknown and suppressed values stay blank.</p>
 ${table(['A year','A','State','B year','B','State','Included','B − A','Relative %'],rows)}
 <div class="stack inset">${m.sources.map(d=>`<article class="rule note"><h3>${esc(s.byId[d.series].label)} · ${esc(d.unit)}</h3>
 <p>${esc(s.byId[d.series].note)}</p><p>${link(d.url,'Official observations')} · ${link(d.metadata_url,'Definition')} · ${link(d.license,'Reuse terms')}</p><p>${esc(d.attribution)}</p>
 <small>Retrieved ${esc(d.retrieved?.slice(0,10))} · SHA-256</small><code>${esc(d.sha256)}</code></article>`).join('')}
 <h3>Calculation</h3>${r.methods.map(v=>`<p class="note">${esc(v)}</p>`).join('')}<pre>${esc(JSON.stringify(m.plan,null,2))}</pre><code>Release · ${esc(m.snapshot)}</code></div></details>`;
}
export function storyView(s){
 const r=s.study.result,p=s.study.manifest.plan,c=r.chosen;
 const mix=p.mode==='mix';
 const recipe=knownRecipes(s).find(row=>row[1].includes(c.x)&&row[1].includes(c.y)&&c.x!==c.y);
 const last=r.pairs.filter(q=>q.included).at(-1);
 const summary=!last?'No shared observations. Change the period, field or country.':p.x===p.y?
 `At the last shared pair (${last.year} / ${last.y_year}), B − A = ${num(last.difference,4)} ${esc(s.byId[p.x].unit)}. Relative difference = ${num(last.pct_difference)}${last.pct_difference==null?'':'%'}.`:
 'Separate scales. No difference is calculated between distinct indicators.';
 const human=text=>esc(text.replaceAll(c.a+' '+c.x,s.catalog.countries[c.a]+' · '+s.byId[c.x].label).replaceAll(c.b+' '+c.y,s.catalog.countries[c.b]+' · '+s.byId[c.y].label).replace('year(s)',Math.abs(c.lag)===1?'year':'years').replace('X leads','A leads').replace('Y leads','B leads'));
 const save=s.public?'':btn('add-story','Add to story','bookmark')+btn('story-export','Export study','download','btnx primary');
 return `<div class="stack">${controls(s,p)}<section class="panel inset stack" id="observation" tabindex="-1">
 <div class="spread wrap"><div><span class="eyebrow">${mix?'Matched annual comparison':'Data story'} · ${p.start}–${p.end} · lag ${p.lag}</span><h2>${esc(s.catalog.countries[c.a])} · ${esc(s.byId[c.x].label)} × ${esc(s.catalog.countries[c.b])} · ${esc(s.byId[c.y].label)}</h2></div><div class="wrap">${save}</div></div>
 <div class="storygrid">${seriesFigure(s,'x')}${seriesFigure(s,'y')}</div>
 <div class="wrap storymetrics"><span>Pairs <b>${c.n} / ${c.total}</b> ${tip('coverage','Coverage')}</span><span>Pearson r <b>${fixed(c.pearson,3)}</b> ${tip('pearson','Pearson')}</span><span>Spearman ρ <b>${fixed(c.spearman,3)}</b> ${tip('spearman','Spearman')}</span><span>Changes r <b>${fixed(c.diff_pearson,3)}</b> · n ${c.diff_n}</span></div>
 <p>${summary} ${c.n?'Each chart uses its own vertical range.':''}</p>
 <div class="notice">${r.warnings.map(esc).join(' ')}</div>
 <details><summary>Stability and sample checks</summary><p class="note">Early half · r ${fixed(c.split.early_r,3)} with ${c.split.early_n} pairs. Later half · r ${fixed(c.split.late_r,3)} with ${c.split.late_n} pairs. Stability ${fixed(c.stability,3)}. ${esc(c.support)}</p><p class="note">Included A years · ${c.years.join(', ')||'none'}. Excluded ${c.excluded} otherwise complete pairs under the common-year rule.</p></details>
 <div class="ribbon"><article><h3>Observation</h3><p>${human(c.observation)}</p></article><article><h3>Hypothesis to test</h3><p>${human(recipe?.[2]||c.hypothesis)}</p></article>
 <article><h3>Alternative & next check</h3><p>${esc(recipe?.[3]||c.alternatives[0]+' '+c.needed[0])}</p></article><article><h3>Evidence</h3><p>${c.missing} omitted · ${p.strict?'common coverage':'available pairs'}</p>${btn('evidence','Inspect annual rows','arrow-down','plain blue')}</article></div>
 </section>${evidence(s)}${mix?'':inspectMatrix(s)}</div>`;
}

