"""Build data/y4/syllabus.js, the starting Fourth Year syllabus, from tools/y4_syllabus/<module>.txt.

Source: JSMU MBBS 2026 study guides (jsmu.edu.pk/institute-smc-mbbs-study-guide-2026.html), one file per module.
RM = Research Methodology, a syllabus-only module (YEARS[4].smod in index.html).
Format: '## Subject', '# Topic', '- learning objective', '-- subtopic'.
Topic and subject ids are derived from their names, so re-running keeps students' tracker progress.
Once the admin saves the syllabus on the site (config/syl_y4), that saved copy is used instead of this file.
"""
import hashlib,json,os
D=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(D)
ORDER=["D","E","O","N","R","P","RM"]
h=lambda *a:hashlib.md5('|'.join(a).encode()).hexdigest()[:10]
mods={}
for m in ORDER:
    subs=[];sb=tp=None
    for ln in open(f'{D}/y4_syllabus/{m}.txt',encoding='utf-8'):
        ln=ln.rstrip()
        if not ln:continue
        if ln.startswith('## '):sb={'id':'s'+h(m,ln[3:]),'name':ln[3:],'pub':True,'topics':[]};subs.append(sb)
        elif ln.startswith('# '):tp={'id':'t'+h(m,sb['name'],ln[2:]),'name':ln[2:],'hy':False,'pub':True,'lo':[],'sub':[]};sb['topics'].append(tp)
        elif ln.startswith('- '):tp['lo'].append(ln[2:])
        elif ln.startswith('-- '):tp['sub'].append(ln[3:])
        else:raise SystemExit(f'{m}: bad line {ln!r}')
    mods[m]={'subjects':subs}
ids=[t['id'] for M in mods.values() for s in M['subjects'] for t in s['topics']]
assert len(ids)==len(set(ids)),'duplicate topic'
for M in mods.values():
    for s in M['subjects']:
        assert len(s['name'])<=80
        for t in s['topics']:assert len(t['name'])<=200 and all(len(x)<=400 for x in t['lo']) and all(len(x)<=200 for x in t['sub']) and len(t['lo'])<=40 and len(t['sub'])<=40,t['name']
doc={'v':1,'updatedAt':0,'src':'JSMU MBBS study guides 2026','mods':mods}
out=f'{ROOT}/data/y4/syllabus.js'
open(out,'w').write('const SYL_SEED='+json.dumps(doc,ensure_ascii=False,separators=(',',':'))+';\n')
print(len(ids),'topics',os.path.getsize(out),'bytes')
