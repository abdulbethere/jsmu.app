"""Build data/y5/ospe.js (Final Year OSPE stations). Usage: python3 tools/build_y5_ospe.py

tools/y5_ospe/<module>.txt  the stations. One station:
    @key|Subject|Neutral title|U, O or UO (unobserved, observed)|search words (not used here)
    >stem                                 {text used with the image|text used without it}
    R1|question|answer                    R = recalled from an exam, P = practice question added by us; digit = marks
    RM4|prompt|left=right;left=right      matching question
tools/y5_ospe/seen.txt      key|batch: date, shift; date, shift|batch ...   (the exams a station was reported in)
tools/y5_ospe/images.txt    where each image comes from, its crop, credit and licence
img/ospe/y5/<key>.jpg       the image, when the station has one 
A station's id is its place in tools/y5_ospe_order.json and is saved in students' history, so that list is append-only.
"""
import json,os,re,html
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);D=os.path.join(HERE,'y5_ospe');ORD=os.path.join(HERE,'y5_ospe_order.json')
MODS='MSC'
SUBJS=set(json.loads(re.search(r'5:\{.*?subjs:(\[.*?\])',open(os.path.join(ROOT,'index.html'),encoding='utf-8').read(),re.S)[1].replace("'",'"')))
e=lambda s:html.escape(s.strip(),quote=False)
st={}
for m in MODS:
    for ln in open(os.path.join(D,m+'.txt'),encoding='utf-8'):
        ln=ln.rstrip('\n')
        if not ln.strip():continue
        if ln[0]=='@':
            p=ln[1:].split('|');k=p[0];assert k not in st,k
            s=st[k]={'mod':m,'subj':p[1],'title':e(p[2]),'kind':p[3],'stem':'','qs':[]};assert s['subj'] in SUBJS and s['kind'] in('U','O','UO'),(k,p)
        elif ln[0]=='>':s['stem']=e(ln[1:])
        else:
            a,q,t=ln.split('|',2);x=re.fullmatch(r'([RP])(M?)(\d+)',a);assert x,(k,ln)
            if x[2]:
                pr=[[e(v) for v in y.split('=',1)] for y in t.split(';')];assert len(pr)>1 and all(len(y)==2 and all(y) for y in pr),(k,ln)
                s['qs'].append([e(q),'',int(x[3]),x[1],pr])
            else:assert t.strip(),(k,ln);s['qs'].append([e(q),e(t),int(x[3]),x[1]])
for ln in open(os.path.join(D,'seen.txt'),encoding='utf-8'):
    k,*b=ln.rstrip('\n').split('|');b=[x for x in b if x]
    if b:st[k]['seen']=[[y.strip() for y in x.split(':',1)] for x in b]
cr={}
for ln in open(os.path.join(D,'images.txt'),encoding='utf-8'):
    if ln.strip() and ln[0]!='#':
        k,pm,u,c,who,lic=[x.strip() for x in ln.split(' | ')];cr.setdefault(k,[]).append([e(who),pm,lic,int(c!='full')])
order=json.load(open(ORD)) if os.path.exists(ORD) else [];assert all(k in st for k in order),'a station was removed: hide it in the admin page instead'
order+=[k for k in st if k not in order];json.dump(order,open(ORD,'w'),indent=0)
out=[];img=0
for k in order:
    s=st[k];assert s['stem'] and s['qs'],k
    f=os.path.join(ROOT,'img','ospe','y5',k+'.jpg');has=os.path.exists(f)
    s['stem']=re.sub(r'\{([^{}|]*)\|([^{}|]*)\}',lambda m:m[1 if has else 2],s['stem']).strip();assert '{' not in s['stem'],k
    if has:assert k in cr,k;s['img']='y5/'+k;s['w']=Image.open(f).size[0];s['cr']=cr.get(k,[]);img+=1
    else:
        assert k not in cr,k
        assert not re.search(r'\b(is|are|was|has the \w+) shown\b|\bpicture\b|\bpictures\b|X-ray shows',s['stem']),(k,s['stem'])
    out.append(s)
pre=os.path.join(ROOT,'img','ospe','y5');assert {x[:-4] for x in os.listdir(pre)}<=set(st)
with open(os.path.join(ROOT,'data','y5','ospe.js'),'w',encoding='utf-8') as f:
    f.write('/* jsmu.app FINAL YEAR OSPE stations (append-only order). Built by tools/build_y5_ospe.py. */\nconst OSPE_DATA='+json.dumps(out,ensure_ascii=False,separators=(',',':'))+';\n')
n=lambda f:sum(1 for s in out if f(s))
print(len(out),'stations,',sum(len(s['qs']) for s in out),'questions,',img,'with images,',n(lambda s:not any(q[3]=='R' for q in s['qs'])),'practice only,',n(lambda s:'seen' not in s),'without a known exam')
print({k:n(lambda s:s['mod']==k) for k in MODS},'2+ exams:',n(lambda s:len({b[0].replace(' retake','') for b in s.get('seen',[])})>=2))
