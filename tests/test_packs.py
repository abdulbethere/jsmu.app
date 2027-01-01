"""Pictures in packs and the file count of the build. Run after fb/make_deploy.py."""
import asyncio,subprocess,time,sys,json,os,re,glob
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=ROOT+'/deploy';PORT=8841;BAD=[];N=[0]
def chk(c,m):N[0]+=1;c or BAD.append(m);print(('PASS ' if c else 'FAIL ')+str(m)[:400],flush=True)
fs=[f for f in glob.glob(D+'/**/*',recursive=True) if os.path.isfile(f)];chk(len(fs)+1<1000,f'{len(fs)} files');chk(max(map(os.path.getsize,fs))<25*2**20,'no file over 25 MB')
packs={re.search(r'(\d+)\.json',f)[1]:json.load(open(f)) for f in glob.glob(D+'/img/pk/*.json')};src=open(D+'/index.html').read()
miss=[];seen=0
for f in glob.glob(D+'/data/**/*.js',recursive=True):
    t=open(f).read()
    for n,p in re.findall(r'(?:pk:|data-pk=\\")(\d+)\|([^"\\]+)',t):seen+=1;p in packs[n] or miss.append(p)
    for p in re.findall(r'(?<![|])img/(?:notes|ospe)/[\w/.-]+\.jpg',t):seen+=1;os.path.exists(D+'/'+p) or miss.append(p)
    if f.endswith('ospe.js'):
        for p in re.findall(r'"(?:img|ref|photo)":"([^":|]+)"',t):seen+=1;os.path.exists(f'{D}/img/ospe/{p}.jpg') or miss.append(p)
for a,b in re.findall(r'photoFig\("([^"]*)","?([^",)]*)',src):
    for p in(a,b):
        if p and p not in('null','0',"''"):seen+=1;os.path.exists(f'{D}/img/ospe/{p}.jpg') or miss.append(p)
chk(not miss,f'every picture named in the data is in the build ({seen} uses) {miss[:8]}')
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'-d',D],stdout=-3,stderr=-3);time.sleep(1);MOCK=open(ROOT+'/fb/mockfb.js').read()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);ctx=await b.new_context();errs=[];fail=[1]
    await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")
    await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
    await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''));await ctx.route('wss://**',lambda r:r.abort())
    async def pk(r):
      if fail[0]:fail[0]-=1;await r.abort()
      else:await r.continue_()
    await ctx.route('**/img/pk/**',pk)
    pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:300]));pg.on('response',lambda r:r.status==404 and errs.append('404 '+r.url));E=pg.evaluate
    await pg.goto(f'http://localhost:{PORT}/');await pg.wait_for_timeout(2000);await pg.click('.gbtn');await pg.wait_for_timeout(2000);await pg.click('.ycard.y1');await pg.wait_for_timeout(3000)
    await E("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1000)
    html=json.loads('"'+re.search(r'<div class=\\"sgal(?:(?!</div>).)*data-pk.*?</div>',open(D+'/data/notes.js').read())[0]+'"')
    n=await E("h=>{const d=document.createElement('div');d.id='tp';d.innerHTML=h;document.querySelector('main,#app').prepend(d);return d.querySelectorAll('img').length}",html)
    await pg.wait_for_timeout(3500);chk(await E("[...document.querySelectorAll('#tp img')].filter(i=>i.naturalWidth>100).length")==n and n>0,f'lecture slides show, also after one failed download ({n})')
    await pg.click('#tp img');await pg.wait_for_timeout(400);chk(await E("document.querySelector('#zoomv img').naturalWidth>100"),'a slide opens in the zoom view');await E('closeZoom(true)')
    for y in(1,2,3):
      if y>1:await E(f'chooseYear({y})');await pg.wait_for_timeout(4000)
      r=await E("(async()=>{const s=OSPE.find(s=>String(s.ref||'').startsWith('pk:'));openStation(s.id);await new Promise(r=>setTimeout(r,500));const b=document.querySelectorAll('figure.lab img').length;S.station.revealed=true;render();await new Promise(r=>setTimeout(r,1500));const i=document.querySelector('figure.lab img');i.scrollIntoView();await new Promise(r=>setTimeout(r,800));return [b,i.naturalWidth]})()");chk(r[0]==0 and r[1]>100,f'Year {y}: labelled picture shows only after the answer {r}')
    chk(not errs,f'no errors {errs[:3]}');await b.close()
try:asyncio.run(main())
finally:srv.kill()
print(N[0]-len(BAD),'passed',len(BAD),'failed',BAD);sys.exit(bool(BAD))
