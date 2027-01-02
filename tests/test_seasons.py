"""Leaderboard seasons and Second Year battles on the built site. Needs python3 fb/make_deploy.py first, and the battle server:
cd battle && npx wrangler dev --port 8799 --var DEV_AUTH:1 --var DEV_ADMIN:adm --var BANK_URL:http://127.0.0.1:8798/battle-bank.json --persist-to <new folder>
(8798 serves deploy/data; this script starts it). Usage: test_seasons.py seasons|battles"""
import asyncio,subprocess,time,sys,json,os
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));MOCK=open(ROOT+'/fb/mockfb.js').read();part=sys.argv[1]
PORT={'seasons':'8791','battles':'8792'}[part]
srv=[subprocess.Popen(['python3','-m','http.server',p,'-d',ROOT+d],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for p,d in [(PORT,'/deploy')]+([('8798','/deploy/data')] if part=='battles' else [])];time.sleep(1)
OK=[];BAD=[];URL=f'http://localhost:{PORT}/'
def chk(c,m):(OK if c else BAD).append(m);print(('PASS ' if c else 'FAIL ')+m,flush=True)
MEM={'uni':'Jinnah Sindh Medical University (JSMU)','session':'2025–2030','name':'x','year':1}
def row(n,xp,c=None):return {'name':n,'avatar':'🧠','color':'#783C50','college':'','batch':'','bio':'','xp':xp,'correct':c or xp//10,'attempted':(c or xp//10)*2,'ospe':0,'streak':1}
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);errs=[]
    async def mk(uid,name,year=1,db=None,email=None,w=1366,battle=False):
      ctx=await b.new_context(viewport={'width':w,'height':860},accept_downloads=True);ls={'jsmu_igpop':{'t':4e12,'f':1},'pp2_year':year,'MOCKAUTH':{'uid':uid,'displayName':name,'email':email or uid+'@gmail.com','emailVerified':True,'photoURL':''},
        'FSDB':{f'profiles/{uid}':row(name,0),**({f'profiles_y2/{uid}':row(name,0)} if year==2 else {}),**(db or {}),f'members/{uid}':{**MEM,'name':name,'year':year}}}
      await ctx.add_init_script("if(!sessionStorage.getItem('sd')&&!localStorage.getItem('FSDB')){const d=%s;for(const k in d)localStorage.setItem(k,JSON.stringify(d[k]))%s}"%(json.dumps(ls),";localStorage.setItem('battleUrl','ws://127.0.0.1:8799')" if battle else ''))
      await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else ''))
      await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
      if not battle:await ctx.route_web_socket('**',lambda ws:ws.close())
      pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(uid+' '+str(e)[:300]));await pg.goto(URL);await pg.wait_for_function("typeof App!=='undefined'&&App.ready",timeout=30000);await pg.wait_for_timeout(600);return pg
    DB=lambda pg:pg.evaluate("JSON.parse(localStorage.getItem('FSDB'))")
    async def patch(pg,d):await pg.evaluate("d=>{const x=JSON.parse(localStorage.getItem('FSDB'));Object.assign(x,d);localStorage.setItem('FSDB',JSON.stringify(x))}",d)
    async def reload(pg):await pg.reload();await pg.wait_for_function("typeof App!=='undefined'&&App.ready",timeout=30000);await pg.wait_for_timeout(700)
    async def right(pg,n):await pg.evaluate("n=>{startQuiz(MCQS.slice(0,n).map(q=>q.id),'practice');S.quiz.qs.forEach((q,i)=>{S.quiz.i=i;pick(q.ans)});finishQuiz()}",n);await pg.wait_for_timeout(700)
    txt=lambda pg:pg.evaluate("document.body.innerText")
    if part=='seasons':
      others={f'profiles/o{i}':row(f'Student {i}',5000-i*10) for i in range(40)};others.update({f'profiles_y2/p{i}':row(f'Senior {i}',900-i*10) for i in range(5)});others.update({f'profiles_y3/q{i}':row(f'Third {i}',700-i) for i in range(3)})
      pg=await mk('me','Ayesha Khan',db={**others,'profiles/me':row('Ayesha Khan',300),'data/users/me/progress':{'correct':30,'attempted':60,'ospeV':2,'sx':40,'bx':20,'wrong':[],'stats':{},'hist':[],'streak':{'last':'','count':3},'bmq':[1]}})
      chk(await pg.evaluate("calcXp()")==360,'before the season: XP as before')
      r=await pg.evaluate("[App.board.length,myRank(),App.boardTotal]");chk(r==[16,41,41],f'rank outside the loaded rows comes from the count {r}')
      reads=await pg.evaluate("__fsr");chk(reads<=30,f'a page load costs {reads} database reads (was over 100)')
      await reload(pg);r2=await pg.evaluate("__fsr");chk(r2<=12 and await pg.evaluate("myRank()")==41,f'a reload within 10 minutes costs {r2}, same rank')
      await pg.evaluate("go('board')");chk('Your position' in await txt(pg) and '41 students ranked' in await txt(pg),'board shows own place and total')
      await right(pg,2);d=await DB(pg);chk(d['profiles/me']['xp']==380 and 'base' not in d['profiles/me'],'without a season the old leaderboard row is written as before')
      # ---- admin starts the season
      await patch(pg,{'MOCK':1})
      adm=await mk('adm','Admin',db={**others,'profiles/me':row('Ayesha Khan',380)},email='abdulbethere@gmail.com')
      await adm.evaluate("go('seasons')");await adm.wait_for_timeout(600);chk('All time' in await txt(adm),'admin page lists the years')
      await adm.screenshot(path='/tmp/sea_admin0.png',full_page=True)
      await adm.evaluate("window.__failSet={re:'season_arch/2026_y2',n:1,code:'permission-denied'};SEA.sid='2027';seaRun()");await adm.wait_for_function("!SEA.busy",timeout=60000)
      d=await DB(adm);chk('config/seasons' not in d and 'not changed' in await txt(adm),'if saving any archive fails, no leaderboard is switched')
      await adm.evaluate("seaStart()");chk(await adm.locator('#seago').is_disabled(),'start needs the tick');await adm.check('#modal input');await adm.click('#seago');await adm.wait_for_function("!SEA.busy",timeout=90000)
      d=await DB(adm);cfg=d['config/seasons'];chk(set(cfg['years'])=={'1','2'} and cfg['years']['1']['id']=='2027','First and Second Year switched, other years not')
      chk(all(d[k]==v for k,v in others.items()),'every old leaderboard row is still there, unchanged')
      a=d['season_arch/2026_y1_0']['rows'];chk(len(a)==42 and a[0]=={'u':'o0','n':'Student 0','x':5000,'c':500,'a':1000,'o':0} and [x for x in a if x['u']=='me'][0]['x']==380,'First Year archive has every student with exact scores, ranked')
      chk('were not reset' in await txt(adm),'battle server offline: says so and offers a retry')
      await adm.evaluate("seaRun()");await adm.wait_for_function("!SEA.busy",timeout=90000);chk((await DB(adm))['config/seasons']==cfg,'starting again changes nothing')
      await adm.evaluate("seaOpen('2026',1,'xp')");await adm.wait_for_timeout(300);chk('5,000' in await txt(adm) and 'Download CSV' in await txt(adm),'past session opens')
      async with adm.expect_download() as dl:await adm.evaluate("seaCsv()")
      f=open(await (await dl.value).path(),newline='').read();chk(f.count('\r\n')==42 and f.split('\r\n')[1].startswith('"1","Student 0","5000"'),'CSV has every student')
      await adm.screenshot(path='/tmp/sea_admin1.png',full_page=True)
      # ---- the student after the switch
      await patch(pg,{'config/seasons':cfg});await reload(pg)
      s=await pg.evaluate("[App.season.id,calcXp(),seasonXp(),App.board.length,App.prog.correct,App.prog.bmq.length]");chk(s==['2027',380,0,0,32,1],f'season starts at 0, XP, progress and bookmarks kept {s}')
      await pg.wait_for_selector('.seah',timeout=8000);await pg.screenshot(path='/tmp/sea_hello.png');chk("380 XP" in await pg.inner_text('.seah') and "moved up to Second Year" in await pg.inner_text('.seah'),'student is told once and can move up')
      await pg.evaluate("go('board')");await pg.wait_for_timeout(200);chk('leaderboard is open' in await txt(pg),'empty new board')
      await pg.evaluate("go('dash')");await pg.evaluate("seasonAck(0)");await right(pg,3);d=await DB(pg);rw=d.get('seasons/2027/y1/me')
      chk(rw and rw['xp']==30 and rw['correct']==3 and rw['base']['x']==340,f"season row counts only new XP {rw and rw['xp']}");chk(d['profiles/me']['xp']==380,'last session row frozen')
      await pg.evaluate("go('dash')");await pg.evaluate("stXp(500)");await pg.wait_for_timeout(300);chk(await pg.evaluate("[seasonXp(),calcXp()]")==[30,870],'old study-room XP does not enter the season')
      await pg.evaluate("stXp(520)");await pg.wait_for_timeout(300);chk(await pg.evaluate("seasonXp()")==50,'new study-room XP does')
      await pg.evaluate("btShowDone({id:'b1',how:'complete',summary:[{uid:'me',name:'A',xp:25,rank:1,score:1,correct:1,wrong:0,unanswered:0}],review:[]})");await pg.wait_for_timeout(400);await pg.evaluate("btExit()");chk(await pg.evaluate("seasonXp()")==75,'battle XP counts in the season')
      await patch(pg,{f'seasons/2027/y1/z{i}':{**row(f'Z{i}',1000-i*10),'base':{}} for i in range(30)});await pg.evaluate("localStorage.removeItem('pp2_boardC');subscribeBoard(true)");await pg.wait_for_timeout(500)
      await pg.evaluate("go('board')");await pg.wait_for_timeout(300);chk(await pg.evaluate("myRank()")==31,'season rank');await pg.screenshot(path='/tmp/sea_board.png',full_page=True)
      await reload(pg);chk(await pg.evaluate("[seasonXp(),App.prog.sn.p,document.querySelectorAll('.seah').length]")==[75,1,0],'season XP survives a reload, message not shown again')
      # a lost starting point (older copy of the progress from another device) is taken back from the row
      await pg.evaluate("()=>{const x=JSON.parse(localStorage.getItem('FSDB'));delete x['data/users/me/progress'].sn;localStorage.setItem('FSDB',JSON.stringify(x));localStorage.removeItem('pp2_progPend')}");await reload(pg);chk(await pg.evaluate("seasonXp()")==75,'starting point recovered from the leaderboard row')
      await pg.evaluate("go('profile')");await pg.wait_for_timeout(200);t=await txt(pg);chk('2026 session' in t and '2027 session' in t,'profile shows both sessions');await pg.screenshot(path='/tmp/sea_profile.png',full_page=True)
      await pg.evaluate("S.form.name='Ayesha K';saveProfile()");await pg.wait_for_timeout(500);d=await DB(pg);chk(d['profiles/me']['name']=='Ayesha K' and d['profiles/me']['xp']==380 and d['seasons/2027/y1/me']['name']=='Ayesha K','new name reaches both rows, old score untouched')
      # promotion
      await pg.evaluate("yearBusy=false;chooseYear(2)");await pg.wait_for_timeout(3500);await pg.wait_for_function("typeof App!=='undefined'&&App.ready&&YEAR===2",timeout=30000)
      chk(await pg.evaluate("[App.season.id,seasonXp(),calcXp()]")==['2027',0,0],'promoted to Second Year: 0 XP there');await right(pg,1);d=await DB(pg);chk(d['seasons/2027/y2/me']['xp']==10 and d['seasons/2027/y1/me']['xp']==75 and d['members/me']['year']==2,'Second Year row separate, year saved on the account')
      await pg.evaluate("stXp(520)");await pg.wait_for_timeout(300);chk(await pg.evaluate("seasonXp()")==10,'study XP from First Year does not follow into the Second Year board')
      # other years: no season
      for y in (3,4,5):
        await pg.evaluate(f"chooseYear({y})");await pg.wait_for_timeout(2500);await pg.wait_for_function(f"typeof App!=='undefined'&&App.ready&&YEAR==={y}",timeout=30000);await pg.evaluate("go('board')");await pg.wait_for_timeout(200)
        chk(await pg.evaluate("[App.season,NAV.some(n=>n[0]==='battle')]")==[None,False],f'Year {y} has no season and no battles')
        await pg.evaluate("go('dash')")
        if y<5:await right(pg,1);chk((await DB(pg))[f'profiles_y{y}/me']['xp']>=10,f'Year {y} leaderboard row written as before')
      # settings unreadable: never write to the wrong board
      await pg.evaluate("chooseYear(1)");await pg.wait_for_timeout(2500);await pg.wait_for_function("typeof App!=='undefined'&&App.ready&&YEAR===1",timeout=30000)
      await pg.evaluate("localStorage.removeItem('pp2_seaC')");await pg.context.add_init_script("window.__failGet={re:'config/seasons',n:-1}");await reload(pg);b4=(await DB(pg));await right(pg,1);d=await DB(pg)
      chk(d['profiles/me']==b4['profiles/me'] and d['seasons/2027/y1/me']==b4['seasons/2027/y1/me'] and d['data/users/me/progress']['correct']==b4['data/users/me/progress']['correct']+1,'season settings unreadable: progress saved, no leaderboard row touched')
      await pg.context.close()
      for v,w in [('board',390),('seasons',390)]:
        await adm.set_viewport_size({'width':w,'height':844});await adm.evaluate(f"go('{v}')");await adm.wait_for_timeout(400);chk(await adm.evaluate('document.documentElement.scrollWidth')<=391,f'{v} fits a phone');await adm.screenshot(path=f'/tmp/sea_m_{v}.png',full_page=True)
    else:
      k=str(int(time.time())%100000);B={'year':2,'battle':True}
      A=await mk('wa'+k,'Hamza Ali',**B);C=await mk('wb'+k,'Zainab Noor',w=390,**B);F=await mk('wf'+k,'First Year Student',year=1,battle=True)
      for g in (A,C,F):await g.evaluate("go('battle')");await g.wait_for_function("BT.hubUp&&BT.me&&BT.lb.rows",timeout=20000)
      await A.wait_for_timeout(400);t=await txt(A);chk(all(x in t for x in ['GIT','Neuro','Repro','H&N','Endo','Urinary','All modules','SECOND YEAR']) and 'Locomotor' not in t,'Second Year page shows its own modules');await A.screenshot(path='/tmp/bt_home.png',full_page=True);await C.screenshot(path='/tmp/bt_home_m.png',full_page=True)
      chk('Foundation' in await txt(F) and 'GIT' not in await F.evaluate("document.querySelector('.bt-page').innerText"),'First Year page unchanged')
      chk(await C.evaluate('document.documentElement.scrollWidth')<=391,'battle page fits a phone')
      async def battle(pages,skill):
        bank={r[0]:r for r in json.load(open(ROOT+'/deploy/data/battle-bank-y2.json'))};byq={r[3]:r for r in bank.values()};qs=[]
        async def one(pg,ok):
          last=-1
          while True:
            st=await pg.evaluate("({s:BT.screen,i:BT.q&&!BT.rev?BT.q.i:null,q:BT.q&&BT.q.q,o:BT.q&&BT.q.opts,w:BT.q?BT.q.openAt-btNow():0,l:BT.locked})")
            if st['s']=='results':return
            if st['i'] is not None and st['i']!=last and st['w']<=0 and not st['l']:
              r=byq.get(st['q']);qs.append(r);j=st['o'].index(r[4][r[5]]);j=j if ok else (j+1)%len(st['o']);await pg.click(f'.bt-opt >> nth={j}');last=st['i']
              if last==1 and ok:await pg.screenshot(path=f"/tmp/bt_live_{(await pg.evaluate('innerWidth'))}.png")
            await pg.wait_for_timeout(120)
        await asyncio.gather(*[one(p_,s_) for p_,s_ in zip(pages,skill)]);return qs
      # challenge a friend, one module
      await A.evaluate("btFriendModal()");await A.fill('#btq','Zainab');await A.wait_for_timeout(900);await A.evaluate("BT.cfg={n:5,tpq:10,mod:'E',diff:'mixed',type:'mixed'}");await A.click('.btsrow .bt-btn');await C.wait_for_selector('.btinv',timeout=8000);chk('Endo' in await C.inner_text('.btinv'),'challenge arrives with its module');await C.screenshot(path='/tmp/bt_inv.png');await C.click('.btinv .bt-btn.y')
      qs=await battle([A,C],[1,0]);chk(all(q and q[1]=='E' for q in qs) and len(qs)==10,f'Endocrine battle played by clicks on two screens {[q and (q[0],q[1]) for q in qs]}');await A.wait_for_timeout(1500)
      chk('VICTORY' in await txt(A) and 'GOOD GAME' in await txt(C),'results on both screens');await A.screenshot(path='/tmp/bt_res.png');await C.screenshot(path='/tmp/bt_res_m.png')
      chk(await A.evaluate("App.prog.bx")>0 and await A.evaluate("BT.me.n")==1,'battle XP and rating saved')
      await A.evaluate("btRoomSend({t:'rematch'})");await C.evaluate("btRoomSend({t:'rematch'})");await A.wait_for_function("BT.screen==='live'",timeout=15000);await A.wait_for_function("BT.q",timeout=15000)
      await C.evaluate("BT.rws.close()");await C.wait_for_timeout(1500);chk(await C.evaluate("BT.screen==='live'&&!!BT.q&&!!BT.rws"),'a dropped phone rejoins the running battle')
      await battle([A,C],[0,1]);await A.wait_for_timeout(1200);chk('VICTORY' in await txt(C),'rematch finished, the other side won')
      await A.evaluate("btExit()");await C.evaluate("btExit()")
      await A.evaluate("BT.cfg={n:5,tpq:10,mod:'all',diff:'hard',type:'clinical'};btCreate(true)");await A.wait_for_function("BT.rs&&BT.rs.code");code=await A.evaluate("BT.rs.code")
      await F.evaluate(f"btJoin('{code}')");await F.wait_for_timeout(1200);chk('Second Year battle' in await F.inner_text('#toast') and await F.evaluate("BT.screen===null"),'a First Year joining by code is told to switch year')
      await C.evaluate(f"btJoin('{code}')");await A.wait_for_function("BT.rs.players.length===2");await A.screenshot(path='/tmp/bt_lobby.png');await A.evaluate("btRoomSend({t:'start'})")
      qs=await battle([A,C],[1,1]);chk(len(qs)==10 and all(q[7]==1 for q in qs) and len({q[1] for q in qs})>=1,'mixed-module clinical battle by code')
      await A.evaluate("btExit()");await A.wait_for_timeout(900)
      # admin: season for the real battle server, from the Seasons page
      ad=await mk('adm','Admin',year=1,email='abdulbethere@gmail.com',battle=True);await ad.evaluate("go('seasons')");await ad.wait_for_function("SEA.bt[1]&&SEA.bt[2]",timeout=20000)
      await ad.evaluate("SEA.sid='2027';seaRun()");await ad.wait_for_function("!SEA.busy",timeout=60000);t=await txt(ad);chk('Second Year battles: ratings saved and reset' in t and 'First Year battles: ratings saved and reset' in t,'Seasons page resets the battle ratings of both years')
      await ad.evaluate("seaLoad()");await ad.wait_for_timeout(1200);await ad.evaluate("seaOpen('2026',2,'bt')");await ad.wait_for_timeout(700);chk('Hamza Ali' in await txt(ad),'admin can open the past battle ratings');await ad.screenshot(path='/tmp/bt_admin.png',full_page=True)
      await A.evaluate("btRefresh()");await A.wait_for_timeout(900);t=await txt(A);chk('2027 session' in t and 'Your past sessions' in t and await A.evaluate("BT.me.n===0&&BT.me.rating===1200&&BT.stats.hist.length===3"),'student sees the new session, past result and old battles');await A.screenshot(path='/tmp/bt_home2.png',full_page=True)
    chk(not errs,f'no page errors {errs[:3]}');await b.close()
try:asyncio.run(main())
finally:[x.kill() for x in srv]
print(len(OK),'passed',len(BAD),'failed')
