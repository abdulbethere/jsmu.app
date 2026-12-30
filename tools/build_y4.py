"""Build data/y4/mcqs.js (Fourth Year MBBS question bank).

Usage: python3 tools/build_y4.py

Inputs, all in tools/y4/:
  rows.json    6,754 source rows: src (exam batch, or "PB" for undated practice questions), mod, n, chap, q, o, a, e, r (exam sitting), m (module)
  groups.json  [[row to show, other rows asking the same question...], ...]: a repeated question appears once and keeps every exam reference
  fixes.py     hand corrections (answers, text, notes on disputed questions)
  topics.py    chapter -> subject and topic
Question ids are permanent: 400001-489999 (admin-added start at 490001), kept in tools/y4_idmap.json by row number.
Exam year = batch year minus 2 (Batch 2027 sat in 2025); a retake is held the year after.
The source of the questions is never named in the data.
"""
import json,os,re,sys,collections
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);Y4=os.path.join(HERE,'y4')
sys.path[:0]=[Y4,HERE]
import fixes as F, topics as T
D=json.load(open(os.path.join(Y4,'rows.json')));G=json.load(open(os.path.join(Y4,'groups.json')))
MAP=os.path.join(HERE,'y4_idmap.json');idmap=json.load(open(MAP)) if os.path.exists(MAP) else {}
assert sorted(i for g in G for i in g)==list(range(len(D))),'every source row must be in exactly one group'
FRAG=set(json.load(open(os.path.join(Y4,'fragments.json'))))
def sitting(r):
    """'D1 S2, D2 S1' / 'Shifts A, C' / 'Day 1 Shift 2 + Day 2 Shift 1' -> set of (day, shift)"""
    if not r: return set()
    if r=='Retake': return {('R','')}
    out=set();x=re.sub(r'\bDay ','D',r);x=re.sub(r'\bShift ','S',x)
    p=re.findall(r'D(\d) ?S(\d)',x)
    if p: return set(p)
    m=re.fullmatch(r'(?:Shifts?|S) ?([A-D1-4](?:, [A-D1-4])*)',r) or re.fullmatch(r'S([A-D1-4])',x)
    assert m,r
    return {('',s) for s in m[1].split(', ')}
def slabel(s):
    if ('R','') in s: return 'Retake'
    if any(d for d,_ in s): return ', '.join('Day %s Shift %s'%x for x in sorted(s))
    v=sorted(x for _,x in s);return ('Shift ' if len(v)==1 else 'Shifts ')+', '.join(v)
WR=re.compile(r'\b('+'|'.join(map(re.escape,F.WORDS))+r')\b',re.I)
def words(s):
    def f(m):
        w=F.WORDS[m[0].lower()];return w[0].upper()+w[1:] if m[0][0].isupper() else w
    return WR.sub(f,s)
def tidy(s):
    s=words(re.sub(r'\s+',' ',s).strip())
    s=re.sub(r'\s+([,;?!])',r'\1',s);s=re.sub(r',(?=[A-Za-z])',', ',s);s=re.sub(r'([a-z]{3})\.(?=[A-Z][a-z])',r'\1. ',s)
    s=re.sub(r'\.\.+(?=\s|$)','.',s);s=re.sub(r'\b[Ww]ith complain of','with a complaint of',s);s=re.sub(r'\bwith complains of','with complaints of',s)
    return s.replace(' -- ',', ')
def stem(s):
    s=tidy(s);s=re.sub(r'^A(?=\d)','A ',s);s=re.sub(r'\b(\d+) (year|month|week|day)s? old\b',r'\1-\2-old',s);s=re.sub(r'\b(\d+)[- ]?years?[- ]old\b',r'\1-year-old',s)
    s=re.sub(r'\?\.$','?',s);s=re.sub(r'\s*:-$',':',s);s=re.sub(r'\s*;$',':',s);s=re.sub(r'\b(is|are|by|of|in|for|with|be|as|the|to|at|on|by|from|a|an|because|when) ?[?.]$',r'\1:',s);s=re.sub(r'\bIs$','is',s)
    if re.search(r'[A-Za-z0-9)]$',s): s+='?' if re.search(r'(^|[.,] ?)(what|which|who|where|when|how|why)\b[^.]*$',s,re.I) else ':'
    return s[0].upper()+s[1:]
KEEPLOW=re.compile(r"^(mRNA|tRNA|pH|p53|t-PA|tPA|c-|i\.v|von |d[A-Z]|β|α|cAMP|cGMP|p-|b-)")
def opt(s):
    s=tidy(s);s=re.sub(r'(?<=[A-Za-z)\d%])\.$','',s) if not re.search(r'\b(etc|spp?|sp|i\.e|e\.g|vs)\.$',s) else s
    s=re.sub(r'^E\.\s?[Cc]oli$','E. coli',s);s=re.sub(r'^coli$','E. coli',s)
    if re.fullmatch(r'(all|any) of (the )?(above|these|below)',s,re.I): return 'All of these'
    if re.fullmatch(r'none of (the )?(above|these)|none',s,re.I): return 'None of these'
    return s if KEEPLOW.match(s) or not s else s[0].upper()+s[1:]
def expl(s):
    s=re.sub(r'^(As (established|before|earlier|noted|above|explained|discussed)( above| earlier| before)?|As in Q\d+|As with Q\d+)\s*,\s*','',s.strip());s=re.sub(r'\s*\((as|see) (in )?Q\d+\)','',s);s=tidy(s)
    s=re.sub(r'\ball of the above\b','all of these',s,flags=re.I)
    s=s[0].upper()+s[1:];return s if s[-1] in '.!?' else s+'.'
def low(s): return s if re.match(r"(I\b|(?!A )[A-Z]\b|[A-Z][A-Z0-9-]+|[A-Z][a-z]*[A-Z]|(Wernicke|Parkinson|Alzheimer|Huntington|Cushing|Hakim|Lhermitte|Guillain|Risperidone|DSM|Pakistani|Ortolani|Gower|Todd|Babinski|Homer|British|Bell)\w*|[A-Z]\w*'s\b)",s) else s[0].lower()+s[1:]
nxt=max([400000]+list(idmap.values()))+1
out=[];codes={};log=collections.Counter()
for g in G:
    i=g[0];d=D[i];q,o,a,e=d['q'],list(d['o']),d['a'],d['e']
    if i in F.SUB: assert F.SUB[i][0] in q or F.SUB[i][0]==F.SUB[i][1] or any(F.SUB[i][0] in x for x in o),i;q=q.replace(*F.SUB[i]);o=[x.replace(*F.SUB[i]) for x in o]
    if i in F.Q: q=F.Q[i]
    for x,y in F.O.get(i,{}).items(): o[o.index(x)]=y
    if i in F.KEY: a=o.index(F.KEY[i][0]);e=F.KEY[i][1];log['keys']+=1
    q=stem(q);o=[opt(x) for x in o]
    if i in F.E: e=F.E[i]
    elif i in FRAG and i not in F.KEY:
        e=re.sub(r'^"|"$','',e) if e.count('"')==1 else e;e=o[a].rstrip('.')+': '+low(e.strip());log['frag']+=1
    e=expl(e)
    if i in F.NOTE: e+=' '+F.NOTE[i];log['notes']+=1
    assert len({x.lower() for x in o})==len(o),(i,o)
    assert 4<=len(o)<=5 and 0<=a<len(o) and len(e)>=20 and '|' not in q,(i,o,e)
    sub,top=T.classify(d['m'],d['chap'],q,o[a],e)
    ref=collections.defaultdict(set)
    for j in g:
        if D[j]['src']!='PB': ref[(int(D[j]['src']),'Retake' in D[j]['mod'] or D[j]['r']=='Retake')]|=sitting(D[j]['r']) or set()
    parts=[]
    for (b,rt),s in sorted(ref.items(),reverse=True):
        c='B%02d%s_%d'%(b-2000,'R' if rt else '',b-2+rt);codes[c]=str(b-2+rt)
        parts+=[c,'Batch %d · %s'%(b,'Retake' if rt else slabel(s))]
    k=str(i)
    old=[idmap[str(j)] for j in g if str(j) in idmap]
    if k not in idmap: idmap[k]=old[0] if old else nxt;nxt+=not old
    out.append([d['m'],sub,top,q,o,a,e,1 if parts else 0,'|'.join(parts),idmap[k]])
import option_fixes;option_fixes.apply(out)
assert len({x[9] for x in out})==len(out)==len(G) and 400001<=min(x[9] for x in out) and max(x[9] for x in out)<490000
out.sort(key=lambda r:r[9])
json.dump(idmap,open(MAP,'w'),indent=0,sort_keys=True)
txt=json.dumps(out,ensure_ascii=False,separators=(',',':'))
assert not re.search(r'q-?smc|crack the|the mbbs|\bSMC\b',txt,re.I),re.search(r'.{40}(q-?smc|crack the|the mbbs|\bSMC\b).{40}',txt,re.I)[0]
os.makedirs(os.path.join(ROOT,'data','y4'),exist_ok=True)
with open(os.path.join(ROOT,'data','y4','mcqs.js'),'w') as f:
    f.write('/* jsmu.app FOURTH YEAR MBBS MCQ bank: [module, subject, topic, question, options, answer, explanation, flags(1=past paper), batch "CODE|sitting", stable id 400001+]. Built by tools/build_y4.py. */\n')
    f.write('const MCQ_DATA='+txt+';\nconst MCQ_ALIAS={};\nconst BYEAR_Y4='+json.dumps(dict(sorted(codes.items())))+';\nconst MCQ_BYEAR=BYEAR_Y4;\nconst NOTES=[],FC_CLIN=[];\n')
print(len(D),'rows ->',len(out),'questions;',sum(1 for r in out if r[7]&1),'past paper;',dict(log));print(codes);print(collections.Counter(r[0] for r in out))
