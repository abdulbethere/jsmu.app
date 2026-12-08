# Instagram follow popup: shows once after sign-in, never over a quiz, remembers dismissal. Run after python3 fb/make_deploy.py
import asyncio,subprocess,time,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK=open(ROOT+'/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server','8767','-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
OK=[];BAD=[]
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m)
POP="!!document.querySelector('#modal .igpop')"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    async def mk(w=1366,h=860):
      ctx=await b.new_context(viewport={'width':w,'height':h})
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      await ctx.route('wss://**',lambda r:r.abort())
      pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:300]))
      return ctx,pg,errs
    E=lambda pg,js:pg.evaluate(js)
    ctx,pg,errs=await mk()
    await pg.goto('http://localhost:8767/');await pg.wait_for_timeout(6500)
    chk(not await E(pg,POP),'no popup on the sign-in screen')
    await pg.click('.gbtn');await pg.wait_for_timeout(3000)
    await pg.click('.ycard.y1');await pg.wait_for_timeout(6000)
    chk(await E(pg,"S.view")=='onboard' and not await E(pg,POP),'no popup during onboarding')
    # finish onboarding and start a quiz straight away: the popup must wait
    await E(pg,"S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true);go('practice');startQuiz(MCQS.slice(0,10).map(q=>q.id),'practice')");await pg.wait_for_timeout(8000)
    chk(await E(pg,"S.view")=='quiz' and not await E(pg,POP),'no popup over an active quiz')
    await E(pg,"S.quiz.done=1;go('dash')");await pg.wait_for_timeout(6500)
    chk(await E(pg,POP),'popup appears once back on home')
    await pg.screenshot(path='/tmp/igpop_desktop.png')
    chk(await E(pg,"!!document.querySelector('.igban')"),'home follow card still shown')
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(300)
    chk(not await E(pg,POP),'Escape closes it')
    await pg.reload();await pg.wait_for_timeout(9000)
    chk(not await E(pg,POP),'not shown again after reload')
    # long gap without following: comes back
    await E(pg,"localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now()-31*864e5,f:0}))");await pg.reload();await pg.wait_for_timeout(9000)
    chk(await E(pg,POP),'comes back after 30+ days if they did not follow')
    await E(pg,"document.querySelector('#modal .igcta').removeAttribute('target');document.querySelector('#modal .igcta').href='javascript:void 0'")
    await pg.click('#modal .igcta');await pg.wait_for_timeout(500)
    chk(not await E(pg,POP) and await E(pg,"JSON.parse(localStorage.getItem('jsmu_igpop')).f")==1,'Follow closes it and remembers')
    await E(pg,"localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now()-400*864e5,f:1}))");await pg.reload();await pg.wait_for_timeout(9000)
    chk(not await E(pg,POP),'never again after Follow')
    # Maybe later + backdrop
    await E(pg,"localStorage.removeItem('jsmu_igpop')");await pg.reload();await pg.wait_for_timeout(9000)
    await pg.click('#modal .iglater');await pg.wait_for_timeout(300)
    chk(not await E(pg,POP),'Maybe later closes it')
    await E(pg,"localStorage.removeItem('jsmu_igpop');igPopShow()");await pg.mouse.click(10,10);await pg.wait_for_timeout(300)
    chk(not await E(pg,POP),'tapping outside closes it')
    # another popup open: waits
    await E(pg,"localStorage.removeItem('jsmu_igpop');igPopArm.on=0;yearModal();igPopArm()");await pg.wait_for_timeout(8000)
    chk(await E(pg,"!!document.querySelector('#modal .ymini')") and not await E(pg,POP),'does not replace another popup')
    # same flag across years
    await E(pg,"closeModal();igPopMark(0)");await E(pg,"chooseYear(2)");await pg.wait_for_timeout(9000)
    chk(not await E(pg,POP),'switching year does not show it again')
    chk(not errs,'no page errors '+';'.join(errs[:3]))
    await ctx.close()
    # phone, light and dark
    for th in ['dark','light']:
      ctx,pg,errs=await mk(390,844)
      await ctx.add_init_script(f"localStorage.setItem('pp2_theme',JSON.stringify('{th}'))")
      await pg.goto('http://localhost:8767/');await pg.wait_for_timeout(2500)
      await pg.click('.gbtn');await pg.wait_for_timeout(3000);await pg.click('.ycard.y1');await pg.wait_for_timeout(3000)
      await E(pg,"S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1000)
      await E(pg,"igPopShow()");await pg.wait_for_timeout(600)
      box=await E(pg,"(()=>{const r=document.querySelector('#modal .igpop').getBoundingClientRect();return [r.left,r.right,r.top,r.bottom]})()")
      chk(box[0]>=0 and box[1]<=390 and box[2]>=0 and box[3]<=844,f'phone {th}: popup fits the screen {box}')
      await pg.screenshot(path=f'/tmp/igpop_phone_{th}.png')
      await ctx.close()
    await b.close()
asyncio.run(main());srv.terminate()
print(f'\n{len(OK)} passed, {len(BAD)} failed');exit(1 if BAD else 0)
