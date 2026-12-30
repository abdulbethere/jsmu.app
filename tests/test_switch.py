"""Switching academic years: fast, survives a failed or slow cloud write, keeps the page and the unsaved answers.
   Run after python3 fb/make_deploy.py. PORT can be set so test files can run side by side."""
import asyncio,subprocess,time,sys,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));PORT=os.environ.get('PORT','8771');URL=f'http://localhost:{PORT}/'
MOCK=open(ROOT+'/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server',PORT,'-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
OK=[];BAD=[]
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m,flush=True)
SEED="""if(!localStorage.getItem('SEEDED')){localStorage.setItem('SEEDED','1');localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}));
localStorage.setItem('MOCKAUTH',JSON.stringify({uid:'u1',displayName:'Ayesha Khan',email:'a@gmail.com',emailVerified:true}));
localStorage.setItem('FSDB',JSON.stringify({'members/u1':{uni:'Jinnah Sindh Medical University (JSMU)',session:'2025–2030',name:'Ayesha Khan',year:1,email:'a@gmail.com',updatedAt:1},'profiles/u1':{name:'Ayesha Khan',xp:0,avatar:'',color:''}}))}"""
READY="typeof App!=='undefined'&&App.ready&&!!document.querySelector('.shell')"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    async def mk(extra='',w=1366):
      ctx=await b.new_context(viewport={'width':w,'height':860});await ctx.add_init_script(SEED+extra)
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/**/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      await ctx.route('wss://**',lambda r:r.abort());await ctx.route('https://*.workers.dev/**',lambda r:r.abort())
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:300]));pg.loads=0
      pg.on('domcontentloaded',lambda _:setattr(pg,'loads',pg.loads+1))
      await pg.goto(URL);await pg.wait_for_function(READY,timeout=20000);return ctx,pg,errs
    async def sw(pg,y,t=25000):
      t0=time.time();pg.loads=0;await pg.evaluate(f'void chooseYear({y})')
      try:await pg.wait_for_function(f"typeof YEAR!=='undefined'&&YEAR==={y}&&{READY}",timeout=t)
      except Exception:return None
      return time.time()-t0
    async def plain():
      ctx,pg,errs=await mk()
      n=await pg.evaluate('Object.keys(YEARS).map(Number)')
      for y in n[1:]+[1]:
        t=await sw(pg,y);chk(t is not None and pg.loads==1,f'switch to year {y}: {t and round(t,1)} s, {pg.loads} load(s)')
      chk(not errs,f'no page errors {errs}');await ctx.close()
    async def failed_write():
      ctx,pg,errs=await mk("if(sessionStorage.getItem('fail'))window.__failSet={re:'^members/',n:-1};")
      await pg.evaluate("sessionStorage.setItem('fail','1');window.__failSet={re:'^members/',n:-1}")
      t=await sw(pg,2,8000);chk(t is not None,'the switch holds when the account write fails')
      await pg.wait_for_timeout(1500);chk(await pg.evaluate('YEAR')==2,'and does not bounce back')
      await pg.evaluate("sessionStorage.removeItem('fail');window.__failSet=null");await pg.reload();await pg.wait_for_function(READY)
      await pg.wait_for_timeout(1200);chk(await pg.evaluate("YEAR===2&&JSON.parse(localStorage.FSDB)['members/u1'].year===2"),'the account gets the new year on the next load')
      # a later switch on another device wins once this device has nothing pending
      await pg.evaluate("(()=>{const d=JSON.parse(localStorage.FSDB);d['members/u1'].year=3;localStorage.FSDB=JSON.stringify(d)})()");await pg.reload()
      await pg.wait_for_function(f"typeof YEAR!=='undefined'&&YEAR===3&&{READY}",timeout=10000);chk(True,'a switch made on another device is followed');await ctx.close()
    async def slow():
      lat="""window.addEventListener('DOMContentLoaded',()=>{});(()=>{let f;Object.defineProperty(window,'firebase',{configurable:true,get:()=>f,set:v=>{const o=v.firestore;v.firestore=()=>{const s=o();const d=s.doc;return{...s,doc:p=>{const r=d(p),w=n=>async(...a)=>{await new Promise(k=>setTimeout(k,1200));return r[n](...a)};return{...r,get:w('get'),set:w('set')}}}};f=v}})})();"""
      ctx,pg,errs=await mk(lat);await pg.evaluate("App.prog.attempted=5;App.prog.correct=4;saveSoon()")
      t0=time.time();pg.loads=0;await pg.evaluate('void chooseYear(2)')
      await pg.wait_for_timeout(150);chk(await pg.evaluate("!!document.getElementById('yrgo')"),'a full-screen "Opening ..." cover shows at once')
      await pg.wait_for_function("typeof YEAR!=='undefined'&&YEAR===2",timeout=25000);t1=time.time()-t0
      chk(t1<3.2,f'slow connection (1.2 s per request): new year starts loading in {t1:.1f} s')
      await pg.wait_for_function(READY,timeout=25000);await pg.wait_for_timeout(3000);chk(await pg.evaluate("JSON.parse(localStorage.FSDB)['data/users/u1/progress'].attempted")==5,'last answers of the old year reached the account');await ctx.close()
    async def page_and_quiz():
      ctx,pg,errs=await mk()
      await pg.evaluate("go('practice')");await sw(pg,2);chk(await pg.evaluate('S.view')=='practice','stays on the same page (Practice)')
      await sw(pg,1);await pg.evaluate("go('flash')");await sw(pg,2);chk(await pg.evaluate('S.view')=='dash','a page the new year lacks falls back to Home')
      await sw(pg,1);await pg.evaluate("go('practice');quick()");await pg.wait_for_timeout(300)
      await pg.evaluate("for(let i=0;i<6;i++){pick(S.quiz.qs[S.quiz.i].order[0]);S.quiz.i<S.quiz.qs.length-1&&S.quiz.i++}")
      await sw(pg,2);chk(await pg.evaluate('S.view')!='quiz','switching out of a quiz opens the new year');chk(await pg.evaluate('App.prog.attempted')==0,'quiz answers do not leak into the other year')
      await sw(pg,1);r=await pg.evaluate("[App.prog.attempted,!!document.querySelector('.pzc,[onclick*=pzResume]')]");chk(r[0]==6 and r[1],f'the quiz is waiting to be resumed in the old year {r}')
      await pg.evaluate("void chooseYear(2);void chooseYear(3)");await pg.wait_for_function(f"typeof YEAR!=='undefined'&&YEAR!==1&&{READY}",timeout=20000);await pg.wait_for_timeout(1500)
      chk(await pg.evaluate("YEAR===JSON.parse(localStorage.FSDB)['members/u1'].year"),'double tap ends on one year, same as the account')
      chk(not errs,f'no page errors {errs}');await ctx.close()
    await asyncio.gather(plain(),failed_write(),slow(),page_and_quiz(),return_exceptions=False)
    await b.close()
try:asyncio.run(main())
finally:srv.kill()
print(len(OK),'passed',len(BAD),'failed');sys.exit(1 if BAD else 0)
