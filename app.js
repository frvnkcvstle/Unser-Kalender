{
const CFG=window.APP_CONFIG||{};
const CATS=['Markt','Kreativ','Fest','Ausstellung','Bühne','Musik'];
const LBL={Markt:'Märkte',Kreativ:'Kreativmärkte',Fest:'Feste',Ausstellung:'Ausstellungen',Bühne:'Bühne & Shows',Musik:'Musik',Eigene:'Eigene Idee'};
const MON=['Januar','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'];
const WD=['So','Mo','Di','Mi','Do','Fr','Sa'];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safeUrl=u=>/^https:\/\//.test(u||'')?u:'';
const iso=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const parse=s=>{const[y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d)};
const add=(d,n)=>{const x=new Date(d);x.setDate(x.getDate()+n);return x};
const today=new Date();today.setHours(0,0,0,0);
const $=id=>document.getElementById(id);
const hash=s=>{let h=5381;for(const c of s)h=(h*33^c.codePointAt(0))>>>0;return h.toString(36)};
const store={get(k,f){try{const v=localStorage.getItem(k);return v?JSON.parse(v):f}catch(e){return f}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};

const prefs=store.get('wz-prefs',{});
const st={cats:new Set(prefs.cats||CATS),km:prefs.km||100,month:new Date(today.getFullYear(),today.getMonth(),1),from:today,to:today,q:'today'};
let EV=[];
let PL=new Map(store.get('wz-plans',[]).map(p=>[p.id,p]));

const savePrefs=()=>store.set('wz-prefs',{cats:[...st.cats],km:st.km});
const savePlans=()=>store.set('wz-plans',[...PL.values()]);
const visible=()=>EV.filter(e=>st.cats.has(e.cat)&&(e.km??0)<=st.km);
const onDay=(e,ds)=>ds>=e.d&&ds<=(e.e||e.d);
const toast=msg=>{const t=$('toast');t.textContent=msg;t.classList.add('on');clearTimeout(toast.h);toast.h=setTimeout(()=>t.classList.remove('on'),2600)};
const fmtDay=d=>`${WD[d.getDay()]}, ${d.getDate()}. ${MON[d.getMonth()]}`;
const short=s=>{const d=parse(s);return `${d.getDate()}.${d.getMonth()+1}.`};

if(CFG.title){$('apptitle').textContent=CFG.title;document.title=CFG.title}

/* ---------- rendering ---------- */
function evRow(e,{showDate=false}={}){
  const liked=PL.has(e.id),u=safeUrl(e.url);
  const where=[e.venue,e.city&&e.city!=='Leipzig'?e.city:'',e.price].filter(Boolean).map(esc).join(' · ');
  const end=e.e?` · bis ${short(e.e)}`:'';
  const when=showDate?short(e.d):esc(e.t||'ganzt.');
  const sub=showDate?(e.t?esc(e.t):'ganztags'):(e.km?esc(e.km)+' km':'Leipzig');
  return `<div class="ev" data-id="${esc(e.id)}">
    <div class="tm">${when}<small>${sub}</small></div>
    <div><h3>${u?`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(e.title)}</a>`:esc(e.title)}</h3>
      <p><span class="tag ${esc(e.cat)}">${esc(LBL[e.cat]||e.cat)}</span>${where}${end}</p>
      ${e.note?`<p class="note">${esc(e.note)}</p>`:''}</div>
    <div class="acts">
      <button class="heart" data-act="like" aria-pressed="${liked}" aria-label="${liked?'Nicht mehr merken':'Merken'}">${liked?'♥':'♡'}</button>
      <button data-act="ics" aria-label="In den Kalender">📅</button>
      <button data-act="share" aria-label="Teilen">↗</button>
    </div></div>`;
}
function renderCats(){$('cats').innerHTML=CATS.map(c=>`<button data-c="${c}" aria-pressed="${st.cats.has(c)}">${LBL[c]}</button>`).join('')}
function renderGrid(){
  const m=st.month,mo=m.getMonth();
  $('mname').textContent=`${MON[mo]} ${m.getFullYear()}`;
  const start=add(m,-((m.getDay()+6)%7)),vis=visible(),plans=[...PL.values()];
  let h=['Mo','Di','Mi','Do','Fr','Sa','So'].map(d=>`<div class="dow">${d}</div>`).join('');
  for(let i=0;i<42;i++){
    const d=add(start,i),ds=iso(d),n=vis.filter(e=>onDay(e,ds)).length,liked=plans.some(p=>onDay(p,ds));
    const sel=ds>=iso(st.from)&&ds<=iso(st.to);
    const cls=['day',d.getMonth()!==mo?'out':'',d<today?'past':'',ds===iso(today)?'today':''].join(' ');
    h+=`<button class="${cls}" data-d="${ds}" aria-pressed="${sel}" aria-label="${d.getDate()}. ${MON[d.getMonth()]}, ${n} Angebote${liked?', gemerkt':''}">${liked?'<span class="h">♥</span>':''}${d.getDate()}${n?`<i style="--n:${Math.min(n,8)}"></i>`:'<small>&nbsp;</small>'}</button>`;
  }
  $('grid').innerHTML=h;
}
function renderList(){
  const vis=visible(),f=iso(st.from),t=iso(st.to);
  const titles={today:'Heute',tomorrow:'Morgen',weekend:'Wochenende',week:'Die nächsten 7 Tage'};
  $('ltitle').textContent=titles[st.q]||fmtDay(st.from);
  let html='',total=0;
  for(let d=new Date(st.from);iso(d)<=t;d=add(d,1)){
    const ds=iso(d);
    const list=vis.filter(e=>onDay(e,ds)).sort((a,b)=>(a.t||'99').localeCompare(b.t||'99')||((a.km||0)-(b.km||0)));
    total+=list.length;
    if(f!==t)html+=`<div class="dgrp">${fmtDay(d)}</div>`;
    html+=list.length?list.map(e=>evRow(e)).join(''):(f!==t?'<p class="empty">Nichts gefunden.</p>':'');
  }
  if(f===t&&!total)html='<p class="empty">Für diesen Tag ist (noch) nichts eingetragen.</p>';
  $('items').innerHTML=html;
  $('lsub').textContent=`${total} Angebote · bis ${st.km} km`;
}
function renderPlans(){
  const all=[...PL.values()].sort((a,b)=>a.d.localeCompare(b.d)||(a.t||'99').localeCompare(b.t||'99'));
  const up=all.filter(p=>(p.e||p.d)>=iso(today)),past=all.filter(p=>(p.e||p.d)<iso(today));
  const c=$('pcount');c.textContent=up.length;c.hidden=!up.length;
  let h='',lastM='';
  for(const p of up){const d=parse(p.d),m=`${MON[d.getMonth()]} ${d.getFullYear()}`;if(m!==lastM){h+=`<div class="dgrp">${m}</div>`;lastM=m}h+=evRow(p,{showDate:true})}
  if(!up.length)h='<p class="empty">Noch nichts gemerkt. Tippt bei „Entdecken“ auf ♡ oder tragt eine eigene Idee ein.</p>';
  if(past.length)h+='<div class="dgrp">Schon erlebt</div>'+past.reverse().map(p=>evRow(p,{showDate:true})).join('');
  $('plans').innerHTML=h;
}
function setRange(q,from,to){
  st.q=q;st.from=from;st.to=to;st.month=new Date(from.getFullYear(),from.getMonth(),1);
  document.querySelectorAll('#quick button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.q===q));
  renderGrid();renderList();
}
function quick(q){
  if(q==='today')return setRange(q,today,today);
  if(q==='tomorrow'){const t=add(today,1);return setRange(q,t,t)}
  if(q==='week')return setRange(q,today,add(today,6));
  if(q==='weekend'){const wd=today.getDay();let sat=add(today,(6-wd+7)%7);if(wd===0)sat=add(today,-1);const fr=add(sat,-1);return setRange(q,fr<today?today:fr,add(sat,1))}
}
const all=()=>{renderGrid();renderList();renderPlans()};

/* ---------- iCalendar (eigene Ideen; Events haben fertige Dateien unter ics/) ---------- */
const icsEsc=s=>String(s||'').replace(/\\/g,'\\\\').replace(/;/g,'\\;').replace(/,/g,'\\,').replace(/\n/g,'\\n');
function ics(e){
  const ymd=s=>s.replace(/-/g,''),f2=n=>String(n).padStart(2,'0');
  let ds,de;
  if(e.t){const[h,m]=e.t.split(':').map(Number);const s=parse(e.d);s.setHours(h,m);const en=new Date(s.getTime()+2*3600e3);const f=x=>`${ymd(iso(x))}T${f2(x.getHours())}${f2(x.getMinutes())}00`;ds=`DTSTART;TZID=Europe/Berlin:${f(s)}`;de=`DTEND;TZID=Europe/Berlin:${f(en)}`}
  else{ds=`DTSTART;VALUE=DATE:${ymd(e.d)}`;de=`DTEND;VALUE=DATE:${ymd(iso(add(parse(e.e||e.d),1)))}`}
  const stamp=new Date().toISOString().replace(/[-:]/g,'').replace(/\.\d+/,'');
  const loc=[e.venue,e.city].filter(Boolean).join(', '),desc=[e.price,e.note,e.url].filter(Boolean).join('\n');
  return['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Unsere Unternehmungen//DE',
    'BEGIN:VTIMEZONE','TZID:Europe/Berlin','BEGIN:DAYLIGHT','TZOFFSETFROM:+0100','TZOFFSETTO:+0200','TZNAME:CEST','DTSTART:19700329T020000','RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU','END:DAYLIGHT','BEGIN:STANDARD','TZOFFSETFROM:+0200','TZOFFSETTO:+0100','TZNAME:CET','DTSTART:19701025T030000','RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU','END:STANDARD','END:VTIMEZONE',
    'BEGIN:VEVENT',`UID:${e.id}@unsere-unternehmungen`,`DTSTAMP:${stamp}`,ds,de,'SUMMARY:'+icsEsc(e.title),
    loc?'LOCATION:'+icsEsc(loc):'',desc?'DESCRIPTION:'+icsEsc(desc):'',
    'BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:Erinnerung',e.t?'TRIGGER:-PT3H':'TRIGGER:-PT6H','END:VALARM','END:VEVENT','END:VCALENDAR'].filter(Boolean).join('\r\n');
}
function toCalendar(e){
  const a=document.createElement('a');
  if(e.src!=='eigen'&&e.id){a.href='ics/'+encodeURIComponent(e.id)+'.ics'}
  else{a.href=URL.createObjectURL(new Blob([ics(e)],{type:'text/calendar'}));a.download=(e.title||'Termin').replace(/[^\p{L}\p{N} _-]/gu,'').slice(0,60)+'.ics';setTimeout(()=>URL.revokeObjectURL(a.href),60000)}
  document.body.appendChild(a);a.click();a.remove();
}
async function share(e){
  const d=parse(e.d),when=`${WD[d.getDay()]}, ${d.getDate()}. ${MON[d.getMonth()]}${e.t?' um '+e.t:''}`;
  const text=`Lust? ${e.title} – ${when}${e.venue?', '+e.venue:''}${e.city&&e.city!=='Leipzig'?' ('+e.city+')':''}`;
  const data={title:e.title,text};if(safeUrl(e.url))data.url=e.url;
  if(navigator.share){try{await navigator.share(data)}catch(err){}return}
  try{await navigator.clipboard.writeText(text+(data.url?'\n'+data.url:''));toast('In die Zwischenablage kopiert')}catch(err){toast(text)}
}

/* ---------- interactions ---------- */
const PICK=['id','d','e','t','title','venue','city','km','cat','price','url','note','src'];
document.addEventListener('click',ev=>{
  const b=ev.target.closest('[data-act]');if(!b)return;
  const id=b.closest('.ev').dataset.id,e=PL.get(id)||EV.find(x=>x.id===id);if(!e)return;
  const act=b.dataset.act;
  if(act==='ics')return toCalendar(e);
  if(act==='share')return share(e);
  if(PL.has(id)){PL.delete(id);toast('Aus den Plänen entfernt')}
  else{const p={};PICK.forEach(k=>{if(e[k]!==undefined)p[k]=e[k]});p.added=new Date().toISOString();PL.set(id,p);toast('♥ Zu euren Plänen hinzugefügt')}
  savePlans();all();
});
$('quick').addEventListener('click',e=>{const b=e.target.closest('button');if(b)quick(b.dataset.q)});
$('cats').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const c=b.dataset.c;st.cats.has(c)?st.cats.delete(c):st.cats.add(c);if(!st.cats.size)st.cats.add(c);savePrefs();renderCats();renderGrid();renderList()});
$('km').addEventListener('input',e=>{st.km=+e.target.value;$('kmv').textContent=st.km+' km';savePrefs();renderGrid();renderList()});
$('grid').addEventListener('click',e=>{const b=e.target.closest('.day');if(b){const d=parse(b.dataset.d);setRange('day',d,d);if(innerWidth<900)$('ltitle').scrollIntoView({behavior:'smooth'})}});
$('prev').addEventListener('click',()=>{st.month=new Date(st.month.getFullYear(),st.month.getMonth()-1,1);renderGrid()});
$('next').addEventListener('click',()=>{st.month=new Date(st.month.getFullYear(),st.month.getMonth()+1,1);renderGrid()});
const tab=w=>{$('v-find').hidden=w!=='find';$('v-plan').hidden=w!=='plan';$('t-find').setAttribute('aria-selected',w==='find');$('t-plan').setAttribute('aria-selected',w==='plan');scrollTo(0,0)};
$('t-find').addEventListener('click',()=>tab('find'));
$('t-plan').addEventListener('click',()=>tab('plan'));
$('o-d').value=iso(add(today,1));
$('own').addEventListener('submit',e=>{
  e.preventDefault();
  const p={title:$('o-title').value.trim(),d:$('o-d').value,t:$('o-t').value,venue:$('o-venue').value.trim(),note:$('o-note').value.trim(),cat:'Eigene',src:'eigen',km:0};
  if(!p.title||!p.d)return;
  p.id='o'+hash(p.title+p.d+Date.now());p.added=new Date().toISOString();
  PL.set(p.id,p);savePlans();all();e.target.reset();$('o-d').value=iso(add(today,1));toast('Idee eingetragen');
});

/* ---------- greeting (einmalig) ---------- */
const g=CFG.greeting;
if(g&&g.heading&&!store.get('wz-greeted',false)){
  $('g-h').textContent=g.heading;$('g-t').textContent=g.text||'';$('g-f').textContent=g.from?'– '+g.from:'';
  $('greet').hidden=false;
  $('g-ok').addEventListener('click',()=>{$('greet').hidden=true;store.set('wz-greeted',true)});
}

/* ---------- start ---------- */
$('km').value=st.km;$('kmv').textContent=st.km+' km';
renderCats();quick('today');renderPlans();
fetch('events.json',{cache:'no-cache'}).then(r=>r.json()).then(j=>{
  EV=j.events||[];
  if(j.updated){const u=new Date(j.updated);$('upd').textContent=`Märkte, Feste und Kultur · Leipzig + 100 km · Stand ${u.getDate()}.${u.getMonth()+1}.`}
  all();
}).catch(()=>{$('items').innerHTML='<p class="empty">Termine konnten nicht geladen werden. Bist du online?</p>'});

if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});
}
