import asyncio,json,subprocess,time
from playwright.async_api import async_playwright
MOCK=open('/home/claude/fb/mockfb.js').read()
srv=subprocess.Popen(['python3','-m','http.server','8767','-d','/home/claude/deploy'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
SEEDDB={'profiles/g1':{'name':'Hamza','xp':500,'attempted':40,'correct':30},'members/g1':{'uni':'Jinnah Sindh Medical University (JSMU)','session':'2025–2030','email':'h@gmail.com'},
 'data/users/g1/progress':{'stats':{'1':[1,1],'2':[0,1],'3':[1,2]},'attempted':40,'correct':30,'wrong':[2],'hist':[],'ospeBest':{'3':4},'sylList':['F_0_0'],'streak':{'count':5,'last':'2026-11-23'}},
 'data/users/g1/fc':{'st':{'c_1':{'_a':[2,3,5,1,1795000000000,1795000000000,4,0]}},'hist':[],'log':{}}}
def init(fail):
  return ("if(!sessionStorage.getItem('s')){sessionStorage.setItem('s',1);localStorage.clear();localStorage.setItem('MOCKAUTH',JSON.stringify({uid:'g1',displayName:'Hamza',email:'h@gmail.com',emailVerified:true}));localStorage.setItem('FSDB',%s)}window.__failGet=%s;"%(json.dumps(json.dumps(SEEDDB)),json.dumps(fail)))
async def case(b,name,fail,act):
  ctx=await b.new_context(viewport={'width':390,'height':844})
  await ctx.route('https://www.gstatic.com/firebasejs/**',lambda r:r.fulfill(status=200,content_type='application/javascript',body=MOCK if 'app-compat' in r.request.url else ''))
  await ctx.route('https://fonts.googleapis.com/**',lambda r:r.fulfill(status=200,content_type='text/css',body=''))
  await ctx.add_init_script(init(fail))
  pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:150]))
  await pg.goto('http://localhost:8767/');await pg.wait_for_timeout(act.get('wait',3000))
  r={'view':await pg.evaluate('S.view')}
  if act.get('play'):
    await pg.evaluate("try{startQuiz(MCQS.slice(10,13).map(q=>q.id),'practice');for(let i=0;i<3;i++){S.quiz.i=i;pick(S.quiz.qs[i].ans)}finishQuiz()}catch(e){window.__e=String(e)}")
    await pg.evaluate("try{go('flash');fsStart('random',fcAll().map(c=>c.id).slice(0,5))}catch(e){}");await pg.wait_for_timeout(300)
    r['flash_view']=await pg.evaluate('S.view')
    await pg.evaluate("try{fcRate(fcAll()[3].id,3,'daily')}catch(e){}")
    await pg.wait_for_timeout(act.get('after',3000))
  fs=await pg.evaluate("JSON.parse(localStorage.getItem('FSDB'))")
  g=fs.get('data/users/g1/progress',{});f=fs.get('data/users/g1/fc',{})
  r['cloud_prog_attempted']=g.get('attempted');r['cloud_stats_n']=len(g.get('stats',{}));r['cloud_fc_cards']=len(f.get('st',{}))
  r['FC.bad']=await pg.evaluate('typeof FC!=="undefined"&&FC.bad')
  if act.get('shot'):await pg.screenshot(path=act['shot'])
  print(name,json.dumps(r),errs[:3]);await ctx.close()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    await case(b,'progress read always fails',{'re':'progress$','n':-1},{'wait':12000,'shot':'/tmp/loaderr.png'})
    await case(b,'progress fails twice then works',{'re':'progress$','n':2},{'wait':9000,'play':1})
    await case(b,'flashcards read fails then recovers',{'re':'/fc$','n':1},{'wait':3000,'play':1,'after':12000})
    await case(b,'normal',{},{'wait':3000,'play':1})
    await b.close()
asyncio.run(main());srv.terminate()
