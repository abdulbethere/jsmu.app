import shutil,os,re,json
SRC=os.environ.get('JSMU_SRC') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)));OUT=os.environ.get('JSMU_OUT') or SRC+'/deploy'
if os.path.exists(OUT):shutil.rmtree(OUT)
os.makedirs(OUT)
for d in ['img','data','js','atlas']:shutil.copytree(f'{SRC}/{d}',f'{OUT}/{d}')
shutil.copy(SRC+'/fb/firebase-adapter.js',f'{OUT}/js/firebase-adapter.js')
shutil.copy(SRC+'/fb/config.js',f'{OUT}/js/config.js')
h=open(f'{SRC}/index.html').read()
def rep(a,b,c=1):
    global h
    n=h.count(a);assert n==c,(a[:80],n);h=h.replace(a,b)
V='10.14.1'
sdk=''.join(f'<script src="https://www.gstatic.com/firebasejs/{V}/firebase-{x}-compat.js"></script>\n' for x in ['app','app-check','auth','firestore'])
rep('<script id="yearboot">',sdk+'<script src="js/config.js"></script>\n<script src="js/firebase-adapter.js"></script>\n<script id="yearboot">')
rep('<link rel="preconnect" href="https://fonts.googleapis.com">','<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://www.gstatic.com" crossorigin>\n<link rel="preconnect" href="https://firestore.googleapis.com" crossorigin>')
# --- sign-in screen
i=h.index('function vGate(){');j=h.index('\n}\n',i)+2
gate=h[i:j]
g2=re.sub(r'<a class="gbtn" href="https://claude.ai/login" target="_blank" rel="noopener">','<button class="gbtn" onclick="fbSignIn(this)">',gate)
g2=g2.replace('<span>Continue with Google</span></a>','<span>Continue with Google</span></button>')
g2=re.sub(r'\n\s*<button class="btn ghost"[^\n]*I\'ve signed in, reload</button>','',g2)
g2=g2.replace("On the sign-in page, choose <b>Continue with Google</b> and pick your Gmail account. jsmu.app never sees your password.","Google handles the sign-in, so jsmu.app never sees your password.")
assert g2!=gate and 'claude.ai' not in g2;h=h.replace(gate,g2)
# --- sign out: real sign-out
i=h.index('function signOut(){');j=h.index('function vLoadErr(){')
h=h[:i]+'''function signOut(){modal(`<h3>Sign out of jsmu.app?</h3><p>Your progress is saved to your account, so nothing is lost. Next time, sign in with the same Google account to carry on.</p><div class="row" style="justify-content:flex-end;gap:8px;flex-wrap:wrap"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn pri" onclick="doSignOut()">${ic('logout','s')}Sign out</button></div>`)}
async function doSignOut(){if(doSignOut.on)return;doSignOut.on=1;closeModal();toast('Signing out…');
  try{saveAll()}catch(e){}try{if(AN.dirty.size)anFlush()}catch(e){}try{if(fcT){clearTimeout(fcT);fcT=null;fcSave(true)}}catch(e){}
  const q=p=>Promise.resolve(p).catch(()=>{});await withTimeout(Promise.all([saveChain,memChain,AN.chain,fcChain,mineChain].map(q)),8000).catch(()=>{});
  /* clear this device, except answers and a year choice the account hasn't accepted yet: they are tied to this account and are sent at its next sign-in */
  try{Object.keys(localStorage).filter(k=>k.startsWith('pp2_')&&!/^pp2_(theme|year|yearTo|(y\\d+_)?progPend)$/.test(k)).forEach(k=>localStorage.removeItem(k))}catch(e){}
  fbSignOut()}
'''+h[j:]
# --- wording
rep("Your email is verified through your Claude sign-in. Only your name is shown to other students.","Your email is verified through your Google sign-in. Only your name is shown to other students.")
rep("Your account is verified through your Claude sign-in. Only your display name and avatar are public.","Your account is verified through your Google sign-in. Only your display name and avatar are public.")
h=h.replace("Sign in to Claude to","Sign in with Google to")
rep("AI generation runs on your own Claude account, so it needs a Claude sign-in.","AI card generation isn't available yet.")
# --- members: keep email in the private member doc
rep("App.db.doc('members/'+App.uid).set({uni,session,name,year:App.memberYear||YEAR,updatedAt:Date.now()})","App.db.doc('members/'+App.uid).set({uni,session,name,year:App.memberYear||YEAR,email:(App.me&&App.me.email)||'',updatedAt:Date.now()})")
rep("mn:String((d.data()||{}).name||'').slice(0,40),at:num((d.data()||{}).updatedAt)}));","mn:String((d.data()||{}).name||'').slice(0,40),em:String((d.data()||{}).email||'').slice(0,120),at:num((d.data()||{}).updatedAt)}));")
rep("email:(ps[x.id]&&ps[x.id].email)||''})","email:(ps[x.id]&&ps[x.id].email)||x.em||''})")
# --- leaderboard: one read of the top 100 on load, refreshed at most every 3 minutes (keeps Firestore reads low)
i=h.index('function subscribeBoard(){');j=h.index('\n}\n',i)+2
h=h[:i]+'''function subscribeBoard(force){
  if(!App.cloud)return;const now=Date.now();if(!force&&App.boardAt&&now-App.boardAt<180000)return;App.boardAt=now;
  const t=setTimeout(()=>{if(App.boardState==='loading'){App.boardState='slow';if(['dash','board'].includes(S.view))render()}},10000);
  App.db.collection('profiles').orderBy('xp','desc').limit(100).get().then(s=>{clearTimeout(t);
    App.board=s.docs.map(d=>({id:d.id,...cleanProfile(d.data())})).filter(x=>x.name&&!lbHidden(x.id));App.boardState='ok';
    if(['dash','board'].includes(S.view))render();
  },e=>{clearTimeout(t);if(!App.board.length)App.boardState='err';if(['dash','board'].includes(S.view))render()});
}'''+h[j:]
rep("function go(v){","function go(v){if((v==='board'||v==='dash')&&App.cloud)subscribeBoard();",1)
# after saving, refresh own leaderboard row locally
rep("function saveAll(){\n  if(!App.profile)return;\n  Object.assign(App.profile,{xp:calcXp(),correct:App.prog.correct,attempted:App.prog.attempted,ospe:ospeSum(),streak:App.prog.streak.count});",
"function saveAll(){\n  if(!App.profile)return;\n  Object.assign(App.profile,{xp:calcXp(),correct:App.prog.correct,attempted:App.prog.attempted,ospe:ospeSum(),streak:App.prog.streak.count});\n  if(App.cloud&&App.uid){const me={id:App.uid,...cleanProfile(profileDoc())};const i=App.board.findIndex(b=>b.id===App.uid);if(i>=0)App.board[i]=me;else App.board.push(me);App.board.sort((a,b)=>b.xp-a.xp)}")
rep('<p class="cp">© ${new Date().getFullYear()} jsmu.app</p></footer>`;','<p class="cp">© ${new Date().getFullYear()} jsmu.app · <a href="/privacy.html">Privacy</a></p></footer>`;')
# --- link previews, icons and install metadata
for f in ['og.jpg','icon-192.png','icon-512.png']:shutil.copy(SRC+'/brand/'+f,f'{OUT}/'+f)
shutil.copy(SRC+'/brand/icon-180.png',f'{OUT}/apple-touch-icon.png');shutil.copy(SRC+'/brand/icon-32.png',f'{OUT}/favicon-32.png')
json.dump({"name":"jsmu.app","short_name":"jsmu.app","description":"Past-paper MCQs, OSPE stations, flashcards and high-yield notes for JSMU first to final year MBBS.","start_url":"/","scope":"/","display":"standalone","background_color":"#FBF7F1","theme_color":"#3E1726","icons":[{"src":"/icon-192.png","sizes":"192x192","type":"image/png"},{"src":"/icon-512.png","sizes":"512x512","type":"image/png"},{"src":"/icon-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]},open(f'{OUT}/site.webmanifest','w'))
D='All in one app made for JSMU exams: past-paper MCQs, OSPE stations, flashcards, high-yield notes and analytics.'
OGD='All in one app made for JSMU exams.'
meta=f'''<meta name="description" content="{D}">
<link rel="canonical" href="https://jsmu.app/">
<meta name="theme-color" content="#FBF7F1" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1D1418" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="apple-mobile-web-app-title" content="jsmu.app">
<meta name="application-name" content="jsmu.app">
<meta property="og:type" content="website">
<meta property="og:site_name" content="jsmu.app">
<meta property="og:url" content="https://jsmu.app/">
<meta property="og:title" content="jsmu.app · prof szn">
<meta property="og:description" content="{OGD}">
<meta property="og:image" content="https://jsmu.app/og.jpg">
<meta property="og:image:secure_url" content="https://jsmu.app/og.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="jsmu.app: Ace your prof exams. All in one app made for JSMU exams.">
<meta property="og:locale" content="en_GB">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="jsmu.app · prof szn">
<meta name="twitter:description" content="{OGD}">
<meta name="twitter:image" content="https://jsmu.app/og.jpg">
'''
h=h.replace('<title>',meta+'<title>',1)
# --- file count: the host's upload page takes at most 1,000 files, so small files that are used together are joined
import hashlib,json,time,glob,base64
# pictures that no page uses are left out
_txt='\n'.join([h]+[open(f,encoding='utf-8').read() for f in glob.glob(OUT+'/data/*.js')+glob.glob(OUT+'/data/y*/*.js')+glob.glob(OUT+'/atlas/*.js*')])
_use=set(re.findall(r'[A-Za-z0-9_./\-]+',_txt));_use|={re.sub(r'^(?:\./|/)?img/(?:ospe|notes)/','',u) for u in _use};_use|={u[:-4] for u in _use if u.endswith('.jpg')}
_rel=lambda f:os.path.relpath(f,OUT)
for f in glob.glob(OUT+'/img/ospe/**/*.jpg',recursive=True):
    if _rel(f)[9:-4] not in _use:os.remove(f)
# lecture slides (6 to a file) and labelled reference pictures (5 to a file): see PICTURES IN PACKS in index.html
_lb=sorted((_rel(f) for f in glob.glob(OUT+'/img/notes/lb/*.jpg')),key=lambda f:[int(x) if x.isdigit() else x for x in re.split(r'(\d+)',f)])
_grp={};[_grp.setdefault(re.match(r'.*/(L\d+)',f).group(1),[]).append(f) for f in _lb]
_packs=[g[i:i+6] for g in _grp.values() for i in range(0,len(g),6)]
_od={f:open(f,encoding='utf-8').read() for f in sorted(glob.glob(OUT+'/data/y*/ospe.js'))}
_ref=[r for t in _od.values() for r in dict.fromkeys(re.findall(r'"ref":"([^"]+_L)"',t))]
_ref=[r for r in dict.fromkeys(_ref) if not any(re.search(r'"(?:img|photo)":"'+re.escape(r)+'"',t) for t in _od.values()) and f"'{r}'" not in h and f'"{r}"' not in h]
_packs+=[[f'img/ospe/{r}.jpg' for r in _ref[i:i+5]] for i in range(0,len(_ref),5)]
os.makedirs(OUT+'/img/pk');_pk={};_ph=hashlib.md5()
for n,g in enumerate(_packs):
    b=json.dumps({f:'data:image/jpeg;base64,'+base64.b64encode(open(f'{OUT}/{f}','rb').read()).decode() for f in g});_ph.update(b.encode())
    open(f'{OUT}/img/pk/{n}.json','w').write(b)
    for f in g:_pk[f]=f'pk:{n}|{f}';os.remove(f'{OUT}/{f}')
for f in ['data/notes.js','data/fc_clin.js']:
    t=open(f'{OUT}/{f}',encoding='utf-8').read()
    t=re.sub(r'src=\\"(img/notes/lb/[^"\\]+)\\"',lambda m:f'src=\\"data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==\\" data-pk=\\"{_pk[m[1]][3:]}\\"',t)
    t=re.sub(r'"(img/notes/lb/[^"\\]+)"',lambda m:f'"{_pk[m[1]]}"',t);assert not re.search(r'(?<![|])img/notes/lb/',t),f
    open(f'{OUT}/{f}','w',encoding='utf-8').write(t)
for f,t in _od.items():
    open(f,'w',encoding='utf-8').write(re.sub(r'"ref":"([^"]+)"',lambda m:f'"ref":"{_pk["img/ospe/"+m[1]+".jpg"]}"' if f'img/ospe/{m[1]}.jpg' in _pk else m[0],t))
h=h.replace('<script id="yearboot">',f'<script>window.JSMU_PKV="{_ph.hexdigest()[:10]}"</script>\n<script id="yearboot">',1)
# Final Year question text: 100 questions to a file
_q={};[_q.update(json.load(open(f,encoding='utf-8'))) for f in glob.glob(OUT+'/data/y5/q/*.json')];shutil.rmtree(OUT+'/data/y5/q');os.makedirs(OUT+'/data/y5/q');_g={}
for i,t in _q.items():_g.setdefault((int(i)-500001)//100,{})[i]=t
for k,t in _g.items():json.dump(t,open(f'{OUT}/data/y5/q/{k}.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
t=open(OUT+'/data/y5/index.js',encoding='utf-8').read();assert t.count('"size":25,')==1;open(OUT+'/data/y5/index.js','w',encoding='utf-8').write(re.sub(r'("size":)25(,"v":"\w+)',r'\g<1>100\2b',t,count=1))
# --- safe updates: cache-busted file names + version check
shutil.copy(SRC+'/fb/update.js',f'{OUT}/js/update.js')
def hv(path):return hashlib.md5(open(path,'rb').read()).hexdigest()[:10]
for fpath in re.findall(r'<script src="((?:data|js)/[^"?]+\.js)"></script>',h):
    h=h.replace(f'<script src="{fpath}"></script>',f'<script src="{fpath}?v={hv(OUT+"/"+fpath)}"></script>')
# year content files are loaded by the yearboot script: give them version hashes too
_yj=re.search(r'window\.JSMU_YEARS=(\{.*?\});',h).group(1).replace("'",'"')
_yf=sorted({f for fs in json.loads(re.sub(r'([{,])(\d+):',r'\1"\2":',_yj)).values() for f in fs})
h=h.replace('<script id="yearboot">','<script>window.JSMU_V='+json.dumps({f:hv(OUT+'/'+f) for f in _yf})+'</script>\n<script id="yearboot">',1)
build=hashlib.md5(h.encode()).hexdigest()[:12]
h=h.replace('<script src="js/config.js','<script>window.JSMU_BUILD="'+build+'"</script>\n<script src="js/config.js',1)
h=h.replace('</body>','<script src="js/update.js?v='+hv(OUT+'/js/update.js')+'"></script>\n</body>',1)
h=h.replace('</style>','#updbar{position:fixed;left:50%;bottom:calc(84px + env(safe-area-inset-bottom));transform:translateX(-50%);z-index:9998;display:flex;align-items:center;gap:12px;padding:10px 12px 10px 16px;border-radius:14px;background:var(--tx);color:var(--bg);font-size:14px;box-shadow:0 10px 30px -10px rgba(0,0,0,.45);max-width:calc(100vw - 24px)}#updbar button{border:0;border-radius:10px;padding:8px 14px;font:inherit;font-weight:700;background:var(--g);color:#fff;cursor:pointer}@media(min-width:900px){#updbar{bottom:24px}}\n</style>',1)
json.dump({'build':build,'at':int(time.time())},open(f'{OUT}/version.json','w'))
open(f'{OUT}/index.html','w').write(h)
print('build',build)
for f in ['privacy.html','_headers']:
    if os.path.exists(SRC+'/fb/'+f):shutil.copy(SRC+'/fb/'+f,f'{OUT}/'+f)
print('index ok',len(h))
# Battle Mode question bank (served for the battle server; same questions as data/mcqs.js)
import subprocess as _sp
_sp.run(['node',SRC+'/battle/build_bank.js',f'{OUT}/data/battle-bank.json'],check=True,cwd=SRC+'/battle')
print('battle bank',os.path.getsize(f'{OUT}/data/battle-bank.json'))
_n=sum(len(f) for _,_,f in os.walk(OUT));print('files',_n,'| packs',len(_packs));assert _n<1000,'too many files for the upload page'
