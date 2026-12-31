"""OSPE stations for First, Second and Third Year. Usage: python3 tools/build_ospe_db.py [1 2 3]

Sources, in tools/ospe_db/:
  yN*.txt       the stations. One station:
      @key|Module|Subject|Title|U, O or UO|picture (a key of pins.json; blank = none)
      ~regex            exams it was asked in: matched against the topics in digest/yN*.md (~~text = no known exam)
      >stem             !note shown after marking (optional)
      R2 type|...       R = recalled from an exam, P = practice question written by us; digit = marks. Types:
        drag|prompt|distractor;..|note        names of the picture's points (drag:1,3 = only those points)
        drag@x,y;x,y|prompt|name;..|distractor;..|note      own points
        match|prompt|left=right;..|distractor;..|note        order|prompt|first;second;..|note
        fill|question|answer / also accepted / ..|note       num|question|value;tolerance;unit|note
        pick|question|*right;wrong;..|note                   hot|question|x,y,rx,ry;..|note
        say|question|marking point;..|model answer           line|question|answer
  old_y3.txt    the first 87 Third Year stations, under their old ids
  digest/       which topics each recalled sitting held (exam, shift, observed or not)
  pins.json     size and labelled points of every picture (built by figs.py from figs.txt, which holds the sources)
Writes tools/ospe_db/yN.jsonl (the full database, one station a line) and data/yN/ospe.js (what the site loads).
A station's id is its place in tools/ospe_db/yN_order.json and is saved in students' history: that list is append-only.
"""
import json,os,re,html,sys,glob
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(H);D=os.path.join(H,'ospe_db')
MODS={1:'FLHCR',2:'GNPSEU',3:'ABMTVD'};EXAM={1:{'24':'2019','27':'2023','28':'2024','29':'2025','30':'2026'},2:{'28':'2024','29':'2025'},3:{'25':'2022','26':'2023','27':'2024','28':'2025'}}
IDX=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
PINS=json.load(open(os.path.join(D,'pins.json')));FIGS={**json.load(open(os.path.join(D,'figsrc.json'))),**json.load(open(os.path.join(D,'photosrc.json')))}
for y_ in (4,5):   # pictures that the Fourth and Final Year stations already use
    for l_ in open(os.path.join(H,f'y{y_}_ospe','images.txt'),encoding='utf-8'):
        c_=[z.strip() for z in l_.split('|')]
        if l_[0]!='#' and len(c_)>5:FIGS[f'y{y_}/{c_[0]}']=[[c_[4],f'https://pmc.ncbi.nlm.nih.gov/articles/PMC{c_[1]}/',c_[5],'cropped' if c_[3]!='full' else 0]]
e=lambda s:html.escape(s.strip(),quote=False).replace('＝','=')
sp=lambda s:[e(x) for x in s.split(';') if x.strip()]
OWNC=[['jsmu.app drawing','','own work',0]]
def subjs(y): return set(json.loads(re.search(r'\n %d:\{.*?subjs:(\[.*?\])'%y,IDX)[1].replace("'",'"')))
def digests(y):
    out=[]
    for f in sorted(glob.glob(f'{D}/digest/y{y}*.md')):
        fb={'y2_b28':'28','y2_b29':'29'}.get(os.path.basename(f)[:-3],'')
        for ln in open(f,encoding='utf-8'):
            m=re.match(r'(U|O)\|([^|]+)\|(.*)',ln)
            if not m or m[2]=='sitting':continue
            k,s,t=m.groups();x=re.match(r'B(\d\d)(R?)\b',s);b=x[1] if x else fb
            if not b:continue
            R=(x and x[2]) or '';s=re.sub(r'^B\d\dR?\s*|\(\d{4}\)\s*|\(B25R.*','',s).strip()
            pp=re.search(r'\bP([34])\b',s);p=pp[1] if pp else '*' if y==1 else f[-4:-3];s=re.sub(r'\bP[34]\b\s*','',s).strip()
            s=re.sub(r'\bS(\d(?:/\d)?)',r'Shift \1',s);s=re.sub(r'(\w) Shift',r'\1, Shift',s);s=re.sub(r'\bD(\d)',r'Day \1',s)
            out.append((f'Batch {b}'+(' retake' if R else ''),s or 'date not known',p,k,[z.strip() for z in t.split(';')]))
    return out
PAPER={'F':'3','L':'3','H':'4','C':'4','R':'4','G':'3','N':'3','P':'3','S':'4','E':'4','U':'4','A':'3','B':'3','M':'4','T':'4','V':'4','D':'4'}
def parse(y,only=None):
    st={};SJ=subjs(y);DG=digests(y);used=set();none=[]
    for f in sorted(glob.glob(f'{D}/y{y}_*.txt')) if not only else only:
        for no,ln in enumerate(open(f,encoding='utf-8'),1):
            ln=ln.rstrip('\n');at=f'{os.path.basename(f)}:{no}'
            if not ln.strip() or ln[0]=='#':continue
            if ln[0]=='@':
                p=(ln[1:]+'|').split('|');k=p[0];assert k not in st,(at,k)
                s=st[k]={'mod':p[1],'subj':p[2],'title':e(p[3]),'kind':p[4],'stem':'','qs':[],'at':at}
                assert p[1] in MODS[y] and p[2] in SJ and p[4] in('U','O','UO'),(at,ln)
                g=p[5].strip()
                if g:
                    g=f'y{y}/{g}' if '/' not in g else g;pth=f'{ROOT}/img/ospe/{g}.jpg';assert os.path.exists(pth),(at,g)
                    s['img']=g;s['w'],s['h']=Image.open(pth).size
                    if os.path.exists(f'{ROOT}/img/ospe/{g}_L.jpg'):s['ref']=g+'_L'
                    s['cr']=OWNC if '/own_' in g else FIGS[g]
                continue
            if ln[0]=='>':s['stem']=e(ln[1:]);continue
            if ln[0]=='!':s['note']=e(ln[1:]);continue
            if ln[0]=='~':
                if ln[1]=='~':continue
                seen={}
                for b,d,p,kk,ts in DG:
                    if p in('*',PAPER[s['mod']]) and any(re.search(ln[1:],t,re.I) for t in ts):seen.setdefault(b,[]).append(d)
                if seen:s['seen']=[[b,'; '.join(dict.fromkeys(v))] for b,v in sorted(seen.items(),key=lambda x:(-int(x[0][6:8]),x[0]))]
                else:none.append(k)
                continue
            m=re.match(r'([RP])(\d) (\w+)([:@][^|]*)?\|(.*)',ln);assert m,(at,ln)
            f_,mk,t,opt,rest=m.groups();c=rest.split('|')
            if t=='line':assert len(c)==2 and c[1].strip(),(at,ln);s['qs'].append([e(c[0]),e(c[1]),int(mk),f_]);continue
            c+=['']*(5-len(c));q=[e(c[0]),'',int(mk),f_,None,{'t':t}];X=q[5];assert q[0],at
            if t=='drag':
                if opt and opt[0]=='@':X['pins']=[[float(v) for v in z.split(',')] for z in opt[1:].split(';')];X['a']=sp(c[1]);X['d']=sp(c[2]);q[1]=e(c[3])
                else:
                    P=PINS[s['img']]['pins'];ix=[int(v)-1 for v in opt[1:].split(',')] if opt else range(len(P))
                    X['pins']=[[P[i][0],P[i][1]] for i in ix];X['a']=[e(P[i][2]) for i in ix];X['d']=sp(c[1]);q[1]=e(c[2])
                assert len(X['pins'])==len(X['a'])>1 and all(0<=v<=1 for z in X['pins'] for v in z) and 'img' in s,(at,ln)
                assert not set(X['a'])&set(X['d']),(at,'distractor is an answer')
            elif t=='match':
                q[4]=[[e(v) for v in z.split('=',1)] for z in c[1].split(';') if z.strip()];assert len(q[4])>1 and all(len(z)==2 and all(z) for z in q[4]),(at,ln)
                X['d']=[z for z in sp(c[2])];assert not set(X['d'])&{z[1] for z in q[4]},(at,ln);q[1]=e(c[3])
                assert len({z[0] for z in q[4]})==len(q[4]),(at,'same prompt twice');assert len({z[1] for z in q[4]})+len(X['d'])>1,at
            elif t=='order':X['a']=sp(c[1]);assert len(X['a'])>2 and len(set(X['a']))==len(X['a']),(at,ln);q[1]=e(c[2])
            elif t=='fill':X['a']=[e(z) for z in c[1].split(' / ') if z.strip()];assert X['a'] and len(X['a'][0])<70,(at,ln);q[1]=e(c[2])
            elif t=='num':v=c[1].split(';');X.update(v=float(v[0]),tol=float(v[1]),u=e(v[2]) if len(v)>2 else '');q[1]=e(c[2]);X['v']=int(X['v']) if X['v']%1==0 else X['v']
            elif t=='pick':
                o=[z.strip() for z in c[1].split(';') if z.strip()];X['o']=[e(z.lstrip('*')) for z in o];X['c']=[i for i,z in enumerate(o) if z[0]=='*'];assert X['c'] and len(X['c'])<len(o)>2 and len(set(X['o']))==len(o),(at,ln);q[1]=e(c[2])
            elif t=='hot':X['r']=[[float(v) for v in z.split(',')] for z in c[1].split(';')];assert all(len(z)==4 for z in X['r']) and 'img' in s,(at,ln);q[1]=e(c[2])
            elif t=='say':X['k']=sp(c[1]);assert X['k'],(at,ln);q[1]=e(c[2])
            else:raise SystemExit((at,'type',t))
            s['qs'].append(q)
    for k,s in st.items():
        assert s['qs'] and s['stem'],(s['at'],k);s['cr']=s.get('cr',[])
        if s.pop('note',None) if False else s.get('note'):
            q=s['qs'][-1];q[1]=(q[1]+' ' if q[1] else '')+s.pop('note')
        del s['at']
    if none:print(f'  year {y}: no exam found for',' '.join(none))
    return st
def rec(y,k,s,i):  # the full database record of a station
    ty=lambda q:q[5]['t'] if len(q)>5 else 'match' if len(q)>4 and q[4] else 'short_answer'
    def Q(q):
        X=q[5] if len(q)>5 else {};o={'question':q[0],'type':ty(q),'marks':q[2],'origin':'recalled' if q[3]=='R' else 'practice'}
        t=o['type']
        if t=='drag':o.update(targets=[{'x':a[0],'y':a[1],'answer':b} for a,b in zip(X['pins'],X['a'])],distractors=X['d'])
        elif t=='match':o.update(pairs=q[4],distractors=X.get('d',[]))
        elif t=='order':o['correct_order']=X['a']
        elif t=='fill':o['accepted_answers']=X['a']
        elif t=='num':o.update(answer=X['v'],tolerance=X['tol'],unit=X['u'])
        elif t=='pick':o.update(options=X['o'],correct=[X['o'][n] for n in X['c']])
        elif t=='hot':o['regions']=[dict(zip(('x','y','rx','ry'),r)) for r in X['r']]
        elif t=='say':o['marking_points']=X['k']
        if q[1]:o['answer_text' if t in('say','short_answer') else 'explanation']=q[1]
        return o
    return {'id':f'Y{y}-OSPE-{i:03d}','year':y,'module':s['mod'],'subject':s['subj'],'title':s['title'],'category':{'U':'unobserved','O':'observed','UO':'both'}[s['kind']],
      'classification':'recalled' if any(q[3]=='R' for q in s['qs']) else 'reconstructed','exams':[{'batch':b,'exam_year':EXAM[y].get(b[6:8]),'sittings':d} for b,d in s.get('seen',[])],'times_asked':len({b.replace(' retake','') for b,_ in s.get('seen',[])}),
      'stem':s['stem'],'image':f"img/ospe/{s['img']}.jpg" if s.get('img') else None,'reference_image':f"img/ospe/{s['ref']}.jpg" if s.get('ref') else None,
      'image_source':[{'credit':c[0],'source':c[1],'licence':c[2],'edited':bool(c[3])} for c in s.get('cr',[])],'time_limit_s':300,'total_marks':sum(q[2] for q in s['qs']),'questions':[Q(q) for q in s['qs']]}
def slim(s): # drop empty tails so that the file the phone loads stays small
    s=dict(s);s['qs']=[q[:4] if len(q)>5 and False else q for q in s['qs']];return s
def main(years):
    for y in years:
        st=parse(y);op=f'{D}/y{y}_order.json';order=json.load(open(op)) if os.path.exists(op) else []
        assert all(k in st for k in order),'a station was removed: hide it in the admin page instead'
        order+=[k for k in st if k not in order];json.dump(order,open(op,'w'),indent=0)
        new=[slim(st[k]) for k in order];pre=[]
        if y==1:
            from ospe_old import Y1OLD;base=66;body={'base':base,'old':Y1OLD(digests(1)),'list':new}
        elif y==3:
            o=parse(3,[f'{D}/old_y3.txt']);pre=[slim(o[str(i)]) for i in range(87)];base=87;body=pre+new;was=json.load(open(f'{D}/y3_first87.json'))
            assert len(o)==87 and all(s['mod']==w['mod'] and sum(q[2] for q in s['qs'])==sum(q[2] for q in w['qs']) for s,w in zip(pre,was)),[(i,s['mod'],w['mod'],s['subj'],w['subj'],sum(q[2] for q in s['qs']),sum(q[2] for q in w['qs'])) for i,(s,w) in enumerate(zip(pre,was)) if (s['mod'],sum(q[2] for q in s['qs']))!=(w['mod'],sum(q[2] for q in w['qs']))]
        else:base=0;body=new
        js=json.dumps(body,ensure_ascii=False,separators=(',',':'))
        os.makedirs(f'{ROOT}/data/y{y}',exist_ok=True)
        open(f'{ROOT}/data/y{y}/ospe.js','w',encoding='utf-8').write(f'/* jsmu.app Year {y} OSPE stations (append-only order). Built by tools/build_ospe_db.py. */\nconst OSPE_DATA={js};\n')
        with open(f'{D}/y{y}.jsonl','w',encoding='utf-8') as f:
            for i,s in enumerate(pre+new):f.write(json.dumps(rec(y,'',s,i+(base if y==1 else 0)),ensure_ascii=False)+'\n')
        n=lambda g,L=pre+new:sum(1 for s in L if g(s));from collections import Counter
        print(f'Year {y}: {len(new)} new stations + {base} kept | unobserved {n(lambda s:"U" in s["kind"])}, observed {n(lambda s:"O" in s["kind"])} | with recalled questions {n(lambda s:any(q[3]=="R" for q in s["qs"]))} | with an exam {n(lambda s:s.get("seen"))} | pictures {len({s["img"] for s in pre+new if s.get("img")})} | questions {sum(len(s["qs"]) for s in pre+new)} | {len(js)//1024} KB')
        print('   ',dict(Counter(s['mod'] for s in new)),dict(Counter(q[5]['t'] for s in new for q in s['qs'] if len(q)>5)))
if __name__=='__main__':
    sys.path.insert(0,D);main([int(x) for x in sys.argv[1:]] or [1,2,3])
