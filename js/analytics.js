function anMN(m){const o=(typeof QMOD!=='undefined'&&QMOD[m])||MODULES[m];return o?o.name:String(m||'')}
/* ===================== ANALYTICS =====================
   Data sources (all real, per user, private):
   - App.prog.stats   lifetime per-question [correct, attempts] (existing)
   - App.prog.hist    last 30 quiz sessions (existing, used before detailed tracking began)
   - App.prog.ospeBest best mark per station (existing)
   - FC.st / FC.hist / FC.log  flashcard FSRS state, review log, daily rating counts (existing)
   - NEW data/users/<id>/an_meta    goals, thresholds, exam settings, daily active time + sessions
   - NEW data/users/<id>/an_YYYYMM  per-attempt events for that month:
       mq: [questionId, unixSec, result(1 correct,0 wrong,-1 unanswered), msOnQuestion, mode(0 practice,1 exam)]
       os: [stationId, unixSec, marks, maxMarks, secondsUsed, "per-question marks", circuit(0/1)]
*/
const AN={meta:null,mon:{},ok:false,loading:false,err:0,metaBad:0,pend:[],ver:0,saveT:null,chain:Promise.resolve(),dirty:new Set()};
const anDefMeta=()=>({v:1,start:Date.now(),days:{},lt:0,goals:{dMin:60,dQ:40,wQ:250,dFc:30},th:{minN:10,strong:75,weak:50,imp:10,pass:50},exam:{date:'',mods:YC.papers[0][2].slice()},months:[]});
const anMk=(ms=Date.now())=>{const d=new Date(ms);return 'an_'+d.getFullYear()+String(d.getMonth()+1).padStart(2,'0')};
const anDoc=k=>App.db.doc('data/users/'+App.uid+'/'+k);
async function anGet(k){if(App.cloud){const s=await withTimeout(anDoc(k).get(),20000);return s.exists?s.data():null}return lsGet(k,null)}
async function anLoad(){
  if(AN.loading)return;AN.loading=true;AN.ok=false;AN.err=0;AN.metaBad=0;AN.mon={};
  let m=null;for(let a=0;a<3;a++){try{m=await anGet('an_meta');AN.metaBad=0;break}catch(e){AN.metaBad=1;if(a<2)await new Promise(r=>setTimeout(r,1500*(a+1)))}}
  if(AN.metaBad){AN.err=1;AN.loading=false;AN.ok=false;AN.retryT=setTimeout(()=>{AN.loading=false;anLoad()},20000);if(S.view==='analytics')keep();return}
  const d=anDefMeta();m=m&&typeof m==='object'?m:null;
  AN.meta={...d,...(m||{}),goals:{...d.goals,...(m&&m.goals||{})},th:{...d.th,...(m&&m.th||{})},exam:{...d.exam,...(m&&m.exam||{})},days:m&&m.days&&typeof m.days==='object'?m.days:{},months:Array.isArray(m&&m.months)?m.months.filter(k=>/^an_\d{6}$/.test(k)):[]};
  if(!Array.isArray(AN.meta.exam.mods))AN.meta.exam.mods=YC.papers[0][2].slice();
  if(!m&&!AN.metaBad)AN.dirty.add('an_meta');
  await Promise.all(AN.meta.months.map(async k=>{try{let x;try{x=await anGet(k)}catch(e){await new Promise(r=>setTimeout(r,2000));x=await anGet(k)}AN.mon[k]={mq:Array.isArray(x&&x.mq)?x.mq.filter(Array.isArray):[],os:Array.isArray(x&&x.os)?x.os.filter(Array.isArray):[]}}catch(e){AN.err=1;AN.mon[k]={mq:[],os:[],bad:1}}}));
  AN.ok=true;AN.loading=false;const p=AN.pend;AN.pend=[];p.forEach(f=>f());AN.ver++;if(AN.dirty.size)anSave();
  try{anFixCounts()}catch(e){console.error(e)}
  if(S.view==='analytics')keep();
}
function anSave(now){clearTimeout(AN.saveT);AN.saveT=setTimeout(anFlush,now?0:2500)}
function anFlush(){
  const ks=[...AN.dirty];AN.dirty.clear();
  ks.forEach(k=>{
    if(k==='an_meta'?AN.metaBad:(!AN.mon[k]||AN.mon[k].bad))return; // never overwrite history we failed to read
    const d=k==='an_meta'?JSON.parse(JSON.stringify(AN.meta)):{mq:AN.mon[k].mq,os:AN.mon[k].os};
    if(!App.cloud){lsSet(k,d);return}
    AN.chain=AN.chain.then(()=>anDoc(k).set(d)).catch(e=>{AN.dirty.add(k);if(e&&e.code==='quota_exceeded')toast('Analytics storage is full')});
  });
}
window.addEventListener('pagehide',()=>{if(AN.dirty.size)anFlush()});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&AN.dirty.size)anFlush()});
function anAdd(kind,row){
  const f=()=>{const k=anMk(row[1]*1000);if(!AN.mon[k])AN.mon[k]={mq:[],os:[]};AN.mon[k][kind].push(row);
    if(!AN.meta.months.includes(k)){AN.meta.months.push(k);AN.dirty.add('an_meta')}AN.dirty.add(k);AN.ver++;anSave()};
  AN.ok?f():AN.pend.push(f);
}
/* --- one-time correction (24 Nov 2026): before this date, blank exam questions were counted as answered,
   and a double tap on Submit could count a session twice. Uses the dated attempt log to undo both, once per student. */
function anFixCounts(){
  const P=App.prog;if(!P||P.unansFix||!App.progOk||AN.metaBad||!AN.ok)return;
  const ev=anMq().filter(e=>e.length<6); /* rows written by the old counting code have no 6th field */let dA=0,dC=0;const touched=new Set();
  const take=(id,ok)=>{const s=P.stats[id];if(!s)return;s[1]=Math.max(0,num(s[1])-1);if(ok)s[0]=Math.max(0,num(s[0])-1);if(s[0]>s[1])s[0]=s[1];if(!s[1])delete P.stats[id];dA++;if(ok)dC++;touched.add(id)};
  for(const e of ev)if(e[2]===-1)take(e[0],false);
  const hs=[...P.hist].sort((a,b)=>a.t-b.t),dup=[];
  for(let i=1;i<hs.length;i++){const a=hs[i-1],b=hs[i];if(b.t-a.t<4000&&a.c===b.c&&a.n===b.n&&a.m===b.m&&a.tot===undefined&&b.tot===undefined)dup.push(b)}
  for(const d of dup){const xs=ev.filter(e=>Math.abs(e[1]*1000-d.t)<=4000&&e[2]!==-1);if(!xs.length)continue;xs.forEach(e=>take(e[0],e[2]===1))}
  if(dup.length)P.hist=P.hist.filter(h=>!dup.includes(h));
  if(touched.size){const last={};for(const e of anMq())if(e[2]!==-1)last[e[0]]=e[2];
    P.wrong=P.wrong.filter(id=>!touched.has(id)||(last[id]===0)||(last[id]===undefined&&P.wp[id]!=null&&P.stats[id]))}
  P.attempted=Math.max(0,num(P.attempted)-dA);P.correct=Math.max(0,Math.min(P.attempted,num(P.correct)-dC));P.unansFix=1;
  saveAll();if(['dash','profile','analytics','board'].includes(S.view))keep()}
/* --- recording hooks --- */
function qTick(){const Z=S.quiz;if(!Z||!Z.qs)return;const now=Date.now();Z.tm=Z.tm||{};
  if(Z.vs&&Z.vi!=null&&!(Z.mode==='practice'&&Z.answers[Z.vi]!==undefined)&&!document.hidden)Z.tm[Z.vi]=(Z.tm[Z.vi]||0)+Math.min(now-Z.vs,180000);
  Z.vi=Z.i;Z.vs=now}
function anLogQuiz(Z,counted){if(!Z||Z.logged)return;Z.logged=1;qTick();const t=Math.floor(Date.now()/1000),m=Z.mode==='exam'?1:0;
  counted.forEach(i=>{const q=Z.qs[i],a=Z.answers[i];anAdd('mq',[q.id,t,a===undefined?-1:(a===q.ans?1:0),Math.round((Z.tm&&Z.tm[i])||0),m,1])})}
function anLogStation(id,got){const s=OSPE[id],st=S.station;if(!s)return;const mine=st&&st.id===id;if(mine&&st.logged)return;if(mine)st.logged=1;
  const max=s.qs.reduce((a,q)=>a+q[2],0);let secs=0;if(mine)secs=st.circ&&S.circ?num(S.circ.data[id]&&S.circ.data[id].secs):300-st.left;
  secs=Math.max(0,Math.min(600,Math.round(secs)));const mk=mine?s.qs.map((q,i)=>st.marks[i]??'').join(','):'';
  anAdd('os',[id,Math.floor(Date.now()/1000),got,max,secs,mk,mine&&st.circ?1:0])}
/* active study time: counted only on study screens, tab visible, with recent interaction */
let anLastAct=Date.now();['pointerdown','keydown','wheel','touchstart','input'].forEach(e=>addEventListener(e,()=>anLastAct=Date.now(),{passive:true,capture:true}));
const AN_STUDY=['quiz','station','fstudy','notes','flash','mistakes','results','circres'];
setInterval(()=>{
  if(!AN.ok||!App.profile||document.hidden||!AN_STUDY.includes(S.view))return;
  const now=Date.now(),grace=(S.view==='quiz'||S.view==='station')?180000:90000;if(now-anLastAct>grace)return;
  const t=today(),d=AN.meta.days[t]||[0,0];if(now-num(AN.meta.lt)>30*60000)d[1]++;d[0]+=15;AN.meta.days[t]=d;AN.meta.lt=now;AN.dirty.add('an_meta');
  if(!AN.metaT)AN.metaT=setTimeout(()=>{AN.metaT=null;anSave(true)},120000);
},15000);

/* --- helpers --- */
if(!S.an)S.an={tab:'overview',rng:'30',from:'',to:'',per:'week',open:{},wrongN:20,mcqMod:'all',fcBy:'mod'};
const AN_DAY=86400000,pc=(a,b)=>b?Math.round(a/b*100):null,pct=v=>v==null?'—':v+'%';
const dkey=ms=>today(new Date(ms));
const sod=(ms=Date.now())=>{const d=new Date(ms);d.setHours(0,0,0,0);return d.getTime()};
function anRange(){const r=S.an.rng,now=Date.now();
  if(r==='all')return{f:0,t:now+1,all:1,days:null};
  if(r==='custom'){const f=S.an.from?new Date(S.an.from+'T00:00').getTime():0,t=S.an.to?new Date(S.an.to+'T23:59:59').getTime():now+1;return{f,t,all:!S.an.from&&!S.an.to,days:f?Math.ceil((Math.min(t,now)-f)/AN_DAY):null}}
  const n=+r;return{f:sod()-(n-1)*AN_DAY,t:now+1,all:0,days:n}}
function anMq(){if(AN._mqv===AN.ver)return AN._mq;const a=[],AL=typeof MCQ_ALIAS!=='undefined'?MCQ_ALIAS:{};for(const k of Object.keys(AN.mon))for(const e of AN.mon[k].mq)a.push(AL[e[0]]!=null?[AL[e[0]],...e.slice(1)]:e);a.sort((x,y)=>x[1]-y[1]);AN._mq=a;AN._mqv=AN.ver;return a}
function anOs(){if(AN._osv===AN.ver)return AN._os;const a=[];for(const k of Object.keys(AN.mon))for(const e of AN.mon[k].os)if(OSPE[e[0]])a.push(e);a.sort((x,y)=>x[1]-y[1]);AN._os=a;AN._osv=AN.ver;return a}
const inR=(ms,R)=>ms>=R.f&&ms<=R.t;
let AN_BANK=null;function anBank(){if(AN_BANK)return AN_BANK;const b={};for(const q of MCQS){((b[q.mod]=b[q.mod]||{})[q.subj]=b[q.mod][q.subj]||{})[q.topic]=(b[q.mod][q.subj][q.topic]||[]);b[q.mod][q.subj][q.topic].push(q.id)}return AN_BANK=b}
const anFmtT=ms=>{if(!ms)return '—';const s=Math.round(ms/1000);return s<60?s+'s':Math.floor(s/60)+'m '+String(s%60).padStart(2,'0')+'s'};
const anFmtH=sec=>{const m=Math.round(sec/60);return m<60?m+' min':Math.floor(m/60)+'h '+(m%60)+'m'};
const anDate=ms=>new Date(ms).toLocaleDateString(undefined,{day:'numeric',month:'short'});
const anDateY=ms=>new Date(ms).toLocaleDateString(undefined,{day:'numeric',month:'short',year:'numeric'});
const CLS={str:['Strong','ok'],imp:['Improving','g'],rev:['Needs revision','amb'],weak:['Weak','red'],na:['Not attempted','mute'],ins:['Insufficient data','mute']};
const anBadge=k=>`<span class="anb anb-${CLS[k][1]}">${CLS[k][0]}</span>`;
function anClass(n,acc,trend){const T=AN.meta.th;if(!n)return 'na';if(n<T.minN)return 'ins';if(trend!=null&&trend>=T.imp&&acc<T.strong)return 'imp';if(acc>=T.strong)return 'str';if(acc<T.weak)return 'weak';return 'rev'}
function anTrend(ev){const T=AN.meta.th;ev=ev.filter(e=>e[2]!==-1);if(ev.length<T.minN)return null;const h=Math.floor(ev.length/2),a=ev.slice(0,h),b=ev.slice(h);const acc=x=>x.filter(e=>e[2]===1).length/x.length*100;return Math.round(acc(b)-acc(a))}
function anPractice(ids,n=20){ids=ids.filter(id=>QBY[id]);if(!ids.length){toast('No questions here yet');return}const st=App.prog.stats,w=new Set(App.prog.wrong);
  const r=shuffle(ids).sort((a,b)=>(w.has(b)?2:!st[b]?1:0)-(w.has(a)?2:!st[a]?1:0));startQuiz(r.slice(0,n),'practice')}

/* --- MCQ aggregation --- */
function mcqAgg(R){
  const per={},ev=anMq();
  if(R.all)for(const[id,s]of Object.entries(App.prog.stats))per[id]={c:num(s[0]),n:num(s[1]),un:0,ms:0,mc:0,last:0,ev:[]};
  for(const e of ev){const ms=e[1]*1000;if(!inR(ms,R))continue;let o=per[e[0]];
    if(!o){o=per[e[0]]={c:0,n:0,un:0,ms:0,mc:0,last:0,ev:[]};if(R.all&&e[2]!==-1){o.c=e[2]===1?1:0;o.n=1}}
    if(!R.all&&e[2]!==-1){o.n++;if(e[2]===1)o.c++}
    if(e[2]===-1)o.un++;if(e[3]>0&&e[2]!==-1){o.ms+=e[3];o.mc++}o.last=Math.max(o.last,ms);o.ev.push(e)}
  const tree={},tot={c:0,n:0,un:0,ms:0,mc:0,q:0,multi:0,del:0};
  for(const[id,o]of Object.entries(per)){if(!o.n&&!o.un)continue;tot.c+=o.c;tot.n+=o.n;tot.un+=o.un;tot.ms+=o.ms;tot.mc+=o.mc;if(o.n)tot.q++;if(o.n>1)tot.multi++;
    const q=QBY[id];if(!q){tot.del++;continue}
    const M=tree[q.mod]=tree[q.mod]||{c:0,n:0,un:0,ms:0,mc:0,ev:[],s:{}},Sb=M.s[q.subj]=M.s[q.subj]||{c:0,n:0,un:0,ms:0,mc:0,ev:[],t:{}},T=Sb.t[q.topic]=Sb.t[q.topic]||{c:0,n:0,un:0,ms:0,mc:0,ev:[],q:0,last:0};
    for(const X of[M,Sb,T]){X.c+=o.c;X.n+=o.n;X.un+=o.un;X.ms+=o.ms;X.mc+=o.mc;X.ev.push(...o.ev)}if(o.n)T.q++;T.last=Math.max(T.last,o.last)}
  for(const M of Object.values(tree)){M.ev.sort((a,b)=>a[1]-b[1]);for(const Sb of Object.values(M.s)){Sb.ev.sort((a,b)=>a[1]-b[1]);for(const T of Object.values(Sb.t))T.ev.sort((a,b)=>a[1]-b[1])}}
  return{per,tree,tot}}
function anTopics(A){const out=[],B=anBank();
  for(const[m,SB]of Object.entries(B))for(const[s,TB]of Object.entries(SB))for(const[t,ids]of Object.entries(TB)){
    const T=A.tree[m]&&A.tree[m].s[s]&&A.tree[m].s[s].t[t],n=T?T.n:0,acc=T?pc(T.c,T.n):null,tr=T?anTrend(T.ev):null;
    out.push({m,s,t,ids,n,c:T?T.c:0,acc,tr,cls:anClass(n,acc,tr),bank:ids.length,seen:T?T.q:0,last:T?T.last:0,avg:T&&T.mc?T.ms/T.mc:0})}
  return out}

/* --- OSPE helpers --- */
const OSPE_CAT=[[/^Histology/,'Histology','Anatomy'],[/^Embryology|heart tube|lung development|congenital/i,'Embryology','Embryology'],[/X-ray/,'X-rays & imaging','Anatomy'],
 [/Graph|curves/i,'Graphs & lab interpretation','Physiology'],[/collection tubes|instrument/i,'Instruments & lab equipment','Biochemistry'],
 [/test|Lipid|Urine|bilirubin|urea cycle|acetic/i,'Biochemistry practicals','Biochemistry'],[/Clinical photo|Clinical image/i,'Clinical examination photos','Anatomy'],[/./,'Anatomy specimens & diagrams','Anatomy']];
function ospeCat(s){if(s.subj)return{cat:s.subj+' images',subj:s.subj};for(const[r,c,sub]of OSPE_CAT)if(r.test(s.title))return{cat:c,subj:/Physiology/.test(sub)?'Physiology':sub};return{cat:'Other',subj:'Anatomy'}}
OSPE.forEach(s=>{if(/tube|blood collection/i.test(s.title))s.anSubj='Physiology';if(/muscle contraction|flow-volume/i.test(s.title))s.anSubj='Physiology'});
const ospeSubj=s=>s.anSubj||ospeCat(s).subj;
function osAgg(R){const ev=anOs().filter(e=>inR(e[1]*1000,R)),T=AN.meta.th,per={};
  for(const e of ev){const o=per[e[0]]=per[e[0]]||{att:[]};o.att.push(e)}
  if(R.all)for(const[id,b]of Object.entries(App.prog.ospeBest)){if(!OSPE[id])continue;if(!per[id])per[id]={att:[],pre:num(b)}}
  const rows=Object.entries(per).map(([id,o])=>{const s=OSPE[id],max=ospeTot(s),last=o.att.length?o.att[o.att.length-1]:null,best=Math.max(num(App.prog.ospeBest[id]),...o.att.map(a=>a[2]));
    const scores=o.att.map(a=>a[3]?a[2]/a[3]*100:0),avg=scores.length?scores.reduce((a,b)=>a+b,0)/scores.length:(o.pre!=null?o.pre/max*100:null);
    const fails=scores.filter(x=>x<T.pass).length,lp=last?Math.round(last[2]/last[3]*100):(o.pre!=null?Math.round(o.pre/max*100):null);
    return{id:+id,s,max,att:o.att,pre:o.pre,best,bestP:Math.round(best/max*100),avg:avg==null?null:Math.round(avg),lastP:lp,fails,n:o.att.length||(o.pre!=null?1:0),...ospeCat(s),subj:ospeSubj(s)}});
  const n=rows.reduce((a,r)=>a+r.n,0),passed=rows.filter(r=>(r.lastP??0)>=T.pass).length,timed=ev.filter(e=>e[4]>0);
  return{rows,ev,n,stations:rows.length,passed,failed:rows.length-passed,avg:rows.length?Math.round(rows.reduce((a,r)=>a+(r.avg||0),0)/rows.length):null,avgT:timed.length?timed.reduce((a,e)=>a+e[4],0)/timed.length:0,outOfTime:timed.filter(e=>e[4]>=295).length,timed:timed.length}}

/* --- flashcard helpers --- */
function fcAgg(R){const ids=fcAll().map(c=>c.id),C=fcCounts(ids),now=Date.now(),eod=endOfToday(),sd=sod();let over=0,tom=0,d7=0,d30=0,forgot=0,lapses=0,unrev=0;
  for(const id of ids){const c=cs(id);if(c.st===0){unrev++;continue}if(c.due<sd)over++;else if(c.due>eod&&c.due<=eod+AN_DAY)tom++;if(c.due>eod&&c.due<=eod+7*AN_DAY)d7++;if(c.due>eod&&c.due<=eod+30*AN_DAY)d30++;if(c.lapses>0)forgot++;lapses+=c.lapses}
  const h=FC.hist.filter(x=>inR(x[1],R)),rate=[0,0,0,0];h.forEach(x=>{if(x[2]>=1&&x[2]<=4)rate[x[2]-1]++});
  if(R.all){const L=[0,0,0,0];for(const v of Object.values(FC.log))for(let i=0;i<4;i++)L[i]+=num(v[i]);if(L.reduce((a,b)=>a+b,0)>rate.reduce((a,b)=>a+b,0))rate.splice(0,4,...L)}
  const rev=h.filter(x=>x[3]>0),ok=rev.filter(x=>x[2]>1).length,totalRev=rate.reduce((a,b)=>a+b,0);
  return{ids,C,over,tom,d7,d30,forgot,lapses,unrev,rate,totalRev,recall:pc(ok,rev.length),recallN:rev.length,h}}
function fcGroup(by,R){const g={};const h=FC.hist.filter(x=>inR(x[1],R));const key=c=>by==='mod'?anMN(c.mod):by==='subj'?c.subj:by==='deck'?(c.src==='mine'?'My cards':c.src==='core'?'Core deck':c.src==='mcq'?'MCQ-based cards':c.src==='clin'?'Clinical & slide cards':'Community'):(c.topic||'General');
  for(const c of fcAll()){const k=key(c),o=g[k]=g[k]||{n:0,m:0,w:0,lap:0,r:0,ok:0,ids:[]};o.n++;o.ids.push(c.id);if(isMastered(c.id))o.m++;if(isWeak(c.id))o.w++;o.lap+=cs(c.id).lapses}
  for(const x of h){if(x[3]<=0)continue;const c=fcById(x[0]);if(!c)continue;const o=g[key(c)];if(!o)continue;o.r++;if(x[2]>1)o.ok++}
  return Object.entries(g).map(([k,o])=>({k,...o,recall:pc(o.ok,o.r)})).sort((a,b)=>b.n-a.n)}

/* --- daily activity (all sources) --- */
function anDays(){const d={},add=(k,f,v)=>{const o=d[k]=d[k]||{q:0,qc:0,o:0,f:0,sec:0,ses:0};o[f]+=v};
  for(const e of anMq()){if(e[2]===-1)continue;const k=dkey(e[1]*1000);add(k,'q',1);if(e[2]===1)add(k,'qc',1)}
  const st=AN.meta?num(AN.meta.start):Date.now();for(const h of App.prog.hist)if(h.t<st){const k=dkey(h.t);add(k,'q',num(h.n));add(k,'qc',num(h.c));add(k,'ses',1)}
  for(const e of anOs())add(dkey(e[1]*1000),'o',1);
  for(const[k,v]of Object.entries(FC.log))add(k,'f',num(v[0])+num(v[1])+num(v[2])+num(v[3]));
  /* a study session = a burst of activity; a gap of 30+ minutes starts a new one */
  const ts=[];for(const e of anMq())ts.push(e[1]*1000);for(const e of anOs())ts.push(e[1]*1000);for(const x of FC.hist)ts.push(x[1]);
  ts.sort((a,b)=>a-b);const burst={};let prev=0;for(const t of ts){if(t-prev>30*60000){const k=dkey(t);burst[k]=(burst[k]||0)+1}prev=t}
  /* active time = the study timer, but never less than the time actually measured on questions and stations */
  const meas={};for(const e of anMq())if(e[3]>0&&e[2]!==-1){const k=dkey(e[1]*1000);meas[k]=(meas[k]||0)+Math.min(e[3],180000)/1000}
  for(const e of anOs())if(e[4]>0){const k=dkey(e[1]*1000);meas[k]=(meas[k]||0)+e[4]}
  const tsec={};if(AN.meta)for(const[k,v]of Object.entries(AN.meta.days))tsec[k]=num(v[0]);
  for(const k of new Set([...Object.keys(meas),...Object.keys(tsec)]))add(k,'sec',Math.round(Math.max(num(tsec[k]),num(meas[k]))));
  const tick=AN.meta?AN.meta.days:{};for(const k of new Set([...Object.keys(burst),...Object.keys(tick)])){const o=d[k]=d[k]||{q:0,qc:0,o:0,f:0,sec:0,ses:0};o.ses=Math.max(o.ses,num(burst[k]),num(tick[k]&&tick[k][1]))}
  return d}
const dayItems=o=>o?o.q+o.o+o.f:0;
function anStreaks(D){const act=k=>D[k]&&(dayItems(D[k])>0||D[k].sec>=60);const ks=Object.keys(D).filter(act).sort();let best=0,run=0,prev=null;
  for(const k of ks){const t=new Date(k+'T12:00').getTime();run=prev&&Math.round((t-prev)/AN_DAY)===1?run+1:1;best=Math.max(best,run);prev=t}
  let cur=0;const d=new Date();if(!act(today(d)))d.setDate(d.getDate()-1);while(act(today(d))){cur++;d.setDate(d.getDate()-1)}
  return{active:ks.length,best,cur}}

/* --- charts --- */
function tipInit(){if(window._antip)return;const t=document.createElement('div');t.id='antip';document.body.appendChild(t);window._antip=t;
  const show=(e,el)=>{t.innerHTML=el.getAttribute('data-tip');t.style.display='block';const r=t.getBoundingClientRect();let x=e.clientX+12,y=e.clientY-r.height-10;if(x+r.width>innerWidth-8)x=e.clientX-r.width-12;if(y<8)y=e.clientY+16;t.style.left=x+'px';t.style.top=y+'px'};
  document.addEventListener('pointermove',e=>{const el=e.target.closest&&e.target.closest('[data-tip]');if(el)show(e,el);else t.style.display='none'},{passive:true});
  document.addEventListener('pointerdown',e=>{const el=e.target.closest&&e.target.closest('[data-tip]');if(el)show(e,el)},{passive:true});
  document.addEventListener('scroll',()=>t.style.display='none',{passive:true})}
const tipA=s=>String(s).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;');
function lineSvg(series,labels,{max=100,unit='%',h=190}={}){
  const W=680,H=h,pl=36,pr=14,pt=12,pb=26,n=labels.length,iw=W-pl-pr,ih=H-pt-pb;
  const X=i=>pl+(n<=1?iw/2:i*iw/(n-1)),Y=v=>pt+ih*(1-v/max);
  let g='';for(let k=0;k<=4;k++){const v=max*k/4,y=Y(v);g+=`<line x1="${pl}" x2="${W-pr}" y1="${y}" y2="${y}" class="angrid"/><text x="${pl-6}" y="${y+3}" text-anchor="end" class="anax">${Math.round(v)}${unit}</text>`}
  const step=Math.max(1,Math.ceil(n/7));labels.forEach((l,i)=>{if(i%step===0||i===n-1)g+=`<text x="${X(i)}" y="${H-8}" text-anchor="middle" class="anax">${esc(l)}</text>`});
  series.forEach((s,si)=>{let d='',pen=false;s.v.forEach((v,i)=>{if(v==null){pen=false;return}d+=(pen?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);pen=true});
    g+=`<path d="${d}" fill="none" stroke="${s.c}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
    s.v.forEach((v,i)=>{if(v==null)return;const tip=`<b>${esc(labels[i])}</b><br>${esc(s.name)}: ${v}${unit}${s.n?` · ${s.n[i]} ${s.nl||'answers'}`:''}`;
      g+=`<circle cx="${X(i)}" cy="${Y(v)}" r="3.5" fill="${s.c}" stroke="var(--s1)" stroke-width="2"/><circle cx="${X(i)}" cy="${Y(v)}" r="11" fill="transparent" data-tip="${tipA(tip)}"/>`})});
  const leg=series.length>1?`<div class="anleg">${series.map(s=>`<span><i style="background:${s.c}"></i>${esc(s.name)}</span>`).join('')}</div>`:'';
  return leg+`<svg class="ansvg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" style="height:${H}px">${g}</svg>`}
function vbarSvg(vals,labels,tips,{h=150,color='var(--g)'}={}){const W=680,H=h,pl=30,pr=8,pt=10,pb=24,n=vals.length,iw=W-pl-pr,ih=H-pt-pb,max=Math.max(1,...vals),bw=Math.max(2,Math.min(22,iw/n*0.62));
  const nice=max<=5?5:Math.ceil(max/5)*5;let g='';for(let k=0;k<=2;k++){const v=nice*k/2,y=pt+ih*(1-v/nice);g+=`<line x1="${pl}" x2="${W-pr}" y1="${y}" y2="${y}" class="angrid"/><text x="${pl-5}" y="${y+3}" text-anchor="end" class="anax">${Math.round(v)}</text>`}
  const step=Math.max(1,Math.ceil(n/8));vals.forEach((v,i)=>{const cx=pl+iw*(i+.5)/n,bh=v?Math.max(2,ih*v/nice):0;if(bh)g+=`<rect x="${cx-bw/2}" y="${pt+ih-bh}" width="${bw}" height="${bh}" rx="${Math.min(3,bw/2)}" fill="${color}"/>`;
    g+=`<rect x="${cx-iw/n/2}" y="${pt}" width="${iw/n}" height="${ih}" fill="transparent" data-tip="${tipA(tips[i])}"/>`;if(i%step===0)g+=`<text x="${cx}" y="${H-8}" text-anchor="middle" class="anax">${esc(labels[i])}</text>`});
  return `<svg class="ansvg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" style="height:${H}px">${g}</svg>`}
function hbar(label,v,max,{val,tip,color='var(--g)',click,sub}={}){return `<div class="anhb ${click?'tap':''}" ${click?`onclick="${click}"`:''} ${tip?`data-tip="${tipA(tip)}"`:''}><div class="lb"><span>${label}</span>${sub?`<small>${sub}</small>`:''}</div><div class="tr"><i style="width:${max?Math.max(0,Math.min(100,v/max*100)):0}%;background:${color}"></i></div><b>${val??v}</b></div>`}
const clsColor=k=>({str:'var(--ok)',imp:'var(--g)',rev:'var(--amb)',weak:'var(--red)'}[k]||'var(--gl3)');
function ringSeg(parts,center,sub){let a=0;const tot=parts.reduce((x,p)=>x+p.v,0);const stops=tot?parts.map(p=>{const s=a;a+=p.v/tot*360;return `${p.c} ${s}deg ${a}deg`}).join(','):'var(--bd) 0deg 360deg';
  return `<div class="anring"><div class="d" style="background:conic-gradient(${stops})"><div class="h"><b>${center}</b><small>${sub||''}</small></div></div><div class="anleg col">${parts.map(p=>`<span><i style="background:${p.c}"></i>${esc(p.l)} <b>${p.v.toLocaleString()}</b>${tot?` <small>(${Math.round(p.v/tot*100)}%)</small>`:''}</span>`).join('')}</div></div>`}
function buckets(R){const now=Date.now(),f=R.f||Math.min(...[AN.meta?AN.meta.start:now,...App.prog.hist.map(h=>h.t),...FC.hist.map(x=>x[1]),...anMq().slice(0,1).map(e=>e[1]*1000)].filter(Boolean)),days=Math.ceil((Math.min(R.t,now)-f)/AN_DAY)+1;
  const unit=days<=31?'day':days<=130?'week':'month',out=[];
  if(unit==='day'){for(let t=sod(f);t<=Math.min(R.t,now);t+=AN_DAY){out.push({f:t,t:t+AN_DAY-1,l:anDate(t)})}}
  else if(unit==='week'){let t=sod(f);const d=new Date(t);t-=((d.getDay()+6)%7)*AN_DAY;for(;t<=Math.min(R.t,now);t+=7*AN_DAY)out.push({f:t,t:t+7*AN_DAY-1,l:anDate(t)})}
  else{const d=new Date(f);d.setDate(1);d.setHours(0,0,0,0);while(d.getTime()<=Math.min(R.t,now)){const s=d.getTime();d.setMonth(d.getMonth()+1);out.push({f:s,t:d.getTime()-1,l:new Date(s).toLocaleDateString(undefined,{month:'short',year:'2-digit'})})}}
  return{unit,b:out.slice(-120)}}
function seriesMcq(B){const ev=anMq();return B.map(b=>{const x=ev.filter(e=>e[1]*1000>=b.f&&e[1]*1000<=b.t&&e[2]!==-1);const pre=App.prog.hist.filter(h=>h.t>=b.f&&h.t<=b.t&&h.t<num(AN.meta.start));const n=x.length+pre.reduce((a,h)=>a+num(h.n),0),c=x.filter(e=>e[2]===1).length+pre.reduce((a,h)=>a+num(h.c),0);return{n,v:pc(c,n)}})}
function seriesOs(B){const ev=anOs();return B.map(b=>{const x=ev.filter(e=>e[1]*1000>=b.f&&e[1]*1000<=b.t);const g=x.reduce((a,e)=>a+e[2],0),m=x.reduce((a,e)=>a+e[3],0);return{n:x.length,v:pc(g,m)}})}
function seriesFc(B){return B.map(b=>{const x=FC.hist.filter(h=>h[1]>=b.f&&h[1]<=b.t&&h[3]>0);return{n:x.length,v:pc(x.filter(h=>h[2]>1).length,x.length)}})}

/* --- unified subject report --- */
function anSubjects(){const A=mcqAgg({f:0,t:Date.now()+1,all:1}),O=osAgg({f:0,t:Date.now()+1,all:1}),T=AN.meta.th,rows={};
  const r=(m,s)=>rows[m+'|'+s]=rows[m+'|'+s]||{m,s,mq:{c:0,n:0},os:{g:0,x:0,n:0,st:0},fc:{ok:0,r:0},ids:[]};
  for(const[m,M]of Object.entries(A.tree))for(const[s,Sb]of Object.entries(M.s)){const o=r(m,s);o.mq.c+=Sb.c;o.mq.n+=Sb.n}
  for(const x of O.rows){const o=r(x.s.mod,x.subj);o.os.st++;if(x.att.length){x.att.forEach(a=>{o.os.g+=a[2];o.os.x+=a[3];o.os.n++})}else if(x.pre!=null){o.os.g+=x.pre;o.os.x+=x.max;o.os.n++}}
  for(const h of FC.hist){if(h[3]<=0)continue;const c=fcById(h[0]);if(!c)continue;const o=r(c.mod,c.subj);o.fc.r++;if(h[2]>1)o.fc.ok++}
  const rate=(v,ok)=>!ok||v==null?null:v>=T.strong?'str':v<T.weak?'weak':'rev';
  return Object.values(rows).map(o=>{const mq=pc(o.mq.c,o.mq.n),os=pc(o.os.g,o.os.x),fc=pc(o.fc.ok,o.fc.r);
    const parts=[rate(mq,o.mq.n>=20),rate(os,o.os.n>=2),rate(fc,o.fc.r>=20)].filter(Boolean),order=['weak','rev','str'];
    const status=!parts.length?(o.mq.n+o.os.n+o.fc.r?'ins':'na'):order.find(k=>parts.includes(k));
    const vals=[[mq,o.mq.n>=20,'MCQ (theory)'],[os,o.os.n>=2,'OSPE (practical)'],[fc,o.fc.r>=20,'Flashcard recall (memory)']].filter(x=>x[1]&&x[0]!=null);
    let gap='';if(vals.length>1){const hi=vals.reduce((a,b)=>b[0]>a[0]?b:a),lo=vals.reduce((a,b)=>b[0]<a[0]?b:a);if(hi[0]-lo[0]>=20)gap=`${lo[2]} is ${hi[0]-lo[0]} points behind ${hi[2].toLowerCase()}`}
    return{...o,mqP:mq,osP:os,fcP:fc,vol:o.mq.n+o.os.n+o.fc.r,status,gap}}).filter(o=>MODULES[o.m]).sort((a,b)=>Object.keys(MODULES).indexOf(a.m)-Object.keys(MODULES).indexOf(b.m)||b.vol-a.vol)}

/* --- recommendations (derived only from measured data) --- */
function anRecs(){const recs=[],T=AN.meta.th,A=mcqAgg({f:0,t:Date.now()+1,all:1}),tp=anTopics(A);
  const subj=[];for(const[m,M]of Object.entries(A.tree))for(const[s,Sb]of Object.entries(M.s))if(Sb.n>=Math.max(20,T.minN*2))subj.push({m,s,n:Sb.n,acc:pc(Sb.c,Sb.n)});
  subj.sort((a,b)=>a.acc-b.acc);const ws=subj.find(x=>x.acc<T.strong);
  if(ws){const tps=tp.filter(t=>t.m===ws.m&&t.s===ws.s&&t.n>=T.minN).sort((a,b)=>a.acc-b.acc),wt=tps[0];const ids=wt?wt.ids:tp.filter(t=>t.m===ws.m&&t.s===ws.s).flatMap(t=>t.ids);
    recs.push({k:'mcq',t:`${anMN(ws.m)} · ${ws.s}: ${ws.acc}% MCQ accuracy across ${ws.n} attempts`,d:wt?`Your weakest topic here is ${esc(wt.t)} at ${wt.acc}% across ${wt.n} attempts. Complete a 20-question session on it.`:`Complete a 20-question session in this subject.`,a:'Practise 20 MCQs',fn:`anPractice(AN_IDS[${anIdx(ids)}],20)`})}
  tp.filter(t=>t.cls==='weak').sort((a,b)=>a.acc-b.acc).slice(ws?1:0,ws?3:2).forEach(t=>recs.push({k:'mcq',t:`${esc(t.t)}: ${t.acc}% across ${t.n} attempts`,d:`${anMN(t.m)} · ${t.s}. Below your ${T.weak}% weak threshold.`,a:'Practise this topic',fn:`anPractice(AN_IDS[${anIdx(t.ids)}],20)`}));
  const O=osAgg({f:0,t:Date.now()+1,all:1}),wst=O.rows.filter(r=>r.lastP!=null&&r.lastP<T.pass).sort((a,b)=>b.fails-a.fails||a.lastP-b.lastP).slice(0,2);
  wst.forEach(r=>recs.push({k:'ospe',t:`OSPE: ${esc(r.s.title)}, last score ${r.lastP}%`,d:`${r.fails>1?`Below ${T.pass}% in ${r.fails} attempts. `:''}Best so far ${r.best}/${r.max}.`,a:'Revisit station',fn:`openStation(${r.id})`}));
  const F=fcAgg({f:0,t:Date.now()+1,all:1});
  if(F.over)recs.push({k:'fc',t:`${F.over} flashcard${F.over>1?'s are':' is'} overdue`,d:`Plus ${F.C.due-F.over>0?F.C.due-F.over:0} due today. Overdue cards are the ones you are most likely to have forgotten.`,a:'Review due cards',fn:`fsStart('daily',fcAll().map(c=>c.id))`});
  if(F.C.w>=5)recs.push({k:'fc',t:`${F.C.w} weak flashcards`,d:`Cards you have forgotten twice or more, or rated hard repeatedly.`,a:'Drill weak cards',fn:`fsStart('weak',fcAll().map(c=>c.id))`});
  const nw=App.prog.wrong.length;if(nw>=5)recs.push({k:'mcq',t:`${nw} MCQs still marked wrong`,d:`Questions you got wrong and have not yet answered correctly since.`,a:'Retry 20 of them',fn:`anPractice(App.prog.wrong.slice(),20)`});
  const now=Date.now(),act=new Set(Object.keys(A.tree));const neg=tp.filter(t=>act.has(t.m)&&t.n>=T.minN&&t.last&&now-t.last>21*AN_DAY&&t.cls!=='str').sort((a,b)=>a.last-b.last)[0];
  if(neg)recs.push({k:'mcq',t:`Not practised for ${Math.floor((now-neg.last)/AN_DAY)} days: ${esc(neg.t)}`,d:`${neg.acc}% across ${neg.n} attempts when you last practised it.`,a:'Practise again',fn:`anPractice(AN_IDS[${anIdx(neg.ids)}],15)`});
  const un=tp.filter(t=>act.has(t.m)&&!t.n&&t.bank>=10).sort((a,b)=>b.bank-a.bank)[0];
  if(un)recs.push({k:'mcq',t:`Never attempted: ${esc(un.t)}`,d:`${anMN(un.m)} · ${un.s}, ${un.bank} questions in the bank.`,a:'Start this topic',fn:`anPractice(AN_IDS[${anIdx(un.ids)}],15)`});
  const imp=tp.filter(t=>t.cls==='imp').sort((a,b)=>b.tr-a.tr)[0];
  if(imp)recs.push({k:'mcq',t:`Improving: ${esc(imp.t)} (+${imp.tr} points)`,d:`Now ${imp.acc}% across ${imp.n} attempts. Keep going until it reaches ${T.strong}%.`,a:'Continue practice',fn:`anPractice(AN_IDS[${anIdx(imp.ids)}],15)`});
  return recs}
let AN_IDS=[];const anIdx=ids=>{AN_IDS.push(ids);return AN_IDS.length-1};

/* ===================== VIEW ===================== */
const AN_TABS_ALL=[['overview','Overview'],['mcq','MCQs'],['ospe','OSPE'],['fc','Flashcards'],['subjects','Subjects'],['weak','Weak spots'],['activity','Activity'],['exam','Exam readiness']];
/* years without OSPE stations or flashcards don't show those tabs */
const AN_TABS=AN_TABS_ALL.filter(([k])=>(k!=='ospe'||FEAT.ospe)&&(k!=='fc'||FEAT.flash));
function anSet(k,v){S.an[k]=v;keep()}
function rangeBar(){const r=S.an.rng;return `<div class="row wrap anrng" style="gap:10px;margin-bottom:18px"><div class="seg">${[['7','7 days'],['30','30 days'],['90','90 days'],['all','All time'],['custom','Custom']].map(([k,l])=>`<button class="${r===k?'on':''}" onclick="anSet('rng','${k}')">${l}</button>`).join('')}</div>
  ${r==='custom'?`<div class="row" style="gap:6px"><input type="date" class="fsel" value="${S.an.from}" max="${today()}" onchange="anSet('from',this.value)"><span class="t3 sm">to</span><input type="date" class="fsel" value="${S.an.to}" max="${today()}" onchange="anSet('to',this.value)"></div>`:''}</div>`}
function anEmpty(t,p,btn=''){return `<div class="anempty"><b>${t}</b><p>${p}</p>${btn}</div>`}
function vAnalytics(){tipInit();AN_IDS=[];
  const head=`<div class="head"><h1>Analytics</h1><p>${FEAT.flash?'Your performance across MCQs, OSPE and flashcards, calculated from your own practice.':FEAT.ospe?'Your performance across MCQs and OSPE, calculated from your own practice.':'Your MCQ performance and study activity, calculated from your own practice.'}</p></div>
   <div class="seg fctabs antabs" style="margin-bottom:20px">${AN_TABS.map(([k,l])=>`<button class="${S.an.tab===k?'on':''}" onclick="anSet('tab','${k}')">${l}</button>`).join('')}</div>`;
  if(!AN.ok)return head+(AN.metaBad?`<div class="card empty"><p><b>Couldn't load your analytics yet.</b></p><p class="sm t2">Your history is safe. Check your internet connection; we'll keep retrying.</p><button class="btn sm pri" style="margin-top:10px" onclick="clearTimeout(AN.retryT);AN.loading=false;anLoad();keep()">Retry now</button></div>`:`<div class="card empty"><div class="spin" style="margin:0 auto"></div><p style="margin-top:14px">Loading your analytics…</p></div>`);
  const warn=AN.err?`<div class="anwarn">Some of your history couldn't be loaded, so a few numbers may be low. New activity is still recorded. <button class="btn sm" onclick="anLoad()">Retry</button></div>`:'';
  if(!AN_TABS.some(t=>t[0]===S.an.tab))S.an.tab='overview';
  let body='';try{body=({overview:anOverview,mcq:anMcqTab,ospe:anOspeTab,fc:anFcTab,subjects:anSubjTab,weak:anWeakTab,activity:anActTab,exam:anExamTab}[S.an.tab]||anOverview)()}catch(e){console.error(e);body=anEmpty("This section couldn't be calculated",'Please reload the page. Your data is safe.')}
  return head+warn+body}

function anOverview(){const R=anRange(),A=mcqAgg(R),O=osAgg(R),F=fcAgg(R),D=anDays(),ST=anStreaks(D),T=AN.meta.th;
  const dIn=Object.entries(D).filter(([k])=>{const t=new Date(k+'T00:00').getTime();return R.all||(t>=sod(R.f)&&t<=R.t)});
  const ses=dIn.reduce((a,[,o])=>a+o.ses,0),sec=dIn.reduce((a,[,o])=>a+o.sec,0);
  const mq=pc(A.tot.c,A.tot.n),os=O.ev.length?pc(O.ev.reduce((a,e)=>a+e[2],0),O.ev.reduce((a,e)=>a+e[3],0)):(R.all&&O.rows.length?Math.round(O.rows.reduce((a,r)=>a+r.bestP,0)/O.rows.length):null);
  const fc=F.recall,parts=[[mq,A.tot.n>=20],[os,O.n>=2],[fc,F.recallN>=20]].filter(x=>x[1]&&x[0]!=null).map(x=>x[0]);const score=parts.length?Math.round(parts.reduce((a,b)=>a+b,0)/parts.length):null;
  const K=(lbl,v,sub,tab)=>`<button class="ank" onclick="anSet('tab','${tab}')"><span class="l">${lbl}</span><b>${v}</b><small>${sub}</small></button>`;
  const B=buckets(R),labels=B.b.map(b=>b.l),sm=seriesMcq(B.b),so=seriesOs(B.b),sf=seriesFc(B.b);
  const act=B.b.map(b=>{let q=0,o=0,f=0,s=0;for(const[k,v]of Object.entries(D)){const t=new Date(k+'T12:00').getTime();if(t>=b.f&&t<=b.t){q+=v.q;o+=v.o;f+=v.f;s+=v.sec}}return{q,o,f,s}});
  const recs=anRecs();
  return rangeBar()+`
  <div class="card anhero"><div><div class="xs t3 b">OVERALL PERFORMANCE SCORE</div><div class="anbig">${score==null?'—':score+'%'}</div>
    <p class="sm t2">${score==null?(FEAT.flash?'Not enough data yet. You need at least 20 MCQ answers, 2 OSPE attempts or 20 flashcard reviews in this period.':FEAT.ospe?'Not enough data yet. You need at least 20 MCQ answers or 2 OSPE attempts in this period.':'Not enough data yet. Answer at least 20 MCQs in this period.'):`Average of ${parts.length===3?'MCQ accuracy, OSPE score and flashcard recall':parts.length===2?'two measured areas':'one measured area'}, weighted equally. Each area only counts once it has enough data (20 MCQs, 2 OSPE attempts, 20 card reviews).`}</p></div>
    <div class="anstreak"><div><b>${ST.cur}</b><small>day streak</small></div><div><b>${ST.active}</b><small>active days</small></div><div><b>${ST.best}</b><small>best streak</small></div></div></div>
  <div class="ankgrid">
   ${K('MCQs attempted',A.tot.n.toLocaleString(),`${A.tot.q.toLocaleString()} different questions`,'mcq')}
   ${K('MCQ accuracy',pct(mq),`${A.tot.c.toLocaleString()} correct`,'mcq')}
   ${!FEAT.ospe?'':`${K('OSPE stations',O.stations,`${O.n} attempt${O.n===1?'':'s'}`,'ospe')}
   ${K('OSPE score',pct(os),`pass mark ${T.pass}%`,'ospe')}`}${!FEAT.flash?'':`
   ${K('Cards reviewed',F.totalRev.toLocaleString(),`${F.C.total-F.unrev} cards studied`,'fc')}
   ${K('Flashcard recall',pct(fc),`${F.recallN} reviews of seen cards`,'fc')}`}
   ${K('Study sessions',ses,sec?anFmtH(sec)+' active study time':'study time is counted while you practise','activity')}
   ${K('Active days',dIn.filter(([,o])=>dayItems(o)||o.sec>=60).length,`${ST.cur}-day streak now`,'activity')}
  </div>
  <div class="ansec"><h2>What to do next</h2></div>
  ${recs.length?`<div class="grid c2" style="gap:12px">${recs.filter(r=>r.k==='mcq'||(r.k==='ospe'&&FEAT.ospe)||(r.k==='fc'&&FEAT.flash)).slice(0,6).map(r=>`<div class="card anrec"><div class="pill ${r.k==='ospe'?'a':r.k==='fc'?'':'g'}" style="margin-bottom:8px">${r.k==='mcq'?'MCQs':r.k==='ospe'?'OSPE':'Flashcards'}</div><b>${r.t}</b><p class="sm t2">${r.d}</p><button class="btn sm pri" onclick="${r.fn}">${r.a} ${ic('arrow','s')}</button></div>`).join('')}</div>`:anEmpty('No recommendations yet','Recommendations appear once you have answered enough questions for a pattern to show (at least '+T.minN+' per topic).',`<button class="btn pri sm" onclick="go('practice')">Start practising</button>`)}
  <div class="ansec"><h2>Trends</h2><span class="xs t3 b">${B.unit==='day'?'Daily':B.unit==='week'?'Weekly':'Monthly'} · ${labels.length} points</span></div>
  <div class="grid c2" style="gap:14px">
   <div class="card anc"><h3>Study activity</h3><p class="xs t3">${FEAT.flash?'Questions, stations and cards':FEAT.ospe?'Questions and stations':'Questions answered'} per ${B.unit}</p>${act.some(a=>a.q+a.o+a.f)?vbarSvg(act.map(a=>a.q+a.o+a.f),labels,act.map((a,i)=>`<b>${labels[i]}</b><br>${a.q} MCQs · ${a.o} stations · ${a.f} cards${a.s?`<br>${anFmtH(a.s)} active`:''}`)):anEmpty('No activity in this period',FEAT.flash?'Practice MCQs, OSPE stations or flashcards to see it here.':FEAT.ospe?'Practise MCQs or OSPE stations to see it here.':'Practise MCQs to see it here.')}</div>
   <div class="card anc"><h3>MCQ accuracy</h3><p class="xs t3">Correct answers per ${B.unit}</p>${sm.some(x=>x.v!=null)?lineSvg([{name:'MCQ accuracy',c:'var(--g)',v:sm.map(x=>x.v),n:sm.map(x=>x.n)}],labels):anEmpty('No MCQ answers in this period','')}</div>
   ${!FEAT.ospe?'':`<div class="card anc"><h3>OSPE score</h3><p class="xs t3">Marks obtained per ${B.unit}</p>${so.some(x=>x.v!=null)?lineSvg([{name:'OSPE score',c:'var(--g)',v:so.map(x=>x.v),n:so.map(x=>x.n),nl:'attempts'}],labels):anEmpty('No OSPE attempts in this period','Station marks are recorded from now on each time you save a score.')}</div>`}
   ${!FEAT.flash?'':`<div class="card anc"><h3>Flashcard recall</h3><p class="xs t3">Reviews of seen cards not rated "Again"</p>${sf.some(x=>x.v!=null)?lineSvg([{name:'Recall',c:'var(--g)',v:sf.map(x=>x.v),n:sf.map(x=>x.n),nl:'reviews'}],labels):anEmpty('No reviews in this period','')}</div>`}
  </div>
  ${anPeriodTable()}`}
function anPeriodTable(){const per=S.an.per,ev=anMq(),os=anOs(),now=Date.now(),rows=[];
  for(let i=0;i<(per==='week'?8:6);i++){let f,t,l;if(per==='week'){const d=sod()-((new Date().getDay()+6)%7)*AN_DAY-i*7*AN_DAY;f=d;t=d+7*AN_DAY-1;l=i===0?'This week':i===1?'Last week':'Week of '+anDate(d)}else{const d=new Date();d.setDate(1);d.setHours(0,0,0,0);d.setMonth(d.getMonth()-i);f=d.getTime();d.setMonth(d.getMonth()+1);t=d.getTime()-1;l=new Date(f).toLocaleDateString(undefined,{month:'long',year:'numeric'})}
    const q=ev.filter(e=>e[1]*1000>=f&&e[1]*1000<=t&&e[2]!==-1),o=os.filter(e=>e[1]*1000>=f&&e[1]*1000<=t),h=FC.hist.filter(x=>x[1]>=f&&x[1]<=t),hr=h.filter(x=>x[3]>0);
    rows.push({l,q:q.length,qa:pc(q.filter(e=>e[2]===1).length,q.length),o:o.length,oa:pc(o.reduce((a,e)=>a+e[2],0),o.reduce((a,e)=>a+e[3],0)),f:h.length,fa:pc(hr.filter(x=>x[2]>1).length,hr.length)})}
  return `<div class="ansec"><h2>${per==='week'?'Weekly':'Monthly'} performance</h2><div class="seg"><button class="${per==='week'?'on':''}" onclick="anSet('per','week')">Weekly</button><button class="${per==='month'?'on':''}" onclick="anSet('per','month')">Monthly</button></div></div>
  <div class="card antw"><table class="antbl"><thead><tr><th>Period</th><th>MCQs</th><th>Accuracy</th>${FEAT.ospe?'<th>Stations</th><th>OSPE</th>':''}${FEAT.flash?'<th>Cards</th><th>Recall</th>':''}</tr></thead><tbody>${rows.map(r=>`<tr><td>${r.l}</td><td>${r.q}</td><td>${pct(r.qa)}</td>${FEAT.ospe?`<td>${r.o}</td><td>${pct(r.oa)}</td>`:''}${FEAT.flash?`<td>${r.f}</td><td>${pct(r.fa)}</td>`:''}</tr>`).join('')}</tbody></table>
  <p class="xs t3" style="padding:10px 14px 0">Counts here come from detailed tracking, which started ${anDateY(num(AN.meta.start))}. Earlier practice is included in all-time totals.</p></div>`}

function anMcqTab(){const R=anRange(),A=mcqAgg(R),t=A.tot,T=AN.meta.th,mods=Object.keys(MODULES).filter(m=>A.tree[m]);
  if(!t.n)return rangeBar()+anEmpty('No MCQ answers in this period','Finish a practice session or exam and your results appear here.',`<button class="btn pri sm" onclick="go('practice')">Practise MCQs</button>`);
  const wrong=t.n-t.c,flag=(App.myReports||[]).filter(r=>r.kind==='mcq').length,tp=anTopics(A);
  const ev=anMq().filter(e=>inR(e[1]*1000,R)&&e[2]!==-1&&e[3]>0),bins=[[0,15e3,'<15s'],[15e3,30e3,'15–30s'],[30e3,60e3,'30–60s'],[60e3,120e3,'1–2 min'],[120e3,1e12,'>2 min']],bc=bins.map(b=>ev.filter(e=>e[3]>=b[0]&&e[3]<b[1]).length);
  const B=buckets(R),sm=seriesMcq(B.b);
  const subjRows=[];for(const m of mods)for(const[s,Sb]of Object.entries(A.tree[m].s)){const acc=pc(Sb.c,Sb.n),tr=anTrend(Sb.ev);subjRows.push({m,s,Sb,acc,tr,cls:anClass(Sb.n,acc,tr)})}
  const seen=tp.filter(x=>x.n>=T.minN),low=[...seen].sort((a,b)=>a.acc-b.acc).slice(0,6),high=[...seen].sort((a,b)=>b.acc-a.acc).slice(0,6);
  const wrongTopics=tp.filter(x=>x.n).map(x=>({...x,w:x.n-x.c})).filter(x=>x.w>0).sort((a,b)=>b.w-a.w).slice(0,6);
  const notAtt=tp.filter(x=>!x.n&&mods.includes(x.m)).length,ins=tp.filter(x=>x.cls==='ins').length;
  const sessions={};anMq().filter(e=>inR(e[1]*1000,R)).forEach(e=>{const k=e[1]+'_'+e[4];const o=sessions[k]=sessions[k]||{t:e[1]*1000,m:e[4],n:0,c:0,un:0};o.n++;if(e[2]===1)o.c++;if(e[2]===-1)o.un++});
  const sl=Object.values(sessions).sort((a,b)=>b.t-a.t).slice(0,10);
  const preH=App.prog.hist.filter(h=>h.t<num(AN.meta.start)&&inR(h.t,R)).reverse().slice(0,Math.max(0,10-sl.length));
  return rangeBar()+`
  <div class="ankgrid">
   ${[['Attempted',t.n.toLocaleString(),`${t.q.toLocaleString()} different questions`],['Correct',t.c.toLocaleString(),pct(pc(t.c,t.n))+' accuracy'],['Incorrect',wrong.toLocaleString(),''],['Unanswered',t.un.toLocaleString(),'left blank in exams'],
     ['Avg time / question',anFmtT(t.mc?t.ms/t.mc:0),t.mc?`from ${t.mc.toLocaleString()} timed answers`:'timed from now on'],['Time on MCQs',t.ms?anFmtH(t.ms/1000):'—','while answering'],['Flagged',flag,'questions you reported'],['Repeated',t.multi.toLocaleString(),'attempted more than once']].map(([l,v,s])=>`<div class="ank st"><span class="l">${l}</span><b>${v}</b><small>${s}</small></div>`).join('')}
  </div>
  ${R.all?`<p class="xs t3" style="margin:-6px 0 14px">All-time totals include answers from before detailed tracking began on ${anDateY(num(AN.meta.start))}; time and unanswered counts start from that date.${t.del?` ${t.del} answered questions have since been removed from the bank and are counted in totals only.`:''}</p>`:''}
  <div class="grid c2" style="gap:14px">
   <div class="card anc"><h3>Correct vs incorrect</h3>${ringSeg([{l:'Correct',v:t.c,c:'var(--ok)'},{l:'Incorrect',v:wrong,c:'var(--red)'},{l:'Unanswered',v:t.un,c:'var(--gl3)'}],pct(pc(t.c,t.n)),'accuracy')}</div>
   <div class="card anc"><h3>Accuracy over time</h3>${sm.some(x=>x.v!=null)?lineSvg([{name:'Accuracy',c:'var(--g)',v:sm.map(x=>x.v),n:sm.map(x=>x.n)}],B.b.map(b=>b.l),{h:170}):anEmpty('Not enough dated answers','')}</div>
  </div>
  <div class="ansec"><h2>By subject</h2><span class="xs t3 b">${YC.name} · tap a subject for its topics</span></div>
  <div class="card antw"><table class="antbl"><thead><tr><th>Module · Subject</th><th>Attempted</th><th>Accuracy</th><th>Correct / wrong</th><th>Avg time</th><th>Trend</th><th>Status</th></tr></thead><tbody>
   ${subjRows.map(r=>{const k=r.m+'|'+r.s,op=S.an.open[k];const tps=tp.filter(x=>x.m===r.m&&x.s===r.s);const strong=tps.filter(x=>x.cls==='str').map(x=>x.t),weak=tps.filter(x=>x.cls==='weak').map(x=>x.t);
     return `<tr class="tap" onclick="S.an.open['${k}']=!S.an.open['${k}'];keep()"><td><b>${anMN(r.m)}</b> · ${esc(r.s)}</td><td>${r.Sb.n.toLocaleString()}</td><td><div class="anmini"><i style="width:${r.acc}%;background:${clsColor(r.cls)}"></i></div>${pct(r.acc)}</td><td>${r.Sb.c} / ${r.Sb.n-r.Sb.c}</td><td>${anFmtT(r.Sb.mc?r.Sb.ms/r.Sb.mc:0)}</td><td>${r.tr==null?'<span class="t3">—</span>':(r.tr>0?'▲ +':r.tr<0?'▼ ':'')+r.tr+' pts'}</td><td>${anBadge(r.cls)}</td></tr>
     ${op?`<tr class="ansub"><td colspan="7"><div class="xs t2" style="margin-bottom:8px">${weak.length?`<b style="color:var(--red)">Weak:</b> ${weak.slice(0,6).map(esc).join(', ')}. `:''}${strong.length?`<b style="color:var(--ok)">Strong:</b> ${strong.slice(0,6).map(esc).join(', ')}.`:''}${!weak.length&&!strong.length?'No topic has enough answers to classify yet.':''}</div>
       ${tps.sort((a,b)=>(b.n?1:0)-(a.n?1:0)||(a.acc??101)-(b.acc??101)).map(x=>`<div class="antopic"><span class="nm">${esc(x.t)}</span><span class="xs t3">${x.n?`${x.acc}% · ${x.n} answers · ${x.seen}/${x.bank} Qs seen`:`${x.bank} Qs, not attempted`}</span>${anBadge(x.cls)}<button class="btn sm" onclick="event.stopPropagation();anPractice(AN_IDS[${anIdx(x.ids)}],20)">Practise</button></div>`).join('')}</td></tr>`:''}`}).join('')}
  </tbody></table></div>
  <div class="grid c2" style="gap:14px;margin-top:14px">
   <div class="card anc"><h3>Lowest-accuracy topics</h3><p class="xs t3">At least ${T.minN} answers</p>${low.length?low.map(x=>hbar(esc(x.t),x.acc,100,{val:x.acc+'%',sub:`${anMN(x.m)} · ${esc(x.s)} · ${x.n} answers`,color:clsColor(x.cls),click:`anPractice(AN_IDS[${anIdx(x.ids)}],20)`,tip:`Tap to practise ${esc(x.t)}`})).join(''):anEmpty('Not enough data',`Answer at least ${T.minN} questions in a topic.`)}</div>
   <div class="card anc"><h3>Highest-accuracy topics</h3><p class="xs t3">At least ${T.minN} answers</p>${high.length?high.map(x=>hbar(esc(x.t),x.acc,100,{val:x.acc+'%',sub:`${anMN(x.m)} · ${esc(x.s)} · ${x.n} answers`,color:clsColor(x.cls),click:`anPractice(AN_IDS[${anIdx(x.ids)}],20)`})).join(''):anEmpty('Not enough data','')}</div>
   <div class="card anc"><h3>Most wrong answers by topic</h3><p class="xs t3">Concepts you get wrong most often</p>${wrongTopics.length?wrongTopics.map(x=>hbar(esc(x.t),x.w,wrongTopics[0].w,{val:x.w,sub:`${x.acc}% accuracy · ${x.n} answers`,color:'var(--red)',click:`anPractice(AN_IDS[${anIdx(x.ids)}],20)`})).join(''):anEmpty('No wrong answers','')}</div>
   <div class="card anc"><h3>Time per question</h3><p class="xs t3">How long your answers took</p>${ev.length?bins.map((b,i)=>hbar(b[2],bc[i],Math.max(...bc),{val:bc[i],tip:`${bc[i]} answers took ${b[2]}`})).join(''):anEmpty('No timed answers yet','Time per question is recorded from now on.')}</div>
  </div>
  <p class="sm t2" style="margin:14px 2px 0">${notAtt} topic${notAtt===1?'':'s'} in the modules you practise ${notAtt===1?'has':'have'} not been attempted, and ${ins} ${ins===1?'has':'have'} fewer than ${T.minN} answers (insufficient data). See <a href="#" onclick="anSet('tab','weak');return false">Weak spots</a>.</p>
  ${anWrongBlock()}
  <div class="ansec"><h2>Attempt history</h2></div>
  <div class="card antw">${sl.length||preH.length?`<table class="antbl"><thead><tr><th>Date</th><th>Type</th><th>Questions</th><th>Score</th></tr></thead><tbody>${sl.map(s=>`<tr><td>${anDateY(s.t)} · ${new Date(s.t).toLocaleTimeString(undefined,{hour:'numeric',minute:'2-digit'})}</td><td>${s.m?'Exam':'Practice'}</td><td>${s.n}${s.un?` <span class="t3">(${s.un} blank)</span>`:''}</td><td><b>${pc(s.c,s.n)}%</b> <span class="t3">${s.c}/${s.n}</span></td></tr>`).join('')}${preH.map(h=>`<tr><td>${anDateY(h.t)}</td><td>${h.m==='exam'?'Exam':'Practice'}</td><td>${h.n}</td><td><b>${pc(h.c,h.n)}%</b> <span class="t3">${h.c}/${h.n}</span></td></tr>`).join('')}</tbody></table>`:anEmpty('No sessions in this period','')}</div>`}
function anWrongBlock(){const st=App.prog.stats,last={};for(const e of anMq())last[e[0]]=e[1]*1000;
  const all=App.prog.wrong.map(id=>QBY[id]).filter(Boolean).map(q=>({q,w:num(st[q.id]&&st[q.id][1])-num(st[q.id]&&st[q.id][0]),last:last[q.id]||0})).sort((a,b)=>b.w-a.w||b.last-a.last);
  const rep=Object.entries(st).filter(([id,s])=>QBY[id]&&num(s[1])-num(s[0])>=2).length,n=S.an.wrongN;
  const mods=[...new Set(all.map(x=>x.q.mod))];
  return `<div class="ansec"><h2>Wrong answers</h2><span class="xs t3 b">${all.length} still wrong · ${rep} answered wrong 2+ times</span></div>
  ${all.length?`<div class="row wrap" style="gap:8px;margin-bottom:12px"><button class="btn pri sm" onclick="startQuiz(App.prog.wrong.filter(id=>QBY[id]),'practice')">${ic('redo','s')}Retry all ${all.length}</button>${mods.map(m=>`<button class="btn sm" onclick="anPractice(App.prog.wrong.filter(id=>QBY[id]&&QBY[id].mod==='${m}'),50)">${anMN(m)} (${all.filter(x=>x.q.mod===m).length})</button>`).join('')}<button class="btn sm ghost" onclick="anPractice(AN_IDS[${anIdx(all.filter(x=>x.w>=2).map(x=>x.q.id))}],30)">Wrong 2+ times</button></div>
  <div class="card antw">${all.slice(0,n).map(({q,w,last})=>`<details class="anwq"><summary><div style="flex:1;min-width:0"><div class="qq">${q.q}</div><div class="xs t3" style="margin-top:4px">${anMN(q.mod)} · ${esc(q.subj)} · ${esc(q.topic)} · wrong ${w}× · ${last?'last tried '+anDate(last):'last tried before tracking began'}</div></div></summary><div class="ans"><b>Correct answer:</b> ${q.opts[q.ans]}<div class="t2" style="margin-top:6px">${q.exp}</div></div></details>`).join('')}
   ${all.length>n?`<div style="padding:12px"><button class="btn sm" onclick="anSet('wrongN',${n+30})">Show more</button></div>`:''}</div>`:anEmpty('No wrong answers to review','Questions you get wrong are listed here until you answer them correctly.')}`}

function anOspeTab(){const R=anRange(),O=osAgg(R),T=AN.meta.th;
  if(!O.rows.length)return rangeBar()+anEmpty('No OSPE attempts in this period','Mark a station or finish a mock circuit to see your OSPE analytics.',`<button class="btn pri sm" onclick="go('ospe')">Go to OSPE</button>`);
  const cats={};for(const r of O.rows){const c=cats[r.cat]=cats[r.cat]||{g:0,x:0,n:0,st:0,fail:0};c.st++;if(r.att.length)r.att.forEach(a=>{c.g+=a[2];c.x+=a[3];c.n++;if(a[2]/a[3]*100<T.pass)c.fail++});else{c.g+=r.pre;c.x+=r.max;c.n++}}
  const subj={};for(const r of O.rows){const c=subj[r.subj]=subj[r.subj]||{g:0,x:0,n:0};if(r.att.length)r.att.forEach(a=>{c.g+=a[2];c.x+=a[3];c.n++});else{c.g+=r.pre;c.x+=r.max;c.n++}}
  const B=buckets(R),so=seriesOs(B.b);
  const total=OSPE.length,rep={};O.ev.forEach(e=>{if(!e[5])return;e[5].split(',').forEach((v,i)=>{if(v==='0'){const k=e[0]+'_'+i;rep[k]=(rep[k]||0)+1}})});
  const repeated=Object.entries(rep).filter(([,c])=>c>=2).map(([k,c])=>{const[id,i]=k.split('_');return{id:+id,i:+i,c}}).sort((a,b)=>b.c-a.c);
  const idf=O.ev.reduce((a,e)=>{if(!e[5])return a;const s=OSPE[e[0]];e[5].split(',').forEach((v,i)=>{if(/^(Identify|Label|Name the|A and|[A-J] and|[1-9] and)/i.test(s.qs[i]?s.qs[i][0]:'')){a.n++;if(v==='0')a.z++}});return a},{n:0,z:0});
  const failed=O.rows.filter(r=>r.fails>=2||(r.lastP!=null&&r.lastP<T.pass)).sort((a,b)=>b.fails-a.fails||a.lastP-b.lastP);
  const ordered=[...O.rows].sort((a,b)=>(b.att.length?b.att[b.att.length-1][1]:0)-(a.att.length?a.att[a.att.length-1][1]:0));
  return rangeBar()+`
  <div class="ankgrid">${[['Stations attempted',O.stations,`of ${total} (${pc(O.stations,total)}% completion)`],['Passed',O.passed,`latest score ≥ ${T.pass}%`],['Failed',O.failed,`latest score < ${T.pass}%`],['Average score',pct(O.avg),'mean of station averages'],['Attempts',O.n,O.ev.length<O.n?`${O.n-O.ev.length} recorded as best score only`:''],['Avg time / station',O.avgT?fmt(Math.round(O.avgT)):'—',`of 5:00 · ${O.timed} timed`],['Ran out of time',O.outOfTime,O.timed?`${pc(O.outOfTime,O.timed)}% of timed attempts`:''],['Identification',idf.n?pct(pc(idf.n-idf.z,idf.n)):'—','marks on "identify/label" items']].map(([l,v,s])=>`<div class="ank st"><span class="l">${l}</span><b>${v}</b><small>${s}</small></div>`).join('')}</div>
  <div class="grid c2" style="gap:14px">
   <div class="card anc"><h3>Average marks by category</h3>${Object.entries(cats).sort((a,b)=>pc(a[1].g,a[1].x)-pc(b[1].g,b[1].x)).map(([k,c])=>{const p=pc(c.g,c.x);return hbar(esc(k),p,100,{val:p+'%',sub:`${c.st} station${c.st>1?'s':''} · ${c.n} attempt${c.n>1?'s':''}`,color:p>=T.strong?'var(--ok)':p<T.pass?'var(--red)':'var(--amb)'})}).join('')}<p class="xs t3" style="margin-top:8px">No specimen-pot or clinical-procedure stations exist on the site yet, so those categories don't appear.</p></div>
   <div class="card anc"><h3>Pass vs fail</h3>${ringSeg([{l:'Passed',v:O.passed,c:'var(--ok)'},{l:'Failed',v:O.failed,c:'var(--red)'}],O.stations,'stations')}<h3 style="margin-top:18px">By subject</h3>${Object.entries(subj).map(([k,c])=>{const p=pc(c.g,c.x);return hbar(esc(k),p,100,{val:p+'%',sub:`${c.n} attempts`,color:'var(--g)'})}).join('')}</div>
   <div class="card anc" style="grid-column:1/-1"><h3>OSPE score over time</h3>${so.some(x=>x.v!=null)?lineSvg([{name:'OSPE score',c:'var(--g)',v:so.map(x=>x.v),n:so.map(x=>x.n),nl:'attempts'}],B.b.map(b=>b.l),{h:170}):anEmpty('No dated attempts yet','Each saved station score is dated from now on.')}</div>
  </div>
  <div class="ansec"><h2>Weak stations</h2></div>
  ${failed.length||repeated.length?`<div class="card antw">${failed.slice(0,8).map(r=>`<div class="antopic"><span class="nm">${esc(r.s.title)}</span><span class="xs t3">${r.cat} · last ${r.lastP}% · ${r.fails} failed attempt${r.fails===1?'':'s'}</span><button class="btn sm" onclick="openStation(${r.id})">Revisit</button></div>`).join('')}
    ${repeated.length?`<div style="padding:12px 14px"><div class="xs t3 b" style="margin-bottom:6px">QUESTIONS YOU SCORED ZERO ON MORE THAN ONCE</div>${repeated.slice(0,8).map(x=>`<div class="sm" style="margin:4px 0">${esc(OSPE[x.id].title)}: <span class="t2">${esc(OSPE[x.id].qs[x.i]?OSPE[x.id].qs[x.i][0]:'')}</span> <b>(${x.c}×)</b></div>`).join('')}</div>`:''}</div>`:anEmpty('No weak stations','Every station you have attempted is at or above the pass mark.')}
  ${O.timed&&O.outOfTime/O.timed>=.3?`<div class="anwarn" style="margin-top:12px">You ran out of time on ${O.outOfTime} of ${O.timed} timed stations (${pc(O.outOfTime,O.timed)}%). Practise writing shorter answers within 5 minutes.</div>`:''}
  <div class="ansec"><h2>Station history</h2></div>
  <div class="card antw"><table class="antbl"><thead><tr><th>Station</th><th>Category</th><th>Last attempt</th><th>Time</th><th>Marks</th><th>%</th><th>Missed</th><th>Attempts</th></tr></thead><tbody>
  ${ordered.map(r=>{const l=r.att[r.att.length-1];const missed=l&&l[5]?l[5].split(',').map((v,i)=>v==='0'?i+1:null).filter(Boolean):[];
    return `<tr class="tap" onclick="openStation(${r.id})"><td><b>${esc(r.s.title)}</b></td><td>${r.cat}</td><td>${l?anDate(l[1]*1000):'<span class="t3">before tracking</span>'}</td><td>${l&&l[4]?fmt(l[4]):'—'}</td><td>${l?l[2]:r.pre}/${r.max}</td><td>${anBadge((r.lastP??0)>=T.strong?'str':(r.lastP??0)<T.pass?'weak':'rev')} ${r.lastP}%</td><td>${missed.length?'Q'+missed.join(', Q'):l&&l[5]?'none':'—'}</td><td>${r.n}${r.n>1?` <span class="t3">best ${r.bestP}%</span>`:''}</td></tr>`}).join('')}</tbody></table></div>`}

function anFcTab(){const R=anRange(),F=fcAgg(R),C=F.C;
  if(!C.total)return anEmpty('No flashcards yet','','');
  const g=fcGroup(S.an.fcBy,R),B=buckets(R),sf=seriesFc(B.b),forgotIds=F.ids.filter(id=>cs(id).lapses>0),overIds=F.ids.filter(id=>{const c=cs(id);return c.st>0&&c.due<sod()}),unrevIds=F.ids.filter(id=>cs(id).st===0);
  const repeatF=g.filter(x=>x.r>=20&&x.recall!=null).sort((a,b)=>a.recall-b.recall).slice(0,3);
  return rangeBar()+`
  <div class="ankgrid">${[['Cards in collection',C.total.toLocaleString(),''],['New',C.n.toLocaleString(),'never studied'],['Learning',C.l.toLocaleString(),'learning or relearning'],['Review',C.r.toLocaleString(),'graduated'],['Mastered',C.m.toLocaleString(),'stability ≥ 21 days'],['Due today',C.due.toLocaleString(),''],['Overdue',F.over.toLocaleString(),'due before today'],['Reviews',F.totalRev.toLocaleString(),'in this period']].map(([l,v,s])=>`<div class="ank st"><span class="l">${l}</span><b>${v}</b><small>${s}</small></div>`).join('')}</div>
  <div class="grid c2" style="gap:14px">
   <div class="card anc"><h3>Ratings</h3>${F.rate.some(Boolean)?ringSeg([{l:'Again',v:F.rate[0],c:'var(--red)'},{l:'Hard',v:F.rate[1],c:'var(--amb)'},{l:'Good',v:F.rate[2],c:'var(--g)'},{l:'Easy',v:F.rate[3],c:'var(--ok)'}],pct(F.recall),'recall'):anEmpty('No reviews in this period','')}
    <p class="xs t3" style="margin-top:10px">Recall success = reviews of already-seen cards not rated Again (${F.recallN} reviews). ${F.forgot} cards forgotten at least once · relearning rate ${F.recallN?Math.round(F.lapses/Math.max(1,C.total-F.unrev)*100)/100:0} lapses per studied card.</p></div>
   <div class="card anc"><h3>Upcoming reviews</h3>${hbar('Overdue',F.over,Math.max(F.over,F.d30,1),{color:'var(--red)'})}${hbar('Due today',Math.max(0,C.due-F.over),Math.max(F.over,F.d30,1),{color:'var(--g)'})}${hbar('Tomorrow',F.tom,Math.max(F.over,F.d30,1),{color:'var(--g)'})}${hbar('Next 7 days',F.d7,Math.max(F.over,F.d30,1),{color:'var(--g)'})}${hbar('Next 30 days',F.d30,Math.max(F.over,F.d30,1),{color:'var(--g)'})}
    <div class="row wrap" style="gap:8px;margin-top:12px">${C.due?`<button class="btn pri sm" onclick="fsStart('daily',fcAll().map(c=>c.id))">Review due (${C.due})</button>`:''}${overIds.length?`<button class="btn sm" onclick="fsStart('list',AN_IDS[${anIdx(overIds)}])">Overdue (${overIds.length})</button>`:''}${C.w?`<button class="btn sm" onclick="fsStart('weak',fcAll().map(c=>c.id))">Weak (${C.w})</button>`:''}${forgotIds.length?`<button class="btn sm" onclick="fsStart('list',AN_IDS[${anIdx(shuffle(forgotIds).slice(0,40))}])">Forgotten (${forgotIds.length})</button>`:''}${unrevIds.length?`<button class="btn sm" onclick="fsStart('new',fcAll().map(c=>c.id))">Unreviewed (${unrevIds.length})</button>`:''}</div></div>
   <div class="card anc" style="grid-column:1/-1"><h3>Retention over time</h3>${sf.some(x=>x.v!=null)?lineSvg([{name:'Recall',c:'var(--g)',v:sf.map(x=>x.v),n:sf.map(x=>x.n),nl:'reviews'}],B.b.map(b=>b.l),{h:170}):anEmpty('No reviews of seen cards in this period','')}</div>
  </div>
  <div class="ansec"><h2>Retention and mastery by ${S.an.fcBy==='mod'?'module':S.an.fcBy==='subj'?'subject':S.an.fcBy}</h2><div class="seg">${[['mod','Module'],['subj','Subject'],['topic','Topic'],['deck','Deck']].map(([k,l])=>`<button class="${S.an.fcBy===k?'on':''}" onclick="anSet('fcBy','${k}')">${l}</button>`).join('')}</div></div>
  ${repeatF.length&&repeatF[0].recall<75?`<p class="sm t2" style="margin:0 2px 10px">Lowest recall: ${repeatF.map(x=>`<b>${esc(x.k)}</b> ${x.recall}%`).join(', ')}.</p>`:''}
  <div class="card antw"><table class="antbl"><thead><tr><th>${S.an.fcBy==='mod'?'Module':S.an.fcBy==='subj'?'Subject':S.an.fcBy==='topic'?'Topic':'Deck'}</th><th>Cards</th><th>Mastered</th><th>Recall</th><th>Forgotten</th><th></th></tr></thead><tbody>${g.slice(0,S.an.fcBy==='topic'?40:20).map(x=>`<tr><td><b>${esc(x.k)}</b></td><td>${x.n}</td><td><div class="anmini"><i style="width:${pc(x.m,x.n)}%;background:var(--ok)"></i></div>${pc(x.m,x.n)}%</td><td>${x.r?`${x.recall}% <span class="t3">(${x.r})</span>`:'<span class="t3">no reviews</span>'}</td><td>${x.lap}</td><td>${x.w?`<button class="btn sm" onclick="fsStart('weak',AN_IDS[${anIdx(x.ids)}])">Weak ${x.w}</button>`:''}</td></tr>`).join('')}</tbody></table></div>`}

function anSubjTab(){const rows=anSubjects(),T=AN.meta.th;
  if(!rows.length)return anEmpty('No data yet',FEAT.flash?'Practise MCQs, OSPE stations or flashcards to build your subject report.':FEAT.ospe?'Practise MCQs or OSPE stations to build your subject report.':'Practise MCQs to build your subject report.');
  return `<div class="card anexp"><b>How status is decided</b><p class="sm t2">Each area is rated only when it has enough data: MCQs need 20 answers, OSPE 2 attempts, flashcards 20 reviews of seen cards. A rating is Strong at ${T.strong}% or above, Weak below ${T.weak}%, otherwise Needs revision. The subject's overall status is its lowest rated area, so a strong theory score cannot hide weak practical or memory performance. No weighted score is combined here.</p></div>
  <div class="card antw"><table class="antbl"><thead><tr><th>Module · Subject</th><th>MCQ accuracy<br><small>theory</small></th><th>OSPE score<br><small>practical</small></th><th>Flashcard recall<br><small>memory</small></th><th>Practice volume</th><th>Status</th></tr></thead><tbody>
  ${rows.map(r=>`<tr><td><b>${anMN(r.m)}</b> · ${esc(r.s)}${r.gap?`<div class="xs" style="color:var(--amb);margin-top:3px">${r.gap}</div>`:''}</td><td>${r.mq.n?`${r.mqP}% <span class="t3">(${r.mq.n})</span>`:'<span class="t3">—</span>'}</td><td>${r.os.n?`${r.osP}% <span class="t3">(${r.os.n})</span>`:'<span class="t3">—</span>'}</td><td>${r.fc.r?`${r.fcP}% <span class="t3">(${r.fc.r})</span>`:'<span class="t3">—</span>'}</td><td>${r.vol.toLocaleString()}</td><td>${anBadge(r.status)}</td></tr>`).join('')}
  </tbody></table><p class="xs t3" style="padding:10px 14px 0">Numbers in brackets are answers, attempts or reviews. Practice volume adds all three. Histology stations count under Anatomy.</p></div>`}

function anWeakTab(){const T=AN.meta.th,A=mcqAgg({f:0,t:Date.now()+1,all:1}),tp=anTopics(A),O=osAgg({f:0,t:Date.now()+1,all:1}),F=fcAgg({f:0,t:Date.now()+1,all:1});
  const act=new Set(Object.keys(A.tree)),cnt=k=>tp.filter(t=>t.cls===k&&(k!=='na'||act.has(t.m))).length;
  const decl=tp.filter(t=>t.tr!=null&&t.tr<=-T.imp).sort((a,b)=>a.tr-b.tr);
  const rep=Object.entries(App.prog.stats).filter(([id,s])=>QBY[id]&&num(s[1])-num(s[0])>=2).map(([id,s])=>({q:QBY[id],w:num(s[1])-num(s[0])})).sort((a,b)=>b.w-a.w);
  const ev=anMq().filter(e=>e[3]>0&&e[2]!==-1),med=ev.length?ev.map(e=>e[3]).sort((a,b)=>a-b)[Math.floor(ev.length/2)]:0;
  const slow={};ev.forEach(e=>{const q=QBY[e[0]];if(!q)return;const k=q.mod+'|'+q.subj+'|'+q.topic,o=slow[k]=slow[k]||{q,s:0,n:0};o.s+=e[3];o.n++});
  const slowT=med?Object.values(slow).filter(o=>o.n>=5&&o.s/o.n>Math.max(2*med,45000)).sort((a,b)=>b.s/b.n-a.s/a.n):[];
  const sub=[];for(const[m,M]of Object.entries(A.tree))for(const[s,Sb]of Object.entries(M.s))if(Sb.n>=T.minN*3&&pc(Sb.c,Sb.n)<T.weak)sub.push({m,s,n:Sb.n,acc:pc(Sb.c,Sb.n)});
  const fcw=fcGroup('topic',{f:0,t:Date.now()+1,all:1}).filter(x=>x.r>=10&&x.recall<70).sort((a,b)=>a.recall-b.recall);
  const ofail=O.rows.filter(r=>r.fails>=2);
  const list=(arr,f,e)=>arr.length?arr.slice(0,8).map(f).join(''):`<p class="sm t3">${e}</p>`;
  const show=S.an.cls||'weak';const sel=tp.filter(t=>t.cls===show&&(show!=='na'||act.has(t.m)));
  return `<div class="card anexp"><b>Classification rules</b><p class="sm t2">A topic needs at least <b>${T.minN}</b> answers before it is classified; fewer is "Insufficient data". Strong ≥ <b>${T.strong}%</b>, Weak &lt; <b>${T.weak}%</b>, otherwise Needs revision. Improving = the later half of your answers is at least <b>${T.imp}</b> points higher than the earlier half and the topic is not yet strong.${FEAT.ospe?` OSPE pass mark <b>${T.pass}%</b>.`:''}</p>
   <details style="margin-top:8px"><summary class="sm b" style="cursor:pointer">Change thresholds</summary><div class="row wrap anthr">${[['minN','Minimum answers',3,50],['strong','Strong at %',50,100],['weak','Weak below %',10,90],['imp','Improving by points',5,40],['pass','OSPE pass %',30,90]].map(([k,l,a,b])=>`<label>${l}<input type="number" min="${a}" max="${b}" value="${T[k]}" onchange="anTh('${k}',this.value,${a},${b})"></label>`).join('')}</div></details></div>
  <div class="anchips">${['weak','rev','imp','str','ins','na'].map(k=>`<button class="anchip ${show===k?'on':''}" onclick="anSet('cls','${k}')">${anBadge(k)}<b>${cnt(k)}</b></button>`).join('')}</div>
  <div class="card antw">${sel.length?sel.sort((a,b)=>(a.acc??0)-(b.acc??0)).slice(0,60).map(x=>`<div class="antopic"><span class="nm">${esc(x.t)}</span><span class="xs t3">${anMN(x.m)} · ${esc(x.s)} · ${x.n?`${x.acc}% · ${x.n} answers${x.tr!=null?` · trend ${x.tr>0?'+':''}${x.tr}`:''}`:`${x.bank} questions`}</span><button class="btn sm" onclick="anPractice(AN_IDS[${anIdx(x.ids)}],20)">Practise</button></div>`).join('')+(sel.length>60?`<p class="xs t3" style="padding:10px 14px">Showing 60 of ${sel.length}.</p>`:''):`<p class="sm t3" style="padding:16px">No topics in this group.</p>`}</div>
  <div class="grid c2" style="gap:14px;margin-top:14px">
   <div class="card anc"><h3>Subjects consistently low</h3><p class="xs t3">Below ${T.weak}% with at least ${T.minN*3} answers</p>${list(sub,x=>hbar(`${anMN(x.m)} · ${esc(x.s)}`,x.acc,100,{val:x.acc+'%',sub:x.n+' answers',color:'var(--red)'}),'None.')}</div>
   <div class="card anc"><h3>Declining topics</h3><p class="xs t3">Later answers at least ${T.imp} points worse</p>${list(decl,x=>`<div class="antopic"><span class="nm">${esc(x.t)}</span><span class="xs" style="color:var(--red)">${x.tr} pts</span><button class="btn sm" onclick="anPractice(AN_IDS[${anIdx(x.ids)}],20)">Practise</button></div>`,'None. This needs at least '+T.minN+' dated answers per topic.')}</div>
   <div class="card anc"><h3>Questions wrong 2+ times</h3>${rep.length?`<p class="sm">${rep.length} questions</p><button class="btn sm pri" onclick="anPractice(AN_IDS[${anIdx(rep.map(x=>x.q.id))}],30)">Retry them</button>`:'<p class="sm t3">None.</p>'}</div>
   <div class="card anc"><h3>Slow topics</h3><p class="xs t3">Average answer time over twice your median (${anFmtT(med)})</p>${list(slowT,o=>`<div class="antopic"><span class="nm">${esc(o.q.topic)}</span><span class="xs t3">${anFmtT(o.s/o.n)} avg · ${o.n} answers</span></div>`,'None.')}</div>
   ${!FEAT.flash?'':`<div class="card anc"><h3>Frequently forgotten flashcards</h3><p class="xs t3">Topics under 70% recall, 10+ reviews</p>${list(fcw,x=>`<div class="antopic"><span class="nm">${esc(x.k)}</span><span class="xs t3">${x.recall}% · ${x.r} reviews</span><button class="btn sm" onclick="fsStart('list',AN_IDS[${anIdx(x.ids.filter(id=>cs(id).st>0))}])">Review</button></div>`,'None.')}</div>`}
   ${!FEAT.ospe?'':`<div class="card anc"><h3>Repeatedly failed OSPE stations</h3><p class="xs t3">Below ${T.pass}% on 2+ attempts</p>${list(ofail,r=>`<div class="antopic"><span class="nm">${esc(r.s.title)}</span><span class="xs t3">${r.fails} fails · last ${r.lastP}%</span><button class="btn sm" onclick="openStation(${r.id})">Revisit</button></div>`,'None.')}</div>`}
  </div>`}
function anTh(k,v,a,b){v=Math.max(a,Math.min(b,Math.round(+v||0)));AN.meta.th[k]=v;AN.dirty.add('an_meta');anSave();keep()}

function anActTab(){const D=anDays(),ST=anStreaks(D),G=AN.meta.goals,t=today(),td=D[t]||{q:0,o:0,f:0,sec:0,ses:0};
  const wk=[];const d0=sod()-((new Date().getDay()+6)%7)*AN_DAY;let wq=0,wmin=0;for(let i=0;i<7;i++){const k=dkey(d0+i*AN_DAY),o=D[k];if(o){wq+=o.q;wmin+=o.sec/60}}
  const weeks=window.innerWidth<700?18:26,start=sod()-((new Date().getDay()+6)%7)*AN_DAY-(weeks-1)*7*AN_DAY;let cells='';const mx=Math.max(1,...Object.values(D).map(dayItems));
  for(let w=0;w<weeks;w++){cells+='<div class="hcol">';for(let i=0;i<7;i++){const ms=start+(w*7+i)*AN_DAY;if(ms>Date.now()){cells+='<i class="hx"></i>';continue}const o=D[dkey(ms)],v=dayItems(o),lv=!v&&!(o&&o.sec>=60)?0:Math.min(4,1+Math.floor(v/mx*3.99));cells+=`<i class="h${lv}" data-tip="${tipA(`<b>${anDateY(ms)}</b><br>${o?`${o.q} MCQs · ${o.o} stations · ${o.f} cards${o.sec?`<br>${anFmtH(o.sec)} active`:''}`:'No activity'}`)}"></i>`}cells+='</div>'}
  const R=anRange(),B=buckets(R),labels=B.b.map(b=>b.l),per=B.b.map(b=>{let s=0,n=0;for(const[k,v]of Object.entries(D)){const x=new Date(k+'T12:00').getTime();if(x>=b.f&&x<=b.t){s+=v.sec;n+=v.ses}}return{s,n}});
  const goal=(l,v,g,u)=>`<div class="angoal"><div class="row between"><span class="sm b">${l}</span><span class="sm"><b>${Math.round(v)}</b> / ${g} ${u}</span></div><div class="track thin"><i style="width:${Math.min(100,g?v/g*100:0)}%;${v>=g?'background:var(--ok)':''}"></i></div></div>`;
  return `<div class="ankgrid">${[['Current streak',ST.cur+' days',''],['Best streak',ST.best+' days',''],['Active days',ST.active,'days with any study'],['Active today',anFmtH(td.sec),`${td.ses} session${td.ses===1?'':'s'}`],['MCQs today',td.q,''],['Stations today',td.o,''],['Cards today',td.f,''],['This week',anFmtH(wmin*60),wq+' MCQs']].map(([l,v,s])=>`<div class="ank st"><span class="l">${l}</span><b>${v}</b><small>${s}</small></div>`).join('')}</div>
  <div class="card anc"><div class="row between wrap"><h3>Study consistency</h3><span class="xs t3">Last ${weeks} weeks</span></div><div class="anheat">${cells}</div><div class="anleg" style="justify-content:flex-end"><span class="xs t3">Less</span>${[0,1,2,3,4].map(i=>`<i class="hm h${i}"></i>`).join('')}<span class="xs t3">More</span></div></div>
  <div class="grid c2" style="gap:14px;margin-top:14px">
   <div class="card anc"><h3>Goals</h3>${goal('Active minutes today',td.sec/60,G.dMin,'min')}${goal('MCQs today',td.q,G.dQ,'')}${FEAT.flash?goal('Flashcards today',td.f,G.dFc,''):''}${goal('MCQs this week',wq,G.wQ,'')}
    <details style="margin-top:10px"><summary class="sm b" style="cursor:pointer">Edit goals</summary><div class="row wrap anthr">${[['dMin','Daily minutes'],['dQ','Daily MCQs'],['dFc','Daily flashcards'],['wQ','Weekly MCQs']].filter(([k])=>FEAT.flash||k!=='dFc').map(([k,l])=>`<label>${l}<input type="number" min="0" max="2000" value="${G[k]}" onchange="anGoal('${k}',this.value)"></label>`).join('')}</div></details></div>
   <div class="card anc"><h3>Active study time</h3><p class="xs t3">Counted only while you are on a study screen (${FEAT.flash?'practice, OSPE, flashcards, notes':FEAT.ospe?'practice, OSPE, syllabus':'practice, syllabus'}) with the tab open and you've interacted in the last 1.5 minutes (3 in a timed quiz or station). Idle time is not counted. A new session starts after 30 minutes away.</p>${rangeBar()}${per.some(x=>x.s)?vbarSvg(per.map(x=>Math.round(x.s/60)),labels,per.map((x,i)=>`<b>${labels[i]}</b><br>${anFmtH(x.s)} · ${x.n} session${x.n===1?'':'s'}`),{h:140}):anEmpty('No active time recorded in this period',`Active time is recorded from ${anDateY(num(AN.meta.start))}.`)}</div>
  </div>`}
function anGoal(k,v){AN.meta.goals[k]=Math.max(0,Math.min(2000,Math.round(+v||0)));AN.dirty.add('an_meta');anSave();keep()}

function anExamTab(){const E=AN.meta.exam,T=AN.meta.th,mods=E.mods.filter(m=>MODULES[m]),now=Date.now();
  const days=E.date?Math.ceil((new Date(E.date+'T09:00').getTime()-now)/AN_DAY):null;
  const setup=`<div class="card anc"><h3>Your exam</h3><div class="row wrap" style="gap:14px;align-items:flex-end"><label class="anlab">Year<select class="fsel" disabled><option>${YC.name}</option></select></label><label class="anlab">Exam date<input type="date" class="fsel" value="${E.date}" onchange="anExam('date',this.value)"></label>
    <div class="anlab">Modules in this exam<div class="row wrap" style="gap:6px">${Object.entries(MODULES).map(([k,M])=>`<button class="chip ${mods.includes(k)?'on':''}" onclick="anExamMod('${k}')">${M.name}</button>`).join('')}</div></div>
    <div class="row" style="gap:6px">${YC.papers.map(([,nm,ms])=>`<button class="btn sm" onclick="anExam('mods',${esc(JSON.stringify(ms))})">${nm}</button>`).join('')}</div></div></div>`;
  if(!mods.length)return setup+anEmpty('Choose at least one module','');
  const ids=MCQS.filter(q=>mods.includes(q.mod)).map(q=>q.id),st=App.prog.stats,seen=ids.filter(id=>st[id]).length;
  const syl=mods.map(sylStats).reduce((a,s)=>({d:a.d+s.d,n:a.n+s.n}),{d:0,n:0}),sylP=pc(syl.d,syl.n);
  const rec=anMq().filter(e=>e[2]!==-1&&e[1]*1000>=now-30*AN_DAY&&QBY[e[0]]&&mods.includes(QBY[e[0]].mod)),life=ids.reduce((a,id)=>{const s=st[id];if(s){a.c+=num(s[0]);a.n+=num(s[1])}return a},{c:0,n:0});
  const mAcc=rec.length>=20?pc(rec.filter(e=>e[2]===1).length,rec.length):pc(life.c,life.n),mBasis=rec.length>=20?`last 30 days, ${rec.length} answers`:`all time, ${life.n} answers`;
  const os=OSPE.filter(s=>mods.includes(s.mod)),ob=App.prog.ospeBest,osDone=os.filter(s=>s.id in ob),osAvg=osDone.length?Math.round(osDone.reduce((a,s)=>a+num(ob[s.id])/ospeTot(s)*100,0)/osDone.length):null;
  const cards=fcAll().filter(c=>mods.includes(c.mod)),cIds=cards.map(c=>c.id),seenC=cIds.filter(id=>cs(id).st>0),cSet=new Set(cIds);
  const fh=FC.hist.filter(h=>h[1]>=now-30*AN_DAY&&h[3]>0&&cSet.has(h[0])),fAll=FC.hist.filter(h=>h[3]>0&&cSet.has(h[0])),fRec=fh.length>=20?pc(fh.filter(h=>h[2]>1).length,fh.length):pc(fAll.filter(h=>h[2]>1).length,fAll.length);
  const overdue=seenC.filter(id=>cs(id).due<sod()).length;
  const A=mcqAgg({f:0,t:now+1,all:1}),weak=anTopics(A).filter(t=>mods.includes(t.m)&&t.cls==='weak');
  const lastAct=Math.max(0,...anMq().filter(e=>QBY[e[0]]&&mods.includes(QBY[e[0]].mod)).map(e=>e[1]*1000),...anOs().filter(e=>mods.includes(OSPE[e[0]].mod)).map(e=>e[1]*1000),...FC.hist.filter(h=>cSet.has(h[0])).map(h=>h[1]),...App.prog.hist.map(h=>h.t));
  const ago=lastAct?Math.floor((now-lastAct)/AN_DAY):null,recency=ago==null?0:ago<=2?100:Math.max(0,Math.round(100-(ago-2)*100/12));
  const cov=(a,b)=>Math.min(1,b?a/b:0);
  const comp=[['Syllabus coverage',sylP??0,`${syl.d} of ${syl.n} ${YEAR===1?'lectures':'topics'} ticked`],
    ['MCQ preparation',mAcc==null?0:Math.round(mAcc*cov(seen,ids.length*0.3)),mAcc==null?'no answers yet':`${mAcc}% accuracy (${mBasis}) × coverage ${Math.round(cov(seen,ids.length*.3)*100)}% (${seen} of ${ids.length} Qs seen; full credit at 30%)`],
    ...(!FEAT.ospe?[]:[['OSPE preparation',osAvg==null?0:Math.round(osAvg*cov(osDone.length,os.length)),osAvg==null?'no stations attempted':`${osAvg}% average best score × ${osDone.length}/${os.length} stations attempted`],
    ['Flashcard retention',fRec==null?0:Math.round(fRec*cov(seenC.length,cIds.length*0.5)),fRec==null?'no reviews yet':`${fRec}% recall × coverage ${Math.round(cov(seenC.length,cIds.length*.5)*100)}% (${seenC.length} of ${cIds.length} cards studied; full credit at 50%)`]]),
    ['Recency of practice',recency,ago==null?'no practice yet':ago===0?'practised today':`last practised ${ago} day${ago>1?'s':''} ago (100 within 2 days, 0 after 14)`]];
  const est=Math.round(comp.reduce((a,c)=>a+c[1],0)/comp.length);
  const mocks=[];const sess={};anMq().filter(e=>e[4]===1&&QBY[e[0]]&&mods.includes(QBY[e[0]].mod)).forEach(e=>{const o=sess[e[1]]=sess[e[1]]||{t:e[1]*1000,n:0,c:0,k:'MCQ exam'};o.n++;if(e[2]===1)o.c++});mocks.push(...Object.values(sess));
  const circ={};anOs().filter(e=>e[6]&&mods.includes(OSPE[e[0]].mod)).forEach(e=>{const k=Math.floor(e[1]/1800);const o=circ[k]=circ[k]||{t:e[1]*1000,n:0,c:0,k:'Mock OSPE'};o.n+=e[3];o.c+=e[2]});mocks.push(...Object.values(circ));mocks.sort((a,b)=>b.t-a.t);
  return setup+`
  <div class="card anhero" style="margin-top:14px"><div><div class="xs t3 b">ESTIMATED READINESS</div><div class="anbig">${est}%</div><p class="sm t2">An estimate from your practice so far, not a prediction of your result. It is the plain average of the five components below.</p></div>
   <div class="anstreak">${days!=null?`<div><b>${days>=0?days:0}</b><small>${days>0?'days to exam':days===0?'exam today':'exam passed'}</small></div>`:'<div><b>—</b><small>set exam date</small></div>'}<div><b>${weak.length}</b><small>weak topics</small></div><div><b>${overdue}</b><small>overdue cards</small></div></div></div>
  <div class="card anc" style="margin-top:14px"><h3>Readiness components</h3>${comp.map(c=>hbar(c[0],c[1],100,{val:c[1]+'%',sub:c[2],color:c[1]>=T.strong?'var(--ok)':c[1]<T.weak?'var(--red)':'var(--amb)'})).join('')}</div>
  <div class="ansec"><h2>Measured performance</h2><span class="xs t3 b">${mods.map(m=>anMN(m)).join(', ')}</span></div>
  <div class="ankgrid">${[['Syllabus',pct(sylP),`${syl.d}/${syl.n} ${YEAR===1?'lectures':'topics'}`],['MCQ accuracy',pct(mAcc),mBasis],['MCQ coverage',pct(pc(seen,ids.length)),`${seen} of ${ids.length}`],...(FEAT.ospe?[['OSPE average',pct(osAvg),`${osDone.length} of ${os.length} stations`]]:[]),...(FEAT.flash?[['Flashcard recall',pct(fRec),`${seenC.length} of ${cIds.length} cards studied`],['Overdue revisions',overdue,'flashcards']]:[]),['Weak topics',weak.length,`below ${T.weak}%, ${T.minN}+ answers`],['Wrong MCQs',App.prog.wrong.filter(id=>QBY[id]&&mods.includes(QBY[id].mod)).length,'not yet corrected']].map(([l,v,s])=>`<div class="ank st"><span class="l">${l}</span><b>${v}</b><small>${s}</small></div>`).join('')}</div>
  <div class="grid c2" style="gap:14px">
   <div class="card anc"><h3>Weak topics remaining</h3>${weak.length?weak.sort((a,b)=>a.acc-b.acc).slice(0,8).map(x=>`<div class="antopic"><span class="nm">${esc(x.t)}</span><span class="xs t3">${x.acc}% · ${x.n}</span><button class="btn sm" onclick="anPractice(AN_IDS[${anIdx(x.ids)}],20)">Practise</button></div>`).join(''):'<p class="sm t3">None with enough data.</p>'}</div>
   <div class="card anc"><h3>Recent mock exams</h3>${mocks.length?mocks.slice(0,6).map(m=>`<div class="antopic"><span class="nm">${m.k}</span><span class="xs t3">${anDateY(m.t)}</span><b>${pc(m.c,m.n)}%</b></div>`).join(''):`<p class="sm t3">${FEAT.ospe?'No exam-mode quizzes or mock OSPE circuits recorded for these modules yet.':'No exam-mode quizzes or mock exams recorded for these modules yet.'}</p><div class="row wrap" style="gap:8px"><button class="btn sm" onclick="go('practice')">MCQ exam</button>${FEAT.ospe?`<button class="btn sm" onclick="go('ospe')">Mock OSPE</button>`:''}</div>`}</div>
  </div>`}
function anExam(k,v){AN.meta.exam[k]=v;AN.dirty.add('an_meta');anSave();keep()}
function anExamMod(m){const a=AN.meta.exam.mods;AN.meta.exam.mods=a.includes(m)?a.filter(x=>x!==m):[...a,m];AN.dirty.add('an_meta');anSave();keep()}
