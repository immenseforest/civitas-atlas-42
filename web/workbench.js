
import {$,esc,btn} from './common.js';
import {appliedPlan,countryPicker,filterCountries,defaultStudy,readStudy,fieldPlan,fieldPicker,drill,knownRecipes,split} from './context.js';
export const studying = s=>['patterns','mix'].includes(s.page);
export function mountWorkbench(s,ui){
 const {render,modal,close,toast,change,study,busy}=ui;
 s.lastStudies={};
 let runNumber=0;
 s.cancelStudy = ()=>{ ++runNumber;busy(''); };
 // Only user dismissal invalidates a pending apply. Successful renders also call close().
 const cancelPending = () => { ui.cancelBase?.(); s.cancelStudy(); };
 const dismiss = () => { cancelPending(); close(); };
 const dialog = $('#modal');
 dialog.addEventListener('cancel', cancelPending);
 dialog.addEventListener('click', e => {
   if(e.target !== dialog) return;
   const r = dialog.getBoundingClientRect();
   if(e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dismiss();
 });
 const baseWithScope = countries=>({...s.req.plan,countries:[...countries]});
 const editScope = countries=>{
   if(s.page!=='patterns') return select(baseWithScope(countries));
   const plan = readStudy(s);
   const a=countries.includes(plan.a)?plan.a:countries[0];
   return apply({...plan,countries,a,b:a});
 };
 const pick=()=>modal('Explore one country',countryPicker(s,false));
 const multi=()=>modal(s.page==='patterns'?'Countries for this scan':'Compare countries',countryPicker(s,true));
 const select=plan=>{
  ++runNumber;busy('');
  change(plan,{toStudio:true});
 };
 async function apply(plan,inspect=false){
   if(plan.end-plan.start<Math.abs(plan.lag))return toast('Choose a date range that can contain this lag.');
   if(plan.mode==='mix'&&plan.a===plan.b&&plan.x===plan.y&&!plan.lag)return toast('Change one country, indicator or lag. The slots are identical.');
   for(const [country,field] of [[plan.a,plan.x],[plan.b,plan.y]])if(!s.byId[field].countries.includes(country))return toast('This field is unavailable for that country. Canada CPI is national only.');
   ui.cancelBase?.(); const ticket=++runNumber;
   busy('Aligning years and checking coverage…');
   try{
    const response=await study(plan);
    if(ticket!==runNumber)return;
    if(studying(s)&&s.study&&JSON.stringify(s.study.manifest.plan)!==JSON.stringify(plan)){
       (s.backStudies??=[]).push(s.study.manifest.plan);if(s.backStudies.length>20)s.backStudies.shift();
    }
    s.study=response;s.page=response.manifest.plan.mode;
    s.lastStudies[plan.mode]=structuredClone(response.manifest.plan);
    s.lastStudies[plan.mode+'From']=JSON.stringify(s.req.plan);
    $('#rail')?.classList.remove('open');
    close();render();
    if(inspect)$('#observation')?.focus();else window.scrollTo(0,0);
   }catch(e){if(ticket===runNumber)toast(e.message||'The scan failed. Previous results remain available.');}
   finally{if(ticket===runNumber)busy('');}
 }
 document.addEventListener('input',e=>{
    if(e.target.id==='countryq')filterCountries(e.target.value);
    if(e.target.matches('.draft select')){
      $('#draft-status').textContent='Unapplied changes · The results below still use the previous selection. Run again to update.';
      $('#draft-status').classList.add('gold');
    }
 });
 document.addEventListener('keydown',e=>{
    if(e.target.id==='countryq'&&['Enter','ArrowDown'].includes(e.key)){
      const first=$('#countryrows > :not([hidden])');
      if(first){e.preventDefault();if(e.key==='Enter')first.click();else (first.querySelector('input')||first).focus();}
    }
 });
 return {
   close:dismiss,
   focus:()=>s.single&&s.req.plan.countries.length>1?select(baseWithScope(s.single.countries)):pick(),
   pickfocus:pick,
   single:c=>select({...s.req.plan,countries:[c]}),
   compare:()=>s.req.plan.countries.length<2&&s.group?select(baseWithScope(s.group.countries)):studying(s)&&s.req.plan.countries.length>=2?select(s.req.plan):multi(),
   countries:multi,
   group:v=>document.querySelectorAll('input[name=country]').forEach(e=>e.checked=v.split(',').includes(e.value)),
   applycountries:()=>{
    const countries=[...document.querySelectorAll('input[name=country]:checked')].map(e=>e.value);
    if(!countries.length)return toast('Select at least one country.');
    if(s.page!=='patterns'&&countries.length<2)return toast('Choose at least two countries, or use One country.');
    return editScope(countries);
   },
   'remove-country':c=>{const countries=appliedPlan(s).countries.filter(v=>v!==c);if(countries.length>=(s.page==='patterns'?1:2))return editScope(countries);multi();},
   'use-split':()=>modal('Within each country',split(s)),
   mix:()=>apply(defaultStudy(s,'mix')),
   patterns:()=>apply(defaultStudy(s,'patterns')),
   scan:()=>apply(readStudy(s)),
   recipe:id=>apply(fieldPlan(s,knownRecipes(s)[id][1])),
   'custom-fields':()=>modal('Choose indicators',fieldPicker(s)),
   'apply-fields':()=>apply(fieldPlan(s,[...document.querySelectorAll('input[name=pattern-field]:checked')].map(e=>e.value))),
   candidate:i=>apply(drill(s,s.study.result.matrix[i]),true),
   lead:i=>apply(drill(s,s.study.result.lags[i]),true),
   evidence:()=>{const d=$('#study-evidence');d.open=true;d.querySelector('summary').focus();d.scrollIntoView({block:'start'});},
   'study-undo':()=>{const prev=s.backStudies?.pop();if(prev)return apply(prev);},
   'restore-study':i=>apply(s.stories[i].plan),
   'close-study':()=>select(s.req.plan)
 };
}

