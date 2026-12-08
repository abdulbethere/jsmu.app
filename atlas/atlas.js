/* jsmu.app 3D Atlas: upper and lower limb regions, bones and joints on a turnable model,
   with numbered labels, a spotter quiz, cadaver photos and past-paper MCQs.
   The app calls JSMUAtlas.attach(host) each time the Atlas page renders. The atlas keeps one DOM tree
   and one WebGL context for the whole visit and simply moves them into the new host. */
(function(){
'use strict';
const BASE=(window.JSMU_ATLAS_BASE||'/atlas/');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const LS='pp2_atlas';
const lsGet=()=>{try{return JSON.parse(localStorage.getItem(LS)||'{}')||{}}catch(e){return {}}};
const lsSet=o=>{try{localStorage.setItem(LS,JSON.stringify({...lsGet(),...o}))}catch(e){}};
const reduce=()=>{try{return matchMedia('(prefers-reduced-motion:reduce)').matches}catch(e){return false}};
const GROUPS=[['regions','Regions'],['bones','Bones'],['joints','Joints']],LIMBS=[['upper','Upper<span class="a-xl"> limb</span>'],['lower','Lower<span class="a-xl"> limb</span>']];

let R=null,D=null,PL=[],pi=0,mode='explore',sel=1,quiz=null,hit=null,focusOn=true,V=null,PR=null,dataP=null,started=false;
const q=s=>R.querySelector(s);
const plate=()=>PL[pi],pins=()=>plate().pins,pin=id=>pins().find(p=>p.id===id);

function shell(){
  const el=document.createElement('div');el.className='atl';
  el.innerHTML=`
  <div class="a-nav a-glass">
    <div class="a-segs">
      <div class="a-seg" role="group" aria-label="Limb">${LIMBS.map(([k,l])=>`<button data-limb="${k}" aria-pressed="false">${l}</button>`).join('')}</div>
      <div class="a-seg" role="group" aria-label="Section">${GROUPS.map(([k,l])=>`<button data-group="${k}" aria-pressed="false">${l}</button>`).join('')}</div>
    </div>
    <div class="a-tabs" role="group" aria-label="Plates"></div>
  </div>
  <div class="a-rhead"><h2 class="a-title"></h2><p class="a-intro"></p></div>
  <div class="a-grid">
    <div>
      <div class="a-stage a-glass" role="application" aria-label="3D model with numbered labels. Drag to turn, pinch or scroll to zoom.">
        <div class="a-sky"></div>
        <canvas tabindex="-1" aria-hidden="true"></canvas>
        <svg class="a-leads" aria-hidden="true"></svg>
        <div class="a-pins"></div>
        <div class="a-load"><span class="a-lt">Loading 3D model…</span><div class="a-prog"><i></i></div></div>
        <div class="a-sel a-glass" hidden><span class="a-sn"></span><button class="a-sg">Notes</button></div>
        <div class="a-hint">Drag to turn · scroll to zoom</div>
        <div class="a-bar">
          <div class="a-seg sm" role="group" aria-label="View">${['Front','Back','Medial','Lateral'].map(v=>`<button data-view="${v.toLowerCase()}">${v}</button>`).join('')}</div>
          <button class="a-pill a-reset">Reset</button>
          <button class="a-pill a-focus" aria-pressed="true">Fade others</button>
          <button class="a-pill a-mode" aria-pressed="false">Quiz me</button>
        </div>
      </div>
      <ul class="a-key" aria-label="Structures"></ul>
    </div>
    <aside class="a-panel a-glass" aria-live="polite"></aside>
  </div>
  <section class="a-sec a-psec" hidden><h2>Cadaver photos</h2><p class="a-lead">Real human dissections, labelled by the anatomist who prepared them and shared on Wikimedia Commons. Tap a photo to see it full size.</p><div class="a-photos"></div><button class="a-btn a-more" data-act="allph" hidden></button></section>
  <section class="a-sec"><h2 class="a-gh">At a glance</h2><div class="a-glance"></div></section>
  <section class="a-sec"><h2>Clinical notes</h2><div class="a-cards a-clin"></div></section>
  <section class="a-sec"><h2>Practice</h2><p class="a-lead">Past-paper style MCQs from the jsmu.app first-year bank. Practice here does not change your XP.</p><div class="a-prac a-glass"></div></section>
  <p class="a-note">3D model: <a href="https://www.z-anatomy.com" target="_blank" rel="noopener">Z-Anatomy</a> and Open 3D Model (via Human Atlas), licensed <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>, simplified for the web. Cadaver photos: individual authors on Wikimedia Commons, credited on each photo with its licence. Notes and labels written for jsmu.app.</p>
  <div class="a-lb" hidden role="dialog" aria-modal="true" aria-label="Photo"><figure><img alt=""></figure><div class="a-lbbar"><span class="a-lbc"></span><span class="a-lbn"><button class="a-lbp" aria-label="Previous photo">‹</button><button class="a-lbx">Close</button><button class="a-lbf" aria-label="Next photo">›</button></span></div></div>`;
  return el;
}

/* ---------- plate picking ---------- */
function drawTabs(){const P=plate();
  R.querySelectorAll('[data-limb]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.limb===P.limb));
  R.querySelectorAll('[data-group]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.group===P.group));
  const t=q('.a-tabs');t.innerHTML=PL.map((p,i)=>p.group===P.group&&p.limb===P.limb?`<button data-plate="${i}"${i===pi?' aria-current="true"':''}>${esc(p.title)}</button>`:'').join('');
  const on=t.querySelector('[aria-current]');if(on){const a=t.getBoundingClientRect(),b=on.getBoundingClientRect();t.scrollLeft+=b.left-a.left-(a.width-b.width)/2}}
function jump(group,limb){const i=PL.findIndex(p=>p.group===group&&p.limb===limb);if(i>=0&&i!==pi)goPlate(i)}
function drawKey(){q('.a-key').innerHTML=pins().map(p=>`<li><button data-id="${p.id}" class="${mode==='explore'&&sel===p.id?'on':''}"><i>${p.id}</i>${mode==='quiz'?'?':esc(p.short)}</button></li>`).join('')}
function drawPins(){q('.a-pins').innerHTML=pins().map(p=>`<button class="a-dot" data-id="${p.id}" aria-label="${esc(p.id+'. '+(mode==='quiz'?'Label '+p.id:p.name))}"></button><button class="a-lab" data-id="${p.id}" tabindex="-1" aria-hidden="true"><i>${p.id}</i><span>${esc(p.short)}</span></button>`).join('')}
function mark(){
  const target=mode==='explore'?sel:hit;
  q('.a-pins').querySelectorAll('[data-id]').forEach(g=>{const id=+g.dataset.id;g.classList.toggle('on',id===target);g.classList.remove('ok','bad');
    if(quiz&&g.classList.contains('a-lab')){if(quiz.done.includes(id))g.classList.add('ok');if(quiz.wrong===id)g.classList.add('bad')}});
  const sb=q('.a-sel'),p=target?pin(target):null;sb.hidden=!p||(mode==='quiz'&&!(quiz&&quiz.done.includes(target)));
  if(p)q('.a-sn').textContent=`${p.id} · ${p.name}`;q('.a-sg').hidden=mode==='quiz';
  if(V)V.apply();
}
function explorePanel(){
  const p=pin(sel),n=pins().length;
  q('.a-panel').innerHTML=`<span class="a-tag">${p.id} of ${n}</span><h2>${esc(p.name)}</h2><p class="a-sub">${esc(p.sub)}</p><dl class="a-facts">${p.f.map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>
  <div class="a-row"><button class="a-btn" data-act="prev">Previous</button><button class="a-btn pri" data-act="next">Next</button></div>`;
}
function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function startQuiz(){quiz={order:shuffle(pins().map(p=>p.id)),i:0,done:[],score:0,wrong:null,fb:'',fbc:'',miss:false};hit=null;quizPanel()}
function quizPanel(){
  const Z=quiz,n=pins().length,box=q('.a-panel');
  if(Z.i>=n){box.innerHTML=`<div class="a-qbox"><span class="a-tag">Spotter done</span><div class="a-big">${Z.score} of ${n} on the first try</div><p class="a-sub">${Z.score===n?'A perfect spotter run.':'Switch back to Explore to read the ones you missed, then try again.'}</p><div class="a-row" style="justify-content:center"><button class="a-btn pri" data-act="again">Try again</button><button class="a-btn" data-act="explore">Back to Explore</button></div></div>`;return}
  const t=pin(Z.order[Z.i]);
  box.innerHTML=`<div class="a-qbox"><span class="a-tag">Question ${Z.i+1} of ${n}</span><p class="a-sub" style="margin:12px 0 0">Tap the label for</p><div class="a-big">${esc(t.name)}</div><div class="a-fb ${Z.fbc}">${esc(Z.fb)}</div>
  <div class="a-meter"><span style="width:${Z.done.length/n*100}%"></span></div><p class="a-sub" style="font-size:13.5px">${Z.score} right first try</p>
  <div class="a-row" style="justify-content:center"><button class="a-btn" data-act="show">Show me</button></div></div>`;
}
function answer(id){
  const Z=quiz,t=Z.order[Z.i];hit=id;
  if(id===t){if(!Z.miss)Z.score++;Z.fb=Z.miss?`That's ${id}: ${pin(id).name}.`:'Correct.';Z.fbc=Z.miss?'':'ok';Z.done.push(id);Z.wrong=null;Z.i++;Z.miss=false}
  else{Z.wrong=id;Z.miss=true;Z.fb=`Not quite. ${id} is ${pin(id).name}.`;Z.fbc='bad'}
  quizPanel();mark();
}
function pick(id){
  if(!pin(id))return;
  if(mode==='quiz'){if(quiz&&quiz.i<pins().length)answer(id);return}
  sel=id;explorePanel();drawKey();mark();
}
function setMode(m){
  mode=m;const b=q('.a-mode');b.setAttribute('aria-pressed',m==='quiz');b.textContent=m==='quiz'?'Exit quiz':'Quiz me';
  q('.a-stage').classList.toggle('a-quiz',m==='quiz');
  if(m==='quiz')startQuiz();else{quiz=null;hit=null;explorePanel()}
  drawPins();drawKey();mark();if(V)V.relabel();
}

/* ---------- practice ---------- */
function startPractice(only){const P=plate();PR={list:only||P.mcq.map(i=>D.mq[i]).filter(Boolean),i:0,ans:{}};drawPractice()}
function drawPractice(){
  const box=q('.a-prac'),L=PR.list,n=L.length;
  if(!n){box.innerHTML='<p class="a-sub">No questions for this plate yet.</p>';return}
  const answered=Object.keys(PR.ans).length,right=Object.entries(PR.ans).filter(([i,a])=>L[i].a===a).length;
  const dots=`<ul class="a-dots">${L.map((m,i)=>{const a=PR.ans[i];return `<li><button data-go="${i}" class="${i===PR.i?'cur':''} ${a===undefined?'':(a===m.a?'ok':'bad')}" aria-label="Question ${i+1}">${i+1}</button></li>`}).join('')}</ul>`;
  if(PR.i>=n){const wrong=L.filter((m,i)=>PR.ans[i]!==m.a);
    box.innerHTML=`<div class="a-ptop"><span class="a-count">Finished</span><span class="a-score">${right} of ${n} correct</span></div>${dots}<div class="a-done"><span class="a-tag">Your score</span><div class="a-big">${right} / ${n}</div><p style="color:var(--tx2)">${right===n?'Full marks. Try another plate.':'Read the explanations for the ones in red, or retry just those.'}</p>
      <div class="a-row" style="justify-content:center">${wrong.length?`<button class="a-btn pri" data-act="retry">Retry the ${wrong.length} wrong</button>`:''}<button class="a-btn" data-act="restart">Start again</button></div></div>`;
    PR.wrong=wrong;return}
  const m=L[PR.i],a=PR.ans[PR.i],done=a!==undefined;
  /* question, options and explanations are bank HTML (trusted, from jsmu.app's own data files) */
  box.innerHTML=`<div class="a-ptop"><span class="a-count">Question ${PR.i+1} of ${n}</span><span class="a-tag">${esc(m.t)}</span><span class="a-score">${right} right · ${answered} answered</span></div>${dots}
  <p class="a-q">${m.q}</p>${m.o.map((o,j)=>`<button class="a-opt ${done&&j===m.a?'ok':''} ${done&&j===a&&a!==m.a?'bad':''}" data-j="${j}" ${done?'disabled':''}><b>${'ABCDE'[j]}</b><span>${o}</span></button>`).join('')}
  ${done?`<div class="a-ex"><b>${a===m.a?'Correct.':'Not quite.'}</b> ${m.e}</div>`:''}
  <div class="a-pnav"><button class="a-btn" data-act="pprev" ${PR.i===0?'disabled':''}>Previous</button><button class="a-btn pri" data-act="pnext">${PR.i===n-1?'See score':done?'Next question':'Skip'}</button></div>`;
}

/* ---------- lower sections ---------- */
function lower(){
  const P=plate();
  q('.a-title').textContent=P.title;q('.a-intro').textContent=P.intro;
  const mus=P.pins.filter(p=>p.mus);let html,gh;
  if(P.tableHtml){html=`<div class="a-glass a-tbl">${P.tableHtml}</div>`;gh=P.title.split(' ')[0]+' at a glance'}
  else if(mus.length){html=`<div class="a-glass a-tbl"><table class="a-stack"><thead><tr><th>Muscle</th><th>Origin</th><th>Insertion</th><th>Nerve</th><th>Action</th></tr></thead><tbody>${mus.map(p=>`<tr><td><b>${esc(p.name)}</b></td>${p.mus.map(v=>`<td>${esc(v)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;gh='Muscles at a glance'}
  else{const b=P.group==='bones',j=P.group==='joints';
    html=`<div class="a-glass a-tbl"><table class="a-stack"><thead><tr><th>${b?'Landmark':j?'Structure':'Nerve'}</th><th>${b?'What it is':j?'Type':'From'}</th><th>Key facts</th></tr></thead><tbody>${P.pins.map(p=>`<tr><td><b>${esc(p.name)}</b></td><td>${esc(b?p.f[0][1]:p.sub)}</td><td>${esc(p.f.slice(b?1:0).map(x=>x[0]+': '+x[1]).join(' '))}</td></tr>`).join('')}</tbody></table></div>`;
    gh=b?'Landmarks at a glance':j?'Joint structures at a glance':'Nerves at a glance'}
  q('.a-glance').innerHTML=html;q('.a-gh').textContent=gh;
  q('.a-clin').innerHTML=P.clin.map(([h,t])=>`<div class="a-glass"><h3>${P.clinHtml?h:esc(h)}</h3><p>${P.clinHtml?t:esc(t)}</p></div>`).join('');
  const ph=(D.photos&&D.photos[P.id])||[];q('.a-psec').hidden=!ph.length;
  q('.a-photos').innerHTML=ph.map((x,i)=>`<button class="a-ph" data-ph="${i}" aria-label="${esc('Enlarge photo: '+x.c)}"><img src="${esc(src(x.s))}" alt="${esc('Cadaver dissection: '+x.c)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" width="320" height="240"><span><b>${esc(x.c)}</b>${x.d?`<small>${esc(x.d)}</small>`:''}</span></button>`).join('');
  const pc=q('.a-photos'),mb=q('.a-more'),cut=ph.length>(matchMedia('(max-width:600px)').matches?6:8);pc.classList.toggle('cut',cut);mb.hidden=!cut;mb.textContent=`Show all ${ph.length} photos`;
  q('.a-photos').querySelectorAll('img').forEach(im=>im.addEventListener('error',()=>{const b=im.closest('.a-ph');if(b)b.hidden=true;if(!q('.a-ph:not([hidden])'))q('.a-psec').hidden=true},{once:true}));
  startPractice();
}
let LB=null,LBX=null,LBF=null;
const lbx=()=>LBX||(LBX=q('.a-lb'));
const src=u=>/^https:\/\//.test(u)?u:BASE+u;
function lightbox(i){const ph=D.photos[plate().id]||[];if(!ph.length)return;i=(i+ph.length)%ph.length;LB=i;const x=ph[i],box=lbx();if(box.parentNode!==document.body)document.body.appendChild(box);
  const im=box.querySelector('img');box.classList.add('ld');im.onload=im.onerror=()=>box.classList.remove('ld');im.referrerPolicy='no-referrer';im.src=src(x.f||x.s);im.alt='Cadaver dissection: '+x.c;
  box.querySelector('.a-lbc').innerHTML=`<b>${esc(x.c)}</b>${x.d?` · ${esc(x.d)}`:''}<br><small>Photo: ${esc(x.a)}, <a href="${esc(x.u)}" target="_blank" rel="noopener">Wikimedia Commons</a>, <a href="${esc(x.lu)}" target="_blank" rel="noopener">${esc(x.l)}</a> · ${i+1} of ${ph.length}</small>`;
  if(box.hidden){LBF=i;box.hidden=false;document.documentElement.classList.add('a-lbopen');box.querySelector('.a-lbx').focus()}}
function closeLB(){const b=lbx();if(!b.hidden){b.hidden=true;document.documentElement.classList.remove('a-lbopen');const t=R.isConnected&&q(`.a-ph[data-ph="${LBF}"]`);LB=null;if(t)t.focus({preventScroll:true})}}

function goPlate(i,keepMode){
  pi=i;sel=1;quiz=null;hit=null;lsSet({p:PL[i].id});
  drawTabs();drawPins();lower();if(V)V.plate();setMode(keepMode?mode:'explore');
}

/* ---------- events (delegated, bound once) ---------- */
function bind(){
  R.addEventListener('click',e=>{
    const t=e.target.closest('button,a');if(!t||!R.contains(t))return;const d=t.dataset;
    if(d.limb){jump(plate().group,d.limb);return}
    if(d.group){jump(d.group,plate().limb);return}
    if(d.plate!==undefined){goPlate(+d.plate);return}
    if(d.id!==undefined){pick(+d.id);return}
    if(d.view){if(V)V.view(d.view);return}
    if(d.ph!==undefined){lightbox(+d.ph);return}
    if(d.j!==undefined&&!t.disabled){PR.ans[PR.i]=+d.j;drawPractice();return}
    if(d.go!==undefined){PR.i=+d.go;drawPractice();return}
    const n=pins().length;
    switch(d.act){
      case 'prev':pick(sel===1?n:sel-1);return;
      case 'next':pick(sel%n+1);return;
      case 'again':startQuiz();drawKey();mark();return;
      case 'explore':setMode('explore');return;
      case 'show':quiz.miss=true;answer(quiz.order[quiz.i]);return;
      case 'retry':startPractice(PR.wrong);return;
      case 'restart':startPractice();return;
      case 'allph':q('.a-photos').classList.remove('cut');t.hidden=true;return;
      case 'pprev':PR.i--;drawPractice();return;
      case 'pnext':PR.i++;drawPractice();q('.a-prac').scrollIntoView({block:'nearest',behavior:reduce()?'auto':'smooth'});return;
    }
    if(t.classList.contains('a-reset')){if(V)V.reset();return}
    if(t.classList.contains('a-focus')){focusOn=!focusOn;t.setAttribute('aria-pressed',focusOn);if(V)V.apply();return}
    if(t.classList.contains('a-mode')){setMode(mode==='quiz'?'explore':'quiz');return}
    if(t.classList.contains('a-sg')){q('.a-panel').scrollIntoView({behavior:reduce()?'auto':'smooth',block:'start'});return}
  });
  lbx().addEventListener('click',e=>{const t=e.target.closest('button');
    if(t){if(t.classList.contains('a-lbx'))closeLB();else if(t.classList.contains('a-lbp'))lightbox(LB-1);else if(t.classList.contains('a-lbf'))lightbox(LB+1);return}
    if(e.target===e.currentTarget||e.target.tagName==='FIGURE')closeLB()});
  window.addEventListener('popstate',()=>closeLB());
  document.addEventListener('keydown',e=>{const lb=lbx();if(lb.hidden&&!R.isConnected)return;
    if(!lb.hidden){if(e.key==='Escape'){e.preventDefault();e.stopPropagation();closeLB()}else if(e.key==='ArrowLeft')lightbox(LB-1);else if(e.key==='ArrowRight')lightbox(LB+1);return}
    const inStage=document.activeElement&&q('.a-stage').contains(document.activeElement);
    if(inStage&&mode==='explore'&&(e.key==='ArrowRight'||e.key==='ArrowLeft')){e.preventDefault();const n=pins().length;pick(e.key==='ArrowRight'?sel%n+1:(sel===1?n:sel-1));const b=q(`.a-dot[data-id="${sel}"]`);if(b)b.focus()}
  },true);
}

/* ---------- 3D ---------- */
const HL={lig:'#2fc4ff',cap:'#5fd0ff',bone:'#f3c96b',bone2:'#f3c96b',mus:'#ff6b5e',tend:'#f3b23c',art:'#ff3b2f',vein:'#3d7bff',nerve:'#ffd21f'};
const COL={lig:'#cfdde3',cap:'#a9c6d6',bone:'#eadfca',bone2:'#e2d5bd',mus:'#b23a47',tend:'#f1e8d8',art:'#d23a2e',vein:'#4f6fb3',nerve:'#e5b437'};
const GEO={upper:'arm.bin',lower:'leg.bin'};
async function getBin(limb,onp){
  const r=await fetch(BASE+GEO[limb]+'?v='+(D.v||1));if(!r.ok)throw new Error('http '+r.status);
  const len=+r.headers.get('content-length')||0;
  if(!r.body||!r.body.getReader){const b=new Uint8Array(await r.arrayBuffer());onp(1);return b}
  const rd=r.body.getReader(),parts=[];let got=0;
  for(;;){const {done,value}=await rd.read();if(done)break;parts.push(value);got+=value.length;onp(len?got/len:0,got)}
  const all=new Uint8Array(got);let o=0;for(const p of parts){all.set(p,o);o+=p.length}return all}
function webglOk(){try{const c=document.createElement('canvas');return !!(window.WebGLRenderingContext&&(c.getContext('webgl')||c.getContext('experimental-webgl')))}catch(e){return false}}
function init3d(){
  const load=q('.a-load'),lt=q('.a-lt'),bar=q('.a-prog i');
  const fail=msg=>{load.hidden=false;lt.textContent=msg;q('.a-prog').hidden=true};
  if(!window.THREE||!THREE.OrbitControls){fail('The 3D viewer could not load. Check your connection and reload the page.');return}
  if(!webglOk()){fail('Your browser has 3D graphics (WebGL) turned off, so the model cannot be shown. The notes, photos and practice below still work.');return}
  const T=THREE,S=10,LIMB={upper:{},lower:{}},state={upper:0,lower:0},group=new T.Group();let meshes={};
  function addLimb(limb,bin){const MT=D.meta[limb];
    for(const m of MT.m){
      const qv=new Uint16Array(bin.buffer,m.o,m.v*3),ix=new Uint16Array(bin.buffer,m.o+m.v*6,m.t*3),pos=new Float32Array(m.v*3);
      for(let i=0;i<pos.length;i++){const a=i%3;pos[i]=(MT.min[a]+qv[i]*MT.sc[a])*S}
      const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(pos,3));g.setIndex(new T.BufferAttribute(new Uint16Array(ix),1));g.computeVertexNormals();g.computeBoundingBox();
      const mesh=new T.Mesh(g,new T.MeshStandardMaterial({color:COL[m.r],roughness:m.r==='nerve'||m.r==='art'?.45:.6,metalness:0,side:T.DoubleSide}));
      mesh.userData.r=m.r;mesh.visible=false;LIMB[limb][m.k]=mesh;group.add(mesh);
    }}
  async function ensure(limb){
    if(state[limb]===2)return true;
    load.hidden=false;q('.a-prog').hidden=false;lt.textContent=`Loading 3D ${limb==='upper'?'arm':'leg'}…`;
    if(!state[limb])state[limb]=getBin(limb,(f,got)=>{bar.style.width=(f?Math.min(99,f*100):Math.min(90,(got||0)/3e4))+'%'}).then(b=>{addLimb(limb,b);state[limb]=2}).catch(e=>{state[limb]=0;throw e});
    try{await state[limb];load.hidden=true;bar.style.width='0';return true}catch(e){fail('The 3D model could not load. Check your connection, then pick the plate again.');return false}
  }
  const cv=q('canvas'),box=q('.a-stage'),leads=q('.a-leads'),pinsBox=q('.a-pins');
  let ren;try{ren=new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true,powerPreference:'high-performance'})}catch(e){fail('Your device could not start 3D graphics. The notes, photos and practice below still work.');return}
  ren.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
  const scene=new T.Scene();scene.add(group);const cam=new T.PerspectiveCamera(28,1,.05,200);scene.add(cam);
  scene.add(new T.HemisphereLight(0xfff6ee,0x3a2a2e,.75));
  const kl=new T.DirectionalLight(0xffffff,.9);kl.position.set(-.6,1,1.2);cam.add(kl);const fl=new T.DirectionalLight(0xffeedd,.35);fl.position.set(1,-.3,.6);cam.add(fl);
  const marker=new T.Mesh(new T.SphereGeometry(1,24,16),new T.MeshStandardMaterial({color:'#ff9f1c',emissive:'#ff7a00',emissiveIntensity:.5,roughness:.4}));marker.visible=false;scene.add(marker);
  const ctl=new T.OrbitControls(cam,cv);ctl.enableDamping=true;ctl.dampingFactor=.12;ctl.enablePan=true;ctl.screenSpacePanning=true;
  const tn=Math.tan(T.MathUtils.degToRad(14)),v=new T.Vector3(),ray=new T.Raycaster(),hi=new T.Color('#ffd27a'),black=new T.Color(0);
  let ctr=new T.Vector3(),sz=new T.Vector3(1,1,1),dirty=true,lastOcc=0,tw=null,anchors={},behind={},viewDir=[0,0,1],want=null,raf=0;
  const gut=()=>box.clientWidth<600?44:Math.min(190,box.clientWidth*.26);
  const fitD=()=>{const w=Math.max(120,box.clientWidth-2*gut()),asp=w/Math.max(1,box.clientHeight);return Math.max(sz.y*.56/tn,Math.max(sz.x,sz.z)*.62/(tn*Math.max(asp,.3)))+Math.max(sz.x,sz.z)*.5};
  /* the right limb: lateral is -x, medial is +x */
  const VIEWS={front:[0,.05,1],back:[0,.05,-1],medial:[1,.05,.3],lateral:[-1,.05,.3]};
  function fly(dir){const from=cam.position.clone(),to=new T.Vector3(...dir).normalize().multiplyScalar(fitD()).add(ctr),tf=ctl.target.clone(),t0=performance.now();
    const dur=from.lengthSq()&&!reduce()?550:0;
    tw=t=>{const k=dur?Math.min(1,(t-t0)/dur):1,e=k<.5?2*k*k:1-(-2*k+2)**2/2;cam.position.lerpVectors(from,to,e);ctl.target.lerpVectors(tf,ctr,e);if(k>=1)tw=null};dirty=true;kick()}
  async function setPlate(){
    const P=plate();want=P;
    for(const l in LIMB)for(const k in LIMB[l])LIMB[l][k].visible=false;
    anchors={};pinsBox.classList.add('a-wait');leads.classList.add('a-wait');marker.visible=false;dirty=true;
    if(!(await ensure(P.limb))||want!==P)return;
    pinsBox.classList.remove('a-wait');leads.classList.remove('a-wait');
    meshes=LIMB[P.limb];
    const bb=new T.Box3(),ctx=P.ctx||[];
    for(const k in meshes)meshes[k].visible=P.show.includes(k)||ctx.includes(k);
    for(const p of P.pins)bb.expandByPoint(v.set(...p.a).multiplyScalar(S));
    if(P.group==='bones')for(const k of P.show)if(meshes[k])bb.union(meshes[k].geometry.boundingBox);
    bb.getSize(sz);bb.expandByScalar(Math.max(sz.x,sz.y,sz.z)*.12+.2);bb.getCenter(ctr);bb.getSize(sz);
    ctl.minDistance=sz.y*.3;ctl.maxDistance=sz.y*4;
    for(const p of P.pins)anchors[p.id]=new T.Vector3(...p.a).multiplyScalar(S);
    viewDir=P.view;fly(P.view);apply();
  }
  function apply(){
    const P=plate(),ctx=P.ctx||[],tid=mode==='explore'?sel:hit,p=tid?pin(tid):null,bones=P.group==='bones',on=p&&!bones?p.m:[];
    marker.visible=!!(p&&bones&&anchors[tid]);if(marker.visible){marker.position.copy(anchors[tid]);marker.scale.setScalar(Math.max(sz.x,sz.y,sz.z)*.018)}
    const fade=focusOn&&on.length>0,ghost=!focusOn&&p&&p.deep;
    for(const k in meshes){const M=meshes[k],m=M.material,h=on.includes(k),isCtx=ctx.includes(k)&&!P.show.includes(k);
      let op=1;
      if(isCtx)op=.13;
      else if(M.userData.r==='cap'&&!h)op=fade?.1:.32;
      else if(fade&&!h)op=M.userData.r.startsWith('bone')?.42:.16;
      else if(ghost&&P.cover.includes(k)&&!h)op=.14;
      m.transparent=op<1;m.opacity=op;m.depthWrite=op===1;M.renderOrder=op<1?2:0;
      m.color.set(h?HL[M.userData.r]||'#f0a830':COL[M.userData.r]);m.emissive.copy(h?hi:black);m.emissiveIntensity=h?.18:0;m.needsUpdate=true}
    dirty=true;lastOcc=0;kick();
  }
  function occlusion(){
    const solid=Object.values(meshes).filter(m=>m.visible&&!m.material.transparent);
    for(const id in anchors){const a=anchors[id],d=a.distanceTo(cam.position);ray.set(cam.position,v.copy(a).sub(cam.position).normalize());ray.far=d;
      const h=ray.intersectObjects(solid,false)[0];behind[id]=!!h&&h.distance<d-.12}
  }
  function place(){
    const W=box.clientWidth,H=box.clientHeight,top=64,bot=H-62,tid=mode==='explore'?sel:hit;
    if(!W||!H)return;
    v.copy(ctr).project(cam);const cx=(v.x+1)/2*W;
    const items=[];
    for(const id in anchors){v.copy(anchors[id]).project(cam);const x=(v.x+1)/2*W,y=(1-v.y)/2*H,off=v.z>1||x<0||x>W||y<0||y>H;items.push({id:+id,x,y,off,left:x<cx})}
    const vis=items.filter(i=>!i.off),cap=Math.max(3,Math.floor((bot-top)/30));
    for(const side of [true,false]){const s=vis.filter(i=>i.left===side).sort((a,b)=>side?b.x-a.x:a.x-b.x);while(s.length>cap){const m=s.shift();m.left=!side}}
    for(const side of [true,false]){
      const s=vis.filter(i=>i.left===side).sort((a,b)=>a.y-b.y);if(!s.length)continue;
      const gap=Math.min(32,(bot-top)/s.length);let prev=top-gap;
      for(const i of s){i.ly=Math.max(i.y,prev+gap,top);prev=i.ly}
      let next=bot+gap;for(let k=s.length-1;k>=0;k--){s[k].ly=Math.min(s[k].ly,next-gap);next=s[k].ly}
    }
    let paths='';
    for(const it of items){const dot=pinsBox.querySelector(`.a-dot[data-id="${it.id}"]`),lab=pinsBox.querySelector(`.a-lab[data-id="${it.id}"]`);if(!dot||!lab)continue;
      const dim=!!behind[it.id];dot.classList.toggle('off',it.off);lab.classList.toggle('off',it.off);dot.classList.toggle('dim',dim);lab.classList.toggle('dim',dim&&it.id!==tid);
      if(it.off)continue;
      dot.style.transform=`translate(${it.x.toFixed(1)}px,${it.y.toFixed(1)}px)`;
      lab.classList.toggle('r',!it.left);
      lab.style.left=it.left?'10px':'auto';lab.style.right=it.left?'auto':'10px';lab.style.transform=`translateY(${it.ly.toFixed(1)}px)`;
      const lw=lab.offsetWidth,ex=it.left?10+lw:W-10-lw,mx=it.left?ex+14:ex-14;
      paths+=`<path class="${it.id===tid?'on':''} ${dim?'dim':''}" d="M${ex.toFixed(1)} ${it.ly.toFixed(1)}L${mx.toFixed(1)} ${it.ly.toFixed(1)}L${it.x.toFixed(1)} ${it.y.toFixed(1)}"/>`;
    }
    leads.innerHTML=paths;
  }
  function size(){const w=box.clientWidth,h=box.clientHeight;if(!w||!h)return;ren.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();dirty=true;kick()}
  const ro=new ResizeObserver(size);ro.observe(box);
  ctl.addEventListener('change',()=>{dirty=true;kick()});
  /* render only while something changes, and only while the atlas is on screen */
  let idle=0;
  function loop(t){raf=0;if(!R.isConnected)return;
    if(tw){tw(t);dirty=true}const moving=ctl.update();
    if(dirty||moving){ren.render(scene,cam);if(t-lastOcc>160){occlusion();lastOcc=t}place();dirty=false;idle=0}
    else if(lastOcc===0){occlusion();lastOcc=t;place()}
    else idle++;
    if(tw||idle<30)raf=requestAnimationFrame(loop)}
  function kick(){if(!raf&&R.isConnected){idle=0;raf=requestAnimationFrame(loop)}}
  cv.addEventListener('pointerdown',kick);cv.addEventListener('wheel',kick,{passive:true});
  V={apply,plate:setPlate,view:k=>fly(VIEWS[k]),reset:()=>fly(viewDir),relabel:()=>{dirty=true;lastOcc=0;kick()},resume:()=>{size();dirty=true;kick()}};
  setPlate();
}

/* ---------- public ---------- */
function loadScript(src){return new Promise((ok,no)=>{const s=document.createElement('script');s.src=src;s.onload=ok;s.onerror=()=>no(new Error('script '+src));document.head.appendChild(s)})}
async function boot(){
  const [data]=await Promise.all([fetch(BASE+'atlas-data.json?v='+(window.JSMU_ATLAS_V||1)).then(r=>{if(!r.ok)throw new Error('data '+r.status);return r.json()}),
    window.THREE?null:loadScript(BASE+'vendor/three.min.js').then(()=>loadScript(BASE+'vendor/OrbitControls.js'))]);
  D=data;PL=D.plates;
  const saved=lsGet().p;let i=PL.findIndex(p=>p.id===saved);if(i<0)i=0;
  bind();goPlate(i);init3d();started=true;
}
window.JSMUAtlas={
  attach(host){
    if(!host)return;
    if(!R){R=shell();R.querySelector('.a-tabs').innerHTML='';}
    host.appendChild(R);
    if(!dataP)dataP=boot().catch(e=>{dataP=null;const l=R.querySelector('.a-load');l.hidden=false;R.querySelector('.a-lt').textContent='The atlas could not load. Check your connection and open it again.';try{console.error(e)}catch(_){}});
    else if(V)V.resume();
  },
  get ready(){return started},
  _state:()=>({plate:PL[pi]&&PL[pi].id,limb:PL[pi]&&PL[pi].limb,mode,sel,plates:PL.length,go:i=>goPlate(i)})
};
})();
