"""Stations that were already on the site: First Year 0-65 (kept in index.html) and Third Year 0-86 (tools/ospe_db/y3_first87.json).
Their ids, order and marks never change, because students' best scores are saved against them. This adds the subject, the exams they
were asked in, and turns short answers and "A: x. B: y" answers into questions the site can mark."""
import json,os,re
D=os.path.dirname(os.path.abspath(__file__))
def seen(dg,rx,p):
    o={}
    for b,d,pp,k,ts in dg:
        if pp in('*',p) and any(re.search(rx,t,re.I) for t in ts):o.setdefault(b,[]).append(d)
    return [[b,'; '.join(dict.fromkeys(v))] for b,v in sorted(o.items(),key=lambda x:(-int(x[0][6:8]),x[0]))]
def auto(q):
    """[question, answer, marks] -> the same question as an interactive one, when its answer is short or a list of labels"""
    a,kx=(q[1].split('<div class="kx">')+[''])[:2];a=a.strip();kx=kx.replace('</div>','').strip()
    L=re.findall(r'(?:^|\. )([A-H]|\d): ([^.:]+)',a)
    if len(L)>1 and len({x[1].strip() for x in L})==len(L):return [q[0]+': match each letter with its name',kx,q[2],None,[[x,y.strip()] for x,y in L],{'t':'match','d':[]}]
    core=re.sub(r'\s*\([^)]*\)','',a).strip().rstrip('.');al=[x.strip() for x in re.findall(r'\(([^)]*)\)',a) if 2<len(x)<40]
    if len(core.split())<=4 and len(core)>2 and not re.search(r'[;,:/+]| — | and | or |≥|≤',core) and not re.match(r'(Why|How|Describe|Give|Which cells|Name (two|three|the [a-z]+s\b))',q[0]):
        return [q[0],kx or (a if a!=core else ''),q[2],None,None,{'t':'fill','a':[core]+al}]
def Y1OLD(dg):
    B24=lambda n:[['Batch 24',f'Annual 2019, station {n}']];RT=[['Batch 29 retake','26 Feb']]
    P=json.load(open(D+'/y1_first66.json'));o={}
    SJ={'Biochemistry':[5,6,7,8,9,10,53,54,56,58,60],'Embryology':[4,13,15,55,61,63],'Physiology':[62,64]}
    st24={53:1,54:2,55:3,56:4,57:5,58:6,59:8,60:10,61:13,62:15}
    rx={0:'areolar',1:'transitional',2:'gland',3:'cartilage',5:'benedict|carbohydrate tests',7:'protein tests',8:'protein tests|amino acid tests',11:'keratinised',12:'adipo',13:'fertilisation',15:'embryo',19:'bone cells',21:'pseudostratified'}
    for s in P:
        i=s['id'];u={'set':{},'q':{}}
        for k,v in SJ.items():
            if i in v:u['set']['subj']=k
        sn=B24(st24[i]) if i in st24 else B24('not known') if 53<=i<=65 else RT if i in(15,18,19,20) else []
        if i in rx:
            b=seen(dg,rx[i],'3');sn=sorted({x[0]:x for x in b+sn}.values(),key=lambda x:(-int(x[0][6:8]),x[0]))
        if sn:u['set']['seen']=[[b,re.sub(', station not known','',d)] for b,d in sn]
        r=not 22<=i<=52
        if r:u['r']=1
        for n,q in enumerate(s['qs']):
            x=auto(q)
            if x:x[3]='R' if r else 'P';u['q'][n]=x
        if not u['q']:del u['q']
        o[i]=u
    return o
def Y3OLD(dg):
    P=json.load(open(D+'/y3_first87.json'));N=json.load(open(D+'/y3_first87_new.json'));out=[]
    from PIL import Image
    for i,s in enumerate(P):
        n=N.get(str(i),{});x={'mod':s['mod'],'subj':s['subj'],'title':n.get('title',s['title']),'kind':'U','stem':n.get('stem','Study the picture and answer.'),'img':s['img'],'cr':[]}
        im=Image.open(f"{D}/../../img/ospe/{s['img']}.jpg");x['w'],x['h']=im.size;x['qs']=[]
        for k,q in enumerate(s['qs']):
            q=n.get('q',{}).get(str(k),q)
            if len(q)>5:q=list(q);q[3]='R' if k==0 else 'P';x['qs'].append(q);continue
            y=auto(q);
            if y:y[3]='P';x['qs'].append(y)
            else:x['qs'].append([q[0],q[1],q[2],'P'])
        rx=n.get('rx')
        if rx:
            v=seen(dg,rx,'3' if s['mod'] in 'AB' else '4')
            if v:x['seen']=v
        assert sum(q[2] for q in x['qs'])==sum(q[2] for q in s['qs']),i
        out.append(x)
    return out
