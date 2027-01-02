/* Preview only. Runs the real battle server code (battle/src/worker.js, pasted in below by tools/make_preview.py) inside this page,
   with sample classmates who accept challenges and answer questions. Nothing leaves the browser. Loaded when the page first connects. */
(function(){
const REAL=window.WebSocket,BASE='wss://preview.invalid',SKEY='previewHub';
let SQLP=null;
function loadSql(){return SQLP||(SQLP=new Promise((res,rej)=>{const s=document.createElement('script');s.src='js/sql-asm.js';s.onload=()=>window.initSqlJs().then(res,rej);s.onerror=()=>rej(new Error('sql'));document.head.appendChild(s)}))}
// ---------- the few platform pieces the server code expects ----------
class DurableObject{constructor(ctx,env){this.ctx=ctx;this.env=env}}
class Response{constructor(b,o){this.body=b;Object.assign(this,o)}}
class WebSocketRequestResponsePair{constructor(a,b){this.a=a;this.b=b}}
const fetch=(u,o)=>/^https?:/.test(u)?Promise.resolve({ok:false}):window.fetch(u);
function pair(){const mk=()=>({readyState:1,inbox:[],att:null,serializeAttachment(x){this.att=JSON.parse(JSON.stringify(x))},deserializeAttachment(){return this.att},
    send(d){const p=this.peer;if(this.readyState!==1)return;setTimeout(()=>p.onmsg?p.onmsg(d):p.inbox.push(d),15)},
    close(c,r){if(this.readyState===3)return;this.readyState=3;const p=this.peer;setTimeout(()=>{if(p.readyState!==3){p.readyState=3;p.onend&&p.onend(c||1000,r||'')}},20)}});
  const a=mk(),b=mk();a.peer=b;b.peer=a;return[a,b]}
function WebSocketPair(){return pair()}
function makeCtx(kind,name,SQL){
  const kv={},socks=[];let alarm=null,obj=null,db=null,auto=null,saveT=null;
  if(kind==='HUB'){let old=null;try{old=JSON.parse(localStorage.getItem(SKEY+':'+name)||'null')}catch(e){}
    db=old?new SQL.Database(Uint8Array.from(atob(old),c=>c.charCodeAt(0))):new SQL.Database()}
  const save=()=>{clearTimeout(saveT);saveT=setTimeout(()=>{try{const b=db.export();let s='';for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode.apply(null,b.subarray(i,i+8192));localStorage.setItem(SKEY+':'+name,JSON.stringify(btoa(s)))}catch(e){console.warn('preview save',e)}},300)};
  const sql=db&&{exec(q,...args){let rows=[];if(!args.length&&/;\s*\S/.test(q))db.run(q);else{const st=db.prepare(q);st.bind(args.map(v=>v===undefined?null:typeof v==='boolean'?+v:v));while(st.step())rows.push(st.getAsObject());st.free()}
      if(!/^\s*SELECT/i.test(q))save();return{toArray:()=>rows,one:()=>rows[0],[Symbol.iterator]:()=>rows[Symbol.iterator]()}}};
  const ctx={storage:{sql,get:async k=>kv[k]&&JSON.parse(kv[k]),put:async(k,v)=>{kv[k]=JSON.stringify(v)},setAlarm:async t=>{clearTimeout(alarm);alarm=setTimeout(()=>obj.alarm&&obj.alarm(),Math.max(0,t-Date.now()))},
      transactionSync(f){db.run('BEGIN');try{const r=f();db.run('COMMIT');return r}catch(e){db.run('ROLLBACK');throw e}}},
    setWebSocketAutoResponse(p){auto=p},blockConcurrencyWhile:f=>f(),
    getWebSockets:tag=>socks.filter(s=>s.ws.readyState===1&&(!tag||s.tags.includes(tag))).map(s=>s.ws),
    acceptWebSocket(ws,tags){socks.push({ws,tags:tags||[]});
      const go=d=>{if(auto&&d===auto.a)return ws.send(auto.b);obj.webSocketMessage(ws,d)};ws.onmsg=go;ws.inbox.splice(0).forEach(go);
      ws.onend=(c,r)=>{const i=socks.findIndex(s=>s.ws===ws);if(i>=0)socks.splice(i,1);obj.webSocketClose&&obj.webSocketClose(ws,c,r)}},
    _bind(o){obj=o}};
  return ctx}
/*WORKER*/
// ---------- running it ----------
let ENV=null;const LIVE={};
function start(){return ENV||(ENV=loadSql().then(SQL=>{const env={BANK_URL:'data/battle-bank.json'};
  const ns=(kind,Cls)=>({idFromName:n=>n,get:n=>{const k=kind+':'+n;if(!LIVE[k]){const ctx=makeCtx(kind,n,SQL),o=new Cls(ctx,env);ctx._bind(o);LIVE[k]=o;if(kind==='HUB')seed(o,n==='hub'?1:2)}return LIVE[k]}});
  env.HUB=ns('HUB',Hub);env.ROOM=ns('ROOM',Room);return env}))}
async function connect(path,q,who){const env=await start();const m=path.match(/^(?:\/y(\d))?\/(hub|room\/([A-Z0-9]{6}))$/);if(!m)throw new Error('offline');
  const yr=m[1]?+m[1]:1,id=cleanId(new URLSearchParams(q),who.email),H={'X-Uid':who.uid,'X-Name':encodeURIComponent(id.name),'X-Av':encodeURIComponent(id.av),'X-Col':id.col,'X-Email':who.email,'X-Yr':String(yr)};
  const stub=m[3]?env.ROOM.get(m[3]):hubOf(env,yr);const r=await stub.fetch({headers:{get:k=>H[k]||null}});if(!who.bot&&m[3])helpers(env,yr,m[3]);return r.webSocket}
// ---------- what the page sees as a WebSocket ----------
class PreviewSocket extends EventTarget{constructor(url,proto){super();this.readyState=0;const u=url.slice(BASE.length),[p,q]=u.split('?');
    connect(p,q,{uid:String((proto||[])[1]||'').replace(/^dev\./,''),email:ADMINS[0]}).then(s=>{if(this.readyState===3)return s.close();this.s=s;this.readyState=1;
      s.onend=(c,r)=>{this.readyState=3;this.onclose&&this.onclose({code:c,reason:r})};s.onmsg=d=>this.onmessage&&this.onmessage({data:d});this.onopen&&this.onopen({});s.inbox.splice(0).forEach(d=>this.onmessage&&this.onmessage({data:d}))})
    .catch(e=>{if(e.message!=='offline')console.error(e);setTimeout(()=>{this.readyState=3;this.onclose&&this.onclose({code:1006})},50)})}
  send(d){if(this.s)this.s.send(d)}close(c,r){if(this.readyState===3)return;this.readyState=3;if(this.s)this.s.close(c,r);setTimeout(()=>this.onclose&&this.onclose({code:c||1000}),20)}}
window.WebSocket=function(u,p){return String(u).startsWith(BASE)?new PreviewSocket(String(u),p):new REAL(u,p)};Object.assign(window.WebSocket,{CONNECTING:0,OPEN:1,CLOSING:2,CLOSED:3});
// ---------- sample classmates ----------
const NAMES=window.PREVIEW_STUDENTS,ME='g123',rnd=(a,b)=>a+Math.random()*(b-a);
function seed(hub,yr){const P=NAMES[yr].slice(0,8);
  if(!hub.sql.exec('SELECT 1 x FROM players WHERE n>0').toArray().length&&!hub.season()){const mods=YRS[yr].mods,old=Date.now()-20*864e5;
    P.concat([['Preview Student','',.7,ME]]).forEach(([name,av,skill,uid],i)=>{const r=Math.round(1050+skill*380),n=14+i*3,w=Math.round(n*skill);
      hub.sql.exec('INSERT OR REPLACE INTO players(uid,name,av,col,rating,n,wins,losses,best,xp,correct,answered,seen) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',uid,name,av,'#783C50',r,n,w,n-w,3,n*40,Math.round(n*10*skill),n*10,old);
      mods.forEach((m,j)=>{if((i+j)%2)hub.sql.exec('INSERT OR REPLACE INTO modr(uid,mod,rating,n,wins) VALUES(?,?,?,?,?)',uid,m,r+(j*17-40),4+j,2)})})}
  P.slice(0,6).forEach(p=>bot(yr,p))}
async function bot(yr,[name,av,skill,uid]){await new Promise(r=>setTimeout(r,60));const who={uid,email:'',bot:1},q=`n=${encodeURIComponent(name)}&a=${encodeURIComponent(av)}&c=%23783C50`;
  const pre=yr>1?'/y'+yr:'';const h=await connect(pre+'/hub',q,who);const st={send:m=>h.send(JSON.stringify(m)),join:code=>room(pre,code,q,who,skill)};BOTS[yr].push(st);
  const on=d=>{const m=JSON.parse(d);if(m.t==='invite')setTimeout(()=>st.send({t:'invite_reply',id:m.invite.id,accept:true}),rnd(1500,2600));if(m.t==='goto'||m.t==='matched')st.join(m.code)};
  h.onmsg=on;h.inbox.splice(0).forEach(on)}
const BOTS={1:[],2:[]},SEEN=new Set();
async function room(pre,code,q,who,skill){const s=await connect(pre+'/room/'+code,q,who),send=m=>s.send(JSON.stringify(m));let asked=-1,again=false;
  const on=d=>{const m=JSON.parse(d);
    if(m.q&&typeof m.q==='object'&&m.q.openAt&&m.q.i!==asked&&m.q.correct===undefined&&m.q.mine==null){asked=m.q.i;const i=asked,S=LIVE['ROOM:'+code].S,right=S.perm[i].indexOf(LIVE['ROOM:'+code].q(S.qs[i])[5]),n=m.q.opts.length;
      const c=Math.random()<skill?right:(right+1+Math.floor(Math.random()*(n-1)))%n;setTimeout(()=>send({t:'ans',i,c}),m.q.openAt-Date.now()+rnd(2500,Math.min(9000,S.settings.tpq*700)))}
    if(m.t==='done')again=false;
    if(m.t==='room'&&m.room&&m.room.phase==='done'&&!again&&m.room.players.some(p=>p.uid===ME&&p.rematch)){again=true;setTimeout(()=>send({t:'rematch'}),900)}
    if(m.t==='goto'){s.close();setTimeout(()=>room(pre,m.code,q,who,skill),500)}};
  s.onmsg=on;s.inbox.splice(0).forEach(on)}
// quick match: a classmate queues a few seconds after you; private room: three classmates join by code
const q0=Hub.prototype.webSocketMessage;Hub.prototype.webSocketMessage=function(ws,raw){const a=ws.deserializeAttachment(),r=q0.call(this,ws,raw);
  if(a&&a.uid===ME){let m={};try{m=JSON.parse(raw)}catch(e){}if(m.t==='queue'){clearTimeout(this._q);this._q=setTimeout(()=>{if(this.sql.exec('SELECT 1 x FROM queue WHERE uid=?',ME).toArray().length){const B=BOTS[a.yr];B[Math.floor(Math.random()*B.length)].send({t:'queue',mod:m.mod})}},rnd(2500,4500))}}return r};
function helpers(env,yr,code){if(SEEN.has(code))return;SEEN.add(code);const S=env.ROOM.get(code).S;if(!S||S.allowed||S.phase!=='lobby'||S.host!==ME)return;BOTS[yr].slice(0,3).forEach((b,i)=>setTimeout(()=>{const s=env.ROOM.get(code).S;if(s.phase==='lobby')b.join(code)},2000+i*1300))}
})();
