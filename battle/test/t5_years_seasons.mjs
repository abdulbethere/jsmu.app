// Second Year battles, year separation and seasons. Against `wrangler dev --port 8799 --var DEV_AUTH:1 --var DEV_ADMIN:adm
// --var BANK_URL:http://127.0.0.1:8798/battle-bank.json` with fresh storage. Run: node test/t5_years_seasons.mjs <bank folder>
import fs from 'node:fs';
const B='ws://127.0.0.1:8799',dir=process.argv[2];
const Q2=new Map(JSON.parse(fs.readFileSync(dir+'/battle-bank-y2.json')).map(r=>[r[3],r])),Q1=new Map(JSON.parse(fs.readFileSync(dir+'/battle-bank.json')).map(r=>[r[3],r]));
let ok=0,bad=0;const chk=(c,m)=>{c?ok++:bad++;console.log((c?'PASS ':'FAIL ')+m)};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function client(uid,yr=1,name=uid){const waiters=[];let ws;const c={uid,log:[],all:[],
  open(path){return new Promise((res,rej)=>{ws=new WebSocket(`${B}/${yr>1?'y'+yr+'/':''}${path}?n=${encodeURIComponent(name)}`,['jsmu.v1','dev.'+uid]);ws.onopen=()=>res(c);ws.onerror=rej;ws.onclose=e=>{c.closed=e.code};
    ws.onmessage=e=>{const m=JSON.parse(e.data);c.all.push(m);const k=waiters.findIndex(w=>w.f(m));if(k>=0)waiters.splice(k,1)[0].r(m);else c.log.push(m)}})},
  send(m){ws.send(JSON.stringify(m))},
  wait(f,ms=25000){const k=c.log.findIndex(f);if(k>=0)return Promise.resolve(c.log.splice(k,1)[0]);return new Promise((r,j)=>{waiters.push({f,r});setTimeout(()=>j(new Error(uid+' timeout '+f)),ms)})},
  ask(m,rid=Math.random()){c.send({...m,rid});return c.wait(x=>x.rid===rid)},close(){ws.close()}};return c}
// plays a whole battle; skill 1 = always right, 0 = always wrong
async function play(c,skill,bank,seen){for(;;){const m=await c.wait(m=>m.t==='q'||m.t==='done',60000);if(m.t==='done')return m;
  const r=bank.get(m.q.q);if(!r){seen.bad.push(m.q.q);continue}seen.n++;seen.ids.add(r[0]);seen.mods.add(r[1]);if('correct'in m.q||'exp'in m.q)seen.leak++;
  await sleep(Math.max(0,m.q.openAt-m.now)+30+Math.random()*120);const right=m.q.opts.indexOf(r[4][r[5]]);c.send({t:'ans',i:m.q.i,c:skill?right:(right+1)%m.q.opts.length})}}
const seen=()=>({n:0,ids:new Set(),mods:new Set(),bad:[],leak:0});
const t=Date.now()%1e5,u=x=>x+t;
// ---- presence, search and ratings are per year
const a=await client(u('a'),2).open('hub'),b=await client(u('b'),2).open('hub'),one=await client(u('one'),1).open('hub');
const h=await a.ask({t:'hello'});await b.ask({t:'hello'});chk(h.yr===2&&h.me.rating===1200,'Second Year hub says it is year 2');
chk((await one.ask({t:'hello'})).yr===1,'First Year hub still answers on the old path');
chk(!(await one.ask({t:'search',q:u('a')})).rows.length&&(await b.ask({t:'search',q:u('a')})).rows.length===1,'a Second Year student is found by Second Years only');
chk((await one.ask({t:'invite',to:u('a')})).t==='error','a First Year cannot challenge a Second Year');
one.send({t:'queue',mod:'all'});await one.wait(m=>m.t==='queued');a.send({t:'queue',mod:'U'});await a.wait(m=>m.t==='queued');await sleep(400);
chk(!a.all.some(m=>m.t==='matched'),'matchmaking never pairs across years');one.send({t:'unqueue'});
// ---- quick match on one module
b.send({t:'queue',mod:'all'});const g=await a.wait(m=>m.t==='matched');await b.wait(m=>m.t==='matched');
const x1=await client(u('one'),1).open('room/'+g.code);chk(/Second Year battle/.test((await x1.wait(m=>m.t==='denied')).msg),'a Second Year code refuses a First Year student and says why');
const ra=await client(u('a'),2).open('room/'+g.code),rb=await client(u('b'),2).open('room/'+g.code);
const s=seen(),[da]=await Promise.all([play(ra,1,Q2,s),play(rb,0,Q2,s)]);
chk(!s.bad.length&&[...s.mods].join()==='U'&&s.ids.size===10,'quick match: 10 different Urinary questions from the Second Year bank');
chk(!s.leak,'answers are not sent with the question');
const A=da.summary.find(p=>p.uid===u('a')),Bb=da.summary.find(p=>p.uid===u('b'));
chk(A.correct===10&&A.rank===1&&Bb.correct===0&&Bb.score===0&&A.score>1000&&A.score<=1500,`scoring: ${A.correct}/10 = ${A.score}, ${Bb.correct}/10 = ${Bb.score}`);
chk(A.dr===24&&Bb.dr===-24&&A.badges.includes('perfect')&&A.badges.includes('first_win'),'ratings and badges');
chk(da.review.length===10&&da.review.every(r=>r.opts[r.correct]===Q2.get(r.q)[4][Q2.get(r.q)[5]]&&r.exp),'review shows the right key and explanation');
// ---- 10 students in one mixed room with hard clinical questions, after the lobby has been idle (the room hibernates)
a.send({t:'create',group:true,settings:{n:5,tpq:10,mod:'all',diff:'hard',type:'clinical'}});const gr=await a.wait(m=>m.t==='goto');
const P=await Promise.all([...Array(10)].map((_,i)=>client(u(i?'p'+i:'a'),2).open('room/'+gr.code)));
await P[0].wait(m=>m.t==='room'&&m.room.players.length===10);const late=await client(u('p11'),2).open('room/'+gr.code);chk(/full/.test((await late.wait(m=>m.t==='denied')).msg),'the 11th student is told the room is full');
await sleep(12000);P[0].send({t:'ping'});await P[0].wait(m=>m.t==='pong');P[0].send({t:'settings',settings:{n:5,tpq:10,mod:'F',diff:'hard',type:'clinical'}});
chk((await P[3].wait(m=>m.t==='room'&&m.room.settings.mod==='all'&&m.room.players.length===10)).room.settings.mod==='all','a First Year module is not accepted in Second Year');
P[0].send({t:'start'});P[0].send({t:'start'});const s2=seen();const D=await Promise.all(P.map((c,i)=>play(c,i<5?1:0,Q2,s2)));
chk(!s2.bad.length&&s2.ids.size===5&&[...s2.ids].every(id=>{const r=[...Q2.values()].find(r=>r[0]===id);return r[7]===1}),'10-player battle: same 5 clinical questions for everyone');
chk(D.every(d=>JSON.stringify(d.summary.map(p=>[p.uid,p.score]))===JSON.stringify(D[0].summary.map(p=>[p.uid,p.score]))),'all 10 screens end with the same scores');
// ---- several rooms at once, both years
const s3=seen(),s4=seen();const duel=async(yr,i,bank,sn)=>{const p=await client(u('d'+yr+i),yr).open('hub'),q=await client(u('e'+yr+i),yr).open('hub');await p.ask({t:'hello'});await q.ask({t:'hello'});
  p.send({t:'invite',to:u('e'+yr+i),settings:{n:5,tpq:10}});const go=await p.wait(m=>m.t==='goto');const iv=await q.wait(m=>m.t==='invite');q.send({t:'invite_reply',id:iv.invite.id,accept:true,rid:9});await q.wait(m=>m.rid===9);
  const r=await client(u('d'+yr+i),yr).open('room/'+go.code),r2=await client(u('e'+yr+i),yr).open('room/'+go.code);return (await Promise.all([play(r,1,bank,sn),play(r2,i%2,bank,sn)]))[0]};
const all=await Promise.all([...Array(12)].map((_,i)=>i<6?duel(2,i,Q2,s3):duel(1,i,Q1,s4)));
chk(all.every(d=>d.how==='complete')&&!s3.bad.length&&!s4.bad.length,'12 battles at once (6 per year) finish, each with only its own year\'s questions');
// ---- seasons
chk((await b.ask({t:'season_start',id:'2027',prev:'2026'})).msg==='Admins only'&&(await b.ask({t:'season_lb',season:'2026'})).msg==='Admins only','students cannot start a season or open the archive');
const ad=await client('adm',2).open('hub'),ad1=await client('adm',1).open('hub');
const before=(await ad.ask({t:'season_info'})).players,y1n=(await ad1.ask({t:'season_info'})).players,stB=await a.ask({t:'stats'});
chk((await ad.ask({t:'season_start',id:'2025',prev:'2026'})).t==='error','a season cannot go backwards');
const ss=await ad.ask({t:'season_start',id:'2027',prev:'2026'});
chk(ss.season.id==='2027'&&ss.players===0&&ss.past[0].id==='2026'&&ss.past[0].players===before,`season started: ${before} Second Year standings archived`);
const arc=(await ad.ask({t:'season_lb',season:'2026'})).rows,ar=arc.find(r=>r.uid===u('a'));
chk(arc.length===before&&ar.rating===stB.me.rating&&ar.wins===stB.me.wins&&ar.xp===stB.me.xp,'archive holds the exact rating, wins and XP');
const sa=await a.ask({t:'stats'});
chk(sa.me.rating===1200&&sa.me.n===0&&sa.me.xp===0&&sa.rank===null,'active rating, battles and XP are back to the start');
chk(sa.hist.length===stB.hist.length&&sa.badges.length===stB.badges.length&&sa.me.best===stB.me.best&&sa.past[0].season==='2026'&&sa.past[0].rating===stB.me.rating,'battle history, badges, best streak and last session\'s result are kept');
for(const k of['global','weekly','monthly','mod'])chk(!(await a.ask({t:'lb',kind:k,mod:'U'})).rows.length,`${k} board starts empty`);
const ag=await ad.ask({t:'season_start',id:'2027',prev:'2026'});chk(ag.already===true&&(await ad.ask({t:'season_lb',season:'2026'})).rows.length===before,'pressing start twice changes nothing');
chk((await ad1.ask({t:'season_info'})).season===null&&(await ad1.ask({t:'season_info'})).players===y1n,'First Year battles are untouched until their own season starts');
const n=await duel(2,50,Q2,seen());chk(n.summary[0].dr===24,'battles count again in the new season');
console.log(ok,'passed',bad,'failed');process.exit(bad?1:0);
