"""Build data/y5/ (Final Year MBBS question bank).

Usage: python3 tools/build_y5.py

Inputs, all in tools/y5/:
  rows.json    10,175 source rows as [paper, n, chapter, sitting, question, options, answer, explanation]; paper "PM"/"PL" = undated practice sets
  topics.json  one 'subject|chapter' per row (practice rows: as supplied; past-paper rows: closest practice topic, see topics.py)
  groups.json  [[row to show, other rows asking the same question...], ...]: a repeated question appears once and keeps every exam reference
  extra.txt    questions recalled by students that rows.json lacks; they become rows 10175 onwards, so only ever add lines at the end
  extra_refs.json  [[first row of a group, paper, shift letters], ...]: exams in which students recalled a question the bank already had
  fixes.py     hand corrections and notes; topics.py  display names
Question ids are permanent: 500001-589999 (admin-added start at 590001), kept in tools/y5_idmap.json by row number.
Exam year = batch year minus 1 (Batch 2026 sat the 2025 annual exam); a retake, quiz or longitudinal exam dated 2026 is 2026.
The source of the questions is never named in the data.

Output, made for a bank this large: the site never downloads all question text at once.
  data/y5/index.js   everything needed to filter, count and score (module, subject, topic, answer, exam references), no text
  data/y5/q/N.json   the text of SIZE questions each: {id: [question, options, explanation]}; N = (id - 500001) // SIZE
"""
import json,os,re,sys,collections,shutil,hashlib
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);Y5=os.path.join(HERE,'y5');OUT=os.path.join(ROOT,'data','y5')
sys.path.insert(0,Y5)
import fixes as F, topics as T
SIZE=25;BASE=500001
L=lambda f:json.load(open(os.path.join(Y5,f)))
D=L('rows.json');G=L('groups.json');TP=L('topics.json')
from moves import MOVES
for i,t in MOVES.items():TP[i]=t
MAP=os.path.join(HERE,'y5_idmap.json');idmap=json.load(open(MAP)) if os.path.exists(MAP) else {}
N0=len(D);assert N0==len(TP)==10175
XR=collections.defaultdict(list);REC=' <i>Recalled by students after the exam; the wording and options were rebuilt.</i>'
for r,c,l in L('extra_refs.json'): XR[r].append((c,l))
for ln in open(os.path.join(Y5,'extra.txt')):
    if ln.startswith('#') or not ln.strip(): continue
    c,t,q,o,x=[z.strip() for z in ln.split(' | ')];c,l=c.split(';');c=c.split(',');o=o.split(' / ');k=len(D);assert t in TP[:N0] and len(o)==5,ln
    a=int(hashlib.md5(q.encode()).hexdigest(),16)%5;o=o[1:a+1]+o[:1]+o[a+1:] # correct option is written first; its place is fixed by the question
    D.append([c[0],0,'','Shift '+l if l else '',q,o,a,[x,[]]]);TP.append(t);G.append([k]);XR[k]+=[(z,l) for z in c[1:]]
assert sorted(i for g in G for i in g)==list(range(len(D))),'every source row must be in exactly one group'
# paper code -> (batch, exam year, name on the site, module)
PAPERS={'B23M1':(2023,2022,'Paper 1A Medicine 1','M'),'B23OB':(2023,2022,'Paper 3B Obstetrics','G'),'B23P':(2023,2022,'Paper 4A Paediatrics','C'),
'B24M1':(2024,2023,'Paper 1A Medicine 1','M'),'B24M2':(2024,2023,'Paper 2A Medicine 2','M'),'B24S1':(2024,2023,'Paper 1B Surgery 1','S'),'B24S2':(2024,2023,'Paper 2B Surgery 2','S'),'B24GY':(2024,2023,'Paper 3B Gynaecology','G'),'B24OB':(2024,2023,'Paper 3B Obstetrics','G'),'B24P':(2024,2023,'Paper 4A Paediatrics','C'),
'B25M1':(2025,2024,'Paper 1A Medicine 1','M'),'B25M2':(2025,2024,'Paper 1B Medicine 2','M'),'B25S1':(2025,2024,'Paper 2A Surgery 1','S'),'B25S2':(2025,2024,'Paper 2B Surgery 2','S'),'B25GY':(2025,2024,'Paper 3B Gynaecology','G'),'B25OB':(2025,2024,'Paper 3B Obstetrics','G'),'B25P':(2025,2024,'Paper 4A Paediatrics','C'),
'B26M1':(2026,2025,'Paper 1A Medicine 1','M'),'B26M2':(2026,2025,'Paper 1B Medicine 2','M'),'B26S1':(2026,2025,'Paper 2A Surgery 1','S'),'B26S2':(2026,2025,'Paper 2B Surgery 2','S'),'B26GY':(2026,2025,'Paper 3B Gynaecology','G'),'B26OB':(2026,2025,'Paper 4B Obstetrics','G'),'B26P':(2026,2025,'Paper 4A Paediatrics','C'),
'B26OBR':(2026,2026,'Obstetrics Retake','G'),'B26GQ':(2026,2026,'Gynaecology Quiz','G'),'L26':(2026,2026,'Longitudinal Exam','L'),
'B22S2':(2022,2021,'Surgery 2','S'),'B21S1':(2021,2020,'Surgery 1','S'),'B19S1':(2019,2018,'Surgery 1','S'),'B19S2':(2019,2018,'Surgery 2','S')}
MODN={v:k for k,v in T.MOD.items()}
esc=lambda s:re.sub(r'<(?=[A-Za-z/!])','&lt;',s)
tidy=lambda s:re.sub(r'\s+',' ',s.replace('✓','')).strip().replace(' -- ',', ').replace(' --',':')
def shifts(js,p,more=''):
    """'Shifts A, B' from every merged row of the same paper -> one label"""
    s=set(more);y=set()
    for j in js:
        r=D[j][3]
        m=re.fullmatch(r'Shifts? ([A-D](?:, [A-D])*)',r)
        if m: s|=set(m[1].split(', '))
        elif re.fullmatch(r'20\d\d(, 20\d\d)*',r): y|=set(r.split(', '))
        else: assert r in ('','Undated','Paper 2A','Retake Exam','Longitudinal 2026'),r
    return ('Shift'+'s'*(len(s)>1)+' '+', '.join(sorted(s)) if s else '')+('also marked '+', '.join(sorted(y)) if y and y!={str(PAPERS[p][1])} else '')
rows=[];log=collections.Counter()
for g in G:
    i=g[0];p,n,chap,sit,q,o,a,e=D[i];o=[tidy(x) for x in o];q=tidy(q);main,items=e;main=tidy(main);items=[[k,tidy(t)] for k,t in items]
    for x,y in F.O.get(i,{}).items(): o[o.index(x)]=y;log['option']+=1
    if i in F.DIMER: assert any(x.startswith('dimer') for x in o),i;o=['D-'+x if x.startswith('dimer') else x for x in o];log['option']+=1
    if i in F.SUB: assert F.SUB[i][0] in q,(i,q);q=q.replace(*F.SUB[i]);log['stem']+=1
    if i in F.ESUB: assert F.ESUB[i][0] in main,i;main=main.replace(*F.ESUB[i])
    assert len(o)==5==len({x.lower() for x in o}) and all(o) and 0<=a<5 and len(main)>=20 and len(q)>=8,(i,q,o,main)
    assert not items or sorted(k for k,_ in items)==[k for k in range(5) if k!=a],i
    x=re.sub(r'\s*\bWhy not:$','',re.sub(r'^Why correct: ?','',main))
    if i in F.NOTE: x+=' '+F.NOTE[i];log['note']+=1
    x=esc(x)+''.join('<br>• <b>%s:</b> %s'%(esc(o[k]),esc(t)) for k,t in items)+(REC if i>=N0 else '')
    sj,ch=TP[i].split('|',1);mod=PAPERS[p][3] if p in PAPERS else ('L' if p=='PL' else T.SMOD[sj])
    ref=collections.defaultdict(list)
    for j in g:
        if D[j][0] in PAPERS: ref[D[j][0]].append(j)
    xl=collections.defaultdict(str)
    for c,l in XR.pop(i,[]): ref[c];xl[c]+=l
    parts=[]
    for c in sorted(ref,key=lambda c:(-PAPERS[c][1],-PAPERS[c][0],list(PAPERS).index(c))): parts+=[c,shifts(ref[c],c,xl[c])]
    assert '|' not in ''.join(parts)
    rows.append([mod,T.SUBJ.get(sj,sj),T.clean(ch),esc(q),[esc(z) for z in o],a,x,1 if parts else 0,'|'.join(parts),0,g])
assert not XR,('not the first row of a group',list(XR))
# ids: follow module > subject > topic, so one topic's questions share text files
order={m:k for k,m in enumerate('MSGCL')}
rows.sort(key=lambda r:(r[10][0]>=N0,order[r[0]],r[1],r[2],r[10][0]))
nxt=max([BASE-1]+list(idmap.values()))+1
for r in rows:
    old=[idmap[str(j)] for j in r[10] if str(j) in idmap]
    r[9]=idmap[str(r[10][0])] if str(r[10][0]) in idmap else old[0] if old else nxt;nxt+=not old
    for j in r[10]: idmap[str(j)]=r[9]
rows.sort(key=lambda r:r[9]);ids=[r[9] for r in rows]
assert len(set(ids))==len(rows)==len(G) and BASE<=ids[0] and ids[-1]<590000 and len(idmap)==len(D)
json.dump(idmap,open(MAP,'w'),indent=0,sort_keys=True)
# ---- write
if os.path.exists(OUT+'/q'): shutil.rmtree(OUT+'/q')
os.makedirs(OUT+'/q');ch=collections.defaultdict(dict)
for r in rows: ch[(r[9]-BASE)//SIZE][r[9]]=[r[3],r[4],r[6]]
J=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
allt=J([[r[:9]] for r in rows]);bad=re.search(r'.{40}(q-?smc|medbank|\bSMC\b|crack the|the mbbs|bailey|davidson|ten teachers|https?:|✓).{40}',allt,re.I);assert not bad,bad[0]
tv=hashlib.md5()
for k in sorted(ch): b=J(ch[k]).encode();tv.update(b);open(f'{OUT}/q/{k}.json','wb').write(b)
runs=[];refs=collections.OrderedDict({'':0})
for r in rows:
    if not runs or runs[-1][:3]!=[r[0],r[1],r[2]]: runs.append([r[0],r[1],r[2],[],[],[]])
    x=runs[-1];x[3].append(r[9]);x[4].append(r[5]);x[5].append(refs.setdefault(r[8],len(refs)))
def idr(v):  # ids as [start,count,...]
    out=[]
    for i in v:
        if out and out[-2]+out[-1]==i: out[-1]+=1
        else: out+=[i,1]
    return out
idx=[[m,s,t,idr(i),''.join(map(str,a)),b if any(b) else 0] for m,s,t,i,a,b in runs]
used=[c for c in PAPERS if any(c in r[8].split('|')[::2] for r in rows)];assert len(used)==len(PAPERS)
with open(OUT+'/index.js','w') as f:
    f.write('/* jsmu.app FINAL YEAR MBBS question index, no question text: that is in data/y5/q/N.json and is fetched when a question is needed. Built by tools/build_y5.py. */\n')
    f.write('const MCQ_TX='+J({'dir':'data/y5/q/','base':BASE,'size':SIZE,'v':tv.hexdigest()[:10]})+';\n')
    f.write('const MCQ_REFS='+J(list(refs))+';\n/* [module, subject, topic, ids as [first,count,...], answers, exam reference numbers] */\nconst MCQ_IDX='+J(idx)+';\n')
    f.write('const MCQ_DATA=[];for(const[m,s,t,r,a,b]of MCQ_IDX){let k=0;for(let i=0;i<r.length;i+=2)for(let j=0;j<r[i+1];j++,k++){const f=b?MCQ_REFS[b[k]]:"";MCQ_DATA.push([m,s,t,null,null,+a[k],null,f?1:0,f,r[i]+j])}}\n')
    f.write('const MCQ_ALIAS={};\nconst BYEAR_Y5='+J({c:str(PAPERS[c][1]) for c in PAPERS})+';\nconst MCQ_BYEAR=BYEAR_Y5;\nconst MCQ_PAPERS='+J({c:PAPERS[c][2] for c in PAPERS})+';\nconst MCQ_BATCH='+J({c:PAPERS[c][0] for c in PAPERS})+';\nconst NOTES=[],FC_CLIN=[];\n')
json.dump([[r[9],r[10]] for r in rows if len(r[10])>1],open('/tmp/fy/merged.json','w')) if os.path.isdir('/tmp/fy') else 0
print(N0,'+',len(D)-N0,'rows ->',len(rows),'questions +',len(D)-len(rows),'repeats merged;',sum(r[7] for r in rows),'past paper;',dict(log),len(ch),'text files')
for m in 'MSGCL': print(m,sum(r[0]==m for r in rows),len({r[1] for r in rows if r[0]==m}),'subjects',sorted({r[1] for r in rows if r[0]==m}))
print(len(idx),'topics;',len(refs),'refs; index bytes',os.path.getsize(OUT+'/index.js'))
