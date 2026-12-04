const B='ws://127.0.0.1:8799';
function client(uid,name){const waiters=[];let ws;
  const c={uid,log:[],open(path){return new Promise((res,rej)=>{ws=new WebSocket(`${B}/${path}?n=${encodeURIComponent(name)}`,['jsmu.v1','dev.'+uid]);c.ws=ws;
    ws.onopen=()=>res();ws.onerror=e=>rej(e);ws.onclose=e=>{c.closed=e.code};ws.onmessage=e=>{const m=JSON.parse(e.data);c.log.push(m);let used=false;for(const w of waiters.slice()){if(!used&&w.f(m)){waiters.splice(waiters.indexOf(w),1);w.r(m);used=true}}if(used)c.log.pop()}})},
    send(m){ws.send(JSON.stringify(m))},
    wait(f,ms=25000){const k=c.log.findIndex(f);if(k>=0)return Promise.resolve(c.log.splice(k,1)[0]);return new Promise((r,j)=>{waiters.push({f,r});setTimeout(()=>j(new Error(uid+' timeout')),ms)})},
    close(){ws.close()}};return c}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const H=client('h1','Host'),h=client('h1','Host');await H.open('hub');
H.send({t:'create',group:true,settings:{n:5,tpq:10,mod:'C',diff:'hard',type:'clinical'}});const g=await H.wait(m=>m.t==='goto');console.log('room',g.code);
const P=['h1','p2','p3','p4'].map((u,i)=>client(u,['Host','Zara','Bilal','Hina'][i]));
for(const c of P){await c.open('room/'+g.code)}
let w=await P[0].wait(m=>m.t==='room'&&m.room.players.length===4);console.log('lobby players',w.room.players.map(p=>p.name).join(','),'settings',JSON.stringify(w.room.settings));
// non-host cannot change settings / start
P[1].send({t:'start'});P[1].send({t:'settings',settings:{n:20}});await sleep(300);
// host kicks p4
P[0].send({t:'kick',uid:'p4'});const kd=await P[3].wait(m=>m.t==='denied');console.log('kicked ->',kd.msg);
P[0].send({t:'settings',settings:{n:5,tpq:10,mod:'C',diff:'hard',type:'clinical'}});
P[0].send({t:'start'});const cd=await P[1].wait(m=>m.t==='countdown');console.log('started by host only; players',cd.room.players.length,'n',cd.room.qn);
// late joiner rejected
const L=client('p9','Late');await L.open('room/'+g.code);const ld=await L.wait(m=>m.t==='denied');console.log('late join ->',ld.msg);
// q0: all answer after open
const q0=await P[1].wait(m=>m.t==='q'&&m.q.i===0);
P[2].send({t:'ans',i:0,c:0});const early=await P[2].wait(m=>m.t==='ans_rej');console.log('early answer ->',early.msg);
await sleep(q0.q.openAt-q0.now+200);for(const c of P.slice(0,3))c.send({t:'ans',i:0,c:1});
const r0=await P[0].wait(m=>m.t==='reveal'&&m.i===0);console.log('q0 reveal all answered early ->',r0.results.map(x=>x.uid+':'+x.pts+':'+x.el).join(' '));
// p3 disconnects during q1, reconnects during q2
const q1=await P[2].wait(m=>m.t==='q'&&m.q.i===1);P[2].close();
await sleep(q1.q.openAt-q1.now+100);P[0].send({t:'ans',i:1,c:2});P[1].send({t:'ans',i:1,c:2});
const r1=await P[0].wait(m=>m.t==='reveal'&&m.i===1);console.log('q1 revealed without waiting for disconnected player:',r1.results.map(x=>x.uid+':'+x.c).join(' '));
const P3b=client('p3','Bilal');await P3b.open('room/'+g.code);const wel=await P3b.wait(m=>m.t==='welcome');console.log('reconnect welcome phase',wel.room.phase,'q index',wel.q&&wel.q.i,'score kept',wel.room.players.find(p=>p.uid==='p3').score);
// p2 leaves explicitly -> group continues with 2 players
P[1].send({t:'leave'});
for(let i=2;i<5;i++){const q=await P[0].wait(m=>m.t==='q'&&m.q.i===i,30000);await sleep(q.q.openAt-q.now+150);P[0].send({t:'ans',i,c:0});P3b.send({t:'ans',i,c:1});}
const d=await P[0].wait(m=>m.t==='done',40000);console.log('GROUP DONE',d.how,JSON.stringify(d.summary.map(s=>[s.name,s.rank,s.score,s.left?'left':'',s.dr,s.xp])));
// ---- friend invite + decline/accept + forfeit
const FA=client('fa','Usman'),FB=client('fb','Ayesha');await FA.open('hub');await FB.open('hub');FB.send({t:'hello'});await FB.wait(m=>m.t==='hello');
FA.send({t:'invite',to:'fb',settings:{n:5,tpq:10}});const ga=await FA.wait(m=>m.t==='goto');const inv=await FB.wait(m=>m.t==='invite');console.log('invite received from',inv.invite.name,'online flag',ga.online);
FB.send({t:'invite_reply',id:inv.invite.id,accept:false});const st=await FA.wait(m=>m.t==='invite_status');console.log('inviter told:',st.status,'by',st.name);
FA.send({t:'invite',to:'fb',settings:{n:5,tpq:10}});const ga2=await FA.wait(m=>m.t==='goto');const inv2=await FB.wait(m=>m.t==='invite');
FB.send({t:'invite_reply',id:inv2.invite.id,accept:true});const gb=await FB.wait(m=>m.t==='goto');console.log('accepted -> same room',ga2.code===gb.code);
const XA=client('fa','Usman'),XB=client('fb','Ayesha'),XC=client('zz','Stranger');await XA.open('room/'+ga2.code);
await XC.open('room/'+ga2.code);console.log('stranger ->',(await XC.wait(m=>m.t==='denied')).msg);
await XB.open('room/'+ga2.code);await XA.wait(m=>m.t==='countdown');
const fq=await XA.wait(m=>m.t==='q');await sleep(fq.q.openAt-fq.now+100);XA.send({t:'ans',i:0,c:0});XB.send({t:'leave'});
const fd=await XA.wait(m=>m.t==='done');console.log('FORFEIT',fd.how,JSON.stringify(fd.summary.map(s=>[s.name,s.rank,s.left?'left':'',s.dr])));
// expired / unknown code
const U=client('fa','Usman');await U.open('room/ZZZZZZ');console.log('unknown code ->',(await U.wait(m=>m.t==='denied')).msg);
// bad token
try{const ws=new WebSocket(B+'/hub',['jsmu.v1','garbage']);await new Promise((r,j)=>{ws.onopen=()=>j(new Error('opened!'));ws.onerror=()=>r();ws.onclose=()=>r()});console.log('bad token rejected')}catch(e){console.log('BAD TOKEN ACCEPTED')}
process.exit(0);
