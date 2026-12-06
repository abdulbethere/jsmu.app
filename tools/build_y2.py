"""Build data/y2/mcqs.js (Second Year MBBS question bank) from the compiled, module-sorted JSON.

Usage: python3 tools/build_y2.py second_year_mcqs_by_module.json [second_year_mcqs_additions.json ...]

- Question ids are permanent. Second-year ids live in the range 200001-299999 so they never
  collide with first-year ids (which stay below 200000). The mapping from the compile's source
  id (Y2-0001...) to the app id is kept in tools/y2_idmap.json; re-running keeps every existing
  id and gives new questions max+1. Never edit or reuse ids by hand.
- Only questions with 4-5 options, a marked answer and a real explanation are loaded.
- The source college is never named in the data.
"""
import json,sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
MAP=os.path.join(HERE,'y2_idmap.json')
idmap=json.load(open(MAP)) if os.path.exists(MAP) else {}
rows=[r for f in sys.argv[1:] for r in json.load(open(f))]
assert len({r['id'] for r in rows})==len(rows),'duplicate source ids'
MODS={'G','N','P','S','E','U','K'}
SUBJ={'Anatomy','Physiology','Biochemistry','Pharmacology','Histology','Pathology','Microbiology','Community Medicine','Medicine','Pakistan Studies'}
SUBJ_ALIAS={'Clinical':'Medicine'}  # the additions file uses both names for the same clinical questions
for r in rows: r['subject']=SUBJ_ALIAS.get(r.get('subject'),r.get('subject'))
nxt=max([200000]+list(idmap.values()))+1
out=[];codes={};skipped=[]
def code(batch,year,paper):
    retake='retake' in paper
    return f"{batch}{'R' if retake else ''}_{year}", paper.split()[0]
for r in rows:
    sid=r['id']
    ok=(r.get('moduleCode') in MODS and r.get('subject') in SUBJ and isinstance(r.get('options'),list)
        and 4<=len(r['options'])<=5 and isinstance(r.get('answerIndex'),int) and 0<=r['answerIndex']<len(r['options'])
        and len(str(r.get('explanation','')).strip())>=25 and str(r.get('question','')).strip())
    if not ok: skipped.append(sid);continue
    if sid not in idmap: idmap[sid]=nxt;nxt+=1
    bs=str(r.get('batch','')).split();ys=str(r.get('examYear','')).split()
    if len(ys)==1 and len(bs)>1: ys=ys*len(bs)
    parts=[]
    for b,y in zip(bs,ys):
        c,p=code(b,y,str(r.get('paper','')));codes[c]=y;parts+=[c,p if p in ('1','2','5') else 'M']
    flags=1 if r.get('pastPaper') else 0
    row=[r['moduleCode'],r['subject'],r['topic'],r['question'],r['options'],r['answerIndex'],r['explanation'],flags,'|'.join(parts),idmap[sid]]
    org=str(r.get('origin','')).strip()
    if org and not parts: row.append({'o':org})  # shown as a label when the question has no dated paper
    out.append(row)
import option_fixes
option_fixes.apply(out)
assert len({x[9] for x in out})==len(out)
json.dump(idmap,open(MAP,'w'),indent=0,sort_keys=True)
os.makedirs(os.path.join(ROOT,'data','y2'),exist_ok=True)
with open(os.path.join(ROOT,'data','y2','mcqs.js'),'w') as f:
    f.write('/* jsmu.app SECOND YEAR MBBS MCQ bank: [module, subject, topic, question, options, answer, explanation, flags(1=past paper,2=clinical), batch "CODE|paper" (paper 1/2/5), stable id 200001+]. Built by tools/build_y2.py. */\n')
    f.write('const MCQ_DATA='+json.dumps(out,ensure_ascii=False)+';\n')
    f.write('const MCQ_ALIAS={};\n')
    f.write('const BYEAR_Y2='+json.dumps(dict(sorted(codes.items())))+';\n')
    f.write('const MCQ_BYEAR=BYEAR_Y2;\n')
    f.write('const NOTES=[],FC_CLIN=[];\n')
print(len(out),'questions;',len(skipped),'skipped',skipped[:10]);print(codes)
