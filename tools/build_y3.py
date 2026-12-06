"""Build data/y3/mcqs.js (Third Year MBBS question bank) from the compiled, module-sorted JSON.

Usage: python3 tools/build_y3.py third_year_mcqs_by_module.json [more.json ...]

- Question ids are permanent. Third-year ids live in the range 300001-389999 (admin-added
  questions start at 390001). The mapping from the compile's source id (Y3-0001...) to the app id
  is kept in tools/y3_idmap.json; re-running keeps every existing id and gives new questions max+1.
- A question asked in several papers carries every batch, e.g. batch "B28 B26", paper "1 1 retake",
  examYear "2025 2024": one paper token (optionally followed by "retake") per batch.
- Remade questions (reworded student recalls with no exam year) get flag 8.
- The source college is never named in the data.
"""
import json,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
MAP=os.path.join(HERE,'y3_idmap.json')
idmap=json.load(open(MAP)) if os.path.exists(MAP) else {}
rows=[r for f in sys.argv[1:] for r in json.load(open(f))]
assert len({r['id'] for r in rows})==len(rows),'duplicate source ids'
MODS={'A','B','M','T','V','D'}
SUBJ={'Pathology','Microbiology','Pharmacology','Forensic Medicine','Community Medicine','Biochemistry'}
nxt=max([300000]+list(idmap.values()))+1
out=[];codes={};skipped=[]
def papers(s):
    t=[];
    for w in s.split():
        if w=='retake' and t: t[-1]=(t[-1][0],True)
        else: t.append((w,False))
    return t
for r in rows:
    sid=r['id']
    ok=(r.get('moduleCode') in MODS and r.get('subject') in SUBJ and isinstance(r.get('options'),list)
        and 4<=len(r['options'])<=5 and isinstance(r.get('answerIndex'),int) and 0<=r['answerIndex']<len(r['options'])
        and len(str(r.get('explanation','')).strip())>=25 and str(r.get('question','')).strip())
    if not ok: skipped.append(sid);continue
    if sid not in idmap: idmap[sid]=nxt;nxt+=1
    bs=str(r.get('batch','')).split();ys=str(r.get('examYear','')).split();ps=papers(str(r.get('paper','')))
    if len(ys)==1 and len(bs)>1: ys=ys*len(bs)
    if len(ps)==1 and len(bs)>1: ps=ps*len(bs)
    assert len(bs)==len(ys)==len(ps) or not bs,(sid,bs,ys,ps)
    parts=[];seen=set()
    for b,y,(p,rt) in zip(bs,ys,ps):
        c=f"{b}{'R' if rt else ''}_{y}";p=p if p in ('1','2') else 'M'
        codes[c]=y
        if (c,p) in seen: continue
        seen.add((c,p));parts+=[c,p]
    flags=(1 if r.get('pastPaper') else 0)|(8 if r.get('remade') else 0)
    row=[r['moduleCode'],r['subject'],r['topic'],r['question'],r['options'],r['answerIndex'],r['explanation'],flags,'|'.join(parts),idmap[sid]]
    org=str(r.get('origin','')).strip()
    if org and not parts: row.append({'o':org})
    out.append(row)
import option_fixes
option_fixes.apply(out)
assert len({x[9] for x in out})==len(out)
assert max(x[9] for x in out)<390000
json.dump(idmap,open(MAP,'w'),indent=0,sort_keys=True)
os.makedirs(os.path.join(ROOT,'data','y3'),exist_ok=True)
with open(os.path.join(ROOT,'data','y3','mcqs.js'),'w') as f:
    f.write('/* jsmu.app THIRD YEAR MBBS MCQ bank: [module, subject, topic, question, options, answer, explanation, flags(1=past paper,8=remade), batch "CODE|paper", stable id 300001+]. Built by tools/build_y3.py. */\n')
    f.write('const MCQ_DATA='+json.dumps(out,ensure_ascii=False)+';\n')
    f.write('const MCQ_ALIAS={};\n')
    f.write('const BYEAR_Y3='+json.dumps(dict(sorted(codes.items())))+';\n')
    f.write('const MCQ_BYEAR=BYEAR_Y3;\n')
    f.write('const NOTES=[],FC_CLIN=[];\n')
print(len(out),'questions;',len(skipped),'skipped',skipped[:10]);print(codes)
