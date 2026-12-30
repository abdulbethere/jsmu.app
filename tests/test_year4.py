import asyncio,subprocess,time,sys,json
from playwright.async_api import async_playwright
import os;ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK=open(ROOT+'/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server','8773','-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
OK=[];BAD=[]
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    async def mk(email=None,w=1366):
      ctx=await b.new_context(viewport={'width':w,'height':860})
      await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")  # no Instagram popup here (tests/test_igpop.py covers it)
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      await ctx.route('wss://**',lambda r:r.abort())
      if email:await ctx.add_init_script(f"window.__email={json.dumps(email)}")
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:300]));pg.on('console',lambda m:m.type=='error' and 'WebSocket' not in m.text and errs.append('CE '+m.text[:200]))
      return ctx,pg,errs
    ctx,pg,errs=await mk()
    await pg.goto('http://localhost:8773/');await pg.wait_for_timeout(2500)
    await pg.click('.gbtn');await pg.wait_for_timeout(3000)
    v=await pg.evaluate('S.view');chk(v=='year',f'new user sees year selection (view={v})')
    await pg.screenshot(path='/tmp/s_year.png')
    # start in first year, answer one question, then move to fourth
    await pg.click('.ycard.y1');await pg.wait_for_timeout(3500)
    await pg.evaluate("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1500)
    await pg.evaluate("(()=>{startQuiz([MCQS[0].id],'practice');pick(S.quiz.qs[0].ans);finishQuiz()})()");await pg.wait_for_timeout(1500)
    y1=await pg.evaluate('App.prog.correct');chk(y1==1,'Y1 answer recorded first')
    # ---- Y4: one paper per module, dated by batch and shift, separate progress
    await pg.evaluate("chooseYear(4)");await pg.wait_for_timeout(4500)
    chk(await pg.evaluate('YEAR')==4,'switched to Y4')
    n=await pg.evaluate('MCQS.length');chk(n==5867,f'Y4 bank {n}')
    chk(await pg.evaluate('MCQS.every(q=>q.id>=400001&&q.id<490000)'),'Y4 ids all in 400001-489999')
    chk(await pg.evaluate('new Set(MCQS.map(q=>q.id)).size===MCQS.length'),'Y4 ids unique')
    chk(await pg.evaluate("JSON.stringify(Object.keys(QMOD).sort())")=='["D","E","N","O","P","R"]','Y4 module set')
    chk(await pg.evaluate("MCQS.every(q=>MCQ_SUBJS.includes(q.subj)&&q.opts.length>=4&&q.ans>=0&&q.ans<q.opts.length&&new Set(q.opts.map(o=>o.toLowerCase())).size===q.opts.length&&q.exp.length>=20)"),'Y4 rows complete')
    chk(await pg.evaluate("MCQS.every(q=>!q.past||(q.yrs.length>0&&q.yrs.every(y=>+y>=2022&&+y<=2025)))"),'Y4 past papers all dated')
    chk(await pg.evaluate("!/q-?smc|crack the|the mbbs|LNMC/i.test(JSON.stringify(MCQ_DATA))"),'source not named in Y4 data')
    chk(await pg.evaluate('App.prog.attempted')==0,'Y4 progress separate (attempted=0)')
    # every option and stem renders as written (some contain < or >), and the right answer stays right after shuffling
    r=await pg.evaluate("""(()=>{const bad=[],d=document.createElement('div'),raw={};MCQ_DATA.forEach(r=>raw[r[9]]=r);
      for(const q of MCQS){const r=raw[q.id];const t=h=>{d.innerHTML=h;return d.textContent};
        if(t(q.q)!==r[3]||t(q.exp)!==r[6]||q.opts.some((o,i)=>t(o)!==r[4][i])||q.ans!==r[5])bad.push(q.id)}return bad})()""")
    chk(not r,f'Y4 text and answers render exactly as in the bank ({len(r)} differ: {r[:8]})')
    r=await pg.evaluate("""(()=>{const bad=[],n=MCQS.filter(q=>/&lt;|&gt;|[<>]/.test(q.q+q.opts.join())).map(q=>q.id).slice(0,20).concat(shuffle(MCQS.map(q=>q.id)).slice(0,180));
      startQuiz(n,'practice');S.quiz.qs.forEach((q,i)=>{S.quiz.i=i;pick(q.ans);const e=document.querySelector('.opt.right span:nth-child(2)');const r=MCQ_DATA.find(r=>r[9]===q.id);if(!e||e.textContent!==r[4][r[5]]||!document.querySelector('.explain.ok'))bad.push(q.id)});return bad})()""")
    chk(not r,f'200 questions answered on screen, all marked right ({r[:8]})')
    await pg.screenshot(path='/tmp/s4_quiz.png')
    for v in ['dash','practice','analytics','syllabus','board','ospe','viva','trends','profile','mistakes','bookmarks','study']:
      await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(300)
      await pg.screenshot(path=f'/tmp/s4_{v}.png',full_page=True)
      chk(await pg.evaluate('S.view')==v,f'Y4 {v} opens')
      chk(not await pg.evaluate("/undefined|NaN|\\[object/.test(document.getElementById('app')?document.getElementById('app').innerText:document.body.innerText)"),f'Y4 {v} has no broken text')
    await pg.evaluate("go('syllabus')");await pg.wait_for_timeout(400)
    src={m:open(f'tools/y4_syllabus/{m}.txt',encoding='utf-8').read().split('\n') for m in ['D','E','O','N','R','P','RM']}
    for m,ls in src.items():
      r=await pg.evaluate(f"(()=>{{const t=trTopics('{m}');return [t.length,t.reduce((a,x)=>a+x.lo.length,0),t.reduce((a,x)=>a+x.sub.length,0),t.flatMap(x=>[...x.lo,...x.sub,x.name])]}})()")
      w=[sum(l.startswith(p) for l in ls) for p in ('# ','- ','-- ')]
      chk(r[:3]==w and set(r[3])=={l.split(' ',1)[1] for l in ls if l and not l.startswith('## ')},f'Y4 syllabus {m}: {w} topics, objectives, subtopics all on the site')
    chk(await pg.locator('#trguides a[href$="/view"]').count()==11 and await pg.locator('#trguides a[href*="export=download"]').count()==11,'11 study guides, each with View and Download')
    await pg.locator('.sylmods .subj',has_text='Research').click();await pg.wait_for_timeout(300)
    chk(await pg.locator('#trguides a[href$="/view"]').count()==2 and await pg.locator('.trow').count()==len([l for l in src['RM'] if l.startswith('# ')]),'Research Methodology filter shows its topics and 2 guides')
    await pg.screenshot(path='/tmp/s4_sylrm.png')
    await pg.locator('.trow .trck').first.click();await pg.locator('.trow .tx').first.click();await pg.wait_for_timeout(300)
    chk('LEARNING OBJECTIVES' in await pg.locator('.trdet').first.inner_text() and await pg.evaluate('sylAll().d')==1,'topic opens and ticks off')
    chk(not await pg.evaluate("MCQS.some(q=>q.mod==='RM')||'RM' in QMOD"),'research is syllabus only')
    for v in ['ospe','viva']:
      await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(200);chk('Coming soon' in await pg.evaluate('document.body.innerText'),f'Y4 {v} says Coming soon')
    for v in ['flash','notes','battle','fstudy']:
      await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(200);chk(await pg.evaluate('S.view')=='dash',f'{v} hidden in Y4')
    for p_,m_ in [('P1','D'),('P2','E'),('P3','O'),('P4','N'),('P5','R'),('P6','P')]:
      await pg.evaluate("go('practice')");await pg.wait_for_timeout(200);await pg.evaluate(f"startMock2('{p_}',50)");await pg.wait_for_timeout(300);await pg.click("#modal .btn.pri");await pg.wait_for_timeout(400)
      chk(await pg.evaluate(f"S.quiz.qs.length===50&&S.quiz.qs.every(q=>q.mod==='{m_}')"),f'Y4 {p_} mock uses {m_} only')
      if p_!='P6':await pg.evaluate("S.quiz=null;go('dash')");await pg.wait_for_timeout(200)
    a0=await pg.evaluate('[App.prog.attempted,App.prog.correct]')
    await pg.evaluate("(()=>{for(let i=0;i<4;i++){S.quiz.i=i;const q=S.quiz.qs[i];pick(i<3?q.ans:(q.ans+1)%q.opts.length)}finishQuiz()})()");await pg.wait_for_timeout(1500)
    a1=await pg.evaluate('[App.prog.attempted,App.prog.correct]');print('Y4 score',a0,a1)
    chk(a1[1]-a0[1]==3 and a1[0]-a0[0]>=4,'Y4 scoring: 3 right out of 4 answered')
    st=await pg.evaluate("JSON.stringify(Object.keys(JSON.parse(localStorage.getItem('FSDB')||'{}')).filter(k=>/y4_|profiles_y4/.test(k)))")
    chk('profiles_y4' in st and 'y4_' in st,'Y4 writes its own docs + leaderboard row')
    await pg.reload();await pg.wait_for_timeout(3500)
    chk(await pg.evaluate('YEAR')==4 and await pg.evaluate('App.prog.correct')==a1[1],'Y4 progress persisted after reload')
    chk(await pg.evaluate('sylAll().d')==1,'Y4 syllabus tick persisted after reload')
    await pg.set_viewport_size({'width':390,'height':844})
    for v in ['dash','practice','trends','ospe','year','syllabus','analytics','board']:
      await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(300);await pg.screenshot(path=f'/tmp/m4_{v}.png',full_page=True)
      w=await pg.evaluate('document.documentElement.scrollWidth');chk(w<=391,f'Y4 {v} fits 390px ({w})')
    await pg.evaluate("go('syllabus')");await pg.wait_for_timeout(300);await pg.locator('.sylmods .subj').first.click();await pg.wait_for_timeout(300)
    chk(await pg.locator('#trguides a[href$="/view"]').count()==3 and await pg.evaluate('document.documentElement.scrollWidth')<=391,'phone: Derma, Rehab & Ortho shows its 3 guides and fits')
    await pg.locator('.trow .tx').first.click();await pg.wait_for_timeout(300);await pg.locator('#trguides').scroll_into_view_if_needed();await pg.evaluate("document.getElementById('trguides').scrollIntoView()");await pg.screenshot(path='/tmp/m4_sylmod.png')
    await pg.set_viewport_size({'width':1366,'height':860})
    await pg.evaluate("chooseYear(1)");await pg.wait_for_timeout(4500)
    chk(await pg.evaluate('YEAR')==1 and await pg.evaluate('App.prog.correct')==y1,'Y1 progress intact after Y4')
    await pg.evaluate("chooseYear(4)");await pg.wait_for_timeout(4500)
    chk(await pg.evaluate('YEAR')==4 and await pg.evaluate('App.prog.correct')==a1[1],'back in Y4 with its progress')
    chk(not errs,'no page errors (Y4) %s'%errs)
    await b.close()
asyncio.run(main());srv.kill()
print(len(OK),'passed',len(BAD),'failed')
