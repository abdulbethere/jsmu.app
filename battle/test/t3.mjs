const B='ws://127.0.0.1:8799';
function client(uid,name){
  const waiters=[];let ws;
  const c={uid,log:[],open(path){return new Promise((res,rej)=>{ws=new WebSocket(`${B}/${path}${path.includes('?')?'&':'?'}n=${encodeURIComponent(name)}`,['jsmu.v1','dev.'+uid]);c.ws=ws;
    ws.onopen=()=>res();ws.onerror=e=>rej(e);ws.onclose=e=>{c.closed=e.code};ws.onmessage=e=>{const m=JSON.parse(e.data);c.log.push(m);let used=false;for(const w of waiters.slice()){if(!used&&w.f(m)){waiters.splice(waiters.indexOf(w),1);w.r(m);used=true}}if(used)c.log.pop()}})},
    send(m){ws.send(JSON.stringify(m))},
    wait(f,ms=20000){const k=c.log.findIndex(f);if(k>=0){return Promise.resolve(c.log.splice(k,1)[0])}return new Promise((r,j)=>{waiters.push({f,r});setTimeout(()=>j(new Error(uid+' timeout')),ms)})},
    last(f){for(let i=c.log.length-1;i>=0;i--)if(f(c.log[i]))return c.log[i]},
    close(){ws.close()}};
  return c}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const t=Date.now()%100000,ua='sa'+t,ub='sb'+t,uc='sc'+t;
const HA=client(ua,'Ali'),HB=client(ub,'Sara'),HC=client(uc,'Bilal');
for(const h of[HA,HB,HC]){await h.open('study');h.send({t:'hello',rid:1});await h.wait(m=>m.t==='hello')}
HA.send({t:'create',rid:2,settings:{name:'CVS Final Revision',mod:'C',priv:false,max:5,dur:60,preset:'custom',f:4,b:2,desc:'last push'},pw:''});
const cr=await HA.wait(m=>m.t==='created');console.log('created',cr.code);
const RA=client(ua,'Ali'),RB=client(ub,'Sara');
await RA.open('sroom/'+cr.code);const w=await RA.wait(m=>m.t==='welcome');console.log('welcome host',w.room.host===ua,'phase',w.room.phase,'set',JSON.stringify(w.room.set));
await RB.open('sroom/'+cr.code);await RB.wait(m=>m.t==='welcome');
HB.send({t:'follow',uid:ua,on:true,rid:3});await HB.wait(m=>m.rid===3);
await sleep(300);HB.send({t:'dir',rid:4});const d=await HB.wait(m=>m.t==='dir');console.log('dir rooms',d.rooms.map(r=>r.name+':'+r.n+':'+r.phase),'friends',d.friends.map(f=>f.name+':'+f.status+':'+f.rname),'studying',d.studying);
RB.send({t:'start'});console.log('non-host start ->',(await RB.wait(m=>m.t==='error')).msg);
RA.send({t:'goal',text:'Complete 50 CVS MCQs'});RA.send({t:'rgoal_add',text:'Finish cardiac embryology'});
RA.send({t:'start'});const st=await RA.wait(m=>m.t==='room'&&m.ev==='focus');console.log('focus endsIn',st.room.endAt-st.room.now,'players',st.room.players.map(p=>p.name+':'+p.status).join(' '));
RB.send({t:'step',on:true});await sleep(1500);RB.send({t:'step',on:false});
RA.send({t:'say',text:'lets go 💪'});const ch=await RB.wait(m=>m.t==='chat');RB.send({t:'react',id:ch.m.id,e:'🔥'});const cu=await RA.wait(m=>m.t==='chat_upd');console.log('chat react',JSON.stringify(cu.m.re));
RA.send({t:'pin',id:ch.m.id});await RA.wait(m=>m.t==='chat_upd'&&m.m.pin);
RA.send({t:'mute',on:true});await sleep(200);RB.send({t:'say',text:'hi'});console.log('muted say ->',(await RB.wait(m=>m.t==='error')).msg);RA.send({t:'mute',on:false});
const br=await RA.wait(m=>m.t==='room'&&m.ev==='break',15000);console.log('break; ms',br.room.players.map(p=>p.name+':'+Math.round(p.ms)+':pomos'+p.pomos).join(' '),'group',Math.round(br.room.focusTotal));
const f2=await RA.wait(m=>m.t==='room'&&m.ev==='focus',15000);console.log('focus again cycle',f2.room.cycle);
// pause / resume
RA.send({t:'pause'});const pz=await RA.wait(m=>m.t==='room'&&m.ev==='pause');console.log('paused left',pz.room.paused.left);
await sleep(1200);RA.send({t:'start'});const rs=await RA.wait(m=>m.t==='room'&&m.ev==='resume');console.log('resumed endsIn',rs.room.endAt-rs.room.now);
// reconnect B
RB.close();await sleep(500);const RB2=client(ub,'Sara');await RB2.open('sroom/'+cr.code);const w2=await RB2.wait(m=>m.t==='welcome');console.log('B back, ms kept',Math.round(w2.room.players.find(p=>p.uid===ub).ms),'chat',w2.chat.length);
// private room with password + invite + kick
HA.send({t:'create',rid:9,settings:{name:'Private',mod:'H',priv:true,max:2,dur:0,preset:'25'},pw:'secret'});const c2=await HA.wait(m=>m.t==='created');
const PA=client(ua,'Ali');await PA.open('sroom/'+c2.code);await PA.wait(m=>m.t==='welcome');
const PC=client(uc,'Bilal');await PC.open('sroom/'+c2.code);console.log('no pw ->',(await PC.wait(m=>m.t==='denied')).msg);
const PC2=client(uc,'Bilal');await PC2.open('sroom/'+c2.code+'?pw=nope');console.log('bad pw ->',(await PC2.wait(m=>m.t==='denied')).msg);
HA.send({t:'invite',to:uc,code:c2.code,rid:10});await HA.wait(m=>m.rid===10);const inv=await HC.wait(m=>m.t==='invite');console.log('invite',inv.invite.rname);
const PC3=client(uc,'Bilal');await PC3.open('sroom/'+c2.code);await PC3.wait(m=>m.t==='welcome');console.log('invited join ok');
const PB=client(ub,'Sara');await PB.open('sroom/'+c2.code+'?pw=secret');console.log('full ->',(await PB.wait(m=>m.t==='denied')).msg);
PA.send({t:'kick',uid:uc});await PC3.wait(m=>m.t==='kicked');const PC4=client(uc,'Bilal');await PC4.open('sroom/'+c2.code);console.log('kicked rejoin ->',(await PC4.wait(m=>m.t==='denied')).msg);
// check-in: wait for a check (20-35 "min" = 20-35 s at test scale)
const chk=await RB2.wait(m=>m.t==='check',45000);console.log('check-in received, deadline in',chk.dl-chk.now);RB2.send({t:'here'});
// leave + stats
RA.send({t:'goal',done:true});
await sleep(1000);RA.send({t:'leave'});RB2.send({t:'leave'});await sleep(800);
HA.send({t:'stats',rid:20});const s=await HA.wait(m=>m.t==='stats');console.log('stats A total',s.total,'today',s.today,'pomos',s.pomos,'sessions',s.sessions,'avg',s.avg,'longest',s.longest,'goals',s.goals,'xp',s.xp,'byMod',JSON.stringify(s.byMod));
for(const k of['day','week','long','goals','rooms','streak']){HA.send({t:'lb',kind:k,rid:30+k.length});const l=await HA.wait(m=>m.t==='lb'&&m.kind===k);console.log('lb',k,JSON.stringify(l.rows.slice(0,3).map(r=>[r.name,r.v])))}
HB.send({t:'block',uid:ua,on:true,rid:40});await HB.wait(m=>m.rid===40);HA.send({t:'invite',to:ub,code:cr.code,rid:41});console.log('invite to blocker ->',JSON.stringify(await HA.wait(m=>m.rid===41)));
HB.send({t:'report',uid:ua,code:cr.code,msg:'spam',reason:'Spam',rid:42});console.log('report',(await HB.wait(m=>m.rid===42)).t);
process.exit(0);
