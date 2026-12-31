# superseded by tools/build_ospe_db.py (texts in tools/ospe_db/). Kept for reference, do not run.
"""Build data/y3/ospe.js (Third Year image OSPE stations) from the curated station JSON.

Usage: python3 tools/build_y3_ospe.py third_year_ospe.json

Each station: {key, mod, subj, ident, qs:[[question, answer, marks]]}; its image is img/ospe/y3/<key>.jpg.
Station order is the station id saved in students' OSPE history, so it is append-only: new stations
go at the end (tools/y3_ospe_order.json keeps the order). Titles shown before the answer are neutral
("Pathology spotter 3") so the title never gives the answer away.
"""
import json,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
ORD=os.path.join(HERE,'y3_ospe_order.json')
st=json.load(open(sys.argv[1]));by={s['key']:s for s in st}
MO='ABMTVD'
order=json.load(open(ORD)) if os.path.exists(ORD) else []
order=[k for k in order if k in by]
order+=sorted([k for k in by if k not in order],key=lambda k:(MO.index(by[k]['mod']),by[k]['subj'],k))
json.dump(order,open(ORD,'w'),indent=0)
out=[];n={}
for k in order:
    s=by[k];assert s['mod'] in MO and os.path.exists(os.path.join(ROOT,'img','ospe','y3',k+'.jpg')),k
    n[s['subj']]=n.get(s['subj'],0)+1
    out.append({'mod':s['mod'],'subj':s['subj'],'title':f"{s['subj']} spotter {n[s['subj']]}",'img':'y3/'+k,'qs':s['qs']})
with open(os.path.join(ROOT,'data','y3','ospe.js'),'w') as f:
    f.write('/* jsmu.app THIRD YEAR image OSPE stations (append-only order). Built by tools/build_y3_ospe.py. */\n')
    f.write('const OSPE_DATA='+json.dumps(out,ensure_ascii=False)+';\n')
print(len(out),'stations',n)
