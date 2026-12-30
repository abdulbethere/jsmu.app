"""Small fixes of 30 Dec 2026: shortcuts, practice filters, mistakes, sign-out, reports, phone width.
   Run after python3 fb/make_deploy.py. PORT can be set so test files can run side by side."""
import asyncio,subprocess,time,sys,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));PORT=os.environ.get('PORT','8774');URL=f'http://localhost:{PORT}/'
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
    async def quiz():
      ctx,pg,errs=await mk('',360)
      await pg.evaluate("startQuiz(MCQS.slice(0,150).map(q=>q.id),'practice')")
      chk(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),'150-question session fits a phone screen')
      await pg.keyboard.press('Control+c');chk(await pg.evaluate("S.quiz.answers[0]===undefined"),'Ctrl+C does not answer the question')
      await pg.keyboard.press('c');chk(await pg.evaluate("S.quiz.answers[0]!==undefined"),'C still answers it')
      await pg.evaluate("S.quiz.done=1;pzClear();go('practice');S.mods=new Set(['F']);S.subjs=new Set();S.year=[...new Set(MCQS.filter(q=>q.mod==='F').flatMap(q=>q.yrs))].find(y=>!MCQS.some(q=>q.mod==='X'&&q.yrs.includes(y)));keep();setMods('Ethics')")
      chk(await pg.evaluate("poolIds().length")>0,'an exam year the new module lacks does not leave 0 questions')
      await pg.evaluate("S.year='all';setMods('all');togSubj('Embryology');setMods('Ethics')");chk(await pg.evaluate("poolIds().length")>0,'same for a subject')
      chk(not errs,f'no page errors {errs}');await ctx.close()
    async def mistakes():
      ctx,pg,errs=await mk()
      await pg.evaluate("""()=>{const d=JSON.parse(localStorage.FSDB);d['config/qb_y1']={n:1,next:190002};d['config/qb_y1_0']={items:[['F','Physiology','Cell','A question added by the admin?',['a','b','c','d'],1,'Because this is the right answer.',0,'',190001,{}]]};
        d['config/mcq']={hidden:[1]};d['data/users/u1/progress']={attempted:3,correct:0,wrong:[190001,1,3],sv:1};localStorage.FSDB=JSON.stringify(d)}""")
      await pg.reload();await pg.wait_for_function(READY);await pg.wait_for_timeout(800);await pg.evaluate("go('mistakes')")
      chk(await pg.evaluate("App.prog.wrong.includes(190001)"),'a mistake in an admin-added question is still there after a reload')
      chk(await pg.evaluate("document.querySelectorAll('main details.mk').length")==2 and await pg.evaluate("wrongIds().length")==2,'a question taken off the site is not counted in Mistakes')
      chk(not errs,f'no page errors {errs}');await ctx.close()
    async def reports():
      ctx,pg,errs=await mk("window.__failGet={re:'^reports/',n:1};")
      await pg.evaluate("""()=>{const d=JSON.parse(localStorage.FSDB);d['reports/u1']={items:[{id:'old',kind:'mcq',qid:3,status:'open'}]};localStorage.FSDB=JSON.stringify(d)}""")
      await pg.reload();await pg.wait_for_function(READY);await pg.evaluate("openReport('mcq',5);RP.reason=REASONS[0];submitReport()");await pg.wait_for_timeout(500)
      chk(await pg.evaluate("JSON.parse(localStorage.FSDB)['reports/u1'].items.map(i=>i.qid).join()")=='3,5','a new report keeps earlier ones that failed to load');await ctx.close()
    async def signout():
      ctx,pg,errs=await mk()
      await pg.evaluate("window.__failSet={re:'progress$',n:-1};App.prog.attempted=9;App.prog.correct=9;saveAll();signOut()");await pg.click('#modal .btn.pri');await pg.wait_for_selector('.gbtn',timeout=12000)
      chk(await pg.evaluate("!localStorage.pp2_member_u1"),'signing out clears this device')
      await pg.evaluate("window.__uid='u1';window.__email='a@gmail.com'");await pg.click('.gbtn');await pg.wait_for_function(READY,timeout=15000);await pg.wait_for_timeout(1200)
      chk(await pg.evaluate("App.prog.attempted")==9 and await pg.evaluate("JSON.parse(localStorage.FSDB)['data/users/u1/progress'].attempted")==9,'answers that had not synced at sign-out are sent at the next sign-in');await ctx.close()
    async def update():
      ctx,pg,errs=await mk()
      await ctx.route('**/version.json*',lambda r:r.fulfill(status=200,content_type='application/json',body='{"build":"newer"}'))
      await pg.evaluate("startQuiz(MCQS.slice(0,8).map(q=>q.id),'practice');pick(0);document.dispatchEvent(new Event('visibilitychange'))")
      await pg.wait_for_selector('#updbar button');await pg.click('#updbar button');await pg.wait_for_timeout(800);await pg.wait_for_function(READY)
      chk(await pg.evaluate("!!document.querySelector('.pzc')"),'Update during a quiz pauses it, ready to resume');await ctx.close()
    await asyncio.gather(quiz(),mistakes(),reports(),signout(),update(),return_exceptions=False)
    await b.close()
try:asyncio.run(main())
finally:srv.kill()
print(len(OK),'passed',len(BAD),'failed');sys.exit(1 if BAD else 0)
