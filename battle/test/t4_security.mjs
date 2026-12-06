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
// Security checks against `wrangler dev --port 8799` (DEV_AUTH=1). Run: node test/t4_security.mjs
let ok=0,bad=0;const chk=(c,m)=>{c?ok++:bad++;console.log((c?'PASS ':'FAIL ')+m)};
const t4=Date.now()%100000,ha='pa'+t4,hb='pb'+t4;
const A=client(ha,'Host'),Bc=client(hb,'Guest');
await A.open('study');A.send({t:'hello',rid:1});const hello=await A.wait(m=>m.t==='hello');
chk(hello.admin===false,'dev user without a verified email is not a Study Rooms admin');
A.send({t:'create',rid:2,settings:{name:'Locked room',mod:'C',priv:true,max:5,dur:60,preset:'25'},pw:'right-pass'});
const cr=await A.wait(m=>m.t==='created');const code=cr.code;
const msgs=[];
for(let i=0;i<7;i++){const g=client(hb,'Guest');await g.open(`sroom/${code}?pw=wrong${i}`);msgs.push((await g.wait(m=>m.t==='denied')).msg);g.close()}
chk(msgs.slice(0,5).every(m=>/Wrong password/.test(m)),'first 5 wrong passwords say wrong password');
chk(msgs.slice(5).every(m=>/Too many/.test(m)),'6th and 7th tries are locked out ('+msgs.slice(5).join(' | ')+')');
const g2=client(hb,'Guest');await g2.open(`sroom/${code}?pw=right-pass`);const r2=await g2.wait(m=>m.t==='denied'||m.t==='welcome');
chk(r2.t==='denied','even the right password is refused while locked out');g2.close();
const g3=client('pc'+t4,'Other');await g3.open(`sroom/${code}?pw=right-pass`);const r3=await g3.wait(m=>m.t==='denied'||m.t==='welcome');
chk(r3.t==='welcome','another student with the right password gets in');g3.close();
// crown avatar is stripped for anyone who is not its owner
const C=client('pd'+t4,'Faker');await C.open('hub?a='+encodeURIComponent('👑'));C.send({t:'hello'});const h2=await C.wait(m=>m.t==='hello');
chk(h2.me&&h2.me.av==='','crown avatar refused for a non-owner (av="'+(h2.me&&h2.me.av)+'")');C.close();
// no token / bad token is refused
const http=await import('node:http');
const st=await new Promise(res=>{const q=http.request({host:'127.0.0.1',port:8799,path:'/hub',headers:{Connection:'Upgrade',Upgrade:'websocket','Sec-WebSocket-Version':'13','Sec-WebSocket-Key':'dGhlIHNhbXBsZSBub25jZQ==','Sec-WebSocket-Protocol':'jsmu.v1, not-a-token'}});q.on('response',r=>res(r.statusCode));q.on('upgrade',()=>res(101));q.on('error',()=>res(0));q.end()});
chk(st===401,'bad token refused with 401 ('+st+')');
A.close();console.log(ok,'passed',bad,'failed');process.exit(bad?1:0);
