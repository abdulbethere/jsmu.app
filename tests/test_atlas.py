# 3D Atlas page: mounts, loads the model, switches limb/group/plate, quiz, practice, photos, remount, no errors.
# Run after python3 fb/make_deploy.py
import asyncio,subprocess,time,os,sys
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK=open(ROOT+'/fb/mockfb.js').read()
OUT=os.environ.get('SHOTS','/tmp')
srv=subprocess.Popen(['python3','-m','http.server','8769','-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
OK=[];BAD=[]
JPG=open(ROOT+'/brand/og.jpg','rb').read()
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    async def mk(w=1366,h=860,theme=None):
      ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1 if w>800 else 2,has_touch=w<800)
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      await ctx.route('wss://**',lambda r:r.abort())
      # the cloud test box cannot reach Wikimedia: serve a stand-in JPEG for the photo URLs
      await ctx.route('https://upload.wikimedia.org/**',lambda r:r.fulfill(status=200,content_type='image/jpeg',body=JPG))
      init="localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}));"+(f"localStorage.setItem('pp2_theme',JSON.stringify('{theme}'));" if theme else '')
      await ctx.add_init_script(init)
      pg=await ctx.new_page();errs=[]
      pg.on('pageerror',lambda e:errs.append('PE '+str(e)[:300]))
      pg.on('console',lambda m:errs.append('CE '+m.text[:300]) if m.type=='error' and 'favicon' not in m.text and 'WebSocket' not in m.text else None)
      return ctx,pg,errs
    E=lambda pg,js:pg.evaluate(js)
    async def signin(pg):
      await pg.goto('http://localhost:8769/');await pg.wait_for_timeout(5000)
      await pg.click('.gbtn');await pg.wait_for_timeout(2500)
      await pg.click('.ycard.y1');await pg.wait_for_timeout(5000)
      if await E(pg,"S.view")=='onboard':
        await E(pg,"S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(2500)
    async def loaded(pg,ms=30000):
      t=0
      while t<ms:
        if await E(pg,"!!(window.JSMUAtlas&&document.querySelector('.atl .a-load')&&document.querySelector('.atl .a-load').hidden&&document.querySelectorAll('.atl .a-dot').length)"):return True
        await pg.wait_for_timeout(300);t+=300
      return False
    ctx,pg,errs=await mk()
    await signin(pg)
    chk(await E(pg,"[...document.querySelectorAll('.nav')].some(b=>b.textContent.includes('3D Atlas'))"),'sidebar shows 3D Atlas')
    await E(pg,"go('atlas')");ok=await loaded(pg)
    chk(ok,'atlas mounts and the arm model loads')
    chk(await E(pg,"!!document.querySelector('#atlasHost .atl canvas')"),'canvas is inside the page host')
    await pg.screenshot(path=OUT+'/atl_desk_dark.png')
    n=await E(pg,"document.querySelectorAll('.atl .a-dot').length");chk(n>=5,f'{n} pins on first plate')
    # labels tapped light up a structure
    await pg.click('.atl .a-key li:nth-child(3) button');await pg.wait_for_timeout(400)
    chk(await E(pg,"document.querySelector('.atl .a-panel .a-tag').textContent.startsWith('3 ')"),'tapping a key item opens its notes')
    # plates
    tabs=await E(pg,"document.querySelectorAll('.atl .a-tabs [data-plate]').length");chk(tabs>=6,f'{tabs} region tabs for the upper limb')
    await pg.click('.atl .a-tabs [data-plate]:nth-of-type(3)');await pg.wait_for_timeout(1200)
    t3=await E(pg,"document.querySelector('.atl .a-title').textContent");chk(bool(t3),'plate switch: '+t3)
    for g in ['bones','joints','regions']:
      await pg.click(f'.atl [data-group={g}]');await pg.wait_for_timeout(1000)
      chk(await E(pg,f"document.querySelector('.atl [data-group={g}]').getAttribute('aria-pressed')==='true'"),'group '+g)
    # lower limb
    await pg.click('.atl [data-limb=lower]');ok=await loaded(pg)
    chk(ok and await E(pg,"window.JSMUAtlas._state().limb==='lower'") if await E(pg,"typeof JSMUAtlas._state==='function'") else ok,'lower limb loads')
    await pg.wait_for_timeout(800);await pg.screenshot(path=OUT+'/atl_desk_leg.png')
    # views
    for v in ['back','medial','lateral','front']:
      await pg.click(f'.atl [data-view={v}]');await pg.wait_for_timeout(300)
    await pg.click('.atl .a-reset');await pg.wait_for_timeout(300)
    # quiz
    await pg.click('.atl .a-mode');await pg.wait_for_timeout(500)
    chk(await E(pg,"document.querySelector('.atl .a-mode').getAttribute('aria-pressed')==='true'"),'quiz mode on')
    chk(await E(pg,"[...document.querySelectorAll('.atl .a-key button')].every(b=>b.textContent.includes('?'))"),'quiz hides key names')
    await pg.click('.atl .a-mode');await pg.wait_for_timeout(500)
    # practice
    await pg.evaluate("document.querySelector('.atl .a-prac').scrollIntoView()");await pg.wait_for_timeout(300)
    nopt=await E(pg,"document.querySelectorAll('.atl .a-prac .a-opt').length");chk(nopt>=4,f'practice shows a question ({nopt} options)')
    await pg.click('.atl .a-prac .a-opt >> nth=0');await pg.wait_for_timeout(300)
    chk(await E(pg,"!!document.querySelector('.atl .a-prac .a-opt.ok')"),'answer marks the correct option')
    await pg.screenshot(path=OUT+'/atl_desk_prac.png',full_page=False)
    # photos (if any)
    ph=await E(pg,"document.querySelectorAll('.atl .a-ph').length")
    if ph:
      await pg.click('.atl .a-ph >> nth=0');await pg.wait_for_timeout(600)
      chk(await E(pg,"!document.querySelector('.a-lb').hidden"),'photo opens in lightbox')
      await pg.keyboard.press('Escape');await pg.wait_for_timeout(300)
      chk(await E(pg,"document.querySelector('.a-lb').hidden"),'Escape closes lightbox')
    else: chk(False,'photos show on the lower-limb plate')
    # navigate away and back
    await E(pg,"go('dash')");await pg.wait_for_timeout(1200)
    await E(pg,"go('atlas')");ok=await loaded(pg,8000)
    chk(ok and await E(pg,"document.querySelectorAll('canvas').length")==1,'remount reuses one canvas')
    chk(await E(pg,"window.JSMUAtlas._state().limb==='lower'") if await E(pg,"typeof JSMUAtlas._state==='function'") else True,'remembers the limb after coming back')
    # theme toggle while on atlas
    await E(pg,"toggleTheme()");await pg.wait_for_timeout(800);ok=await loaded(pg,8000)
    chk(ok,'theme toggle keeps the atlas working');await pg.screenshot(path=OUT+'/atl_desk_light.png')
    # every plate renders without errors
    cnt=await E(pg,"JSMUAtlas._state().plates")
    bad=await E(pg,"""(async()=>{const s=JSMUAtlas._state(),out=[];for(let i=0;i<s.plates;i++){s.go(i);await new Promise(r=>setTimeout(r,i%8==7?1500:250));const pz=document.querySelectorAll('.atl .a-dot').length;if(!pz)out.push(i)}return out})()""")
    await pg.wait_for_timeout(2000)
    chk(not bad,f'all {cnt} plates show pins (bad: {bad})')
    chk(not errs,'no console/page errors '+' | '.join(errs[:4]))
    await ctx.close()
    # phone light
    ctx,pg,errs=await mk(390,844,'light')
    await signin(pg);await E(pg,"go('atlas')");ok=await loaded(pg)
    chk(ok,'phone: atlas loads');await pg.wait_for_timeout(600)
    await pg.screenshot(path=OUT+'/atl_phone_light.png')
    ow=await E(pg,"document.documentElement.scrollWidth-innerWidth");chk(ow<=1,f'phone: no sideways scroll ({ow}px)')
    await pg.evaluate("document.querySelector('.atl .a-panel').scrollIntoView()");await pg.wait_for_timeout(300)
    await pg.screenshot(path=OUT+'/atl_phone_panel.png')
    chk(not errs,'phone: no errors '+' | '.join(errs[:4]))
    await ctx.close()
    ctx,pg,errs=await mk(390,844,'dark')
    await signin(pg);await E(pg,"go('atlas')");ok=await loaded(pg);await pg.wait_for_timeout(600)
    await pg.screenshot(path=OUT+'/atl_phone_dark.png');chk(ok and not errs,'phone dark loads clean '+' | '.join(errs[:3]))
    await ctx.close();await b.close()
try:asyncio.run(main())
finally:srv.terminate()
print(f'\n{len(OK)} passed, {len(BAD)} failed');sys.exit(1 if BAD else 0)
