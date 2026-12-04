import asyncio,json,subprocess,time
from playwright.async_api import async_playwright
MOCK=open('/home/claude/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server','8768','-d','/home/claude/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
SEED={'profiles/g1':{'name':'Hamza','xp':0},'members/g1':{'uni':'Jinnah Sindh Medical University (JSMU)','session':'2025–2030','email':'h@gmail.com'}}
INIT="if(!sessionStorage.getItem('s')){sessionStorage.setItem('s',1);localStorage.clear();localStorage.setItem('MOCKAUTH',JSON.stringify({uid:'g1',displayName:'Hamza',email:'h@gmail.com',emailVerified:true}));localStorage.setItem('FSDB',%s)}"%json.dumps(json.dumps(SEED))
PLAY="""async()=>{
 const mods=['F','L','H','R','C'];let k=0;
 for(let s=0;s<14;s++){const m=mods[s%5];const ids=pickFresh(MCQS.filter(q=>q.mod===m).map(q=>q.id),25);startQuiz(ids,s%4===3?'exam':'practice');
   for(let i=0;i<ids.length;i++){S.quiz.i=i;S.quiz.vs=Date.now()-((i%5)+1)*9000;S.quiz.vi=i;const q=S.quiz.qs[i];if(s%4===3&&i%7===0)continue;pick(((i+s)%3===0)?(q.ans+1)%q.opts.length:q.ans)}
   finishQuiz()}
 for(const id of [0,5,9,12,30,31,40,44,50]){openStation(id);S.station.left=60+id;OSPE[id].qs.forEach((q,i)=>S.station.marks[i]=(i+id)%3?q[2]:0);recordStation(id,Object.values(S.station.marks).reduce((a,b)=>a+b,0));closeModal()}
 const c=fcAll().slice(0,120).map(c=>c.id);c.forEach((id,i)=>fcRate(id,1+(i%4),'daily'));c.slice(0,60).forEach((id,i)=>fcRate(id,1+((i+1)%4),'daily'));
 // backdate a copy of events over 60 days so ranges have data
 const now=Math.floor(Date.now()/1000);const ev=anMq().slice();ev.forEach((e,i)=>{const t=now-((i*7919)%(60*86400));anAdd('mq',[e[0],t,e[2],e[3],e[4]])});
 anOs().slice().forEach((e,i)=>anAdd('os',[e[0],now-(i+1)*86400*3,e[2],e[3],e[4],e[5],e[6]]));
 await new Promise(r=>setTimeout(r,4000));return {mq:anMq().length,os:anOs().length,att:App.prog.attempted,stats:Object.keys(App.prog.stats).length}}"""
CHECK="""()=>{const out=[];const errs=[];const oe=console.error;console.error=(...a)=>{errs.push(String(a[0]&&a[0].stack||a[0]).slice(0,300))};
 for(const t of ['overview','mcq','ospe','fc','subjects','weak','activity','exam'])for(const r of ['7','30','90','all']){S.an.tab=t;S.an.rng=r;render();const tx=document.getElementById('root').innerText;
  const bad=[/couldn.t be calculated/i.test(tx)?'calcfail':'',/NaN/.test(tx)?'NaN':'',/undefined/.test(tx)?'undef':'',/Infinity/.test(tx)?'Inf':'',/null%/.test(tx)?'null%':''].filter(Boolean);if(bad.length)out.push(t+'/'+r+':'+bad.join(','))}
 S.an.rng='all';S.an.tab='overview';render();console.error=oe;
 const A=mcqAgg({f:0,t:Date.now()+1,all:1});const sumStats=Object.values(App.prog.stats).reduce((a,s)=>a+s[1],0);
 return {problems:out,errs:errs.slice(0,4),tot:A.tot.n,sumStats,attempted:App.prog.attempted}}"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1300,'height':900})
    await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else ''))
    await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
    await ctx.add_init_script(INIT)
    pg=await ctx.new_page();pe=[];pg.on('pageerror',lambda e:pe.append(str(e)[:200]))
    await pg.goto('http://localhost:8768/');await pg.wait_for_timeout(2500)
    print('view',await pg.evaluate('S.view'))
    print('play',await pg.evaluate(PLAY))
    await pg.evaluate("go('analytics')");await pg.wait_for_timeout(500)
    print('check1',json.dumps(await pg.evaluate(CHECK)))
    # reload from Firebase and re-check (persistence)
    await pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pp2_')).forEach(k=>localStorage.removeItem(k))")
    await pg.reload();await pg.wait_for_timeout(3500);await pg.evaluate("go('analytics')");await pg.wait_for_timeout(800)
    print('after reload',await pg.evaluate("({ok:AN.ok,mq:anMq().length,os:anOs().length,months:AN.meta.months})"))
    print('check2',json.dumps(await pg.evaluate(CHECK)))
    for t in ['overview','mcq','ospe','fc','subjects','weak','activity','exam']:
      await pg.evaluate(f"anSet('tab','{t}');anSet('rng','30')");await pg.wait_for_timeout(150);await pg.screenshot(path=f'/tmp/an_{t}.png',full_page=True)
    print('pageerrors',pe[:5]);await b.close()
asyncio.run(main());srv.terminate()
