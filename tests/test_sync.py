# Progress sync: syllabus tracker, paused-session popup and mistakes (student bug reports, 8 Dec 2026).
# Run after python3 fb/make_deploy.py
import asyncio,subprocess,time,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK=open(ROOT+'/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server','8767','-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
URL='http://localhost:8767/'
OK=[];BAD=[]
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m)
PROG="App.db.doc('data/users/'+App.uid+'/progress')"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    async def mk(ctx=None,w=1366):
      if ctx is None:
        ctx=await b.new_context(viewport={'width':w,'height':860})
        await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")  # no Instagram popup here (tests/test_igpop.py covers it)
        await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
        await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
        await ctx.route('wss://**',lambda r:r.abort())
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:300]));pg.on('console',lambda m:m.type=='error' and 'WebSocket' not in m.text and errs.append('CE '+m.text[:200]))
      return ctx,pg,errs
    E=lambda pg,js:pg.evaluate(js)
    async def onboard(pg):
      if await E(pg,"S.view")=='onboard':
        await E(pg,"S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1500)
    async def reload(pg,ms=4000):
      await pg.reload();await pg.wait_for_timeout(ms)
    ctx,pg,errs=await mk()
    await pg.goto(URL);await pg.wait_for_timeout(2500)
    await pg.click('.gbtn');await pg.wait_for_timeout(3000)
    await pg.click('.ycard.y1');await pg.wait_for_timeout(3500)
    await onboard(pg)
    for year in [1,2]:
      Y=f'Y{year}'
      if year>1:
        await E(pg,f"chooseYear({year})");await pg.wait_for_timeout(4500);await onboard(pg)
      # ---------- 1. syllabus tracker
      if year==1:
        TOG="(()=>{const m=Object.keys(SYL)[0];const k=sylKey(m,0,0);togTopicDone(k);return k})()"
        DONE=lambda k:f"sylDone('{k}')"
      else:
        await E(pg,"go('syllabus')");await pg.wait_for_timeout(1500)
        TOG="(()=>{const t=trAll()[0];trCycle(t.id);return t.id})()"
        DONE=lambda k:f"trDone('{k}')"
      k=await E(pg,TOG)
      chk(await E(pg,DONE(k)),f'{Y} syllabus topic ticked')
      await reload(pg)   # straight away, before the delayed save
      chk(await E(pg,DONE(k)),f'{Y} syllabus tick survives an immediate refresh')
      # cloud write fails (quota): must survive a refresh and be pushed later
      if year==1:k2=await E(pg,"(()=>{const m=Object.keys(SYL)[0];const k=sylKey(m,0,1);return k})()")
      else:k2=await E(pg,"trAll()[1].id")
      await E(pg,"window.__failSet={re:'/(y[0-9]_)?progress$',n:-1}")
      if year==1:await E(pg,f"togTopicDone('{k2}')")
      else:await E(pg,f"trCycle('{k2}')")
      await pg.wait_for_timeout(2500)
      chk(await E(pg,"!!document.querySelector('#toast.show')||!!App.syncErr"),f'{Y} failed cloud save is not silent')
      await reload(pg)  # reload clears __failSet: cloud works again
      chk(await E(pg,DONE(k2)),f'{Y} syllabus tick kept on this device when the cloud save failed')
      await pg.wait_for_timeout(1500)
      cloud=await E(pg,f"{PROG}.get().then(s=>JSON.stringify(s.data()))")
      chk((k2 in cloud),f'{Y} pending syllabus change is pushed to the cloud on next load')
      # ---------- 2. paused-session popup after finishing every question
      await E(pg,"go('practice');startQuiz(MCQS.slice(0,6).map(q=>q.id),'practice')");await pg.wait_for_timeout(200)
      for i in range(6):
        await E(pg,"pick(S.quiz.qs[S.quiz.i].order[0]);if(S.quiz.i<S.quiz.qs.length-1){S.quiz.i++;render()}")
      await E(pg,"go('dash')");await pg.wait_for_timeout(600)   # left from the sidebar instead of pressing Finish
      chk(await E(pg,"!pzGet()&&!document.querySelector('.pzc')"),f'{Y} no paused-session card after answering every question')
      await E(pg,"startQuiz(MCQS.slice(10,20).map(q=>q.id),'practice')");await pg.wait_for_timeout(200)
      chk(await E(pg,"S.view==='quiz'&&!$('modal').innerHTML"),f'{Y} no "You have a paused session" popup after a completed section')
      await E(pg,"pzLeave()")
      # legacy snapshot left by the live site: fully answered practice session in the synced doc
      await E(pg,"(()=>{const ids=MCQS.slice(20,26).map(q=>q.id);const a={};ids.forEach((_,i)=>a[i]=0);App.prog.pz={v:1,u:App.uid,t:Date.now(),mode:'practice',mock:'',ids,ord:ids.map(id=>QBY[id].opts.map((_,i)=>i)),i:5,a,left:360,rv:{},tm:{}};saveAll()})()")
      await pg.wait_for_timeout(800);await reload(pg)
      chk(await E(pg,"!pzGet()&&!document.querySelector('.pzc')"),f'{Y} old fully answered paused session is settled on load, no popup')
      chk(await E(pg,"MCQS.slice(20,26).every(q=>App.prog.stats[q.id])"),f'{Y} answers in that old session were scored')
      # ---------- 3. mistakes counted as soon as they are shown
      wrongIds=await E(pg,"(()=>{pzClear();App.prog.wrong=[];saveAll();const qs=MCQS.slice(40,50);startQuiz(qs.map(q=>q.id),'practice');const w=[];for(let i=0;i<3;i++){const q=S.quiz.qs[S.quiz.i];const bad=q.order.find(o=>o!==q.ans);pick(bad);w.push(q.id);S.quiz.i++;render()}return w})()")
      chk(await E(pg,f"{json.dumps(wrongIds)}.every(id=>App.prog.wrong.includes(id))"),f'{Y} wrong answer goes to Mistakes straight away')
      att=await E(pg,"App.prog.attempted")
      await pg.wait_for_timeout(300);await reload(pg)   # tab closed mid-session, no Finish
      chk(await E(pg,f"{json.dumps(wrongIds)}.every(id=>App.prog.wrong.includes(id))"),f'{Y} mistakes kept after closing the tab mid-session')
      # discarding the paused session keeps the mistakes already shown
      await E(pg,"go('practice');quick()");await pg.wait_for_timeout(200)
      if await E(pg,"!!document.querySelector('#modal [onclick=\"pzStartNew()\"]')"):
        await E(pg,"pzStartNew()")
      chk(await E(pg,f"{json.dumps(wrongIds)}.every(id=>App.prog.wrong.includes(id))"),f'{Y} mistakes kept after discarding the paused session')
      await E(pg,"pzLeave()")
      # resume + finish must not count the same answers twice
      await E(pg,"(()=>{pzClear();App.prog.correct=0;App.prog.attempted=0;App.prog.stats={};const qs=MCQS.slice(60,66);startQuiz(qs.map(q=>q.id),'practice');for(let i=0;i<3;i++){pick(S.quiz.qs[S.quiz.i].order[0]);S.quiz.i++;render()}go('dash')})()")
      await pg.wait_for_timeout(300)
      await E(pg,"pzResume()");await pg.wait_for_timeout(200)
      await E(pg,"(()=>{for(let i=0;i<3;i++){pick(S.quiz.qs[S.quiz.i].order[0]);if(S.quiz.i<5){S.quiz.i++;render()}}finishQuiz()})()")
      chk(await E(pg,"App.prog.attempted")==6 and await E(pg,"MCQS.slice(60,66).every(q=>App.prog.stats[q.id]&&App.prog.stats[q.id][1]===1)"),f'{Y} resumed session counts each answer once')
      chk(await E(pg,"S.view==='results'&&S.quiz.counted.length===6"),f'{Y} results page still shows the whole session')
      # exam answers are still only scored on submit
      await E(pg,"(()=>{pzClear();const a0=App.prog.attempted;window.__a0=a0;startQuiz(MCQS.slice(70,76).map(q=>q.id),'exam');pick(S.quiz.qs[0].order[0])})()")
      chk(await E(pg,"App.prog.attempted===window.__a0"),f'{Y} exam answers wait for submit')
      await E(pg,"pzLeave()")
    # ---------- 4. a stale tab must not overwrite newer progress from another tab
    await E(pg,"chooseYear(1)");await pg.wait_for_timeout(4500)
    _,pg2,errs2=await mk(ctx)
    await pg2.goto(URL);await pg2.wait_for_timeout(4000)
    k=await E(pg2,"(()=>{const m=Object.keys(SYL)[0];const k=sylKey(m,1,0);togTopicDone(k);return k})()")
    await pg2.wait_for_timeout(2500)
    # the first tab comes back to the front and saves something
    await E(pg,"document.dispatchEvent(new Event('visibilitychange'))");await pg.wait_for_timeout(1500)
    await E(pg,"(()=>{const m=Object.keys(SYL)[0];togTopicDone(sylKey(m,1,1))})()");await pg.wait_for_timeout(2500)
    await reload(pg)
    chk(await E(pg,f"sylDone('{k}')&&sylDone(sylKey(Object.keys(SYL)[0],1,1))"),'older tab keeps the other tab\'s syllabus ticks when it saves')
    print('errors',errs,errs2);chk(not errs and not errs2,'no page errors')
    await b.close()
asyncio.run(main());srv.kill()
print(len(OK),'passed',len(BAD),'failed')
