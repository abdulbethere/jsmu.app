"""Playable preview of a deploy zip, for a private Artifact. Usage: python3 tools/make_preview.py <deploy.zip> <new output folder>

Same pages, code, questions and images as the zip. Only the outside services are swapped, because an Artifact cannot reach them:
sign-in and the database become fb/mockfb.js (a local account kept in this browser), so nothing touches the live site or its data.
The study images are bundled into packs of about 1.5 MB, so the Artifact stays under its file limits.
Battle Mode runs the real server code inside the page (tools/preview_battle.js) against sample classmates; Study Rooms need the live server.
Needs sql-asm.js from the npm package sql.js: set SQLJS to its path."""
import sys,os,re,zipfile
Z,OUT=sys.argv[1:3];ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(OUT)  # must be new
SKIP={'_headers','version.json','site.webmanifest','og.jpg','icon-192.png','icon-512.png','apple-touch-icon.png','favicon-32.png','js/config.js','js/update.js'}
with zipfile.ZipFile(Z) as z:
    for n in z.namelist():
        if n not in SKIP: z.extract(n,OUT)
def edit(f,subs):
    p=f'{OUT}/{f}';s=open(p).read()
    for a,b,c in subs:
        s,n=re.subn(a,b if callable(b) else lambda m:m.expand(b),s,flags=re.S);assert n==c or (c<0 and n),(f,a,n)
    open(p,'w').write(s)
edit('index.html',[
  (r'<script src="https://www\.gstatic\.com/firebasejs/10[^>]*app-compat\.js"></script>','<script src="js/preview-account.js"></script>',1),
  (r'<script src="https://www\.gstatic\.com/firebasejs/[^>]*></script>\n','',3),
  (r'<link rel="(canonical|manifest|apple-touch-icon)"[^>]*>\n','',3),
  (r'<link rel="icon" type="image/png"[^>]*>\n','',1),
  (r'<link rel="preconnect" href="https://(www\.gstatic|firestore)[^>]*>\n?','',2),
  (r'<meta (property="og:|name="twitter:|name="description")[^>]*>\n','',-1),
  (r'<title>[^<]*prof szn</title>','<title>jsmu.app 2027 session preview</title>\n<meta name="claude:search" content="Playable private preview of the jsmu.app student site for the 2027 session: First and Second Year leaderboards that restart each session with the old standings archived, an admin Seasons page, and Second Year Battle Mode against sample classmates. Sign in with the preview account. Cream and maroon exam practice app.">',1),
  (r'<script src="js/update\.js[^>]*></script>\n','',1),
  (r'\?v=[0-9a-f]{10}"','"',-1),(r'window\.JSMU_V=\{[^}]*\}','window.JSMU_V={}',1),
  (r'window\.claude\b','window.jsmuHost',-1),(r'(?<![\w.])claude\.use\b','jsmuHost.use',-1),
  (r'href="/privacy\.html"','href="privacy.html"',1)])
edit('js/firebase-adapter.js',[(r'window\.claude=','window.jsmuHost=',1)])
edit('privacy.html',[(r'href="/"','href="index.html"',1)])
m=open(ROOT+'/fb/mockfb.js').read()
assert 'Ayesha Khan' in m
m=m.replace('Ayesha Khan','Preview Student').replace('ayesha@gmail.com','preview@example.com')
open(f'{OUT}/js/preview-account.js','w').write('/* Preview only: a local account and database in this browser, in place of Google sign-in and Firestore. */\n'+m)
open(f'{OUT}/js/config.js','w').write('/* Preview settings: no live services. */\nwindow.JSMU_FIREBASE_CONFIG={};window.JSMU_OWNER_EMAILS=["preview@example.com"];window.JSMU_BATTLE_URL="wss://preview.invalid";window.JSMU_SPECIAL_AV={};window.JSMU_APPCHECK_SITE_KEY="";\n')
# --- sample students (made up) and a local account that has used both years, so the season reset and battles can be tried
import random,json
R=random.Random(7);FN='Hira Zainab Bilal Umar Mahnoor Saad Areeba Hamza Laiba Taha Noor Usman Iqra Danish Sana Fahad Maryam Ali Rabia Hassan Eman Zara Talha Amna Yusuf Anum Kashif Dua Salman Hafsa Ibrahim Mishal Adeel Komal Rayyan Sidra Owais Alina Shayan Fatima Junaid Aiman Moiz Nimra Basit Warda Haris Saba'.split()
AV=['🧠','🫀','🦴','🔬','🩺','📚','🧬','💊'];FS={};ST={}
row=lambda n,a,xp:{'name':n,'avatar':a,'color':'#783C50','college':'','batch':'','bio':'','xp':xp,'correct':xp//11,'attempted':xp//7,'ospe':xp//300,'streak':R.randint(0,9)}
for y,c in [(1,'profiles'),(2,'profiles_y2')]:
    ns=FN[:24] if y==1 else FN[24:];ST[y]=[]
    for i,n in enumerate(ns):
        u=f'sample{y}{i:02d}';a=R.choice(AV);FS[f'{c}/{u}']=row(n+' (sample)',a,6200-i*230-R.randint(0,90));ST[y].append([n+' (sample)',a,round(.9-i*.05,2),u])
    FS[f'{c}/g123']=row('Preview Student','📚',2400);ST[y]=ST[y][:8]
PR=lambda b:{'correct':200,'attempted':330,'ospeV':2,'sx':200,'bx':200,'wrong':[],'stats':{},'hist':[],'streak':{'last':'','count':3},'bmq':b}
FS['data/users/g123/progress']=PR([1,2,3]);FS['data/users/g123/y2_progress']=PR([200001,200002,200003])
FS['members/g123']={'uni':'Jinnah Sindh Medical University (JSMU)','session':'2025–2030','name':'Preview Student','year':2}
open(f'{OUT}/js/preview-account.js','a').write(f'''
if(!localStorage.getItem('FSDB'))localStorage.setItem('FSDB',JSON.stringify({json.dumps(FS,ensure_ascii=False)}));
if(!localStorage.getItem('jsmu_igpop'))localStorage.setItem('jsmu_igpop','{{"t":4e12,"f":1}}');
window.PREVIEW_STUDENTS={json.dumps(ST,ensure_ascii=False)};
window.confirm=()=>true;  // the Artifact frame has no confirm box
function previewReset(){{localStorage.clear();sessionStorage.clear();location.reload()}}
addEventListener('DOMContentLoaded',()=>{{window.seaCsv=()=>toast('The CSV download works on the live site')}});
''')
# --- Battle Mode: the real server code in the page
w=open(ROOT+'/battle/src/worker.js').read()
for a,b in [(r"import \{ DurableObject \}[^\n]*\n",''),(r"export \{ SHub[^\n]*\n",''),(r'export default \{','const WORKER = {'),(r'export (class|function)',r'\1'),(r"const ADMINS = \[[^\]]*\]","const ADMINS = ['preview@example.com']"),(r"const SPECIAL_AV = \{[^}]*\}",'const SPECIAL_AV = {}'),(r"FB_API_KEY = '[^']*'","FB_API_KEY = ''")]:
    w,n=re.subn(a,b,w);assert n,a
t=open(ROOT+'/tools/preview_battle.js').read();assert t.count('/*WORKER*/')==1
open(f'{OUT}/js/preview-battle.js','w').write(t.replace('/*WORKER*/',w));import shutil;shutil.copy(os.environ['SQLJS'],f'{OUT}/js/sql-asm.js')
BAR='''<div id="pvbar" style="display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center;justify-content:center;padding:7px 12px;background:#3d1524;color:#fff;font:13px/1.4 system-ui,sans-serif;position:relative;z-index:5"><span>Preview with sample students</span><button onclick="go('seasons')" style="all:unset;cursor:pointer;text-decoration:underline;padding:4px 0">Seasons page</button><button onclick="go('battle')" style="all:unset;cursor:pointer;text-decoration:underline;padding:4px 0">Battle Mode</button><button onclick="previewReset()" style="all:unset;cursor:pointer;text-decoration:underline;padding:4px 0">Start over</button></div>'''
edit('index.html',[(r'<body>\n',lambda m:'<body>\n'+BAR+'\n',1),(r'<script src="js/preview-account\.js"></script>','<script src="js/preview-account.js"></script>\n<script src="js/preview-battle.js"></script>',1)])
# --- study images: packs + a small loader that fills in each picture when it is first shown
import json,glob,shutil,base64
ix={};pk=[{}];size=0
for f in sorted(glob.glob(f'{OUT}/img/notes/**/*.jpg',recursive=True)+glob.glob(f'{OUT}/img/ospe/**/*.jpg',recursive=True)):
    b=open(f,'rb').read();n=os.path.relpath(f,OUT)
    if size+len(b)>1500000: pk.append({});size=0
    pk[-1][n]='data:image/jpeg;base64,'+base64.b64encode(b).decode();ix[n]=len(pk)-1;size+=len(b)
for k,d in enumerate(pk): json.dump(d,open(f'{OUT}/img/pack{k}.json','w'),indent=0)
for d in ['notes','ospe']: shutil.rmtree(f'{OUT}/img/{d}')
open(f'{OUT}/js/preview-images.js','w').write('/* Preview only: study images are data URIs in img/pack*.json, loaded when a picture is first shown. */\n(function(){var IX='+json.dumps(ix,separators=(',',':'))+''',P={};
function url(n){var k=IX[n];return (P[k]||(P[k]=fetch('img/pack'+k+'.json').then(function(r){if(!r.ok)throw new Error('pack '+r.status);return r.json()}))).then(function(d){return d[n]})}
window.addEventListener('error',function(e){var t=e.target;if(!t||t.tagName!=='IMG')return;var n=(t.getAttribute('src')||'').split('?')[0];if(IX[n]===undefined)return;e.stopImmediatePropagation();
  url(n).then(function(u){if((t.getAttribute('src')||'').split('?')[0]===n)t.src=u}).catch(function(x){console.error(x)})},true)})();
''')
# --- 3D atlas models as JSON (base64), because binary files may not load inside an Artifact
for n in ['arm','leg']:
    b=open(f'{OUT}/atlas/{n}.bin','rb').read();json.dump([base64.b64encode(b).decode()],open(f'{OUT}/atlas/{n}.json','w'));os.remove(f'{OUT}/atlas/{n}.bin')
edit('atlas/atlas.js',[(r"upper:'arm\.bin',lower:'leg\.bin'","upper:'arm.json',lower:'leg.json'",1),
  (r"(async function getBin\(limb,onp\)\{\n.*?throw new Error\('http '\+r\.status\);)",r"\1{const b=Uint8Array.from(atob((await r.json())[0]),c=>c.charCodeAt(0));onp(1);return b}",1)])
edit('index.html',[(r'<script src="js/preview-account\.js">','<script src="js/preview-images.js"></script>\n<script src="js/preview-account.js">',1)])
# --- Final Year question text: 10 of the site's small files in each, to stay under the Artifact's file count
q=f'{OUT}/data/y5/q';d={}
for f in glob.glob(q+'/*.json'): d.update(json.load(open(f)))
shutil.rmtree(q);os.makedirs(q);pk5={}
for i,t in d.items(): pk5.setdefault((int(i)-500001)//250,{})[i]=t
for k,t in pk5.items(): json.dump(t,open(f'{q}/{k}.json','w'),ensure_ascii=False,indent=0)
edit('data/y5/index.js',[(r'"size":100,','"size":250,',1)])
edit('index.html',[(r"\+k\+'\.json\?v='\+TX\.v","+k+'.json'",1)])
print(len(d),'Final Year questions in',len(pk5),'files')
print(len(ix),'images in',len(pk),'packs')
print(sum(len(f) for _,_,f in os.walk(OUT)),'files')
