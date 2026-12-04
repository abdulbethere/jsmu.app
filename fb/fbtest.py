import asyncio,json,subprocess,time
from playwright.async_api import async_playwright
MOCK=open('/home/claude/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server','8765','-d','/home/claude/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
DEV={'desktop':dict(viewport={'width':1366,'height':860}),'iphone':dict(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True)}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for dev in ['desktop','iphone']:
      ctx=await b.new_context(**DEV[dev])
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:200]));pg.on('console',lambda m:m.type=='error' and errs.append('CE '+m.text[:200]))
      await pg.goto('http://localhost:8765/');await pg.wait_for_timeout(2500)
      print(dev,'1 view',await pg.evaluate('S.view'))
      await pg.screenshot(path=f'/tmp/fb_gate_{dev}.png')
      btn=await pg.query_selector('.gbtn');await (btn.tap() if dev!='desktop' else btn.click());await pg.wait_for_load_state();await pg.wait_for_timeout(2500)
      print(dev,'2 after sign-in',await pg.evaluate('[S.view,App.cloud,App.uid,App.me&&App.me.email,S.form&&S.form.name]'))
      await pg.evaluate("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1500)
      print(dev,'3 after profile',await pg.evaluate("[S.view,Object.keys(JSON.parse(localStorage.getItem('FSDB')))]"))
      # quiz + station + flashcards -> data writes with nested arrays
      await pg.evaluate("startQuiz(MCQS.slice(0,6).map(q=>q.id),'practice');for(let i=0;i<6;i++){S.quiz.i=i;pick(i%2?S.quiz.qs[i].ans:(S.quiz.qs[i].ans+1)%4)}finishQuiz()")
      await pg.evaluate("openStation(5);S.station.left=100;OSPE[5].qs.forEach((q,i)=>S.station.marks[i]=q[2]);recordStation(5,ospeTot(OSPE[5]))")
      await pg.evaluate("fcAll().slice(0,12).forEach((c,i)=>fcRate(c.id,1+i%4,'daily'))")
      await pg.wait_for_timeout(5000)
      fs=await pg.evaluate("JSON.parse(localStorage.getItem('FSDB'))")
      print(dev,'4 docs',sorted(fs.keys()),'writes',await pg.evaluate('__fsw'),'reads',await pg.evaluate('__fsr'))
      # reload: data persists from Firestore (clear local cache first)
      await pg.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('pp2_')).forEach(k=>localStorage.removeItem(k))")
      await pg.reload();await pg.wait_for_timeout(3000)
      print(dev,'5 reload',await pg.evaluate("[S.view,App.prog.attempted,Object.keys(App.prog.stats).length,anMq().length,anOs().length,FC.hist.length,App.profile.avatar,App.board.length,App.member&&App.member.session]"))
      for v in ['dash','board','analytics','flash','profile','members']:
        await pg.evaluate(f"go('{v}')");await pg.wait_for_timeout(300)
      print(dev,'6 owner?',await pg.evaluate('App.isOwner'))
      # sign out
      await pg.evaluate("go('profile')");await pg.wait_for_timeout(300)
      await pg.evaluate("signOut()");await pg.wait_for_timeout(200)
      await pg.click('#modal button:has-text("Sign out")') if dev=='desktop' else await pg.tap('#modal button:has-text("Sign out")')
      await pg.wait_for_timeout(3500)
      print(dev,'7 after sign-out',await pg.evaluate("[S.view,!!localStorage.getItem('MOCKAUTH'),Object.keys(localStorage).filter(k=>k.startsWith('pp2_'))]"))
      await pg.screenshot(path=f'/tmp/fb_out_{dev}.png')
      # popup blocked -> redirect fallback
      await pg.evaluate("window.__popupFail='auth/popup-blocked'");await pg.evaluate("fbSignIn()");await pg.wait_for_timeout(300)
      print(dev,'8 redirect fallback',await pg.evaluate('window.__redirected'))
      print(dev,'ERR',errs[:6]);await ctx.close()
    await b.close()
asyncio.run(main());srv.terminate()
