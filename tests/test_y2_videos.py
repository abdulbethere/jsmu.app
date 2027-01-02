"""Second Year one-shot videos: page, chapters, player, phone width, other years without it. Run after python3 fb/make_deploy.py"""
import asyncio,subprocess,time,sys,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOCK=open(ROOT+'/fb/mockfb.js').read(); DATA=json.load(open(ROOT+'/tools/y2_videos/videos.json'))
for v in DATA['items']: v['img']=f"img/vid/y2-{v['k']}.jpg"
DATA['playlist']='PLtest'; DATA['items'][0]['yt']='abcdefghijk'; DATA['items'][0]['ch']=DATA['items'][0]['ch'] or [[0,'Intro'],[75,'Second']]
srv=subprocess.Popen(['python3','-m','http.server','8797','-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
BAD=[];N=[0]
def chk(c,m):N[0]+=1;c or BAD.append(m);print(('PASS ' if c else 'FAIL ')+m)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=await b.new_context(viewport={'width':1366,'height':860})
    await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")
    await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
    await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
    await ctx.route('wss://**',lambda r:r.abort())
    yt=[]
    async def you(r): yt.append(r.request.url); await r.fulfill(status=200,content_type='text/html',body='<body style="background:#234">player</body>')
    await ctx.route('https://www.youtube-nocookie.com/**',you)
    real=[True]
    async def vd(r): await (r.continue_() if real[0] else r.fulfill(status=200,content_type='application/javascript',body='const VIDEO_DATA='+json.dumps(DATA)))
    await ctx.route('**/data/y2/videos.js*',vd)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:300]));pg.on('response',lambda r:r.status==404 and 'img/' in r.url and errs.append('404 '+r.url))
    ev=pg.evaluate;w=pg.wait_for_timeout
    await pg.goto('http://localhost:8797/');await w(2500);await pg.click('.gbtn');await w(2500);await pg.click('.ycard.y2');await w(3500)
    await ev("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await w(1500)
    await ev("go('videos')");await w(500)
    chk(await ev("VIDS().map(v=>v.k).join('')")=='GNPSEUY','seven videos in module order')
    chk(await ev("VIDS().filter(v=>v.k!=='Y').every(v=>MODULES[v.mod])"),'every module video has its module')
    n=await ev("VIDS().filter(v=>!v.yt).length");chk(await pg.locator('.vfr button:disabled').count()==n and await pg.locator('.vfr iframe').count()==0,'videos without a YouTube id say Coming soon')
    real[0]=False;await pg.reload();await w(3500);await ev("go('home')");await w(500)
    chk(await pg.locator('text=One-shot videos').count()>=1,'home or menu links to the videos');await pg.screenshot(path='/tmp/v_home.png')
    await ev("go('videos')");await w(600);await pg.screenshot(path='/tmp/v_d.png',full_page=True)
    chk(await pg.locator('.vid img').evaluate_all("a=>{a.forEach(i=>i.loading='eager');return Promise.all(a.map(i=>i.decode().then(()=>1,()=>0))).then(r=>r.every(Boolean))}"),'all posters load')
    chk(not yt,'nothing from YouTube before a tap')
    await pg.locator('.vfr button').first.click();await w(500)
    chk(len(yt)==1 and '/embed/abcdefghijk?' in yt[0] and 'list=PLtest' in yt[0],'tap plays the video inside the playlist')
    await pg.locator('.vid').first.locator('text=/Show \\d+ chapters/').click();await w(200);await pg.locator('.vch button').nth(1).click();await w(500)
    chk(f"start={DATA['items'][0]['ch'][1][0]}&" in yt[-1],'a chapter starts the video at its time')
    chk(await pg.locator('a[href*="playlist?list=PLtest"]').count()==1,'playlist button')
    await pg.locator('.vid').first.locator('text=Practise this module').click();await w(600);chk(await ev("S.view")!='videos' and await pg.locator('iframe').count()==0,'practise button leaves and stops the player')
    await pg.set_viewport_size({'width':390,'height':844});await ev("go('videos')");await w(500);await pg.locator('.vid').first.locator('text=/(Show|Hide) \\d+ chapters/').click();await w(200)
    ov=await ev("document.documentElement.scrollWidth");chk(ov<=390,f'fits 390px ({ov})');await pg.screenshot(path='/tmp/v_m.png')
    for y in (1,3,4,5):
      await pg.evaluate(f'void chooseYear({y})');await pg.wait_for_function(f"typeof YEAR!=='undefined'&&YEAR==={y}&&typeof S!=='undefined'&&S.view",timeout=25000);await w(2500)
      await ev("go('videos')");await w(300);chk(await ev(f"YEAR==={y}&&S.view!=='videos'&&!document.querySelector('[onclick*=\"videos\"]')"),f'Year {y} has no videos page and opens normally')
    chk(not errs,f'no page errors {errs[:3]}')
    await b.close()
try: asyncio.run(main())
finally: srv.kill()
print(N[0]-len(BAD),'of',N[0],'passed');sys.exit(bool(BAD))
