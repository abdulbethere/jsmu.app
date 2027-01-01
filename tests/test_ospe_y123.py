"""First, Second and Third Year OSPE: every question type with a mouse and with a finger, exam mode, mock viva, bookmarks, reference pictures,
phone width. Usage: python3 fb/make_deploy.py && python3 tests/test_ospe_y123.py [1|2|3] [desktop|phone]   (separate ports, so all can run at once)"""
import asyncio,subprocess,time,sys,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));Y=int(sys.argv[1]) if len(sys.argv)>1 else 1;PART=sys.argv[2] if len(sys.argv)>2 else 'all';PORT=8800+Y+(10 if PART=='phone' else 0)
MOCK=open(ROOT+'/fb/mockfb.js').read();SHOT=os.environ.get('SHOTS','/tmp')
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'-d',ROOT+'/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
BAD=[];N=[0]
def chk(c,m):N[0]+=1;c or BAD.append(m);print(('PASS ' if c else 'FAIL ')+m,flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    async def ctxt(**k):
      ctx=await b.new_context(**k)
      await ctx.add_init_script("localStorage.setItem('jsmu_igpop',JSON.stringify({t:Date.now(),f:1}))")
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else '/*noop*/'))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''));await ctx.route('wss://**',lambda r:r.abort())
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:300]));pg.on('response',lambda r:r.status==404 and 'img/' in r.url and errs.append('404 '+r.url))
      await pg.goto(f'http://localhost:{PORT}/');await pg.wait_for_timeout(2000);await pg.click('.gbtn');await pg.wait_for_timeout(2000);await pg.click(f'.ycard.y{Y}');await pg.wait_for_timeout(3000)
      await pg.evaluate("S.form.uni=UNIS[0];S.form.session=SESSIONS[0];S.form.avatar='🧠';saveProfile(true)");await pg.wait_for_timeout(1200);return pg
    errs=[]
    async def st(t,q):  # opens the first station with that type, and gives [station, question]
      s=await q.evaluate(f"(()=>{{const s=OSPE.find(s=>s.id>=(YEAR===1?66:0)&&s.qs.some(q=>q[5]&&q[5].t==='{t}'));if(!s)return null;openStation(s.id);return[s.id,s.qs.findIndex(q=>q[5]&&q[5].t==='{t}')]}})()");await q.wait_for_timeout(400);return s
    A=lambda i:f"OSPE[S.station.id].qs[{i}]"
    async def doit(pg,touch):
      ev=pg.evaluate;nm='finger' if touch else 'mouse';w=pg.wait_for_timeout
      async def drag(f,t):
        f=pg.locator(f).first;t=pg.locator(t).first;await t.evaluate("e=>e.scrollIntoView({block:'center'})");await w(60)
        if touch:
          await f.evaluate("e=>{e.scrollIntoView({block:'center'});scrollBy(0,-150)}")
        a=await f.bounding_box();c=await t.bounding_box();vh=pg.viewport_size['height']
        if not(0<=a['y']<vh-20 and 0<=c['y']<vh-20):print('  off screen',a,c);return False
        x0,y0,x1,y1=a['x']+a['width']/2,a['y']+a['height']/2,c['x']+c['width']/2,c['y']+c['height']/2
        if touch:
          cd=await pg.context.new_cdp_session(pg);T=lambda k,x,y:cd.send('Input.dispatchTouchEvent',{'type':k,'touchPoints':[] if k=='touchEnd' else [{'x':x,'y':y}]})
          await T('touchStart',x0,y0);await w(30)
          for k in range(1,7):await T('touchMove',x0+(x1-x0)*k/6,y0+(y1-y0)*k/6);await w(16)
          c=await t.bounding_box();x1,y1=c['x']+c['width']/2,c['y']+c['height']/2;await T('touchMove',x1,y1);await w(30)  # the page may have scrolled under the finger
          await T('touchEnd',x1,y1)
        else:
          await pg.mouse.move(x0,y0);await pg.mouse.down();await pg.mouse.move((x0+x1)/2,(y0+y1)/2,steps=4);await pg.mouse.move(x1,y1,steps=4);await pg.mouse.up()
        await w(150);return True
      s=await st('drag',pg);i=s[1];names=await ev(A(i)+"[5].a");chk(await pg.locator('.opin').count()==len(names),f'{nm}: numbered points show on the picture')
      # one real drag onto the slot below the picture, then the rest by tapping
      chip=f'.obank[data-obank="{i}"] .ochip';txt=await pg.locator(chip).first.inner_text();k=0
      ok=await drag(chip,f'.oslot[data-oq="{i}"][data-ok="0"]');chk(ok and await ev(f"(S.station.notes[{i}]||{{}})[0]")==txt,f'{nm}: a label can be dragged to its place')
      ok=await drag(f'.oslot[data-oq="{i}"][data-ok="0"]',f'.oslot[data-oq="{i}"][data-ok="1"]');chk(ok and await ev(f"(S.station.notes[{i}]||{{}})[1]")==txt,f'{nm}: a placed label can be moved')
      await pg.locator(f'.oslot[data-oq="{i}"][data-ok="1"]').click();chk(await ev(f"Object.keys(S.station.notes[{i}]).length")==0,f'{nm}: a tap takes a label back')
      for k,a in enumerate(names):
        h=pg.locator(chip).filter(has_text=a);c=[x for x in range(await h.count()) if (await h.nth(x).inner_text())==a]
        if not c:break
        await h.nth(c[0]).click();await pg.locator(f'.opin[data-oq="{i}"][data-ok="{k}"]').click()
      chk(await ev(f"XQ.drag.score({A(i)},S.station.notes[{i}])==={A(i)}[2]"),f'{nm}: tap a label, tap its point: full marks')
      chk(await pg.locator('.key').count()==0,'answers stay hidden until asked for')
      await pg.locator('.sq').nth(i).locator('button',has_text='Check answer').click();await w(150);chk(await pg.locator('.key').count()==1 and await pg.locator('.oslot.ok').count()==len(names),f'{nm}: practice gives feedback on one question')
      if not touch:await pg.screenshot(path=f'{SHOT}/y{Y}_drag.png',full_page=True)
      s=await st('match',pg);i=s[1];pr=await ev(A(i)+"[4]")
      for k,q in enumerate(pr):
        h=pg.locator(f'.obank[data-obank="{i}"] .ochip').filter(has_text=q[1]);c=[x for x in range(await h.count()) if (await h.nth(x).inner_text())==q[1]]
        if c:await h.nth(c[0]).click();await pg.locator(f'.oslot[data-oq="{i}"][data-ok="{k}"]').click()
      got=await ev(f"XQ.match.score({A(i)},S.station.notes[{i}])");chk(got==await ev(A(i)+"[2]"),f'{nm}: matching ({got})')
      s=await st('hot',pg)
      if s:
        i=s[1];R=await ev(A(i)+"[5].r[0]");f=pg.locator('.ofigw.tap').first;await f.scroll_into_view_if_needed();bx=await f.bounding_box();pt={'x':R[0]*bx['width'],'y':R[1]*bx['height']}
        await (f.tap(position=pt) if touch else f.click(position=pt));chk(await ev(f"XQ.hot.ok({A(i)},S.station.notes[{i}])"),f'{nm}: tap the right place on a picture')
      s=await st('order',pg);i=s[1]
      for k in range(await ev(A(i)+"[5].a.length")):
        while True:
          o=await ev(f"S.station.notes[{i}]||XQ.order.init({A(i)},OSPE[S.station.id],{i})");j=o.index(k)
          if j==k:break
          await pg.locator('.sq').nth(i).locator('.oord>div').nth(j).locator('[aria-label="Move up"]').click()
      chk(await ev(f"XQ.order.score({A(i)},S.station.notes[{i}]||null)==={A(i)}[2]"),f'{nm}: put in order')
      s=await st('pick',pg);i=s[1]
      for c in await ev(A(i)+"[5].c.map(k=>"+A(i)+"[5].o[k])"):await pg.locator('.sq').nth(i).locator('.opick').get_by_role('button',name=c,exact=True).click()
      chk(await ev(f"XQ.pick.score({A(i)},S.station.notes[{i}])==={A(i)}[2]"),f'{nm}: choose')
      s=await st('fill',pg);i=s[1];a=await ev(A(i)+"[5].a[0]");await pg.locator('.sq').nth(i).locator('.oinp').fill(a.upper());chk(await ev(f"XQ.fill.score({A(i)},S.station.notes[{i}])==={A(i)}[2]"),f'{nm}: one-word answer, capitals accepted')
      s=await st('num',pg);i=s[1];a=await ev(A(i)+"[5].v");await pg.locator('.sq').nth(i).locator('.oinp').fill(f'{a} '+(await ev(A(i)+"[5].u") or ''));chk(await ev(f"XQ.num.score({A(i)},S.station.notes[{i}])==={A(i)}[2]"),f'{nm}: number with its unit')
    if PART!='phone':
      pg=await ctxt(viewport={'width':1280,'height':860});ev=pg.evaluate;w=pg.wait_for_timeout
      await ev("go('ospe')");await w(400)
      db=[json.loads(l) for l in open(f'{ROOT}/tools/ospe_db/y{Y}.jsonl')];n=await ev('OSPE.length')
      chk(n==len(db)+(66 if Y==1 else 0),f'{n} stations load, the same number as the database')
      chk(await ev("OSPE.every((s,i)=>s.id===i&&MODULES[s.mod]&&YC.subjs.includes(s.subj)&&s.qs.length&&s.kind)"),'ids are places in the list; modules and subjects are valid')
      r=await ev("""OSPE.flatMap(s=>s.qs.map((q,i)=>{const X=q[5];if(!X)return q[1]&&q[2]>0?0:[s.id,i,'plain'];if(!XQ[X.t])return[s.id,i,X.t];if(!XQ[X.t].score)return X.k.length?0:[s.id,i];
        const a=X.t==='drag'?{...X.a}:X.t==='match'?Object.fromEntries(q[4].map((p,k)=>[k,p[1]])):X.t==='hot'?X.r[0].slice(0,2):X.t==='fill'?X.a[0]:X.t==='num'?String(X.v):X.t==='pick'?X.c:X.a.map((_,k)=>k);
        const f=XQ[X.t].score(q,a),z=XQ[X.t].score(q,X.t==='pick'?[]:X.t==='order'?XQ.order.init(q,s,i):X.t==='drag'||X.t==='match'?{}:X.t==='hot'?null:'zzzz');return f===q[2]&&z<q[2]?0:[s.id,i,X.t,f,z,q[2]]})).filter(Boolean)""")
      chk(not r,f'the right answer earns full marks and a blank one does not, in every question {r[:5]}')
      bad=await ev("Promise.all([...new Set(OSPE.flatMap(s=>[s.img,s.ref,...s.qs.map(q=>q[5]&&q[5].img)]).filter(Boolean))].map(s=>s.startsWith('pk:')?0:fetch('img/ospe/'+s+'.jpg').then(r=>r.ok?0:s))).then(a=>a.filter(Boolean))");chk(not bad,f'all pictures and reference pictures exist {bad}')
      chk(await ev("OSPE.filter(s=>s.img&&s.qs.some(q=>q[5]&&q[5].t==='drag')&&!/own_/.test(s.img)).every(s=>s.ref)"),'every label-the-picture station has a labelled reference')
      chk(await ev("OSPE.every(s=>!(s.seen||[]).length||s.seen.every(x=>/^Batch \\d\\d/.test(x[0])&&x[1]))"),'exam references are complete')
      await pg.screenshot(path=f'{SHOT}/y{Y}_list.png')
      await doit(pg,False)
      chk(await ev("[['haemoglobin','hemoglobin'],['Haversian canal','the haversian canal'],['trochlear nerve','trochlaer nerve']].every(([a,b])=>oRight(b,[a]))&&![['hyperkalaemia','hypokalaemia'],['abduction','adduction'],['ureter','urethra'],['S1','S2']].some(([a,b])=>oRight(b,[a]))"),'spelling: British or American and small slips pass, opposite words do not')
      # labelled reference after marking
      s=await ev("OSPE.find(s=>s.ref&&s.id>=(YEAR===1?66:0)).id");await ev(f"openStation({s})");await w(200);chk('_L.jpg' not in await ev("document.querySelector('#app,main,body').innerHTML"),'labelled picture is not shown before the answers')
      await pg.click('text=Reveal all answers');await w(300);chk('_L.jpg' in await ev("document.body.innerHTML"),'labelled picture shows in the review');await pg.screenshot(path=f'{SHOT}/y{Y}_rev.png',full_page=True)
      # filters
      await ev("go('ospe')");await w(200)
      for f,t in [('real','s.qs.some(q=>q[3]==="R")'),('drag','s.qs.some(q=>q[5])'),('hot','oSeenN(s)>=OHOT'),('img','s.img||s.id<66')]:
        await ev(f"S.of.show='{f}';keep()");c=await ev("oFilt().length");chk(c>0 and await ev(f"oFilt().every(s=>{t})"),f'filter {f}: {c} stations')
      await ev("S.of.show='all';S.of.kind='O';keep()");o=await ev("oFilt().length");await ev("S.of.kind='U';keep()");u=await ev("oFilt().length");chk(o>5 and u>5,f'observed {o}, unobserved {u}')
      await ev("S.of.kind='all';S.of.sub=YC.subjs.find(x=>OSPE.some(s=>s.subj===x));keep()");chk(await ev("oFilt().length>0&&oFilt().every(s=>s.subj===S.of.sub)"),'subject filter');await ev("S.of.sub='all';keep()")
      # bookmark
      await ev("openStation(OSPE.length-1)");await ev("togOBm(OSPE.length-1)");await ev("S.of.show='bm';go('ospe')");chk(await ev("oFilt().length")==1,'bookmarked station filter');await ev("S.of.show='all';keep()")
      # exam mode: timed, no answers, moves on by itself, marks at the end
      await ev("setOt(120);S.circSet.n=5;S.circSet.auto=1;S.of.kind='U';keep()");await ev("startCircuit()");await w(300)
      chk(await ev("S.circ.ids.length===5&&S.station.left<=120&&S.station.left>115"),'mock exam: 5 stations, 2 minutes each');chk(await pg.locator('text=Show answer').count()+await pg.locator('text=Check answer').count()+await pg.locator('.key').count()==0,'mock exam: no answers visible')
      i0=await ev("S.station.id");await ev("S.station.left=1");await w(2600);chk(await ev("S.station.id")!=i0,'mock exam: moves on when the time is up')
      for _ in range(4):await ev('circNext()');await w(80)
      chk(await ev("S.circ.phase")=='review','mock exam: marking after the last station');await pg.screenshot(path=f'{SHOT}/y{Y}_mark.png',full_page=True)
      for _ in range(5):await ev("OSPE[S.station.id].qs.forEach((q,i)=>{if(S.station.marks[i]===undefined)S.station.marks[i]=q[2]});keep()");await ev('circNext()');await w(80)
      chk(await ev("S.view")=='circres','mock exam: detailed result')
      # mock viva
      await ev("go('ospe');S.of.kind='all';S.circSet.n=3;keep();startCircuit(1)");await w(300)
      chk(await ev("S.circ.viva&&S.circ.ids.every(i=>OSPE[i].kind.includes('O'))") and await pg.locator('.sq').count()==1,'mock viva: observed stations, one question at a time');await pg.screenshot(path=f'{SHOT}/y{Y}_viva.png')
      await ev("vivaNext()");await w(100);chk(await pg.locator('.sq').count()==1 and await pg.locator('.key').count()==0,'mock viva: next question, still no answers')
      await ev("quitCirc?quitCirc():0") if await ev("typeof quitCirc!=='undefined'") else None
      await pg.reload();await w(4500);chk(await ev("Object.keys(App.prog.ospeBest).length>=5&&App.prog.ospeBm.length===1&&S.circSet.t===120"),'scores, bookmark and timer choice are kept')
      await ev("go('ospe')");await w(200);chk(await pg.locator('.operf').count()==1,'performance summary shows')
    if PART!='desktop':
      # phone
      ph=await ctxt(viewport={'width':390,'height':780},has_touch=True,is_mobile=True,device_scale_factor=2);await doit(ph,True);ev=ph.evaluate
      await ev("go('ospe')");await ph.wait_for_timeout(300);await ph.screenshot(path=f'{SHOT}/y{Y}_m_list.png');wide=await ev("""(()=>{const o=[];const c=()=>document.documentElement.scrollWidth;if(c()>390)o.push('list '+c());
        for(const s of OSPE)for(const r of[false,true]){S.station={id:s.id,left:300,running:false,revealed:r,marks:{},notes:{}};go('station');if(c()>390)o.push([s.id,r,c()])}return o})()""");chk(not wide,f'every station fits a phone, before and after marking {wide[:6]}')
      s=await st('drag',ph);await ph.screenshot(path=f'{SHOT}/y{Y}_m_drag.png',full_page=True)
    chk(not errs,f'no page errors {errs[:4]}');await b.close()
try:asyncio.run(main())
finally:srv.kill()
print(N[0]-len(BAD),'passed',len(BAD),'failed',BAD);sys.exit(1 if BAD else 0)
