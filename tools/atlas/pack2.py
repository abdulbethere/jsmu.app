import sys,json,numpy as np,fast_simplification as fs
sys.path.insert(0,'/tmp/ul')
from meshes import MESH,MESH_LL,HB
from plates import PLATES; from osteo import OSTEO; from joints import JOINTS_UL,JOINTS_LL
from ll_plates import LL_PLATES; from ll_osteo import LL_OSTEO
FTB=['tal','calc','nav','cub','cun','mt1','mt','phf']
SETS=json.load(open('/tmp/ul/mcq_sets.json'))
old=json.load(open('/tmp/build/meta.json'))['A']
def build(MS,npz,plist,limb,GX):
    z=np.load(npz);G={}
    for k in MS:
        p=z[k+'_p'].astype(np.float64); f=z[k+'_i'].reshape(-1,3).astype(np.int64)
        n=len(p); red=.85 if n>20000 else .7 if n>5000 else (.5 if n>1200 else 0)
        if red:
            p2,f2=fs.simplify(p,f,target_reduction=red)
            if len(f2)>20: p,f=p2,f2
        assert len(p)<65536,k
        G[k]=(p.astype(np.float32),f.astype(np.uint32))
    allp=np.vstack([v[0] for v in G.values()]); mn=allp.min(0); sc=(allp.max(0)-mn)/65535
    buf=bytearray(); meta=[]
    for k,(p,f) in G.items():
        q=np.round((p-mn)/sc).astype('<u2'); meta.append({'k':k,'r':MS[k][0],'v':len(p),'t':len(f),'o':len(buf)})
        buf+=q.tobytes(); buf+=f.astype('<u2').tobytes()
        if len(buf)%4: buf+=b'\0'*(4-len(buf)%4)
    def anchor(k,t,d):
        p=G[k][0]; y0,y1=p[:,1].min(),p[:,1].max(); yc=y0+t*(y1-y0); h=max(.004,.04*(y1-y0))
        s=p[np.abs(p[:,1]-yc)<h]
        if len(s)==0: s=p
        d=np.array(d,float); d/=np.linalg.norm(d); return s[(s@d).argmax()].round(4).tolist()
    def lmark(k,L):
        p=G[k][0]; kind=L[0]
        if kind=='e':
            d=np.array(L[1],float);d/=np.linalg.norm(d);return p[(p@d).argmax()].round(4).tolist()
        ax=1 if kind=='b' else 0; t=L[1]; d=np.array(L[2],float); d/=np.linalg.norm(d)
        lo,hi=p[:,ax].min(),p[:,ax].max(); c=lo+t*(hi-lo); h=max(.003,.035*(hi-lo)); s=p[np.abs(p[:,ax]-c)<h]
        if len(L)>3:
            xl,xh=p[:,0].min(),p[:,0].max(); f=(s[:,0]-xl)/(xh-xl); s=s[(f>=L[3][0])&(f<=L[3][1])]
        if len(s)==0: s=p
        return s[(s@d).argmax()].round(4).tolist()
    ex=lambda L:[x for k in L for x in (GX.get(k,[k]))]
    out=[]
    for P in plist:
        P=dict(P); pins=[]; P.setdefault('group','regions'); P['limb']=limb
        P['show']=ex(P['show']); P['ctx']=ex(P.get('ctx',[])); P['cover']=ex(P.get('cover',[]))
        for k in P['show']+P['ctx']: assert k in G,(P['id'],k)
        for i,pin in enumerate(P['pins'],1):
            pin=dict(pin); pin['id']=i; pin['m']=pin.pop('mm',None) or [pin['k']]
            pin['a']=lmark(pin['k'],pin.pop('L')) if 'L' in pin else anchor(pin['k'],pin['t'],pin['d'] or P['view'])
            for x in ('t','d','k'): pin.pop(x,None)
            pins.append(pin)
        if P.get('biceps'):
            K={1:['lht'],2:['sht'],3:['lht'],4:['lhb','shb'],5:['ct'],6:['apo'],7:['mcn'],8:['bra'],9:['brl']}
            pins=[{'id':i,'a':old[str(i)],'m':K[i],'deep':i in(7,8,9)} for i in range(1,10)]
        P['pins']=pins; P['mcq']=SETS[P['id']]; out.append(P)
    print(limb,'verts',sum(m['v'] for m in meta),'bytes',len(buf))
    return {'min':mn.tolist(),'sc':sc.tolist(),'m':meta},bytes(buf),out
mu,bu,pu=build(MESH,'/tmp/ul/meshes.npz',PLATES+OSTEO+JOINTS_UL,'upper',{'hb':HB})
ml,bl,pl=build(MESH_LL,'/tmp/ul/meshes_ll.npz',LL_PLATES+LL_OSTEO+JOINTS_LL,'lower',{'ftb':FTB})
json.dump({'upper':mu,'lower':ml},open('/tmp/ul/geo_meta.json','w'),separators=(',',':'))
json.dump(pu+pl,open('/tmp/ul/plates.json','w'),separators=(',',':'),ensure_ascii=False)
open('/tmp/ul/geo.bin','wb').write(bu); open('/tmp/ul/geo_ll.bin','wb').write(bl)
