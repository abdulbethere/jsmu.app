# Final Year: question text loads on demand (data/y5/q), everything else like the other years. Run after fb/make_deploy.py.
import sys,asyncio,subprocess,time,json,glob,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK=open(ROOT+'/fb/mockfb.js').read();PART=(sys.argv+[''])[1];PORT='8777' if PART=='admin' else '8775';U=f'http://localhost:{PORT}/'
srv=subprocess.Popen(['python3','-m','http.server',PORT,'-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
OK=[];BAD=[]
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m,flush=True)
SHOT=os.environ.get('SHOT','/tmp/fy/shots');os.makedirs(SHOT,exist_ok=True)
RAW={};[RAW.update(json.load(open(f))) for f in glob.glob(ROOT+'/data/y5/q/*.json')]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    net={'n':0,'fail':False,'slow':0}
    async def mk(email=None,w=1366,h=860,init=''):
      ctx=await b.new_context(viewport={'width':w,'height':h})
      await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      await ctx.route('wss://**',lambda r:r.abort())
      async def q(r):
        net['n']+=1
        if net['fail']:await r.abort();return
        if net['slow']:await asyncio.sleep(net['slow'])
        await r.continue_()
      await ctx.route('**/data/y5/q/*.json*',q)
      if email:await ctx.add_init_script(f"window.__email={json.dumps(email)}")
      if init:await ctx.add_init_script(init)
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:300]));pg.on('console',lambda m:m.type=='error' and 'WebSocket' not in m.text and 'ERR_FAILED' not in m.text and errs.append('CE '+m.text[:200]))
      return ctx,pg,errs
    async def signin(pg,y):
      await pg.goto(U);await pg.wait_for_selector('.gbtn');await pg.click('.gbtn');await pg.wait_for_selector('.ycards')
      await pg.screenshot(path=SHOT+f'/year{y}.png',full_page=True)
      await pg.click(f'.ycard.y{y}');await pg.wait_for_function("typeof S!=='undefined'&&S.view==='onboard'",timeout=20000)
      await pg.evaluate("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1200)
    E=lambda pg,js:pg.evaluate(js)
    if PART!='admin':
      ctx,pg,errs=await mk()
      await signin(pg,5)
      chk(await E(pg,'YEAR')==5,'new user picks Final Year')
      n=await E(pg,'[MCQS.length,MCQS.filter(q=>q.past).length,new Set(MCQS.map(q=>q.id)).size]');chk(n==[9996,3951,9996],f'bank {n}')
      chk(set(map(str,await E(pg,'MCQS.map(q=>q.id)')))==set(RAW),'every index question has its text file entry and the reverse')
      ans=await E(pg,'Object.fromEntries(MCQS.map(q=>[q.id,q.ans]))');chk(all(0<=ans[k]<5 and len(v[1])==5 and len(v[2])>=20 for k,v in RAW.items()),'5 options, a valid answer and an explanation each')
      chk(await E(pg,"MCQS.every(q=>MCQ_SUBJS.includes(q.subj)&&QMOD[q.mod])&&JSON.stringify(Object.keys(QMOD))==='[\"M\",\"S\",\"G\",\"C\",\"L\"]'"),'modules and subjects known')
      chk(await E(pg,"MCQS.every(q=>!q.past||(q.yrs.length&&!/undefined/.test(bLabel(q))))"),'past papers all dated and labelled')
      for v in ['dash','practice','analytics','syllabus','board','ospe','viva','trends','profile','mistakes','bookmarks','study']:
        if v=='trends':chk(net['n']==0,f'no question files loaded before a question is shown ({net["n"]})')
        await E(pg,f"go('{v}')");await pg.wait_for_timeout(500);await pg.screenshot(path=SHOT+f'/d_{v}.png',full_page=True)
        t=await E(pg,'document.body.innerText');chk(await E(pg,'S.view')==v and not any(x in t for x in ['undefined','NaN','[object']),f'{v} opens clean')
        if v in('ospe','viva','syllabus'):chk('Coming soon' in t,f'{v} says Coming soon')
      chk(net['n']<=12,f'trends loads only the questions it shows ({net["n"]} files)')
      for v in ['flash','notes','battle']:await E(pg,f"go('{v}')");chk(await E(pg,'S.view')=='dash',f'{v} hidden')
      # filters
      await E(pg,"go('practice')");ms=await E(pg,"(()=>{const t=performance.now();for(let i=0;i<5;i++)render();return (performance.now()-t)/5})()");chk(ms<250,f'practice page draws in {ms:.0f} ms')
      for js,m in [("S.year='2023'","q=>q.yrs.includes('2023')"),("setPaper('B25M2')","q=>q.bt.includes('B25M2')"),("S.paper='';S.mods=new Set(['S']);S.subjs=new Set(['Trauma'])","q=>q.mod==='S'&&q.subj==='Trauma'")]:
        await E(pg,"S.year='all';S.paper='';S.mods=new Set(CORE);S.subjs=new Set();"+js+";keep()")
        r=await E(pg,f"[poolIds().length,MCQS.filter({m}).length]");chk(r[0]==r[1]>0,f'filter {js[:32]} gives {r}')
      await E(pg,"S.mods=new Set(CORE);S.subjs=new Set();setPaper('B26P')");await pg.screenshot(path=SHOT+'/d_paper.png',full_page=True)
      await E(pg,"togMod('C')");chk(not await E(pg,'S.paper'),'paper filter drops when its module is off')
      await E(pg,"togMod('C');S.src=new Set(SRC_KEYS)")
      # practice: text, options, marking against the files
      n0=net['n'];await E(pg,"startQuiz(shuffle(MCQS.map(q=>q.id)).slice(0,60),'practice')")
      r=await E(pg,"""(async()=>{const out=[];const w=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<S.quiz.qs.length;i++){S.quiz.i=i;render();for(let k=0;k<100&&!txHas(S.quiz.qs[i]);k++)await w(50);await w(0);render();const q=S.quiz.qs[i],opt=[...document.querySelectorAll('.opt span:nth-child(2)')].map(e=>e.innerHTML),st=document.querySelector('.qtext').innerHTML;
         const right=i%3?q.ans:(q.ans+1)%5;pick(right);out.push([q.id,st,opt,document.querySelector('.opt.right span:nth-child(2)').innerHTML,document.querySelector('.explain .eb').innerHTML,!!document.querySelector('.explain.ok'),!!(i%3)])}return out})()""")
      norm=await pg.evaluate_handle('h=>{const d=document.createElement("div");d.innerHTML=h;return d.innerHTML}')
      bad=[]
      for i,st,o,rt,ex,ok,want in r:
        q,op,e=await E(pg,'x=>{const d=document.createElement("div"),n=h=>{d.innerHTML=h;return d.innerHTML};return [n(x[0]),x[1].map(n),n(x[2])]}' if False else f"(x=>{{const d=document.createElement('div'),n=h=>{{d.innerHTML=h;return d.innerHTML}};return [n(x[0]),x[1].map(n),n(x[2])]}})({json.dumps(RAW[str(i)])})")
        if st!=q or sorted(o)!=sorted(op) or rt!=op[ans[str(i)]] or ex!=e or ok!=want:bad.append(i)
      chk(len(r)==60 and not bad,f'60 questions answered on screen exactly as in the bank ({bad})')
      chk(net['n']-n0<=60,f'at most one file per question ({net["n"]-n0})')
      await pg.screenshot(path=SHOT+'/d_quiz.png',full_page=True)
      await E(pg,'finishQuiz()');await pg.wait_for_timeout(600)
      a=await E(pg,'[App.prog.attempted,App.prog.correct,App.prog.wrong.length]');chk(a==[60,40,20],f'scoring {a}')
      chk(await pg.locator('.rv').count()==25 and await pg.locator('text=Show more (35 left)').count()==1,'review shows 25 at a time');await pg.click('text=Show more (35 left)');chk(await pg.locator('.rv').count()==50,'Show more adds 25')
      await E(pg,"go('mistakes')");await pg.wait_for_timeout(400);t=await E(pg,'document.body.innerText');chk(await pg.locator('details.mk').count()==20 and 'Loading question' not in t,'mistakes listed with text')
      ids=await E(pg,"MCQS.slice(5000,5003).map(q=>q.id)");await E(pg,f"{ids}.forEach(togBm);go('bookmarks')");await pg.wait_for_function("!/Loading question/.test(document.body.innerText)");t=await E(pg,'document.body.innerText')
      chk(await pg.locator('details.mk').count()==3,'bookmarks listed, text loaded');await pg.screenshot(path=SHOT+'/d_bm.png')
      for v in ['analytics','dash','board']:await E(pg,f"go('{v}')");await pg.wait_for_timeout(500);await pg.screenshot(path=SHOT+f'/d2_{v}.png',full_page=True)
      await E(pg,"S.an.tab='mcq';go('analytics');keep()");await pg.wait_for_timeout(500);chk('Loading question' not in await E(pg,'document.body.innerText'),'analytics shows text')
      # mocks
      for p_,m_ in [('P1','M'),('P2','S'),('P3','G'),('P4','C'),('P5','L')]:
        await E(pg,f"go('practice');startMock2('{p_}',50)");t=await pg.inner_text('#modal');await pg.click('#modal .btn.pri');await pg.wait_for_timeout(200)
        chk(await E(pg,f"S.quiz.qs.length===50&&S.quiz.qs.every(q=>q.mod==='{m_}'{'' if m_=='L' else '&&q.past'})") and ('past-paper' in t)==(m_!='L'),f'{p_} mock')
        if p_!='P5':await E(pg,"S.quiz.done=1;pzClear();S.quiz=null;go('dash')")
      await pg.wait_for_function('S.quiz.qs.every(q=>txHas(q))');chk(True,'all 50 mock questions loaded ahead')
      await E(pg,"for(let i=0;i<4;i++){S.quiz.i=i;pick(i<3?S.quiz.qs[i].ans:(S.quiz.qs[i].ans+1)%5)}")
      # pause, reload, resume
      ids=await E(pg,'S.quiz.qs.map(q=>[q.id,q.order])');await E(pg,'pzExit()');await pg.wait_for_timeout(500);await pg.reload();await pg.wait_for_function("typeof App!=='undefined'&&App.ready&&S.view!=='loading'")
      await E(pg,'pzResume()');chk(await E(pg,'S.quiz.qs.map(q=>[q.id,q.order])')==ids and await E(pg,'Object.keys(S.quiz.answers).length')==4,'paused exam resumes after a reload with order and answers')
      await pg.wait_for_function('txHas(S.quiz.qs[S.quiz.i])');await pg.wait_for_timeout(100);chk('Loading question' not in await pg.inner_text('.qcard'),'resumed question shows its text')
      await E(pg,'finishQuiz()');await pg.wait_for_timeout(600);a=await E(pg,'[App.prog.attempted,App.prog.correct,S.quiz.counted.length]');chk(a==[64,43,50],f'mock scoring {a}')
      db=await E(pg,"Object.keys(JSON.parse(localStorage.getItem('FSDB')||'{}')).join()");chk('profiles_y5' in db and 'y5_' in db,'own progress docs and leaderboard')
      # slow and failed downloads
      await pg.reload();await pg.wait_for_function("typeof App!=='undefined'&&App.ready&&S.view!=='loading'")
      net['slow']=1.2;await E(pg,"startQuiz(MCQS.slice(3000,3010).map(q=>q.id),'exam')");chk('Loading question' in await pg.inner_text('.qcard') and await pg.locator('.opt[disabled]').count()==5,'slow connection: waits, options off')
      await E(pg,'pick(0)');chk(await E(pg,'Object.keys(S.quiz.answers).length')==0,'cannot answer before the question is there');await pg.wait_for_timeout(1100);l=await E(pg,'S.quiz.left');chk(l==600,f'exam clock waits ({l})')
      await pg.wait_for_function('txHas(S.quiz.qs[0])');await pg.wait_for_timeout(100);chk(await pg.locator('.opt:not([disabled])').count()==5,'then it appears');net['slow']=0
      await E(pg,"S.quiz.done=1;pzClear();go('dash')")
      net['fail']=True;await E(pg,"startQuiz(MCQS.slice(6000,6010).map(q=>q.id),'practice')");await pg.wait_for_selector('.qcard .btn:has-text("Try again")',timeout=15000);await pg.screenshot(path=SHOT+'/d_fail.png');chk("couldn't load" in await pg.inner_text('.qcard'),'offline: says so with Try again')
      net['fail']=False;await pg.click('.qcard .btn:has-text("Try again")');await pg.wait_for_function('txHas(S.quiz.qs[0])');await pg.wait_for_timeout(100);chk(await pg.locator('.opt:not([disabled])').count()==5,'Try again works')
      await E(pg,"S.quiz.done=1;pzClear();go('dash')")
      # widths
      for w in (360,820):
        await pg.set_viewport_size({'width':w,'height':800})
        for v in ['dash','practice','trends','ospe','year','syllabus','analytics','board','mistakes','quiz']:
          await E(pg,"startQuiz(MCQS.slice(100,110).map(q=>q.id),'practice')" if v=='quiz' else f"go('{v}')");await pg.wait_for_timeout(300);await pg.screenshot(path=SHOT+f'/m{w}_{v}.png',full_page=True)
          x=await E(pg,'document.documentElement.scrollWidth');chk(x<=w+1,f'{v} fits {w}px ({x})')
      await E(pg,"S.quiz.done=1;pzClear();go('dash')");await pg.set_viewport_size({'width':1366,'height':860})
      c=await E(pg,'App.prog.correct')
      for y,n in ((4,5867),(1,None),(5,9996)):
        await E(pg,f'chooseYear({y})');await pg.wait_for_function(f"typeof App!=='undefined'&&YEAR==={y}&&App.ready&&S.view!=='loading'",timeout=20000);r=await E(pg,"[MCQS.length,App.prog.correct,TX?1:0,MCQS.every(q=>TX||(q.q&&q.opts.length>1))]")
        chk((n is None or r[0]==n) and r[1]==(c if y==5 else 0) and r[2]==(y==5) and r[3],f'switch to year {y}: {r}')
      chk(not errs,f'no page errors {errs[:4]}');await ctx.close()
    if PART=='main':return
    # admin
    ctx,pg,errs=await mk(email=os.environ.get('OWNER') or OWNER);await signin(pg,5)
    chk(await E(pg,'App.isOwner'),'owner signed in')
    await E(pg,"go('qadmin')");await pg.wait_for_function("!/Loading question/.test(document.body.innerText)");chk(await pg.locator('.antopic').count()==30,'question bank lists 30 a page')
    i=await E(pg,"MCQS.find(q=>q.bt.length>1).id");bp=await E(pg,f'QBY[{i}].bp');await E(pg,f'qaEdit({i})');await pg.wait_for_function(f'txHas(QBY[{i}])');await E(pg,f'qaEdit({i})');chk(await E(pg,'QA.form.q')==RAW[str(i)][0],'edit form has the question')
    await E(pg,"QA.form.q+=' EDITED';QA.form.exp+=' EDITED';qaSave()");await pg.wait_for_timeout(700)
    chk(await E(pg,f"[QBY[{i}].q.endsWith('EDITED'),QBY[{i}].bp]")==[True,bp],'edit applies and keeps every exam reference')
    await pg.reload();await pg.wait_for_function("typeof App!=='undefined'&&App.ready&&S.view!=='loading'");await pg.wait_for_timeout(500)
    await E(pg,f"startQuiz([{i}],'practice')");await pg.wait_for_timeout(600);chk('EDITED' in await pg.inner_text('.qtext'),'edit survives a reload and wins over the file')
    await E(pg,"QA.q='pregnan';go('qadmin')");await pg.wait_for_function('Object.keys(TXD.txt).length>=9990',timeout=15000);await pg.wait_for_timeout(500)
    chk(await pg.locator('.antopic').count()>0,f'admin text search ({await pg.locator(".antopic").count()} found)')
    chk(not errs,f'no page errors for owner {errs[:4]}')
    await b.close()
import re
OWNER=re.search(r"__email='([^']+)'",open(ROOT+'/tests/test_admin.py').read()).group(1)
try:asyncio.run(main())
finally:srv.kill()
print(len(OK),'passed',len(BAD),'failed');[print('FAILED',x) for x in BAD]
