import json,sys,os,subprocess,numpy as np
sys.path.insert(0,'/tmp/ul'); import meshes; LL=len(sys.argv)>1; MESH=meshes.MESH_LL if LL else meshes.MESH
d=json.load(open('/tmp/ha/f_atlas-open-anatomy.json'))
byc={}
for p in d['parts']:
    byc.setdefault(p['conceptId'],[]).append(p); byc.setdefault(p['id'],[]).append(p)
need=set();miss=[]
for k,(r,ids) in MESH.items():
    for i in ids:
        if i not in byc: miss.append((k,i))
        else: need|={p['chunk'] for p in byc[i]}
print('missing',miss)
B='https://raw.githubusercontent.com/ctzurcanu/human-atlas/HEAD/public'
for c in sorted(need):
    f=f'/tmp/ha/c{c}.bin'
    if not os.path.exists(f):
        url=B+d['chunks'][c]['gzip']; subprocess.run(['curl','-sS','-o',f+'.gz',url],check=True); subprocess.run(['gunzip','-f',f+'.gz'],check=True)
cache={}
def chunk(i):
    if i not in cache: cache[i]=open(f'/tmp/ha/c{i}.bin','rb').read()
    return cache[i]
out={};tot=0
for k,(r,ids) in MESH.items():
    P=[];I=[];off=0
    for cid in ids:
        for p in byc.get(cid,[]):
            b=chunk(p['chunk']);vc=p['vertexCount']
            pos=np.frombuffer(b,'<f4',vc*3,p['positions']).reshape(-1,3); idx=np.frombuffer(b,'<u4',p['indexCount'],p['indices'])
            P.append(pos);I.append(idx+off);off+=vc
    out[k+'_p']=np.vstack(P);out[k+'_i']=np.concatenate(I);tot+=off
    if off>65535: print('BIG',k,off)
print('verts',tot)
np.savez('/tmp/ul/meshes_ll.npz' if LL else '/tmp/ul/meshes.npz',**out)
