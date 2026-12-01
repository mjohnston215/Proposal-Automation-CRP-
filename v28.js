/* ============================ v28 (2026-12-01): INTERACTIVE TOOLS (CRP ORANGE) · PROPOSAL GENERATOR · BUDGETS · EDITABLE CRM · PARTNER TRACKING · MARKET BREAKDOWNS / MAJOR UTILITIES · ACOP (EIA-861) · STATE ICONS ============================ */
/* CRP brand palette (Miles 2026-12-01; docs/CRP_BRAND_AND_METHODS.md): blue #14649c · CRP orange #e3b47c (text shade #b07a3c) · navy #2d3449 · coral #f0544f · sage #c6d8d3 · cream #fdf0d5 */
const V28_ASOF="2026-12-01";
const ACOP_EIA=__EIA__;             /* comparison only: EIA-861 2025 avg revenue/kWh, commercial bundled (or all customers for 861S) — id -> [2025 $/kWh, 2024, short-form?, EIA utility #, EIA name] */
const EIA_URL="https://www.eia.gov/electricity/data/eia861/";
const ACOP_TARIFF=__TARIFF__;       /* major utilities: tariff-sheet ACOP for CRP's standard customer (2.5 GWh/yr, 45% LF, ~634 kW) — volumetric charges only, Playbook §3 */
const STATE_PATHS=__PATHS__;        /* 24×24 state silhouettes, us-atlas 3.0.1 (Census cartographic boundaries) */
const UTIL_PROFILES=__PROFILES__;
const LOAD_FACTORS=__LF__;          /* annual load factor by business type (DOE ITAC, NREL ComStock, DOE reference buildings, ORNL, E3) */   /* researched per-utility profiles (programs · IX · developer considerations), with sources */
const STATE_NAMES={PA:"Pennsylvania",NJ:"New Jersey",NY:"New York",IL:"Illinois",MD:"Maryland",MA:"Massachusetts",DE:"Delaware",VA:"Virginia",OH:"Ohio",CT:"Connecticut",RI:"Rhode Island",VT:"Vermont",NH:"New Hampshire",ME:"Maine",MI:"Michigan",NC:"North Carolina"};

/* ---------- 0. CSS ---------- */
(function(){const s=document.createElement("style");s.id="v28-css";s.textContent=`
:root{--crp-blue:#14649c;--crp-orange:#e3b47c;--crp-orange-text:#b07a3c;--crp-navy:#2d3449;--crp-coral:#f0544f;--crp-sage:#c6d8d3;--crp-cream:#fdf0d5;--crp-orange-soft:rgba(227,180,124,.18);--crp-orange-line:rgba(227,180,124,.7);--primary:#14649c;--coral:#e3b47c}
html[data-theme="light"]{--text:#2d3449}
html[data-theme="light"] .nav-label{color:#2d3449}
html[data-theme="light"] .int-ribbon{background:var(--crp-cream)}
.nav-item.crp-int{color:var(--crp-orange-text)!important;font-weight:750;background:var(--crp-orange-soft);box-shadow:inset 3px 0 0 var(--crp-orange)}
.nav-item.crp-int .dot{background:var(--crp-orange)!important}
.nav-item.crp-int.active{background:var(--crp-orange);color:var(--crp-navy)!important}
.nav-item.crp-int.active .dot{background:var(--crp-navy)!important}
.nav-label.crp-int-lab{border-left-color:var(--crp-orange);color:var(--crp-orange-text)!important;background:var(--crp-orange-soft)}
main.crp-int-view{--primary:var(--crp-orange-text)}
main.crp-int-view .topbar h2{color:var(--crp-orange-text)}
.int-ribbon{display:flex;gap:10px;align-items:center;background:var(--crp-orange-soft);border:1px solid var(--crp-orange-line);border-left:4px solid var(--crp-orange);border-radius:10px;padding:10px 14px;margin-bottom:16px;font-size:12.5px}
.int-ribbon b{color:var(--crp-orange-text)}
.st-ico{display:inline-block;vertical-align:-2px;margin-right:6px;flex-shrink:0}
.st-ico path{fill:var(--primary)}
main.crp-int-view .st-ico path{fill:var(--crp-orange-text)}
.pg-card .sm,.mu-card .sm,.pt-panel .sm,.v28-bar .sm,.int-ribbon .sm{font-size:12px}
.mu-head .sm{font-size:12.5px;color:var(--muted)}
h2 .st-ico{vertical-align:-3px}
.nav-item .st .st-ico{margin-right:3px;vertical-align:-3px}
.nav-item .st{width:44px!important;white-space:nowrap}
.v28-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 14px}
.v28-bar .sm{color:var(--muted-2)}
.v28-modal .modal{width:640px;max-height:84vh;overflow:auto}
.v28-grid{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px}
.v28-grid .full{grid-column:1/-1}
.v28-modal input,.v28-modal select,.v28-modal textarea,.pg-form input,.pg-form select,.pg-form textarea,.pt-panel input,.pt-panel textarea,.pt-panel select{width:100%;background:var(--surface-2);border:1px solid var(--border);color:var(--text);border-radius:8px;padding:8px 10px;font-size:13px;font-family:inherit}
.v28-modal label,.pg-form label,.pt-panel label{display:block;font-size:11.5px;font-weight:800;margin:10px 0 4px;color:var(--muted)}
.pg-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-bottom:18px}
.pg-step{border:1px solid var(--border);border-radius:12px;padding:12px 14px;background:var(--surface)}
.pg-step .n{display:inline-flex;width:24px;height:24px;border-radius:50%;background:var(--crp-orange);color:var(--crp-navy);font-weight:800;font-size:12px;align-items:center;justify-content:center;margin-right:6px}
.pg-step.done{border-color:var(--crp-orange)}
.pg-card{border:1px solid var(--border);border-radius:14px;background:var(--surface);padding:16px 18px;margin-bottom:16px}
.pg-card h4{margin:0 0 4px;font-size:15px}
.pg-card h4 .n{display:inline-flex;width:22px;height:22px;border-radius:50%;background:var(--crp-orange);color:var(--crp-navy);font-size:12px;align-items:center;justify-content:center;margin-right:8px;vertical-align:1px}
.pg-form{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:2px 14px}
.pg-sec{grid-column:1/-1;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:var(--crp-orange-text);font-weight:800;margin-top:12px;border-bottom:1px solid var(--border);padding-bottom:3px}
.pg-kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin-top:8px}
.pg-kv div{background:var(--surface-2);border-radius:9px;padding:8px 10px}
.pg-kv span{display:block;font-size:10.5px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted-2);font-weight:700}
.pg-kv b{font-size:15px}
.pt-panel{border:1px solid var(--crp-orange-line);border-radius:14px;padding:14px 16px;margin-bottom:18px;background:var(--surface)}
.pt-chk{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.pt-item{background:var(--surface-2);border-radius:10px;padding:10px 12px}
.pt-item .h{font-weight:800;font-size:12.5px;display:flex;gap:6px;align-items:center}
.pt-ok{color:var(--good)}.pt-no{color:var(--bad)}
.pchip{display:inline-block;font-size:10px;font-weight:800;border-radius:10px;padding:1px 7px;margin-left:5px;vertical-align:1px}
.pchip.y{background:rgba(55,214,122,.15);color:var(--good)}.pchip.n{background:var(--surface-2);color:var(--muted-2)}
.mu-card{border:1px solid var(--border);border-radius:14px;background:var(--surface);padding:16px 18px;margin-bottom:16px}
.mu-head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;align-items:flex-start}
.mu-head .nm{font-size:16px;font-weight:800}
.mu-acop{text-align:right}
.mu-acop b{font-size:22px}
.mu-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-top:12px}
.mu-grid .blk{background:var(--surface-2);border-radius:10px;padding:10px 12px;font-size:12.5px;line-height:1.5}
.mu-grid .blk h5{margin:0 0 5px;font-size:11px;text-transform:uppercase;letter-spacing:.6px;color:var(--muted-2)}
.mu-src{font-size:11px;color:var(--muted-2);margin-top:10px;line-height:1.7}
.mu-src a{color:var(--primary)}
.ixbar{display:flex;height:8px;border-radius:5px;overflow:hidden;margin:6px 0 4px;background:var(--border)}
.ixbar i{display:block;height:100%}
`;document.head.appendChild(s);})();

/* ---------- small helpers ---------- */
const v28=(()=>{let db=null,assets=null,ready=false;const subs=[];
  const p=(async()=>{try{if(window.claude&&typeof window.claude.use==="function"){db=await window.claude.use("db");}}catch(e){db=null;}
    try{assets=(typeof _assets!=="undefined"&&_assets)||(window.claude&&await window.claude.use("assets"));}catch(e){assets=null;}ready=true;subs.forEach(f=>f());return db;})();
  return {get db(){return db;},get assets(){return assets;},get ready(){return ready;},when:p,onReady(f){ready?f():subs.push(f);}};})();
function v28Today(){return new Date().toISOString().slice(0,10);}
function v28Num(v){if(v===""||v==null)return null;const n=Number(String(v).replace(/[$,\s]/g,""));return isFinite(n)?n:null;}
function v28Uniq(arr){return [...new Set(arr.filter(x=>x!=null&&x!==""&&x!=="null"))].sort((a,b)=>String(a).localeCompare(String(b)));}
function v28Opts(list,cur,blank){return (blank!==false?`<option value="">${blank||"—"}</option>`:"")+list.map(o=>`<option ${String(o)===String(cur??"")?"selected":""}>${esc(o)}</option>`).join("");}
function v28Id(prefix){return prefix+"-"+Date.now().toString(36)+Math.random().toString(36).slice(2,6);}
function v28Clean(o){return JSON.parse(JSON.stringify(o));}
function v28Modal(html,onMount){let bg=document.getElementById("v28Modal");if(!bg){bg=document.createElement("div");bg.id="v28Modal";bg.className="modal-bg v28-modal";bg.onclick=e=>{if(e.target===bg)v28Close();};document.body.appendChild(bg);}
  bg.innerHTML=`<div class="modal">${html}</div>`;bg.classList.add("show");if(onMount)onMount(bg.querySelector(".modal"));}
function v28Close(){const bg=document.getElementById("v28Modal");if(bg)bg.classList.remove("show");}
function v28NoDb(){return `<div class="note-banner">▸ <div>Saving needs the hosted hub (shared database). Open the claude.ai link to add or edit records.</div></div>`;}
const V28_TEAM=["Miles Johnston","Eric Gilbert","Andrew Sullivan","Justin","Summer Internship","Corey Wolff"];

/* ---------- 1. ACOP from utility tariff sheets (major utilities) ---------- */
const ACOP_STD="standard customer 2.5 GWh/yr (1–5 GWh band), priced at ~634 kW peak · secondary · default supply";
(function(){Object.entries(ACOP_TARIFF).forEach(([id,t])=>{const r=UTILITY_RATES[id];if(!r||t.acop_c_kwh==null)return;
  Object.assign(r,{acop:t.acop_c_kwh/100,acopPrior:t.acop_prior_c_kwh!=null?t.acop_prior_c_kwh/100:null,asOf:t.effective_date||null,rateClass:t.rate_class||null,
    source:"Tariff sheets ("+ACOP_STD+")",acopBasis:"tariff",hourly:t.supply_type==="hourly",tariff:t});});})();
/* 1b. Eric: whatever the tariff research couldn't price */
(function(){if(typeof TEAM_MEMBERS==="undefined"||!TEAM_MEMBERS.eric)return;
  const maj=UTILITIES.filter(u=>u.tier==="Major"),miss=maj.filter(u=>UTILITY_RATES[u.id].acop==null),low=maj.filter(u=>ACOP_TARIFF[u.id]&&ACOP_TARIFF[u.id].confidence==="Low");
  if(!miss.length&&!low.length)return;
  TEAM_MEMBERS.eric.tasks.push(Object.assign(TK(`Utility Catalog ACOP: ${miss.length} major utilities still unpriced${low.length?`, ${low.length} low-confidence`:""}`,"Market Research","todo","2026-12-12","high","crm-utilities"),
    {aid:"acop-tariff-gaps",auto:true,hand:`Claude priced ${maj.length-miss.length} of ${maj.length} major utilities from their tariff sheets for CRP's standard customer (${ACOP_STD}). Still unpriced: ${miss.map(u=>u.st+" "+u.sh).join(", ")||"none"}. Low confidence: ${low.map(u=>u.st+" "+u.sh).join(", ")||"none"}. Fastest fix: upload one recent bill from a 1–5 GWh/yr customer in that territory on CRM › Utility Bill Breakdown (Claude extracts the ACOP), or send Claude the current tariff + default-service price sheet. Small munis/co-ops stay blank until a deal comes up there.`}));})();

/* ---------- 2. State icons ---------- */
function stIcon(st,px){const d=STATE_PATHS[st];if(!d)return "";px=px||14;return `<svg class="st-ico" width="${px}" height="${px}" viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;}
const V28_ST_RE=new RegExp("\\b("+Object.keys(STATE_NAMES).join("|")+")\\b|\\b("+Object.values(STATE_NAMES).join("|")+")\\b");
const V28_NAME2ST=Object.fromEntries(Object.entries(STATE_NAMES).map(([k,v])=>[v,k]));
function v28DecorateTitle(el,px){if(!el||el.dataset.sti===el.textContent)return;
  el.querySelectorAll(":scope > .st-ico").forEach(x=>x.remove());
  const m=el.textContent.match(V28_ST_RE);if(!m){el.dataset.sti=el.textContent;return;}
  const st=m[1]||V28_NAME2ST[m[2]];
  /* put the icon just before the first text node that contains the match */
  const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);let tn;
  while((tn=w.nextNode())){const i=tn.nodeValue.search(V28_ST_RE);if(i<0)continue;
    if(tn.parentElement&&tn.parentElement.closest("svg"))continue;
    const after=tn.splitText(i);const tmp=document.createElement("span");tmp.innerHTML=stIcon(st,px);after.parentNode.insertBefore(tmp.firstChild,after);break;}
  el.dataset.sti=el.textContent;}
function v28DecorateAll(){
  v28DecorateTitle(titleEl,20);v28DecorateTitle(crumbEl,12);
  document.querySelectorAll("#content h3,#content h4,#content .sub-head,#content .tab,#content .cw-goal,#content .kpi .lab,#content .mu-head .nm,#v28Modal h3").forEach(el=>v28DecorateTitle(el,14));
  document.querySelectorAll("#stateNav .nav-item").forEach(n=>{const s=n.querySelector(".st");if(s&&!s.querySelector(".st-ico")){const st=s.textContent.trim();s.innerHTML=stIcon(st,15)+st;}});}
(function(){let t=null;const mo=new MutationObserver(()=>{clearTimeout(t);t=setTimeout(v28DecorateAll,60);});
  mo.observe(document.getElementById("content"),{childList:true,subtree:true});mo.observe(titleEl,{childList:true,characterData:true,subtree:true});})();

/* ---------- 3. Navigation ---------- */
(function(){const nav=document.getElementById("nav");if(!nav)return;const g=v=>nav.querySelector(`.nav-item[data-view="${v}"]`);
  const lab=t=>{const d=document.createElement("div");d.className="nav-label";d.textContent=t;return d;};
  {const dv=g("dealvalues");if(dv){const dot=dv.querySelector(".dot");dv.innerHTML="";if(dot)dv.appendChild(dot);dv.appendChild(document.createTextNode("Edits"));}}
  const mk=(v,t)=>{const n=(g("overview")).cloneNode(true);n.dataset.view=v;n.classList.remove("active");n.innerHTML=`<span class="dot"></span>${t}`;n.onclick=()=>route(v);return n;};
  const pg=mk("proposalgen","Proposal Generator");pg.classList.add("crp-int");
  const bills=g("crm-bills");if(bills)bills.classList.add("crp-int");
  const pricing=g("pricing");if(pricing)pricing.classList.add("crp-int");
  const intLab=lab("Interactive Tools");intLab.classList.add("crp-int-lab");
  const port=g("portfolio");if(port)port.remove();   /* Recently Executed tab removed (Miles 2026-12-01) */
  const teamNav=document.getElementById("teamNav"),stateNav=document.getElementById("stateNav");
  const labs=[...nav.querySelectorAll(".nav-label")];const L=t=>labs.find(x=>x.textContent.trim()===t)||lab(t);
  const order=[intLab,pg,
    L("Command"),g("overview"),g("pipeline"),g("campaigns"),g("activity"),g("signals"),g("legislation"),g("incentives"),
    L("Management"),g("roi"),g("notes"),g("team"),
    L("CRM"),g("crm-deals"),g("dealvalues"),g("crm-utilities"),bills,g("crm-insights"),g("footprint"),g("crm-companies"),
    L("Proposals & Financials"),pricing,g("archive"),
    L("My Team"),teamNav];
  const mb=L("Target Markets");mb.textContent="Market Breakdowns";order.push(mb,stateNav);
  nav.innerHTML="";order.filter(Boolean).forEach(n=>nav.appendChild(n));
  nav.querySelectorAll(".nav-item[data-view]").forEach(n=>{if(!n.onclick)n.onclick=()=>route(n.dataset.view);});})();

/* ---------- 4. Hub-side CRM edits (new / edited deals, partners, companies) — HubSpot itself is unchanged ---------- */
const V28CRM={edits:{},meta:{},budgets:{},reqs:{},loaded:false,applied:{}};
function v28PartnerNew(rec){const key=rec.key||("p-"+String(rec.nm).toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,""));
  return Object.assign({nm:rec.nm,opt:rec.nm,cat:"Referral Partner",kind:"Firm",tier:"Listed — no deals",health:"No deals",deals:0,open:0,won:0,lost:0,inactive:0,openAmt:0,openKw:0,wonAmt:0,wonKw:0,wr:null,states:"",verts:"",prods:"",first:null,last:null,days:null,cid:null,key,hubNew:true},rec,{key});}
function v28PartnerRecount(p){const ds=CRM.deals.filter(d=>d.src===p.nm);const open=ds.filter(d=>d.status==="Open"||d.status==="LOI / Due Diligence"),won=ds.filter(d=>/Won|Complete/.test(d.status));
  Object.assign(p,{deals:ds.length,open:open.length,won:won.length,lost:ds.filter(d=>d.status==="Lost").length,inactive:ds.filter(d=>d.status==="Inactive").length,
    openAmt:open.reduce((s,d)=>s+(d.amt||0),0),openKw:open.reduce((s,d)=>s+(d.kw||0),0),wonKw:won.reduce((s,d)=>s+(d.kw||0),0)});
  const dates=ds.map(d=>d.lad||d.cd).filter(Boolean).sort();p.last=dates.length?dates[dates.length-1]:p.last;p.first=ds.map(d=>d.cd).filter(Boolean).sort()[0]||p.first;
  if(p.hubNew){p.tier=p.deals?"Bronze":"Listed — no deals";p.health=p.deals?(open.length?"Active":"Cold"):"No deals";}}
function v28ApplyEdit(e){if(!e||!e.type||!e.rec)return;const r=e.rec;
  if(e.type==="deal"){let d=CRM.dealById[e.id];
    if(!d){d=Object.assign({id:e.id,mkt:r.st||null,la:null,lo:null,sg:null,uid:null,itc:null,cd:r.cd||v28Today()},r,{hubNew:true});CRM.deals.unshift(d);CRM.dealById[e.id]=d;}
    else{if(!d._hs)d._hs=Object.assign({},d);Object.assign(d,r,{hubEdited:true});}
    if(r.util&&typeof UTILITIES!=="undefined"){const u=UTILITIES.find(u=>u.st===d.st&&(u.sh===r.util||u.nm===r.util));if(u)d.uid=u.id;}
    if(typeof utilStats!=="undefined")utilStats._c=null;
    if(d.src&&PARTNER_BY_NAME[d.src]&&PARTNER_BY_NAME[d.src].hubNew)v28PartnerRecount(PARTNER_BY_NAME[d.src]);}
  else if(e.type==="partner"){let p=PARTNER_BY_KEY[e.id];
    if(!p){p=v28PartnerNew(Object.assign({key:e.id},r));PARTNERS.push(p);PARTNER_BY_KEY[p.key]=p;PARTNER_BY_NAME[p.nm]=p;v28PartnerRecount(p);}
    else{const old=p.nm;Object.assign(p,r,{hubEdited:true});if(old!==p.nm){PARTNER_BY_NAME[p.nm]=p;}}}
  else if(e.type==="company"){let c=CRM.coById[e.id];
    if(!c){c=Object.assign({id:e.id,nc:0,acts:0},r,{hubNew:true});CRM.companies.unshift(c);CRM.coById[e.id]=c;}
    else Object.assign(c,r,{hubEdited:true});}}
function v28Rerender(){if(document.activeElement&&document.activeElement.closest&&document.activeElement.closest("#content")&&/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName))return;
  if(/^(crm-|crmdeal:|crmco:|crmct:|partner:|roi$|state:|proposalgen$|pricing$|archive$|dealvalues$|footprint$)/.test(_view||""))route(_view);}
v28.onReady(()=>{const db=v28.db;if(!db)return;
  const sub=(col,store,after)=>{let first=true;db.collection(col).onSnapshot(snap=>{snap.docs.forEach(d=>{store[d.id]=d.data();if(after)after(d.id,d.data());});
      (snap.docChanges?snap.docChanges():[]).forEach(ch=>{if(ch.type==="removed")delete store[ch.doc.id];});
      if(first||!(snap.metadata&&snap.metadata.hasPendingWrites)){first=false;V28CRM.loaded=true;v28Rerender();}},e=>console.warn("v28 "+col,e));};
  sub("crm_edits",V28CRM.edits,(id,e)=>{const sig=JSON.stringify(e);if(V28CRM.applied[id]===sig)return;V28CRM.applied[id]=sig;v28ApplyEdit(e);});
  sub("partner_meta",V28CRM.meta);sub("budgets",V28CRM.budgets);sub("proposal_requests",V28CRM.reqs);});
async function v28SaveEdit(type,id,rec,isNew){const db=v28.db;if(!db){toast("Open the hosted hub to save");return false;}
  const docId=(type+"__"+id).replace(/[^A-Za-z0-9_\-.~:@+]/g,"-").slice(0,190);
  const prev=V28CRM.edits[docId];const e={type,id,isNew:prev?!!prev.isNew:!!isNew,rec:Object.assign({},prev?prev.rec:{},rec),by:rec._by||null,at:new Date().toISOString()};
  delete e.rec._by;
  try{await db.collection("crm_edits").doc(docId).set(v28Clean(e));V28CRM.edits[docId]=e;V28CRM.applied[docId]=JSON.stringify(e);v28ApplyEdit(e);toast(isNew?"Added to the hub CRM":"Saved");return true;}
  catch(err){console.warn(err);toast("Couldn’t save — check your access ("+(err&&err.code||"error")+")");return false;}}

/* 4a. forms */
function v28DealForm(id,preset){const d=id?CRM.dealById[id]:null;const v=Object.assign({},preset||{},d||{});const D=CRM.deals;
  const opt=k=>v28Uniq(D.map(x=>x[k]));const states=v28Uniq(D.map(x=>x.st).concat(Object.keys(STATE_NAMES)));
  const srcs=v28Uniq(PARTNERS.map(p=>p.nm));
  v28Modal(`<h3>${d?"Edit deal":"New deal"}</h3><p class="mh">${d?"Changes are kept in the hub (HubSpot record "+esc(d.id)+" is not changed).":"Adds a deal to the hub CRM. It shows in Deals, the state pages, partner attribution and the footprint."}</p>
    ${v28.db?"":v28NoDb()}
    <div class="v28-grid">
      <div class="full"><label>Deal name *</label><input data-f="nm" value="${esc(v.nm||"")}"></div>
      <div><label>State</label><select data-f="st">${v28Opts(states,v.st)}</select></div><div><label>City</label><input data-f="city" value="${esc(v.city||"")}"></div>
      <div class="full"><label>Site address</label><input data-f="addr" value="${esc(v.addr||"")}"></div>
      <div><label>Size (kW DC)</label><input data-f="kw" inputmode="decimal" value="${v.kw??""}"></div><div><label>Amount ($)</label><input data-f="amt" inputmode="decimal" value="${v.amt??""}"></div>
      <div><label>Product</label><select data-f="prod">${v28Opts(opt("prod"),v.prod)}</select></div><div><label>Deal structure</label><select data-f="struct">${v28Opts(opt("struct"),v.struct)}</select></div>
      <div><label>Application</label><select data-f="app">${v28Opts(opt("app"),v.app)}</select></div><div><label>Vertical</label><select data-f="vert">${v28Opts(opt("vert"),v.vert)}</select></div>
      <div><label>Utility</label><input data-f="util" list="v28utl" value="${esc(v.util||"")}"><datalist id="v28utl">${v28Uniq(UTILITIES.filter(u=>!v.st||u.st===v.st).map(u=>u.sh)).map(x=>`<option value="${esc(x)}">`).join("")}</datalist></div>
      <div><label>Referral / lead source</label><select data-f="src">${v28Opts(srcs,v.src)}</select></div>
      <div><label>Status</label><select data-f="status">${v28Opts(CRM_STATUS_ORDER,v.status||"Open",false)}</select></div><div><label>Pipeline</label><select data-f="pipe">${v28Opts(opt("pipe"),v.pipe)}</select></div>
      <div><label>Stage</label><select data-f="stage">${v28Opts(opt("stage"),v.stage)}</select></div><div><label>Priority</label><select data-f="pri">${v28Opts(["High","Medium","Low"],v.pri)}</select></div>
      <div class="full"><label>Notes (hub only)</label><textarea data-f="hubNote" style="min-height:60px">${esc(v.hubNote||"")}</textarea></div>
      <div><label>Changed by</label><select data-f="_by">${v28Opts(V28_TEAM,"")}</select></div></div>
    <div class="modal-actions"><button class="btn ghost" onclick="v28Close()">Cancel</button><button class="btn" id="v28Save" ${v28.db?"":"disabled"}>${d?"Save changes":"Add deal"}</button></div>`,m=>{
    m.querySelector("#v28Save").onclick=async()=>{const rec={};m.querySelectorAll("[data-f]").forEach(el=>{rec[el.dataset.f]=el.value.trim();});
      if(!rec.nm){toast("Deal name is required");return;}
      rec.kw=v28Num(rec.kw);rec.amt=v28Num(rec.amt);Object.keys(rec).forEach(k=>{if(rec[k]==="")rec[k]=null;});rec.lad=v28Today();rec.mkt=rec.st;
      const nid=id||v28Id("hub-deal");if(!id)rec.cd=v28Today();
      if(await v28SaveEdit("deal",nid,rec,!id)){v28Close();route("crmdeal:"+nid);}};});}
function v28PartnerForm(key,preset){const p=key?PARTNER_BY_KEY[key]:null;const v=Object.assign({},preset||{},p||{});
  v28Modal(`<h3>${p?"Edit partner":"New referral partner"}</h3><p class="mh">${p?"Edits stay in the hub; HubSpot's Referral/Lead Source dropdown is unchanged — add the name there too so new deals can be attributed.":"Adds the partner to Referral Partners and the state pages. Then track onboarding, the referral agreement and touchpoints on the partner page."}</p>
    ${v28.db?"":v28NoDb()}
    <div class="v28-grid">
      <div class="full"><label>Partner name *</label><input data-f="nm" value="${esc(v.nm||"")}" ${p&&!p.hubNew?"disabled title='Name comes from the HubSpot dropdown'":""}></div>
      <div><label>Kind</label><select data-f="kind">${v28Opts(["Firm","Individual"],v.kind||"Firm",false)}</select></div>
      <div><label>Category</label><select data-f="cat">${v28Opts(v28Uniq(PARTNERS.map(x=>x.cat)),v.cat||"Referral Partner",false)}</select></div>
      <div><label>Markets (states, ; separated)</label><input data-f="states" value="${esc(v.states||"")}"></div>
      <div><label>Verticals</label><input data-f="verts" value="${esc(v.verts||"")}"></div>
      <div class="full"><label>Main contact (name · email · phone)</label><input data-f="contact" value="${esc(v.contact||"")}"></div>
      <div><label>Changed by</label><select data-f="_by">${v28Opts(V28_TEAM,"")}</select></div></div>
    <div class="modal-actions"><button class="btn ghost" onclick="v28Close()">Cancel</button><button class="btn" id="v28Save" ${v28.db?"":"disabled"}>${p?"Save changes":"Add partner"}</button></div>`,m=>{
    m.querySelector("#v28Save").onclick=async()=>{const rec={};m.querySelectorAll("[data-f]").forEach(el=>{if(!el.disabled)rec[el.dataset.f]=el.value.trim();});
      if(!p&&!rec.nm){toast("Partner name is required");return;}
      if(!p&&PARTNER_BY_NAME[rec.nm]){toast("That partner already exists");return;}
      const k=key||("p-"+rec.nm.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,""));
      if(await v28SaveEdit("partner",k,rec,!key)){v28Close();route("partner:"+k);}};});}
function v28CompanyForm(id){const c=id?CRM.coById[id]:null;const v=c||{};
  v28Modal(`<h3>${c?"Edit company":"New company"}</h3><p class="mh">Kept in the hub; HubSpot is unchanged.</p>${v28.db?"":v28NoDb()}
    <div class="v28-grid">
      <div class="full"><label>Company name *</label><input data-f="nm" value="${esc(v.nm||"")}"></div>
      <div><label>Domain</label><input data-f="dom" value="${esc(v.dom||"")}"></div><div><label>Type</label><select data-f="type">${v28Opts(v28Uniq(CRM.companies.map(x=>x.type)),v.type)}</select></div>
      <div><label>Industry</label><input data-f="ind" value="${esc(v.ind||"")}"></div><div><label>City</label><input data-f="city" value="${esc(v.city||"")}"></div>
      <div><label>Phone</label><input data-f="ph" value="${esc(v.ph||"")}"></div><div><label>Owner</label><select data-f="own">${v28Opts(V28_TEAM,v.own)}</select></div>
      <div><label>Changed by</label><select data-f="_by">${v28Opts(V28_TEAM,"")}</select></div></div>
    <div class="modal-actions"><button class="btn ghost" onclick="v28Close()">Cancel</button><button class="btn" id="v28Save" ${v28.db?"":"disabled"}>${c?"Save changes":"Add company"}</button></div>`,m=>{
    m.querySelector("#v28Save").onclick=async()=>{const rec={};m.querySelectorAll("[data-f]").forEach(el=>{rec[el.dataset.f]=el.value.trim()||null;});
      if(!rec.nm){toast("Company name is required");return;}rec.lad=v28Today();if(!id)rec.cd=v28Today();
      const nid=id||v28Id("hub-co");if(await v28SaveEdit("company",nid,rec,!id)){v28Close();route("crmco:"+nid);}};});}

/* ---------- 5. Partner tracking: onboarding · referral agreement (+file) · terms · last touchpoint · last deal referred ---------- */
function v28Meta(key){const id=("pm__"+key).slice(0,190);return V28CRM.meta[id]||{};}
async function v28MetaSave(key,patch){const db=v28.db;if(!db){toast("Open the hosted hub to save");return;}
  const id=("pm__"+key).slice(0,190);const cur=Object.assign({},V28CRM.meta[id]||{},patch,{key,updatedAt:new Date().toISOString()});
  try{await db.collection("partner_meta").doc(id).set(v28Clean(cur));V28CRM.meta[id]=cur;toast("Saved");}catch(e){toast("Couldn’t save ("+(e&&e.code||"error")+")");}}
function v28LastDeal(p){const ds=partnerDeals(p).filter(d=>d.cd).sort((a,b)=>b.cd.localeCompare(a.cd));return ds[0]||null;}
function v28PartnerPanel(p){const m=v28Meta(p.key),ld=v28LastDeal(p);const ok=b=>b?`<span class="pt-ok">✓</span>`:`<span class="pt-no">○</span>`;
  const touch=m.lastTouchAt?`${fmtDate(m.lastTouchAt)} · ${esc(m.lastTouchWhat||"")}`:(p.last?`${fmtDate(p.last)} · last HubSpot deal activity`:"—");
  const file=m.agreementFile&&m.agreementFile.url&&/^(https:\/\/|\/_blob\/)/.test(m.agreementFile.url)?`<a href="${esc(m.agreementFile.url)}" target="_blank" rel="noopener" style="color:var(--primary)">📎 ${esc(m.agreementFile.name||"agreement")}</a>`:"";
  return `<div class="pt-panel" id="ptPanel"><div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px"><h4 style="margin:0">Partner status &amp; next steps</h4><span class="sm" style="color:var(--muted-2)">${m.updatedAt?"Updated "+fmtDate(m.updatedAt.slice(0,10))+(m.by?" by "+esc(m.by):""):"Not tracked yet"}</span></div>
    ${v28.db?"":v28NoDb()}
    <div class="pt-chk" style="margin-top:10px">
      <div class="pt-item"><div class="h">${ok(m.onboarded)} Formal onboarding</div>
        <label><input type="checkbox" data-m="onboarded" ${m.onboarded?"checked":""} style="width:auto"> Onboarding completed</label>
        <label>Date</label><input type="date" data-m="onboardedAt" value="${esc(m.onboardedAt||"")}"></div>
      <div class="pt-item"><div class="h">${ok(m.agreement)} Referral agreement ${m.agreement&&!file?`<span class="pchip n">file not uploaded</span>`:""}</div>
        <label><input type="checkbox" data-m="agreement" ${m.agreement?"checked":""} style="width:auto"> Executed</label>
        <label>Date executed</label><input type="date" data-m="agreementAt" value="${esc(m.agreementAt||"")}">
        <label>Signed agreement</label>${file?`<div style="margin-bottom:6px">${file}</div>`:""}${v28.assets?`<input type="file" id="ptFile" accept=".pdf,.docx,.doc,.png,.jpg">`:`<div class="sm">Upload needs the hosted hub (editor access).</div>`}</div>
      <div class="pt-item"><div class="h">Last touchpoint</div><div class="sm" style="margin-bottom:4px">${touch}</div>
        <label>Date</label><input type="date" data-m="lastTouchAt" value="${esc(m.lastTouchAt||"")}"><label>What happened</label><input data-m="lastTouchWhat" placeholder="e.g. Check-in call — sent 2 new leads" value="${esc(m.lastTouchWhat||"")}"></div>
      <div class="pt-item"><div class="h">Last deal referred</div>${ld?`<div style="font-size:12.5px"><a data-goto="crmdeal:${ld.id}" style="cursor:pointer;color:var(--primary)">${esc(ld.nm)}</a><div class="sm">${fmtDate(ld.cd)} · ${esc(ld.status)}</div></div>`:`<div class="sm">No deals attributed yet.</div>`}
        <label>Next step</label><input data-m="nextStep" placeholder="e.g. Webinar invite for Q1 update" value="${esc(m.nextStep||"")}"><label>Next step due</label><input type="date" data-m="nextStepDue" value="${esc(m.nextStepDue||"")}"></div>
    </div>
    <label>Terms of the agreement (fee / commission, term, exclusivity, territory, payment trigger)</label><textarea data-m="terms" style="min-height:70px" placeholder="e.g. 3¢/W at NTP, paid within 30 days of COD; 2-year term, auto-renews; non-exclusive; PA + NJ">${esc(m.terms||"")}</textarea>
    <div style="display:flex;gap:10px;align-items:center;margin-top:10px"><label style="margin:0">Updated by</label><select data-m="by" style="width:200px">${v28Opts(V28_TEAM,m.by)}</select><button class="btn" id="ptSave" ${v28.db?"":"disabled"}>Save partner status</button></div></div>`;}
function v28WirePartnerPanel(p){const el=document.getElementById("ptPanel");if(!el)return;
  el.querySelector("#ptSave").onclick=async()=>{const patch={};el.querySelectorAll("[data-m]").forEach(i=>{patch[i.dataset.m]=i.type==="checkbox"?i.checked:i.value.trim();});
    if(patch.onboarded&&!patch.onboardedAt)patch.onboardedAt=v28Today();if(patch.agreement&&!patch.agreementAt)patch.agreementAt=v28Today();
    await v28MetaSave(p.key,patch);route("partner:"+p.key);};
  const f=el.querySelector("#ptFile");if(f)f.onchange=async()=>{const file=f.files[0];if(!file)return;try{toast("Uploading…");const a=await v28.assets.upload(file);
      await v28MetaSave(p.key,{agreementFile:{id:a.id,url:a.url,name:file.name},agreement:true,agreementAt:v28Meta(p.key).agreementAt||v28Today()});route("partner:"+p.key);}catch(e){toast("Upload failed ("+(e&&e.code||"error")+")");}};
  wireGoto();}

/* ---------- 6. Budgets (uploaded EPC / project budgets → pricing trends) ---------- */
function v28BudgetForm(preset){const D=CRM.deals.filter(d=>d.status!=="Inactive").sort((a,b)=>a.nm.localeCompare(b.nm));
  v28Modal(`<h3>Upload a project budget</h3><p class="mh">Optional, at any stage. Each budget's $/W feeds Pricing &amp; Rate Trends so we can see cost moving over time.</p>${v28.db?"":v28NoDb()}
    <div class="v28-grid">
      <div class="full"><label>Deal (optional)</label><select data-b="deal_id"><option value="">— not tied to a deal —</option>${D.map(d=>`<option value="${esc(d.id)}" ${preset&&preset.deal_id===d.id?"selected":""}>${esc(d.nm)}${d.st?" · "+d.st:""}</option>`).join("")}</select></div>
      <div><label>Project / budget name *</label><input data-b="project" value="${esc(preset&&preset.project||"")}"></div><div><label>Budget date</label><input type="date" data-b="date" value="${v28Today()}"></div>
      <div><label>System size (kW DC) *</label><input data-b="kw" inputmode="decimal" value="${esc(preset&&preset.kw||"")}"></div><div><label>Total installed cost ($) *</label><input data-b="total" inputmode="decimal"></div>
      <div><label>Version</label><select data-b="version">${v28Opts(["Preliminary","Proposal","Final / contract","Actual (as built)"],"Proposal",false)}</select></div><div><label>Application</label><select data-b="app">${v28Opts(["Roof","Ground","Canopy","Hybrid","BESS"],preset&&preset.app)}</select></div>
      <div class="full"><label>Budget file (xlsx / pdf)</label>${v28.assets?`<input type="file" data-bf accept=".xlsx,.xls,.xlsm,.csv,.pdf">`:`<div class="sm">File upload needs the hosted hub (editor access). The numbers still save.</div>`}</div>
      <div class="full"><label>Notes (modules, inverters, racking, adders, interconnection cost…)</label><textarea data-b="notes" style="min-height:60px"></textarea></div>
      <div><label>Uploaded by</label><select data-b="by">${v28Opts(V28_TEAM,"")}</select></div><div style="align-self:end"><div class="sm" id="bPerW" style="font-weight:800"></div></div></div>
    <div class="modal-actions"><button class="btn ghost" onclick="v28Close()">Cancel</button><button class="btn" id="bSave" ${v28.db?"":"disabled"}>Save budget</button></div>`,m=>{
    const g=k=>m.querySelector(`[data-b="${k}"]`);const upd=()=>{const kw=v28Num(g("kw").value),t=v28Num(g("total").value);m.querySelector("#bPerW").textContent=kw&&t?`= $${(t/kw/1000).toFixed(2)}/W`:"";};
    g("kw").oninput=upd;g("total").oninput=upd;
    g("deal_id").onchange=()=>{const d=CRM.dealById[g("deal_id").value];if(d){if(!g("project").value)g("project").value=d.nm;if(!g("kw").value&&d.kw)g("kw").value=d.kw;}upd();};
    m.querySelector("#bSave").onclick=async()=>{const rec={};m.querySelectorAll("[data-b]").forEach(el=>rec[el.dataset.b]=el.value.trim()||null);
      rec.kw=v28Num(rec.kw);rec.total=v28Num(rec.total);if(!rec.project||!rec.kw||!rec.total){toast("Project, size and total cost are required");return;}
      rec.perW=Math.round(rec.total/rec.kw/1000*1000)/1000;rec.at=new Date().toISOString();
      const f=m.querySelector("[data-bf]");if(f&&f.files[0]){try{toast("Uploading file…");const a=await v28.assets.upload(f.files[0]);rec.file={id:a.id,url:a.url,name:f.files[0].name};}catch(e){toast("File upload failed — saving numbers only");}}
      const id=v28Id("bud");try{await v28.db.collection("budgets").doc(id).set(v28Clean(rec));V28CRM.budgets[id]=rec;toast("Budget saved");v28Close();route(_view);}catch(e){toast("Couldn’t save ("+(e&&e.code||"error")+")");}};});}
function v28BudgetPanel(){const B=Object.entries(V28CRM.budgets).map(([id,b])=>Object.assign({id},b)).filter(b=>b.perW).sort((a,b)=>(a.date||"").localeCompare(b.date||""));
  const q=d=>{const t=new Date(d+"T00:00:00");return t.getFullYear()+" Q"+(Math.floor(t.getMonth()/3)+1);};
  const by={};B.forEach(b=>{if(b.date)(by[q(b.date)]=by[q(b.date)]||[]).push(b.perW);});
  const med=a=>{const s=a.slice().sort((x,y)=>x-y);return s[Math.floor((s.length-1)/2)];};const keys=Object.keys(by).sort(),mx=Math.max(1,...keys.map(k=>med(by[k])));
  return `<div class="section-head" style="margin-top:22px"><h3>Uploaded project budgets — installed cost $/W over time</h3><button class="btn" onclick="v28BudgetForm()">＋ Upload budget</button></div>
   <div class="research" style="grid-template-columns:1fr 1.4fr"><div class="panel"><h4>Median $/W by quarter</h4>${keys.length?keys.map(k=>`<div class="barrow"><span class="bl" style="width:90px">${k}</span><span class="track"><i style="width:${med(by[k])/mx*100}%;background:var(--crp-orange)"></i></span><b style="width:70px;text-align:right">$${med(by[k]).toFixed(2)}</b><span class="sm" style="width:60px;text-align:right">${by[k].length} bud.</span></div>`).join(""):`<div class="cw-empty" style="padding:12px;font-size:12.5px">No budgets uploaded yet. Upload one here, from the Proposal Generator, or from Proposal History — the trend fills in as they come.</div>`}</div>
   <div class="panel" style="padding:0"><div class="cw-scroll"><table class="cw-tbl"><thead><tr><th>Budget</th><th>Date</th><th>Version</th><th>kW DC</th><th>Total</th><th>$/W</th><th>File</th></tr></thead><tbody>${B.slice().reverse().map(b=>`<tr><td><div class="nm">${b.deal_id&&CRM.dealById[b.deal_id]?`<a data-goto="crmdeal:${esc(b.deal_id)}" style="cursor:pointer;color:var(--primary)">${esc(b.project)}</a>`:esc(b.project)}</div><div class="sm">${esc(b.notes||"").slice(0,90)}</div></td><td>${b.date?fmtDate(b.date):"—"}</td><td>${esc(b.version||"")}</td><td>${(b.kw||0).toLocaleString()}</td><td>${crmUSD(b.total)}</td><td style="font-weight:800">$${b.perW.toFixed(2)}</td><td>${b.file&&/^(https:\/\/|\/_blob\/)/.test(b.file.url||"")?`<a href="${esc(b.file.url)}" target="_blank" rel="noopener" style="color:var(--primary)">📎</a>`:""}</td></tr>`).join("")||`<tr><td colspan="7" class="sm" style="padding:14px">—</td></tr>`}</tbody></table></div></div></div>`;}

/* ---------- 7. Proposal Generator (bill → breakdown → inputs → budget → proposal) ---------- */
const PG={acct:null,deal:null,params:null};
function pgAcctOpts(){return Object.values(BILLS.accts).sort((a,b)=>(b.extracted_at||"").localeCompare(a.extracted_at||""));}
function renderProposalGen(){crumbEl.textContent="Interactive Tools";titleEl.textContent="Proposal Generator";if(typeof cwCss==="function")cwCss();
  const A=pgAcctOpts();const a=PG.acct?BILLS.accts[PG.acct]:null;const d=PG.deal?CRM.dealById[PG.deal]:(a&&a.deal_id?CRM.dealById[a.deal_id]:null);
  const t=(a&&a.ttm)||{};const util=a&&a.utility||(d&&d.util)||"";
  const eia=(()=>{const u=d&&d.uid?UTILITY_RATES[d.uid]:null;return u&&u.acop?u.acop:null;})(); /* tariff ACOP for the deal's utility */
  const rate=t.all_in_c_kwh?(t.all_in_c_kwh/100).toFixed(4):(eia?eia.toFixed(4):"");
  const reqs=Object.entries(V28CRM.reqs).map(([id,r])=>Object.assign({id},r)).sort((x,y)=>(y.at||"").localeCompare(x.at||""));
  const st=[["Upload a utility bill",!!a],["Bill breakdown report",!!a],["Proposal inputs",!!PG.params],["Project budget (optional)",Object.values(V28CRM.budgets).some(b=>PG.deal&&b.deal_id===PG.deal)],["Generate proposal",reqs.some(r=>r.status==="done")]];
  const deals=CRM.deals.filter(x=>x.status==="Open"||x.status==="LOI / Due Diligence"||x.hubNew).sort((x,y)=>x.nm.localeCompare(y.nm));
  const F=(k,l,val,ext)=>`<div><label>${l}</label><input data-p="${k}" value="${esc(val??"")}" ${ext||""}></div>`;
  content.innerHTML=`<div class="int-ribbon">⚡ <div><b>Interactive tool.</b> Upload a utility bill → Claude reads it and builds the bill breakdown → the calculator pre-fills from the bill and the deal → add the budget if you have one → queue the proposal. Claude runs the CRP Pricing &amp; Proposal pipeline (IRR engine, Word proposal + Excel model) on the queued inputs.</div></div>
   <div class="pg-steps">${st.map(([l,ok],i)=>`<div class="pg-step ${ok?"done":""}"><span class="n">${ok?"✓":i+1}</span><b style="font-size:12.5px">${l}</b></div>`).join("")}</div>
   <div class="pg-card"><h4><span class="n">1</span>Upload a utility bill</h4><div class="sm" style="color:var(--muted)">PDF, image, CSV or XLSX — 12 months is best. Claude extracts usage, cost, demand, load factor, cost stack and ACOP per the CRP Bill Breakdown Playbook and links it to the deal.</div>
     <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:10px">${v28.assets||(typeof _assets!=="undefined"&&_assets)?`<label class="btn" style="cursor:pointer">Upload bills<input type="file" id="pgUp" accept=".pdf,.png,.jpg,.jpeg,.csv,.xlsx" multiple style="display:none"></label>`:`<span class="sm">Uploading needs the hosted hub.</span>`}
       <span class="sm" style="color:var(--muted-2)">or pick a bill already on file:</span>
       <select id="pgAcct" style="max-width:380px;background:var(--surface-2);border:1px solid var(--border);color:var(--text);border-radius:8px;padding:7px 9px"><option value="">— choose an account (${A.length}) —</option>${A.map(x=>`<option value="${esc(x.id)}" ${x.id===PG.acct?"selected":""}>${esc(x.company||x.site||x.id)} · ${esc(x.utility||"")}</option>`).join("")}</select></div>
     <div id="pgUpSt" class="sm" style="margin-top:8px"></div></div>
   <div class="pg-card"><h4><span class="n">2</span>Bill breakdown report</h4>${a?`<div class="pg-kv">
       <div><span>Account</span><b style="font-size:13px">${esc(a.company||a.site||a.id)}</b></div><div><span>Utility · rate</span><b style="font-size:13px">${esc(a.utility||"—")} · ${esc(a.rate_schedule||"—")}</b></div>
       <div><span>TTM usage</span><b>${t.kwh?t.kwh.toLocaleString()+" kWh":"—"}</b></div><div><span>TTM cost</span><b>${t.cost?crmUSD(t.cost):"—"}</b></div>
       <div><span>All-in rate</span><b>${t.all_in_c_kwh!=null?t.all_in_c_kwh.toFixed(2)+"¢":"—"}</b></div><div><span>ACOP (bill)</span><b>${a.acop_c_kwh!=null?a.acop_c_kwh.toFixed(2)+"¢":"—"}</b></div>
       <div><span>Peak kW · LF</span><b>${t.peak_kw?Math.round(t.peak_kw).toLocaleString():"—"} · ${t.load_factor!=null?Math.round(t.load_factor*100)+"%":"—"}</b></div><div><span>Months</span><b>${t.months||"—"}</b></div></div>
       <div style="margin-top:10px"><button class="btn sm ghost" data-goto="bill:${esc(a.id)}">Open the full bill breakdown ›</button></div>`:`<div class="cw-empty" style="padding:12px;font-size:12.5px">Upload or pick a bill above — the breakdown appears here and pre-fills the calculator.</div>`}</div>
   <div class="pg-card"><h4><span class="n">3</span>Proposal inputs (calculator)</h4><div class="sm" style="color:var(--muted)">Same fields the Pricing &amp; Proposal pipeline takes. kW DC drives the IRR math. Blank = pipeline default.</div>
     <div class="pg-form" id="pgForm">
      <div style="grid-column:1/-1"><label>Deal</label><select id="pgDeal"><option value="">— not tied to a deal —</option>${deals.map(x=>`<option value="${esc(x.id)}" ${d&&d.id===x.id?"selected":""}>${esc(x.nm)}${x.st?" · "+x.st:""}</option>`).join("")}</select></div>
      <div class="pg-sec">Client</div>
      ${F("company_name","Company name",d?d.nm:(a&&a.company)||"")}${F("abbreviation","Abbreviation","")}${F("prepared_for","Prepared for (contact)","")}
      <div><label>Deal structure</label><select data-p="deal_structure"><option value="ppa_purchase">System Purchase / PPA</option><option value="lease">Land / Roof Lease</option></select></div>
      <div class="pg-sec">Site</div>
      ${F("name","Site name",d?d.nm:(a&&a.site)||"")}${F("address","Address",d?[d.addr,d.city,d.st].filter(Boolean).join(", "):(a&&a.site)||"")}${F("state","State",d?d.st:"")}
      ${F("utility_company","Utility",util)}${F("application_type","Application (Roof/Ground/Canopy)",d&&d.app&&d.app!=="Unknown"?d.app:"")}${F("target_install_date","Target install date","",'type="date"')}
      <div class="pg-sec">System &amp; cost</div>
      ${F("system_kw","System size (kW DC) *",d&&d.kw?d.kw:"",'inputmode="decimal"')}${F("annual_kwh","Annual production (kWh)","",'inputmode="decimal"')}${F("cost_per_watt","Cost ($/W)",d&&d.kw&&d.amt?(d.amt/d.kw/1000).toFixed(2):"",'inputmode="decimal"')}
      ${F("itc_pct","ITC %",30,'inputmode="decimal"')}${F("bonus_dep_pct","Bonus depreciation %","",'inputmode="decimal"')}${F("rebate","Upfront rebate ($)","",'inputmode="decimal"')}${F("cash_grants","Cash grants ($)","",'inputmode="decimal"')}${F("om_per_kw","O&M ($/kW-yr)",10,'inputmode="decimal"')}
      <div class="pg-sec">PPA</div>
      ${F("ppa_rate","PPA rate ($/kWh)","",'inputmode="decimal"')}${F("ppa_escalator","PPA escalator (%)","",'inputmode="decimal"')}${F("ppa_term","PPA term (years)","",'inputmode="decimal"')}
      <div class="pg-sec">Customer's utility costs (from the bill)</div>
      ${F("utility_rate","Utility rate ($/kWh)",rate,'inputmode="decimal"')}${F("annual_consumption","Annual consumption (kWh)",t.kwh||"",'inputmode="decimal"')}${F("utility_escalator","Utility escalator (%)","",'inputmode="decimal"')}
      ${F("capacity_tag","Capacity tag (kW)",a&&a.tags&&a.tags.plc_kw!=null?a.tags.plc_kw:"",'inputmode="decimal"')}${F("transmission_tag","Transmission tag (kW)",a&&a.tags&&a.tags.nspl_kw!=null?a.tags.nspl_kw:"",'inputmode="decimal"')}
      <div><label>Include cap/trans savings</label><select data-p="include_cap_trans"><option value="true">Yes</option><option value="false">No</option></select></div>${F("client_tax_rate","Client tax rate (%)",26,'inputmode="decimal"')}
     </div>
     <div class="pg-kv" id="pgQuick" style="margin-top:14px"></div>
     <div class="sm" style="color:var(--muted-2);margin-top:6px">Quick check only (simple year-1 math in the page). The IRR, lease solver and pro forma come from the pipeline.${!t.all_in_c_kwh&&eia?` Utility rate pre-filled from the utility's tariff ACOP (CRP standard customer) — replace it with the bill's ACOP when you have one.`:""}</div></div>
   <div class="pg-card"><h4><span class="n">4</span>Project budget <span class="sm" style="font-weight:600;color:var(--muted-2)">(optional)</span></h4><div class="sm" style="color:var(--muted)">Attach the EPC / project budget for this deal. Its $/W is tracked on Pricing &amp; Rate Trends.</div>
     <div style="margin-top:10px;display:flex;gap:10px;flex-wrap:wrap;align-items:center"><button class="btn" id="pgBud">＋ Upload budget</button>${Object.values(V28CRM.budgets).filter(b=>PG.deal&&b.deal_id===PG.deal).map(b=>`<span class="pill">${esc(b.project)} · $${(b.perW||0).toFixed(2)}/W · ${esc(b.version||"")}</span>`).join(" ")}</div></div>
   <div class="pg-card" style="border-color:var(--crp-orange)"><h4><span class="n">5</span>Generate the proposal</h4>
     <div class="sm" style="color:var(--muted)">Saves the inputs as a proposal request. Then tell Claude <b>“generate the proposal for hub request &lt;ID&gt;”</b> — Claude reads the request, runs the CRP pipeline and attaches the Word proposal + Excel model back to it.</div>
     <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px"><button class="btn" id="pgQueue" ${v28.db?"":"disabled"}>Queue proposal request</button><button class="btn ghost" id="pgCopy">Copy inputs (JSON)</button></div>
     <textarea id="pgJson" readonly style="display:none;width:100%;min-height:120px;margin-top:10px;font-family:monospace;font-size:11.5px;background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:8px"></textarea>
     <div class="section-head" style="margin-top:16px"><h3 style="font-size:14px">Proposal requests · ${reqs.length}</h3></div>
     ${reqs.length?`<div class="cw-scroll"><table class="cw-tbl"><thead><tr><th>Request</th><th>Client · site</th><th>kW DC</th><th>Status</th><th>Queued</th><th>Outputs</th></tr></thead><tbody>${reqs.map(r=>{const s=(r.params&&r.params.sites&&r.params.sites[0])||{};const outs=(r.outputs||[]).filter(o=>/^(https:\/\/|\/_blob\/)/.test(o.url||""));
        return `<tr><td class="nm">${esc(r.id)}</td><td>${esc(r.params&&r.params.company_name||"")}<div class="sm">${esc(s.name||"")}</div></td><td>${s.system_kw?Number(s.system_kw).toLocaleString():"—"}</td><td><span class="pill ${r.status==="done"?"g":r.status==="error"?"b":"w"}">${esc(r.status||"queued")}</span>${r.note?`<div class="sm">${esc(r.note)}</div>`:""}</td><td>${r.at?fmtDate(r.at.slice(0,10)):""}</td><td>${outs.map(o=>`<a href="${esc(o.url)}" target="_blank" rel="noopener" style="color:var(--primary)">📎 ${esc(o.name||"file")}</a>`).join("<br>")||"—"}</td></tr>`;}).join("")}</tbody></table></div>`:`<div class="cw-empty" style="padding:12px;font-size:12.5px">No requests yet.</div>`}</div>`;
  const form=document.getElementById("pgForm");
  const collect=()=>{const v={};form.querySelectorAll("[data-p]").forEach(el=>v[el.dataset.p]=el.value.trim());
    const num=["system_kw","annual_kwh","cost_per_watt","itc_pct","bonus_dep_pct","rebate","cash_grants","om_per_kw","ppa_rate","ppa_escalator","ppa_term","utility_rate","annual_consumption","utility_escalator","capacity_tag","transmission_tag","client_tax_rate"];
    const site={};["name","address","utility_company","application_type","target_install_date","state"].concat(num).forEach(k=>{const x=num.includes(k)?v28Num(v[k]):(v[k]||null);if(x!=null&&x!=="")site[k]=x;});
    site.utility=site.utility_company||null;site.include_cap_trans=v.include_cap_trans==="true";
    ["itc_pct","bonus_dep_pct","client_tax_rate","ppa_escalator","utility_escalator"].forEach(k=>{if(site[k]!=null&&site[k]>1)site[k]=site[k]/100;});
    return {company_name:v.company_name||null,abbreviation:v.abbreviation||null,prepared_for:v.prepared_for||null,deal_structure:v.deal_structure||"ppa_purchase",sites:[site]};};
  const quick=()=>{const p=collect(),s=p.sites[0];const el=document.getElementById("pgQuick");const cost=s.system_kw&&s.cost_per_watt?s.system_kw*1000*s.cost_per_watt:null;
    const offset=s.annual_kwh&&s.annual_consumption?s.annual_kwh/s.annual_consumption:null;const sav=s.annual_kwh&&s.utility_rate&&s.ppa_rate?Math.min(s.annual_kwh,s.annual_consumption||Infinity)*(s.utility_rate-s.ppa_rate):null;
    const y=s.system_kw&&s.annual_kwh?s.annual_kwh/s.system_kw:null;
    el.innerHTML=`<div><span>System cost</span><b>${cost?crmUSD(Math.round(cost)):"—"}</b></div><div><span>Net of ITC</span><b>${cost&&s.itc_pct!=null?crmUSD(Math.round(cost*(1-s.itc_pct))):"—"}</b></div><div><span>Specific yield</span><b>${y?Math.round(y).toLocaleString()+" kWh/kW":"—"}</b></div><div><span>Usage offset</span><b>${offset?Math.round(offset*100)+"%":"—"}</b></div><div><span>Yr-1 PPA savings</span><b style="color:${sav!=null&&sav<0?"var(--bad)":"var(--good)"}">${sav!=null?crmUSD(Math.round(sav)):"—"}</b></div><div><span>Rate spread</span><b>${s.utility_rate&&s.ppa_rate?((s.utility_rate-s.ppa_rate)*100).toFixed(2)+"¢":"—"}</b></div>`;
    PG.params=p;return p;};
  form.addEventListener("input",quick);quick();
  document.getElementById("pgDeal").onchange=e=>{PG.deal=e.target.value||null;const ac=Object.values(BILLS.accts).find(x=>x.deal_id===PG.deal);if(ac)PG.acct=ac.id;PG.params=null;renderProposalGen();};
  document.getElementById("pgAcct").onchange=e=>{PG.acct=e.target.value||null;const ac=BILLS.accts[PG.acct];if(ac&&ac.deal_id)PG.deal=ac.deal_id;PG.params=null;renderProposalGen();};
  const up=document.getElementById("pgUp");if(up)up.onchange=async()=>{const st=document.getElementById("pgUpSt");const files=[...up.files];const before=new Set(Object.keys(BILLS.accts));
    for(const f of files){const line=document.createElement("div");line.textContent=f.name+" — starting…";st.appendChild(line);try{await processBillUpload(f,line);}catch(e){line.textContent=f.name+" — "+(e&&e.message||"failed");}}
    const nu=Object.keys(BILLS.accts).find(k=>!before.has(k));if(nu){PG.acct=nu;const ac=BILLS.accts[nu];if(ac.deal_id)PG.deal=ac.deal_id;PG.params=null;renderProposalGen();}};
  document.getElementById("pgBud").onclick=()=>{const dd=PG.deal&&CRM.dealById[PG.deal];v28BudgetForm(dd?{deal_id:dd.id,project:dd.nm,kw:dd.kw,app:dd.app}:null);};
  document.getElementById("pgCopy").onclick=async()=>{const j=JSON.stringify(quick(),null,1);const ta=document.getElementById("pgJson");ta.style.display="block";ta.value=j;ta.select();try{await navigator.clipboard.writeText(j);toast("Inputs copied");}catch(e){toast("Select the text below and copy");}};
  document.getElementById("pgQueue").onclick=async()=>{const p=quick(),s=p.sites[0];if(!s.system_kw){toast("System size (kW DC) is required");return;}
    const id="PR-"+new Date().toISOString().slice(2,10).replace(/-/g,"")+"-"+Math.random().toString(36).slice(2,5).toUpperCase();
    const rec={params:p,deal_id:PG.deal||null,account_id:PG.acct||null,status:"queued",at:new Date().toISOString()};
    try{await v28.db.collection("proposal_requests").doc(id).set(v28Clean(rec));V28CRM.reqs[id]=rec;toast("Queued "+id+" — tell Claude to generate it");renderProposalGen();}catch(e){toast("Couldn’t save ("+(e&&e.code||"error")+")");}};
  wireGoto();}

/* ---------- 8. Market Breakdowns › Major Utilities (first tab on every state page) ---------- */
const V28_RT_ALIAS={"NY|National Grid":"U079","NY|PSEG Long Island":"U080","NJ|Atlantic City Electric":"U062","MA|National Grid":"U222","MA|Eversource":"U221","MD|Delmarva":"U199","DE|Delmarva":"U210","VA|Appalachian Power":"U266","VA|Dominion":"U265"};
function v28IxByUtil(s){const o={};if(typeof RANKED==="undefined"||!RANKED[s])return o;const ci=RANKED_COLS.indexOf("util"),ri=RANKED_COLS.indexOf("rank");
  RANKED[s].forEach(r=>{const nm=r[ci];const u=V28_RT_ALIAS[s+"|"+nm]||(UTILITIES.find(x=>x.st===s&&x.tier==="Major"&&x.sh===nm)||{}).id;if(!u)return;
    const v=(typeof IX_ALL!=="undefined"&&IX_ALL["rt-"+s+"-"+r[ri]])||"";const k=v?v.split("|")[0]:"-";const b=o[u]=o[u]||{n:0,G:0,Y:0,A:0,N:0,"-":0};b.n++;b[k]=(b[k]||0)+1;});return o;}
function v28Eia(id){const e=ACOP_EIA[id];return e?{v:e[0]*100,p:e[1]!=null?e[1]*100:null,short:!!e[2],num:e[3],name:e[4]}:null;}
function v28CompareTable(list){const rows=list.map(u=>{const r=UTILITY_RATES[u.id]||{},e=v28Eia(u.id);return {u,t:r.acop!=null?r.acop*100:null,cls:r.rateClass,hr:r.hourly,e};});
  return `<div class="panel" style="padding:0;margin-bottom:18px"><div class="cw-scroll"><table class="cw-tbl"><thead><tr><th>Utility</th><th>Tariff ACOP (this method)</th><th>EIA-861 2025 avg. all-in</th><th>Difference</th><th>Tariff class</th></tr></thead><tbody>${rows.map(x=>{const d=x.t!=null&&x.e?x.e.v-x.t:null;
    return `<tr><td><div class="nm">${esc(x.u.st)} · ${esc(x.u.sh)}</div></td><td style="font-weight:800">${x.t!=null?x.t.toFixed(2)+"¢"+(x.hr?" ⏱":""):`<span class="sm" style="color:var(--warn)">not priced yet</span>`}</td>
      <td>${x.e?`<a href="${EIA_URL}" target="_blank" rel="noopener" style="color:var(--primary)" title="EIA Form 861, 2025, Sales_Ult_Cust (utility #${x.e.num} ${esc(x.e.name)}): commercial bundled revenue ÷ sales">${x.e.v.toFixed(2)}¢ ↗</a>`:"—"}</td>
      <td>${d!=null?`<span style="font-weight:800;color:${Math.abs(d)>3?"var(--bad)":"var(--muted)"}">${d>0?"+":""}${d.toFixed(2)}¢</span><div class="sm">EIA ${d>0?"above":"below"} tariff by ${Math.abs(d/x.t*100).toFixed(0)}%</div>`:"—"}</td><td class="sm">${esc(x.cls||"")}</td></tr>`;}).join("")}</tbody></table></div>
   <div class="sm" style="padding:10px 14px;color:var(--muted-2)">Why they differ: EIA divides each utility's total 2025 commercial revenue by kWh — it averages every commercial customer (small shops pay more per kWh than a 634 kW site), counts only non-shopping (bundled) customers, and folds in demand and customer charges, which solar mostly does not avoid. The tariff ACOP is the per-kWh charges a 2.5 GWh/yr customer actually saves on today's rates. Source file: <a href="${EIA_URL}" target="_blank" rel="noopener" style="color:var(--primary)">EIA Form 861, 2025 (Sales_Ult_Cust_2025.xlsx)</a>.</div></div>`;}
function v28AcopBuild(t){if(!t||!t.components)return "";const kc={supply:"#1b6ea5",transmission:"#a78bfa",distribution:"#2c8047",rider:"#d4a017"};
  const safe=u=>/^https:\/\//.test(u||"");
  return `<table class="cw-tbl" style="margin-top:8px"><tbody>${t.components.map(c=>`<tr><td style="padding:4px 6px"><span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:${kc[c.kind]||"#8a939c"};margin-right:6px"></span>${safe(c.source_url)?`<a href="${esc(c.source_url)}" target="_blank" rel="noopener" style="color:var(--text)">${esc(c.name)}</a>`:esc(c.name)}${c.effective?`<span class="sm" style="color:var(--muted-2)"> · eff. ${esc(c.effective)}</span>`:""}</td><td style="padding:4px 6px;text-align:right;font-weight:700;white-space:nowrap">${c.c_kwh!=null?Number(c.c_kwh).toFixed(3)+"¢":"—"}</td></tr>`).join("")}
    <tr><td style="padding:5px 6px;font-weight:800">ACOP</td><td style="padding:5px 6px;text-align:right;font-weight:800">${Number(t.acop_c_kwh).toFixed(3)}¢</td></tr></tbody></table>`;}
function renderMajorUtilities(s,body){
  const R=id=>UTILITY_RATES[id]||{};
  const M=UTILITIES.filter(u=>u.st===s&&u.tier==="Major").sort((a,b)=>(b.prim?1:0)-(a.prim?1:0)||(R(b.id).acop||0)-(R(a.id).acop||0));
  if(!M.length){body.innerHTML=`<div class="panel" style="color:var(--muted)">No major utilities catalogued for ${esc(STATE_NAMES[s]||s)} yet.</div>`;return;}
  const S=utilStats(),IX=v28IxByUtil(s),inc=(typeof STATE_INCENTIVES!=="undefined"?STATE_INCENTIVES:[]).filter(r=>r.st===s);
  const ac=M.map(u=>R(u.id).acop).filter(x=>x!=null),avg=ac.length?ac.reduce((a,b)=>a+b,0)/ac.length:null,top=ac.length?M.find(u=>R(u.id).acop===Math.max(...ac)):null;
  const bill=u=>Object.values(BILLS.accts).filter(a=>a.acop_c_kwh!=null&&a.utility&&(a.utility.toLowerCase().includes(u.sh.toLowerCase().split(" (")[0])||a.utility.toLowerCase().includes(u.nm.toLowerCase().split(" ")[0])));
  const prof=u=>UTIL_PROFILES[u.id]||null;
  body.innerHTML=`<div class="note-banner">▸ <div><b>Every major utility in ${esc(STATE_NAMES[s]||s)}: what a CRP customer avoids per kWh, what programs they can stack, how interconnection looks, and what a developer should know.</b>
     ACOP is built from each utility's current tariff sheets for CRP's standard customer (${ACOP_STD}) — supply at the fixed default price plus every per-kWh transmission, distribution and rider charge; demand, customer and tag charges and taxes excluded, same as a bill breakdown. A real bill on Utility Bill Breakdown overrides it for that customer. IX shows CRP's own hosting-capacity screen of the ranked prospects. Verify before quoting.</div></div>
   <div class="kpis">
    <div class="kpi"><div class="lab">Major Utilities</div><div class="val">${M.length}</div><div class="sub">${ac.length} priced from tariffs</div></div>
    <div class="kpi"><div class="lab">Avg. Tariff ACOP</div><div class="val">${avg?(avg*100).toFixed(2)+"¢":"—"}<small>/kWh</small></div><div class="sub">standard 2.5 GWh/yr customer</div></div>
    <div class="kpi"><div class="lab">Highest ACOP</div><div class="val" style="font-size:20px">${top?esc(top.sh):"—"}</div><div class="sub">${top?(R(top.id).acop*100).toFixed(2)+"¢/kWh":""}</div></div>
    <div class="kpi"><div class="lab">State Incentive</div><div class="val" style="font-size:16px">${inc.length?esc(inc[0].prog.split(" (")[0]):"—"}</div><div class="sub">${inc.length?esc(inc[0].cur).slice(0,70):"none on file"}</div></div></div>
   <div class="section-head"><h3>Tariff ACOP vs. EIA average</h3></div>${v28CompareTable(M)}
   ${M.map(u=>{const r=R(u.id),t=r.tariff,P=prof(u),st=S[u.id]||{},ix=IX[u.id],bl=bill(u);const yoy=r.acop&&r.acopPrior?(r.acop-r.acopPrior)/r.acopPrior:null;
     const ixbar=ix&&ix.n?`<div class="ixbar">${[["G","#2c8047"],["Y","#d4a017"],["A","#e8743b"],["N","#8a939c"]].map(([k,c])=>ix[k]?`<i style="width:${ix[k]/ix.n*100}%;background:${c}" title="${IX_LBL[k]?IX_LBL[k][1]:k}: ${ix[k]}"></i>`:"").join("")}</div><div class="sm">${ix.n} ranked prospects screened · ${ix.G||0} green · ${ix.Y||0} yellow · ${ix.A||0} amber · ${(ix.N||0)+(ix["-"]||0)} no data</div>`:`<div class="sm">No CRP screen for this territory yet.</div>`;
     const srcs=[].concat(t&&t.sources||[],P&&P.sources||[]).filter(x=>x&&/^https:\/\//.test(x[1]||""));const seen=new Set();const srcU=srcs.filter(x=>!seen.has(x[1])&&seen.add(x[1]));
     return `<div class="mu-card"><div class="mu-head"><div><div class="nm">${esc(u.sh)}</div><div class="sm">${esc(u.nm)} · ${esc(u.type)} · ${esc(u.iso)} · retail choice: ${esc(u.choice)}${u.parent&&u.parent!=="—"?" · "+esc(u.parent):""}</div>
        <div style="margin-top:6px"><span class="pill">${st.n||0} CRP deals</span> <span class="pill ${st.open?"g":""}">${st.open||0} open</span> ${st.won?`<span class="pill">${st.won} won</span>`:""} ${bl.length?`<span class="pill w">${bl.length} bill${bl.length>1?"s":""} on file · bill ACOP ${(bl.reduce((a,b)=>a+b.acop_c_kwh,0)/bl.length).toFixed(2)}¢</span>`:""}</div></div>
       <div class="mu-acop">${r.acop!=null?`<div class="sm">ACOP · ${esc(r.rateClass||"")}${r.hourly?" · ⏱ hourly default":""}</div><b>${(r.acop*100).toFixed(2)}¢</b><span class="sm">/kWh</span>${yoy!=null?`<div class="sm" style="color:${yoy>0?"var(--bad)":"var(--good)"};font-weight:800">${yoy>0?"▲":"▼"} ${(Math.abs(yoy)*100).toFixed(1)}% vs prior period</div>`:""}<div class="sm">${r.asOf?"effective "+esc(r.asOf):""}${t&&t.confidence?" · "+esc(t.confidence)+" confidence":""}</div>${v28Eia(u.id)?`<div class="sm">EIA 2025 avg: <a href="${EIA_URL}" target="_blank" rel="noopener" style="color:var(--primary)">${v28Eia(u.id).v.toFixed(2)}¢ ↗</a></div>`:""}`:`<div class="sm">ACOP</div><b style="color:var(--warn)">not priced yet</b><div class="sm">assigned to Eric</div>`}</div></div>
      <div class="mu-grid">
       <div class="blk"><h5>ACOP build (¢/kWh)</h5>${t?`${t.threshold_note?`<div class="sm">${esc(t.threshold_note)}</div>`:""}${v28AcopBuild(t)}${t.demand_charges_note?`<div class="sm" style="margin-top:6px">Not in ACOP: ${esc(t.demand_charges_note)}</div>`:""}${t.notes?`<div class="sm" style="margin-top:6px">${esc(t.notes)}</div>`:""}`:`<span class="sm">Tariff research pending.</span>`}</div>
       <div class="blk"><h5>Programs &amp; rebates</h5>${P&&P.programs?esc(P.programs):`<span class="sm">Utility research pending.</span>`}${inc.length?`<div class="sm" style="margin-top:6px">State: ${inc.map(r=>esc(r.prog)).join(" · ")}</div>`:""}</div>
       <div class="blk"><h5>Interconnection feasibility</h5>${ixbar}${P&&P.ix?`<div style="margin-top:6px">${esc(P.ix)}</div>`:""}</div>
       <div class="blk"><h5>Developer considerations</h5>${P&&P.considerations?esc(P.considerations):`<span class="sm">Utility research pending.</span>`}</div></div>
      <div class="mu-src">Sources: ${srcU.map(([tt,l])=>`<a href="${esc(l)}" target="_blank" rel="noopener">${esc(tt)}</a>`).join(" · ")||"—"}${P&&P.confidence?` · profile confidence: ${esc(P.confidence)}`:""}</div></div>`;}).join("")}`;}
const _renderTabV28=renderTab;renderTab=function(s,tab){if(tab==="majutil"){clearMaps();return renderMajorUtilities(s,document.getElementById("tabBody"));}return _renderTabV28(s,tab);};
const _renderStateV28=renderState;renderState=function(s){_renderStateV28(s);
  crumbEl.textContent=crumbEl.textContent.replace("Target Markets","Market Breakdowns");
  const tabs=document.getElementById("stateTabs");if(!tabs)return;const n=UTILITIES.filter(u=>u.st===s&&u.tier==="Major").length;
  tabs.querySelectorAll(".tab").forEach(x=>x.classList.remove("active"));
  const t=document.createElement("div");t.className="tab active";t.dataset.tab="majutil";t.innerHTML=`<span class="dot" style="background:var(--warn)"></span>Major Utilities<span class="cnt">${n}</span>`;
  t.onclick=()=>{clearMaps();tabs.querySelectorAll(".tab").forEach(x=>x.classList.remove("active"));t.classList.add("active");renderTab(s,"majutil");};
  tabs.insertBefore(t,tabs.firstChild);clearMaps();renderTab(s,"majutil");};

/* ---------- 9. Route: new views, interactive styling, CRM action buttons ---------- */
const V28_INT=v=>v==="proposalgen"||v==="crm-bills"||v==="pricing"||/^bill:/.test(v);
function v28Bar(html){const b=document.createElement("div");b.className="v28-bar";b.innerHTML=html;content.insertBefore(b,content.firstChild);return b;}
function v28Post(v){const main=document.querySelector("main.main");if(main)main.classList.toggle("crp-int-view",V28_INT(v));
  if(V28_INT(v)&&v!=="proposalgen"&&!content.querySelector(".int-ribbon")){const r=document.createElement("div");r.className="int-ribbon";
    r.innerHTML=v==="pricing"?`⚡ <div><b>Interactive.</b> Upload project budgets here (or from the Proposal Generator) — their $/W builds the cost trend below. Proposals generated through the pipeline log their PPA rate and IRR.</div>`
      :`⚡ <div><b>Interactive tool.</b> Upload bills and Claude builds the breakdown. To go straight on to a proposal, use the <a style="cursor:pointer;color:var(--crp-orange-text);font-weight:800" onclick="route('proposalgen')">Proposal Generator ›</a></div>`;
    content.insertBefore(r,content.firstChild);}
  const edits=Object.values(V28CRM.edits);const nNew=edits.filter(e=>e.isNew).length,nEd=edits.length-nNew;
  if(v==="crm-deals"){const b=v28Bar(`<button class="btn" id="v28nd">＋ New deal</button><span class="sm">${nNew||nEd?`${nNew} added · ${nEd} edited in the hub (HubSpot snapshot unchanged)`:"Add or edit deals here — changes are shared with the team instantly."}</span>`);b.querySelector("#v28nd").onclick=()=>v28DealForm();}
  if(/^crmdeal:/.test(v)){const id=v.slice(8),d=CRM.dealById[id];if(d){const back=content.querySelector("button[data-goto='crm-deals']");const btn=document.createElement("button");btn.className="btn sm";btn.style.marginLeft="8px";btn.textContent="✎ Edit deal";btn.onclick=()=>v28DealForm(id);
      const bb=document.createElement("button");bb.className="btn sm ghost";bb.style.marginLeft="8px";bb.textContent="＋ Budget";bb.onclick=()=>v28BudgetForm({deal_id:id,project:d.nm,kw:d.kw,app:d.app});
      if(back){back.after(btn);btn.after(bb);}if(d.hubNew||d.hubEdited){const n=document.createElement("div");n.className="note-banner";n.innerHTML=`▸ <div>${d.hubNew?"Added in the hub":"Edited in the hub"} — not in HubSpot. ${d.hubNote?"Note: "+esc(d.hubNote):""}</div>`;content.insertBefore(n,content.children[1]||null);}}}
  if(v==="roi"){const M=V28CRM.meta;const vals=Object.values(M);const b=v28Bar(`<button class="btn" id="v28np">＋ New partner</button><span class="sm">Onboarded ${vals.filter(m=>m.onboarded).length} · agreements executed ${vals.filter(m=>m.agreement).length} (${vals.filter(m=>m.agreementFile).length} on file) · next steps due ${vals.filter(m=>m.nextStepDue&&m.nextStepDue<=v28Today()).length}</span>`);b.querySelector("#v28np").onclick=()=>v28PartnerForm();
    content.querySelectorAll("tr[data-goto^='partner:']").forEach(tr=>{const m=v28Meta(tr.dataset.goto.slice(8));const c=tr.querySelector("td");if(c&&(m.onboarded||m.agreement))c.insertAdjacentHTML("beforeend",`${m.onboarded?'<span class="pchip y">onboarded</span>':""}${m.agreement?'<span class="pchip y">agreement</span>':""}`);});}
  if(/^partner:/.test(v)){const p=PARTNER_BY_KEY[v.slice(8)];if(p){const back=content.querySelector("button[data-goto='roi']");const btn=document.createElement("button");btn.className="btn sm";btn.style.marginLeft="8px";btn.textContent="✎ Edit partner";btn.onclick=()=>v28PartnerForm(p.key);if(back)back.after(btn);
      const k=content.querySelector(".kpis");if(k){k.insertAdjacentHTML("afterend",v28PartnerPanel(p));v28WirePartnerPanel(p);}}}
  if(v==="crm-companies"){const b=v28Bar(`<button class="btn" id="v28nc">＋ New company</button>`);b.querySelector("#v28nc").onclick=()=>v28CompanyForm();}
  if(/^crmco:/.test(v)){const id=v.slice(6);const back=content.querySelector("button[data-goto]");if(back&&CRM.coById[id]){const btn=document.createElement("button");btn.className="btn sm";btn.style.marginLeft="8px";btn.textContent="✎ Edit company";btn.onclick=()=>v28CompanyForm(id);back.after(btn);}}
  if(v==="pricing"){content.insertAdjacentHTML("beforeend",v28BudgetPanel());wireGoto();}
  if(v==="archive"){v28Bar(`<button class="btn" onclick="v28BudgetForm()">＋ Upload budget</button><button class="btn ghost" onclick="route('proposalgen')">Proposal Generator ›</button>`);}
  if(v==="crm-utilities"){const maj=UTILITIES.filter(u=>u.tier==="Major"),got=maj.filter(u=>UTILITY_RATES[u.id].acop!=null),miss=maj.filter(u=>UTILITY_RATES[u.id].acop==null);const n=document.createElement("div");n.className="note-banner";
    n.innerHTML=`▸ <div><b>ACOP = tariff-sheet build for CRP's standard customer (${ACOP_STD}), ${got.length} of ${maj.length} major utilities.</b> Same method as a bill breakdown (Playbook §3): supply at the fixed default price plus every per-kWh transmission, distribution and rider charge; demand, customer and tag charges and taxes excluded. ⏱ = this class's default supply is hourly-priced (see the utility card). Small munis/co-ops are left blank until a deal comes up. ${miss.length?`<details style="margin-top:6px"><summary style="cursor:pointer;font-weight:800">Major utilities still unpriced · ${miss.length} (assigned to Eric)</summary><div class="sm" style="margin-top:6px;line-height:1.8">${miss.map(g=>`<span class="pill" style="margin:2px">${esc(g.st)} · ${esc(g.sh)}</span>`).join(" ")}</div></details>`:""}</div>`;
    content.insertBefore(n,content.firstChild);const lf=document.createElement("div");const LS=(LOAD_FACTORS.segments||[]).filter(x=>x.lf);
    lf.innerHTML=`<details class="panel" style="margin-bottom:16px"><summary style="cursor:pointer;font-weight:800">Load factor by business type → estimated peak kW (replaces the flat 45%)</summary><div class="sm" style="margin:6px 0">Peak kW = annual kWh ÷ (load factor × 8,760). Screening values — a prospect's 12 months of bills (max billed kW) or interval data always win. Electric heating roughly halves the load factor.</div><div class="cw-scroll"><table class="cw-tbl"><thead><tr><th>Business type</th><th>Load factor</th><th>Range</th><th>Peak kW @ 1 GWh</th><th>@ 2.5 GWh</th><th>@ 5 GWh</th><th>@ 10 GWh</th><th>Source</th></tr></thead><tbody>${LS.map(x=>`<tr><td class="nm">${esc(x.segment)}</td><td style="font-weight:800">${Math.round(x.lf*100)}%</td><td class="sm">${x.lf_low!=null?Math.round(x.lf_low*100)+"–"+Math.round(x.lf_high*100)+"%":""}</td>${[1,2.5,5,10].map(g=>`<td>${Math.round(g*1e6/(x.lf*8760)).toLocaleString()}</td>`).join("")}<td class="sm">${(x.sources||[]).filter(s=>/^https:\/\//.test(s[1]||"")).slice(0,2).map(s=>`<a href="${esc(s[1])}" target="_blank" rel="noopener" style="color:var(--primary)">${esc(s[0]).slice(0,40)}</a>`).join("<br>")}</td></tr>`).join("")}</tbody></table></div></details>`;
    n.after(lf);const cw=document.createElement("div");cw.innerHTML=`<div class="section-head"><h3>Major utilities · tariff ACOP vs. EIA-861 average</h3></div>${v28CompareTable(maj.slice().sort((a,b)=>a.st.localeCompare(b.st)||a.sh.localeCompare(b.sh)))}`;lf.after(cw);}
  if(/^state:/.test(v)){content.querySelectorAll(".btn").forEach(b=>{const t=b.textContent.trim();const s=v.slice(6);
    if(t==="+ Add Partner")b.onclick=()=>v28PartnerForm(null,{states:s});if(t==="+ Add Opportunity")b.onclick=()=>v28DealForm(null,{st:s,status:"Open"});});}
  v28DecorateAll();}
const _routeV28=route;route=function(v){
  if(v==="proposalgen"){clearMaps();setActive(v);_view=v;renderProposalGen();window.scrollTo(0,0);v28Post(v);return;}
  _routeV28(v);v28Post(v);};
/* state-page buttons render inside tabs after the route: re-wire on tab clicks */
document.getElementById("content").addEventListener("click",e=>{const b=e.target.closest&&e.target.closest(".btn");if(!b||!/^state:/.test(_view||""))return;const t=b.textContent.trim(),s=_view.slice(6);
  if(t==="+ Add Partner"){e.stopPropagation();v28PartnerForm(null,{states:s});}else if(t==="+ Add Opportunity"){e.stopPropagation();v28DealForm(null,{st:s,status:"Open"});}},true);
v28DecorateAll();

/* ---------- 10. Team (Miles 2026-12-01): Justin's title · Eric S. removed · Eric G.: NY hosting-capacity access ---------- */
(function(){if(typeof TEAM_MEMBERS==="undefined")return;
  if(TEAM_MEMBERS.justin)TEAM_MEMBERS.justin.role="Product and Design Specialist";
  delete TEAM_MEMBERS.erics;if(typeof MEMBER_ORDER!=="undefined"){const i=MEMBER_ORDER.indexOf("erics");if(i>=0)MEMBER_ORDER.splice(i,1);}
  if(TEAM_MEMBERS.eric)TEAM_MEMBERS.eric.tasks.push(Object.assign(TK("Apply for / get access to the NY utility hosting capacity maps","Market Research","todo","2026-12-12","high",null),
    {aid:"ny-hcm-access",auto:true,hand:"NY's six utilities publish hosting-capacity maps through the Joint Utilities of New York (jointutilitiesofny.org → Hosting Capacity); some (e.g. National Grid, NYSEG/RG&E) need a free account or access request. Register for each, keep the logins in the team password store, and tell Claude when access works so the NY interconnection screen of the ranked prospects can use the full feeder data."}));
  if(typeof buildTeamNav==="function")buildTeamNav();})();

/* ---------- 11. Map pop-ups: kW DC · application · address · est. COD (missing → fill in on Edits) ---------- */
function v28Fix(id){return (typeof tkGet==="function"?tkGet("dealfix",id):{})||{};}
function v28ProjPopup(d){const f=v28Fix(d.id);const miss=[];
  const kw=d.kw?Math.round(d.kw).toLocaleString()+" kW DC":(miss.push("size"),null);
  const app=f.app||(d.app&&d.app!=="Unknown"?d.app:null)||(miss.push("application"),null);
  const addr=f.addr||(d.addr&&!/^(not given|don't have yet|unknown)$/i.test(d.addr)?d.addr:null)||(miss.push("address"),null);
  const cod=f.cod?new Date(f.cod+"-01T00:00:00").toLocaleDateString("en-US",{month:"short",year:"numeric"}):(miss.push("est. COD"),null);
  const row=(l,v)=>`<div style="display:flex;justify-content:space-between;gap:12px;font-size:12px"><span style="color:#5c656f">${l}</span><b>${v==null?'<span style="color:#c0392b">missing</span>':esc(v)}</b></div>`;
  return `<b>${esc(d.nm)}</b>${row("Project size",kw)}${row("Application",app)}${row("Site address",addr)}${row("Est. COD",cod)}${miss.length?`<div style="margin-top:4px;font-size:11px"><a onclick="route('dealvalues')" style="cursor:pointer;color:#14649c;font-weight:700">Fill in on Edits ›</a></div>`:""}`;}
const _buildMapV28=buildMap;buildMap=function(id,center,zoom,pins,fit){
  if(id==="natMap"||id==="projectMap"){const P=allProjects();pins=(pins||[]).map(p=>{const pr=P.find(x=>x.nm===p.label&&x.crmId);const d=pr&&CRM.dealById[pr.crmId];return d?Object.assign({},p,{label:v28ProjPopup(d),sub:""}):p;});
    const r=_buildMapV28(id,center,zoom,pins,fit);return r;}
  return _buildMapV28(id,center,zoom,pins,fit);};
function v28MapMissing(){return allProjects().map(p=>p.crmId&&CRM.dealById[p.crmId]).filter(Boolean).filter((d,i,a)=>a.indexOf(d)===i).filter(d=>{const f=v28Fix(d.id);
  return !d.kw||!(f.app||(d.app&&d.app!=="Unknown"))||!(f.addr||(d.addr&&!/^(not given|don't have yet|unknown)$/i.test(d.addr)))||!f.cod;});}
const _renderDVV28=renderDealValues;renderDealValues=function(){_renderDVV28();titleEl.textContent="Edits";crumbEl.textContent="CRM";
  const M=v28MapMissing();const box=document.createElement("div");box.className="panel";box.style.marginBottom="16px";
  box.innerHTML=`<h4 style="margin:0 0 4px">Map details — signed & built projects · ${M.length} missing something</h4><div class="sm" style="margin-bottom:8px">Clicking a project dot on the National Footprint map shows size, application, address and estimated COD. Fill the blanks here (saves automatically, shared with the team).</div>
   ${M.length?`<div class="cw-scroll"><table class="cw-tbl"><thead><tr><th>Project</th><th>kW DC</th><th>Application</th><th>Site address</th><th>Est. COD</th></tr></thead><tbody>${M.map(d=>{const f=v28Fix(d.id);return `<tr><td><div class="nm">${esc(d.nm)}</div><div class="sm">${esc(d.st||"")} · ${esc(d.status)}</div></td>
     <td>${d.kw?Math.round(d.kw).toLocaleString():`<input type="text" inputmode="decimal" data-tk="dealfix|${d.id}|kw" placeholder="kW" style="width:70px">`}</td>
     <td>${(f.app||(d.app&&d.app!=="Unknown"))&&!f._appEdit?esc(f.app||d.app):`<select data-tk="dealfix|${d.id}|app"><option value="">—</option><option>Roof</option><option>Ground</option><option>Canopy</option><option>Roof + Ground</option><option>Roof + Canopy</option><option>Ground + Canopy</option></select>`}</td>
     <td>${d.addr&&!/^(not given|don't have yet|unknown)$/i.test(d.addr)?esc(d.addr):`<input type="text" data-tk="dealfix|${d.id}|addr" placeholder="Street, city, state" style="width:220px">`}</td>
     <td><input type="month" data-tk="dealfix|${d.id}|cod" style="width:140px"></td></tr>`;}).join("")}</tbody></table></div>`:`<div class="sm">Every project on the map has all four details.</div>`}`;
  const head=content.querySelector(".cw-head");if(head)head.after(box);else content.insertBefore(box,content.firstChild);
  if(typeof tkWire==="function")tkWire(box);if(typeof tkApplyDom==="function")tkApplyDom();};

/* ---------- 12. Prime Roof Candidates (Miles 2026-12-01): highest value per kWh (tariff ACOP + state incentive) × large roof, multi-roof flagged ---------- */
const PRIME_MIN=25,STRONG_MIN=20,PRIME_ROOF=100000;
function v28IncC(st){return (typeof STATE_INCENTIVES!=="undefined"?STATE_INCENTIVES:[]).filter(r=>r.st===st).reduce((a,r)=>a+(r.mwh||0)/10,0);}
function v28Prime(){if(v28Prime._c)return v28Prime._c;if(typeof RANKED==="undefined")return {prime:[],strong:[]};const ci=k=>RANKED_COLS.indexOf(k);const all=[];
  Object.keys(RANKED).forEach(st=>RANKED[st].forEach(r=>{const nm=r[ci("util")];const u=V28_RT_ALIAS[st+"|"+nm]||(UTILITIES.find(x=>x.st===st&&x.tier==="Major"&&x.sh===nm)||{}).id;const R=u&&UTILITY_RATES[u];
    if(!R||R.acop==null)return;const acop=R.acop*100,inc=v28IncC(st);all.push({st,rank:r[ci("rank")],nm:r[ci("nm")],parent:r[ci("parent")],addr:r[ci("addr")],city:r[ci("city")],util:nm,uid:u,acop,inc,v:acop+inc,sq:r[ci("sqft")],conf:r[ci("conf")],kwh:r[ci("kwh")],flag:r[ci("flag")],seg:r[ci("seg")],camp:r[ci("camp")],key:"rt-"+st+"-"+r[ci("rank")]});}));
  const pool=all.filter(o=>o.v>=PRIME_MIN&&!o.flag),par={};pool.forEach(o=>{if(o.parent)(par[o.parent]=par[o.parent]||[]).push(o);});
  pool.forEach(o=>{o.sites=o.parent&&par[o.parent]?par[o.parent].length:1;});
  const roofOK=o=>o.sq>=PRIME_ROOF&&o.conf!=="Not found";
  const prime=pool.filter(o=>roofOK(o)||(o.sites>1&&!o.conf&&o.kwh>=2.5e6)).sort((a,b)=>(roofOK(b)?1:0)-(roofOK(a)?1:0)||b.v-a.v||(b.sq||0)-(a.sq||0));
  prime.forEach(o=>o.why=roofOK(o)?"roof confirmed":"multi-site · roof to confirm");
  const strong=all.filter(o=>o.v>=STRONG_MIN&&o.v<PRIME_MIN&&!o.flag&&roofOK(o)).sort((a,b)=>b.v-a.v||b.sq-a.sq);
  return v28Prime._c={prime,strong,all};}
function renderPrime(){crumbEl.textContent="Command";titleEl.textContent="Prime Roof Candidates";if(typeof cwCss==="function")cwCss();
  const {prime,strong}=v28Prime();const P=[...prime,...strong];const ixl=o=>{const v=(typeof IX_ALL!=="undefined"&&IX_ALL[o.key])||"";const k=v.split("|")[0];return k&&IX_LBL[k]?`<span class="pill ${IX_LBL[k][0]}" style="font-size:10px">${IX_LBL[k][1]}</span>`:"";};
  const row=(o,tier)=>`<tr><td><label style="display:flex;gap:6px;align-items:center"><input type="checkbox" data-tk="prime|${o.key}|engaged"> <span class="sm" data-tkstamp="prime|${o.key}"></span></label></td>
    <td><div class="nm">${esc(o.nm)}</div><div class="sm">${esc(o.parent&&o.parent!==o.nm?o.parent+" · ":"")}${esc(o.addr||"")}, ${esc(o.city||"")} ${esc(o.st)} · rank ${o.rank}</div></td>
    <td>${esc(o.util)}</td><td style="font-weight:800">${o.v.toFixed(1)}¢</td><td class="sm">${o.acop.toFixed(1)}¢ + ${o.inc.toFixed(1)}¢</td>
    <td>${o.sq?Math.round(o.sq).toLocaleString()+" sf":"<span class='sm'>to research</span>"}<div class="sm">${esc(o.conf||"")}</div></td><td>${o.kwh?(o.kwh/1e6).toFixed(1)+" GWh":"—"}</td>
    <td>${o.sites>1?`<span class="pill w">${o.sites} roofs</span>`:""}</td><td>${ixl(o)}</td><td class="sm">${tier}${o.why?" · "+o.why:""}</td></tr>`;
  content.innerHTML=`<div class="note-banner">▸ <div><b>Where a CRP rooftop is worth the most — Miles's personal outreach list.</b> Value per kWh = the utility's tariff ACOP (CRP standard customer) + the state incentive converted to ¢/kWh (State Incentives page). <b>Prime</b> = ≥${PRIME_MIN}¢/kWh and a confirmed roof ≥${(PRIME_ROOF/1000)}k sq ft, or a multi-site company in those territories whose roofs aren't measured yet. <b>Strong</b> = ${STRONG_MIN}–${PRIME_MIN}¢ with a confirmed ≥${PRIME_ROOF/1000}k sq ft roof. Closed / moved / office-suite sites are excluded. Tick when you've reached out (shared with the team).</div></div>
   <div class="kpis"><div class="kpi"><div class="lab">Prime</div><div class="val">${prime.length}</div><div class="sub">${[...new Set(prime.map(o=>o.st+" "+o.util))].join(" · ")}</div></div>
    <div class="kpi"><div class="lab">Strong</div><div class="val">${strong.length}</div><div class="sub">${[...new Set(strong.map(o=>o.st+" "+o.util))].slice(0,6).join(" · ")}</div></div>
    <div class="kpi"><div class="lab">Multi-roof companies</div><div class="val">${new Set(prime.filter(o=>o.sites>1).map(o=>o.parent)).size}</div><div class="sub">in prime territories</div></div>
    <div class="kpi"><div class="lab">Reached out</div><div class="val" id="primeDone">—</div><div class="sub">of ${P.length}</div></div></div>
   <div class="panel" style="padding:0"><div class="cw-scroll"><table class="cw-tbl"><thead><tr><th>Reached</th><th>Site</th><th>Utility</th><th>Value</th><th>ACOP + incentive</th><th>Roof</th><th>Est. usage</th><th>Multi-roof</th><th>IX</th><th>Tier</th></tr></thead><tbody>
    ${prime.map(o=>row(o,"Prime")).join("")}${strong.map(o=>row(o,"Strong")).join("")}</tbody></table></div></div>`;
  if(typeof tkWire==="function")tkWire(content);if(typeof tkApplyDom==="function")tkApplyDom();
  const d=document.getElementById("primeDone");if(d)d.textContent=P.filter(o=>tkGet("prime",o.key).engaged).length;}
(function(){const nav=document.getElementById("nav");const ov=nav&&nav.querySelector('.nav-item[data-view="overview"]');if(!ov)return;const n=ov.cloneNode(true);n.dataset.view="prime";n.classList.remove("active");
  n.innerHTML=`<span class="dot" style="background:var(--crp-coral)"></span>Prime Roof Candidates`;n.onclick=()=>route("prime");ov.after(n);
  const {prime,strong}=v28Prime();if(TEAM_MEMBERS.miles)TEAM_MEMBERS.miles.tasks.push(Object.assign(TK(`Prime Roof Candidates: personally reach out to ${prime.length} prime sites (+${strong.length} strong)`,"Marketing / Outreach","todo","2026-12-31","high","prime"),{aid:"prime-roofs",auto:true,hand:"Highest value per kWh (tariff ACOP + state incentive ≥ 25¢) with a big roof, or a multi-roof company there. Tick each site on the Prime Roof Candidates page as you reach out."}));})();
const _routeV28b=route;route=function(v){if(v==="prime"){clearMaps();setActive(v);_view=v;renderPrime();window.scrollTo(0,0);v28Post(v);return;}_routeV28b(v);};

/* ---------- 13. Logo (Miles 2026-12-01): stored in the hub's own asset store via a one-time upload; wordmark fallback ---------- */
(function(){const brand=document.querySelector(".brand");if(!brand)return;
  const svg=brand.querySelector("svg.crlogo,svg");const box=document.createElement("div");box.id="v28Logo";box.style.cssText="position:relative;width:100%;display:flex;flex-direction:column;align-items:center";
  box.innerHTML=`<div id="v28Word" style="font-weight:800;letter-spacing:1.5px;font-size:22px;line-height:1"><span style="color:#14649c">CORAL</span><span style="color:#e3b47c">REEF</span></div>
    <img id="v28LogoImg" alt="Coral Reef Partners" style="display:none;max-width:170px;max-height:96px;width:auto;height:auto">
    <label id="v28LogoUp" style="display:none;position:absolute;top:-8px;right:-6px;font-size:10px;cursor:pointer;color:var(--muted-2);background:var(--surface-2);border:1px solid var(--border);border-radius:8px;padding:1px 6px" title="Upload the CRP logo (PNG/SVG) — shown to everyone">↑ logo<input type="file" accept=".png,.svg,.jpg,.jpeg,.webp" style="display:none"></label>`;
  if(svg)svg.replaceWith(box);else brand.insertBefore(box,brand.firstChild);
  const show=url=>{if(!url||!/^(https:\/\/|\/_blob\/)/.test(url))return;const img=document.getElementById("v28LogoImg");img.src=url;img.style.display="block";document.getElementById("v28Word").style.display="none";};
  v28.onReady(async()=>{const db=v28.db;if(!db)return;
    try{const d=await db.collection("settings").doc("brand").get();const v=d&&(typeof d.data==="function"?d.data():d);if(v&&v.logoUrl)show(v.logoUrl);}catch(e){}
    if(v28.assets){const up=document.getElementById("v28LogoUp");up.style.display="block";up.querySelector("input").onchange=async e=>{const f=e.target.files[0];if(!f)return;
      try{toast("Uploading logo…");const a=await v28.assets.upload(f);await db.collection("settings").doc("brand").set({logoUrl:a.url,logoId:a.id,name:f.name,at:new Date().toISOString()});show(a.url);toast("Logo saved for everyone");}catch(err){toast("Logo upload failed ("+(err&&err.code||"error")+")");}};}});})();
