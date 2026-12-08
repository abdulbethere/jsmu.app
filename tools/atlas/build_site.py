"""Build the site's atlas assets from the content files in this folder.
Inputs are in tools/atlas/build/ (outputs of extract.py, pickmcq.js and pack2.py; set ATLAS_SRC to use a fresh build). Run after extract.py (both limbs: `python3 extract.py` and `python3 extract.py ll`), pickmcq.js and pack2.py.
Writes atlas/atlas-data.json, atlas/arm.bin and atlas/leg.bin. Photos: photos.json (made by build_photos.py)."""
import json,os,shutil
H=os.path.dirname(os.path.abspath(__file__));SRC=os.environ.get("ATLAS_SRC",os.path.join(H,"build"));V=5;OUT=os.path.join(H,'..','..','atlas')
plates=json.load(open(os.path.join(SRC,'plates.json')));meta=json.load(open(os.path.join(SRC,'geo_meta.json')));mq=json.load(open(os.path.join(SRC,'mcqs.json')))
bi=json.load(open(os.path.join(H,'biceps.json')))
for P in plates:
    if P.get('biceps'):
        P['pins']=[{**bi['P'][i],**x} for i,x in enumerate(P['pins'])]
        P['tableHtml']=bi['table'];P['clin']=bi['clin'];P['clinHtml']=True;P.pop('biceps')
    for k in ('tag',):P.pop(k,None)
used={str(i) for P in plates for i in P['mcq']}
mq={k:v for k,v in mq.items() if k in used}
ph=json.load(open(os.path.join(H,'photos.json'))) if os.path.exists(os.path.join(H,'photos.json')) else {}
D={'v':V,'meta':meta,'plates':plates,'mq':mq,'photos':ph}
json.dump(D,open(os.path.join(OUT,'atlas-data.json'),'w'),separators=(',',':'),ensure_ascii=False)
for a,b in (('geo.bin','arm.bin'),('geo_ll.bin','leg.bin')):
    if os.path.exists(os.path.join(SRC,a)):shutil.copy(os.path.join(SRC,a),os.path.join(OUT,b))  # else keep the committed model
print('plates',len(plates),'mcqs',len(mq),'photo plates',len(ph),'bytes',os.path.getsize(os.path.join(OUT,'atlas-data.json')))
