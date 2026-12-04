const B='ws://127.0.0.1:8799';
function client(uid,name){
  const q=[];let ws;const waiters=[];
  const c={uid,log:[],open(path){return new Promise((res,rej)=>{ws=new WebSocket(`${B}/${path}?n=${encodeURIComponent(name)}`,['jsmu.v1','dev.'+uid]);c.ws=ws;
    ws.onopen=()=>res();ws.onerror=e=>rej(e);ws.onmessage=e=>{const m=JSON.parse(e.data);c.log.push(m);let used=false;for(const w of waiters.slice()){if(!used&&w.f(m)){waiters.splice(waiters.indexOf(w),1);w.r(m);used=true}}if(used)c.log.pop()}})},
    send(m){ws.send(JSON.stringify(m))},
    wait(f,ms=20000){const k=c.log.findIndex(f);if(k>=0){const h=c.log.splice(k,1)[0];return Promise.resolve(h)}return new Promise((r,j)=>{waiters.push({f,r});setTimeout(()=>j(new Error(uid+' timeout')),ms)})},
    close(){ws.close()}};
  return c}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const A=client('ua','Ali'),Bb=client('ub','Sara');
await A.open('hub');await Bb.open('hub');
A.send({t:'hello'});console.log('hello',(await A.wait(m=>m.t==='hello')).me);
A.send({t:'queue',mod:'F'});await A.wait(m=>m.t==='queued');
Bb.send({t:'queue',mod:'all'});
const ma=await A.wait(m=>m.t==='matched'),mb=await Bb.wait(m=>m.t==='matched');console.log('matched',ma.code,mb.code);
const RA=client('ua','Ali'),RB=client('ub','Sara');await RA.open('room/'+ma.code);await RB.open('room/'+mb.code);
const cd=await RA.wait(m=>m.t==='countdown');console.log('countdown in',cd.startAt-cd.now,'ms; settings',JSON.stringify(cd.room.settings));
let qn=0;
for(let i=0;i<10;i++){
  const qa=await RA.wait(m=>m.t==='q'&&m.q.i===i,30000);const qb=await RB.wait(m=>m.t==='q'&&m.q.i===i,30000);
  if(i===0){console.log('Q has answer field?', 'correct' in qa.q, Object.keys(qa.q).join(','))}
  if(i===2){ // double submit + too-late
    RA.send({t:'ans',i,c:0});RA.send({t:'ans',i,c:1});const rej=await RA.wait(m=>m.t==='ans_rej'&&m.i===2);console.log('double submit ->',rej.msg);
  } else RA.send({t:'ans',i,c:i%4});
  if(i!==5) RB.send({t:'ans',i,c:(i+1)%4}); // B skips q5 -> times out (15s)
  const rv=await RA.wait(m=>m.t==='reveal'&&m.i===i,30000);
  qn++;if(i<3||i===5)console.log('reveal',i,'correct',rv.correct,rv.results.map(r=>r.uid+':'+r.c+'/'+r.pts).join(' '));
  if(i===6){RA.send({t:'ans',i:6,c:0});const r=await RA.wait(m=>m.t==='ans_rej'&&m.i===6);console.log('answer after reveal ->',r.msg)}
}
const done=await RA.wait(m=>m.t==='done',40000);
console.log('DONE',done.how,JSON.stringify(done.summary.map(s=>({n:s.name,score:s.score,rank:s.rank,c:s.correct,w:s.wrong,u:s.unanswered,acc:s.acc,avg:s.avg,rb:s.rb,ra:s.ra,dr:s.dr,xp:s.xp,badges:s.badges}))));
console.log('review items',done.review.length,'has exp',!!done.review[0].exp);
A.send({t:'stats'});const st=await A.wait(m=>m.t==='stats');console.log('stats',JSON.stringify(st.me),'hist',st.hist.length,'rank',st.rank,'badges',JSON.stringify(st.badges));
A.send({t:'lb',kind:'global'});console.log('lb',JSON.stringify((await A.wait(m=>m.t==='lb')).rows.map(r=>[r.name,r.rating,r.n,r.wr])));
A.send({t:'lb',kind:'weekly'});console.log('weekly',JSON.stringify((await A.wait(m=>m.t==='lb'&&m.kind==='weekly')).rows.map(r=>[r.name,r.pts,r.wins])));
A.send({t:'lb',kind:'mod',mod:'F'});console.log('modF',JSON.stringify((await A.wait(m=>m.t==='lb'&&m.kind==='mod')).rows.map(r=>[r.name,r.rating])));
// rematch
RA.send({t:'rematch'});RB.send({t:'rematch'});const g=await RA.wait(m=>m.t==='goto');console.log('rematch ->',g.code);
process.exit(0);
