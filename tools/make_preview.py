"""Playable preview of a deploy zip, for a private Artifact. Usage: python3 tools/make_preview.py <deploy.zip> <new output folder>

Same pages, code, questions and images as the zip. Only the outside services are swapped, because an Artifact cannot reach them:
sign-in and the database become fb/mockfb.js (a local account kept in this browser), so nothing touches the live site or its data.
The study images are bundled into packs of about 1.5 MB, so the Artifact stays under its file limits.
Study Rooms and Battle Mode need the live server and stay offline in the preview."""
import sys,os,re,zipfile
Z,OUT=sys.argv[1:3];ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(OUT)  # must be new
SKIP={'_headers','version.json','site.webmanifest','og.jpg','icon-192.png','icon-512.png','apple-touch-icon.png','favicon-32.png','data/battle-bank.json','js/config.js','js/update.js'}
with zipfile.ZipFile(Z) as z:
    for n in z.namelist():
        if n not in SKIP: z.extract(n,OUT)
def edit(f,subs):
    p=f'{OUT}/{f}';s=open(p).read()
    for a,b,c in subs:
        s,n=re.subn(a,lambda m:m.expand(b),s,flags=re.S);assert n==c or (c<0 and n),(f,a,n)
    open(p,'w').write(s)
edit('index.html',[
  (r'<script src="https://www\.gstatic\.com/firebasejs/10[^>]*app-compat\.js"></script>','<script src="js/preview-account.js"></script>',1),
  (r'<script src="https://www\.gstatic\.com/firebasejs/[^>]*></script>\n','',3),
  (r'<link rel="(canonical|manifest|apple-touch-icon)"[^>]*>\n','',3),
  (r'<link rel="icon" type="image/png"[^>]*>\n','',1),
  (r'<link rel="preconnect" href="https://(www\.gstatic|firestore)[^>]*>\n?','',2),
  (r'<meta (property="og:|name="twitter:|name="description")[^>]*>\n','',-1),
  (r'<title>[^<]*prof szn</title>','<title>jsmu.app Fourth Year preview</title>\n<meta name="claude:search" content="Playable private preview of the jsmu.app student site before launch, including Fourth Year MBBS. Sign in with the preview account, choose a year, practise past-paper MCQs with explanations, take mock exams and track progress. Cream and maroon exam practice app.">',1),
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
open(f'{OUT}/js/config.js','w').write('/* Preview settings: no live services. */\nwindow.JSMU_FIREBASE_CONFIG={};window.JSMU_OWNER_EMAILS=[];window.JSMU_BATTLE_URL="wss://preview.invalid";window.JSMU_SPECIAL_AV={};window.JSMU_APPCHECK_SITE_KEY="";\n')
# --- study images: packs + a small loader that fills in each picture when it is first shown
import json,glob,shutil
ix={};buf=b'';k=0
def flush():
    global buf,k
    if buf: open(f'{OUT}/img/pack{k}.bin','wb').write(buf);k+=1;buf=b''
for f in sorted(glob.glob(f'{OUT}/img/notes/**/*.jpg',recursive=True)+glob.glob(f'{OUT}/img/ospe/**/*.jpg',recursive=True)):
    b=open(f,'rb').read()
    if len(buf)+len(b)>1500000: flush()
    ix[os.path.relpath(f,OUT)]=[k,len(buf),len(b)];buf+=b
flush()
for d in ['notes','ospe']: shutil.rmtree(f'{OUT}/img/{d}')
open(f'{OUT}/js/preview-images.js','w').write('/* Preview only: study images are served from bundled packs. */\n(function(){var IX='+json.dumps(ix,separators=(',',':'))+''',P={},U={};
function url(n){return U[n]||(U[n]=(P[IX[n][0]]||(P[IX[n][0]]=fetch('img/pack'+IX[n][0]+'.bin').then(function(r){if(!r.ok)throw new Error('pack '+r.status);return r.arrayBuffer()}))).then(function(b){return URL.createObjectURL(new Blob([b.slice(IX[n][1],IX[n][1]+IX[n][2])],{type:'image/jpeg'}))}))}
window.addEventListener('error',function(e){var t=e.target;if(!t||t.tagName!=='IMG')return;var n=(t.getAttribute('src')||'').split('?')[0];if(!IX[n])return;e.stopImmediatePropagation();
  url(n).then(function(u){if((t.getAttribute('src')||'').split('?')[0]===n)t.src=u}).catch(function(x){console.error(x)})},true)})();
''')
edit('index.html',[(r'<script src="js/preview-account\.js">','<script src="js/preview-images.js"></script>\n<script src="js/preview-account.js">',1)])
print(len(ix),'images in',k,'packs')
print(sum(len(f) for _,_,f in os.walk(OUT)),'files')
