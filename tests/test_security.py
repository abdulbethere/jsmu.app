# Security regression tests (run after: python3 fb/make_deploy.py).
# Seeds the mock Firestore with hostile data a student could write to their own docs, then signs in as the
# admin and as another student, opens every page that shows that data, presses the admin buttons, and checks
# that no injected script ever runs and that the buttons still act on the right report / submission.
import asyncio,subprocess,time,json,os,sys
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));MOCK=open(ROOT+'/fb/mockfb.js').read()
OUT=os.environ.get('JSMU_OUT') or ROOT+'/deploy';PORT=int(os.environ.get('PORT','8766'))
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'-d',OUT],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
R=[]
import re as _re
CSP=_re.search(r'Content-Security-Policy-Report-Only: (.*)',open(ROOT+'/fb/_headers').read()).group(1).strip()
async def with_csp(route):
  r=await route.fetch();body=await r.body();hd=dict(r.headers);hd['content-security-policy']=CSP
  await route.fulfill(status=r.status,headers=hd,body=body)
def chk(c,m):R.append(bool(c));print(('PASS ' if c else 'FAIL ')+m)
# every payload sets window.__pwn when it runs
Q="x');window.__pwn=(window.__pwn||[]).concat('Q');('"          # breaks out of '...' inside onclick
D='x");window.__pwn=(window.__pwn||[]).concat("D");("'          # breaks out of "..." inside JS
H='"><img src=x onerror="window.__pwn=(window.__pwn||[]).concat(\'H\')">'   # breaks out of an attribute
T='<img src=x onerror="window.__pwn=(window.__pwn||[]).concat(\'T\')">'      # plain HTML injection
now=int(time.time()*1000)
SEED={
 'reports/evil':{'items':[{'id':Q,'qid':5,'kind':'mcq','reason':T,'note':H,'ref':T,'t':now,'status':'open','y':1},
                          {'id':D,'qid':6,'kind':'mcq','reason':'Wrong answer','note':'','t':now-1,'status':'open','y':1}],'updatedAt':now},
 'fc_sub/evil':{'items':[{'sid':Q,'status':'pending','f':T,'a':H,'x':T,'mod':'F','subj':'Physiology','topic':T,'sub':H,'r':T,'type':'def','t':now},
                         {'sid':D,'status':'pending','f':'Q2','a':'A2','mod':'F','subj':'Physiology','topic':'x','type':'def','t':now-1}],'updatedAt':now},
 'profiles/evil':{'name':T[:40],'avatar':H,'color':H,'college':T,'batch':H,'bio':T,'xp':999999,'correct':1,'attempted':1,'ospe':0,'streak':1,'updatedAt':now},
 'profiles/evil2':{'name':H[:40],'avatar':'🧠','color':'#783C50','xp':999998,'correct':1,'attempted':1,'ospe':0,'streak':1,'updatedAt':now},
 'members/evil':{'uni':T,'session':H,'name':T,'email':H,'year':1,'updatedAt':now},
}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    async def mk(email,uid,seed=None):
      ctx=await b.new_context(viewport={'width':1366,'height':860})
      await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")  # no Instagram popup here (tests/test_igpop.py covers it)
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      await ctx.route('wss://**',lambda r:r.abort())
      await ctx.route(f'http://localhost:{PORT}/',with_csp)
      await ctx.add_init_script(f"window.__email={json.dumps(email)};window.__uid={json.dumps(uid)};"
        f"if(!localStorage.getItem('FSDB'))localStorage.setItem('FSDB',JSON.stringify({json.dumps(seed or SEED)}));window.confirm=()=>true;")
      pg=await ctx.new_page();errs=[]
      pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:300]))
      pg.on('console',lambda m:m.type=='error' and 'WebSocket' not in m.text and 'Failed to load resource' not in m.text and errs.append('CE '+m.text[:200]))
      pg.on('console',lambda m:'Content Security Policy' in m.text and 'fonts.googleapis' not in m.text and errs.append('CSP '+m.text[:200]))
      return ctx,pg,errs
    async def pwn(pg):return await pg.evaluate('window.__pwn||[]')
    # ---- admin
    ctx,pg,errs=await mk('abdulbethere@gmail.com','admin1')
    await pg.goto(f'http://localhost:{PORT}/');await pg.wait_for_timeout(2500)
    await pg.click('.gbtn');await pg.wait_for_timeout(3000)
    await pg.evaluate("chooseYear(1)");await pg.wait_for_timeout(4500)
    await pg.evaluate("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1500)
    chk(await pg.evaluate('App.isOwner'),'admin signed in')
    for v in ['dash','board','members','reports']:
      await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(1200)
    await pg.evaluate("go('reports')");await pg.wait_for_timeout(800)
    # press every "Mark fixed" button (these carry the student-written report ids)
    n=await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/Mark fixed/.test(b.textContent)).length")
    chk(n==2,f'reports page lists both hostile reports ({n})')
    for i in range(n):
      await pg.evaluate("[...document.querySelectorAll('button')].filter(b=>/Mark fixed/.test(b.textContent))[0].click()");await pg.wait_for_timeout(500)
    chk(not await pwn(pg),f'no script ran from report ids/notes ({await pwn(pg)})')
    st=await pg.evaluate("JSON.stringify((JSON.parse(localStorage.getItem('FSDB'))['reports/evil']||{}).items.map(i=>[i.id,i.status]))")
    chk(json.loads(st)==[[Q,'resolved'],[D,'resolved']],'Mark fixed still resolves the right reports '+st)
    # flashcard review queue: open it and press Publish / Reject
    await pg.evaluate("go('flash')");await pg.wait_for_timeout(600)
    await pg.evaluate("S.fcTab='queue';FC.inbox=null;keep()");await pg.wait_for_timeout(1500)
    n=await pg.evaluate("document.querySelectorAll('.fq-item').length")
    chk(n==2,f'flashcard queue shows both hostile submissions ({n})')
    await pg.evaluate("[...document.querySelectorAll('.fq-item button')].filter(b=>/Reject/.test(b.textContent))[0].click()");await pg.wait_for_timeout(800)
    await pg.evaluate("[...document.querySelectorAll('.fq-item button')].filter(b=>/Reject/.test(b.textContent))[0].click()");await pg.wait_for_timeout(800)
    chk(not await pwn(pg),f'no script ran from flashcard submissions ({await pwn(pg)})')
    st=await pg.evaluate("JSON.stringify((JSON.parse(localStorage.getItem('FSDB'))['fc_sub/evil']||{}).items.map(i=>i.status))")
    chk(st=='["rejected","rejected"]','Reject still updates the right submissions '+st)
    await pg.evaluate("go('members')");await pg.wait_for_timeout(1200)
    chk(not await pwn(pg),'members page safe')
    # leaderboard moderation: hide the cheating row from the Members page
    await pg.evaluate("""[...document.querySelectorAll('.mtab button')].find(b=>b.getAttribute('onclick').includes('"evil"')).click()""");await pg.wait_for_timeout(800)
    lh=await pg.evaluate("JSON.stringify((JSON.parse(localStorage.getItem('FSDB'))['config/mcq']||{}).lbHide||[])")
    chk(json.loads(lh)==['evil'],'admin can take a row off the leaderboard '+lh)
    pr=await pg.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('FSDB'))['profiles/admin1']||{})")
    chk('"ts"' in pr,'leaderboard saves carry the save time (ts)')
    # pdf.js now comes from jsmu.app and still reads PDFs (under the CSP)
    PDF="%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 100]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj 4 0 obj<</Length 44>>stream\nBT /F1 18 Tf 20 40 Td (Hello jsmu) Tj ET\nendstream endobj 5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    pdf=await pg.evaluate("""async src=>{await loadScript('/js/vendor/pdfjs-3.11.174/pdf.min.js');const L=window.pdfjsLib;L.GlobalWorkerOptions.workerSrc='/js/vendor/pdfjs-3.11.174/pdf.worker.min.js';
      const d=await L.getDocument({data:new TextEncoder().encode(src),isEvalSupported:false,enableXfa:false}).promise;const p=await d.getPage(1);const c=await p.getTextContent();return c.items.map(x=>x.str).join(' ')}""",PDF)
    chk('Hello jsmu' in pdf,'self-hosted pdf.js reads a PDF ('+pdf+')')
    chk(not errs,'no page errors (admin) %s'%errs)
    db=json.loads(await pg.evaluate("localStorage.getItem('FSDB')"));db.pop('profiles/admin1',None)
    await ctx.close()
    # ---- another student: leaderboard, profile popups
    ctx,pg,errs=await mk('student@gmail.com','stu1',db)
    await pg.goto(f'http://localhost:{PORT}/');await pg.wait_for_timeout(2500)
    await pg.click('.gbtn');await pg.wait_for_timeout(3000)
    await pg.evaluate("chooseYear(1)");await pg.wait_for_timeout(4500)
    await pg.evaluate("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1500)
    for v in ['dash','board','profile']:
      await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(1000)
    # click every leaderboard row (opens profile cards)
    rows=await pg.evaluate("document.querySelectorAll('[onclick*=\"Prof\"],[onclick*=\"prof\"]').length")
    for i in range(min(rows,10)):
      try:await pg.evaluate(f"(document.querySelectorAll('[onclick*=\"Prof\"],[onclick*=\"prof\"]')[{i}]||{{click(){{}}}}).click()");await pg.wait_for_timeout(200)
      except Exception:pass
    chk(not await pwn(pg),f'leaderboard and profile cards safe for students ({await pwn(pg)})')
    chk(await pg.evaluate("!App.board.some(b=>b.id==='evil')"),'hidden row is not on the leaderboard for other students')
    chk(await pg.evaluate("App.board.some(b=>b.id==='evil2')"),'other rows still on the leaderboard')
    chk(await pg.evaluate("!App.isOwner"),'student is not admin')
    await pg.evaluate("go('members')");await pg.wait_for_timeout(600)
    chk(await pg.evaluate("!/Students' university/.test(document.body.innerText)"),'student cannot see Members page')
    await pg.evaluate("go('reports')");await pg.wait_for_timeout(600)
    chk(await pg.evaluate("!/Problems your classmates flagged/.test(document.body.innerText)"),'student cannot see Reports page')
    chk(not errs,'no page errors (student) %s'%errs)
    await ctx.close();await b.close()
try:asyncio.run(main())
finally:srv.kill()
print(sum(R),'of',len(R));sys.exit(0 if all(R) else 1)
