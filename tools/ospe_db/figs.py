"""Cut and unlabel the open textbook figures in figs.txt. Usage: figs.py <folder with N.jpg and N.json (OCR boxes)> [key ...]
Writes img/ospe/<key>.jpg (names covered), img/ospe/<key>_L.jpg (as published) and pins.json (numbered points and names)."""
import sys,re,json,os,difflib
from PIL import Image,ImageDraw
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H));SRC=sys.argv[1];only=set(sys.argv[2:])
n=lambda s:re.sub(r'[^a-z0-9]','',s.lower().replace('ii','ll').replace('i','l').replace('1','l').replace('0','o'))
def find(boxes,label,nth):
    T=n(label);hits=[]
    def grow(used,txt):
        if txt==T or (abs(len(txt)-len(T))<=2 and len(T)>5 and difflib.SequenceMatcher(None,txt,T).ratio()>.9):hits.append(used);return
        if len(txt)>=len(T) or len(used)>6:return
        lb=boxes[used[-1]][0];lh=lb[3]-lb[1]
        for k,(b,t) in enumerate(boxes):
            if k in used:continue
            below=-.4*lh<b[1]-lb[3]<1.1*lh and min(b[2],lb[2])-max(b[0],lb[0])>-.3*lh
            right=abs(b[1]-lb[1])<.5*lh and 0<=b[0]-lb[2]<1.5*lh
            if not(below or right):continue
            x=txt+n(t)
            if difflib.SequenceMatcher(None,x,T[:len(x)]).ratio()>.86:grow(used+[k],x)
    for k,(b,t) in enumerate(boxes):
        x=n(t)
        if x and difflib.SequenceMatcher(None,x,T[:len(x)]).ratio()>.86 and len(x)<=len(T)+2:grow([k],x)
    ex=[h for h in hits if ''.join(n(boxes[k][1]) for k in h)==T] or hits
    seen=[];[seen.append(h) for h in ex if sorted(h) not in [sorted(s) for s in seen]]
    return seen[nth-1] if len(seen)>=nth else None
P=json.load(open(H+'/pins.json')) if os.path.exists(H+'/pins.json') else {}
for ln in open(H+'/figs.txt'):
    if ln[0]=='#' or not ln.strip():continue
    key,fig,crop,labs,keep=[x.strip() for x in ln.rstrip('\n').split('|')]
    if only and key not in only:continue
    im=Image.open(f'{SRC}/{fig}.jpg').convert('RGB');W,Ht=im.size;boxes=json.load(open(f'{SRC}/{fig}.json'))
    x0,y0,x1,y1=[0,0,1,1] if crop=='-' else map(float,crop.split(','));x0,x1,y0,y1=round(x0*W),round(x1*W),round(y0*Ht),round(y1*Ht)
    boxes=[[[b[0]-x0,b[1]-y0,b[2]-x0,b[3]-y0],t] for b,t in boxes if x0<=(b[0]+b[2])/2<=x1 and y0<=(b[1]+b[3])/2<=y1]
    im=im.crop((x0,y0,x1,y1));w,h=im.size;lab=im.copy();d=ImageDraw.Draw(im);kp=[n(k) for k in keep.split(';') if k];px=lab.load();pins=[];miss=[]
    def bg(b):
        c=[px[min(max(x,0),w-1),min(max(y,0),h-1)] for x in range(b[0]-3,b[2]+3,3) for y in (b[1]-3,b[3]+2)];c.sort(key=sum);return c[len(c)*2//3]
    use=set()
    for L in [x for x in labs.split(';') if x and x!='*']:
        if L[0]=='+':
            c,_,s=L[1:].partition('=');c=c.split(',');pins.append([float(c[0]),float(c[1]),s]);continue
        a,_,shown=L.partition('=');a,_,nth=a.partition('@');shown=shown or a;nth=nth.split('=')[0]
        f=find(boxes,a,int(nth or 1))
        if not f:miss.append(a);continue
        use|=set(f);B=[min(boxes[k][0][0] for k in f),min(boxes[k][0][1] for k in f),max(boxes[k][0][2] for k in f),max(boxes[k][0][3] for k in f)];c=bg(B)
        def ink(xs):return sum(1 for x in xs if 0<=x<w for y in range(max(B[1]-4,0),min(B[3]+4,h)) if sum(abs(px[x,y][q]-c[q]) for q in range(3))>110)
        l,r=ink(range(B[0]-14,B[0]-3)),ink(range(B[2]+4,B[2]+15));cy=(B[1]+B[3])/2;s=w/52
        if len(f)>1 and max(l,r)>0:   # the leader line meets one row of the name: put the point on that row
            rows=[]
            for k in f:
                q=boxes[k][0];rows.append((sum(1 for x in list(range(B[0]-14,B[0]-3))+list(range(q[2]+4,q[2]+15)) if 0<=x<w for y in range(max(q[1],0),min(q[3],h)) if sum(abs(px[x,y][z]-c[z]) for z in range(3))>110),(q[1]+q[3])/2))
            cy=max(rows)[1]
        cx=(B[0]+min(s,(B[2]-B[0])/2)) if l>r else (B[2]-min(s,(B[2]-B[0])/2)) if r>l else (B[0]+B[2])/2
        pins.append([round(cx/w,4),round(cy/h,4),shown.strip()])
    was=[q[:] for q in pins]
    for _ in range(6):   # keep points apart so they can be tapped on a phone
        for a in range(len(pins)):
            for b2 in range(a):
                A,Bp=pins[a],pins[b2];dx,dy=(A[0]-Bp[0])*w,(A[1]-Bp[1])*h
                if abs(dx)<.066*w and abs(dy)<.066*w:
                    s=1 if A[0]>.5 else -1;A[0]=round(min(max(Bp[0]+s*.07,.03),.97),4)
                    if A[0] in(.03,.97):Bp[0]=round(A[0]-s*.07,4)
    for k,(b,t) in enumerate(boxes):
        if labs and (k in use or not(re.fullmatch(r'\W*\(?[a-d]\)?\W*',t) or any(q and (q==n(t) or len(q)>4 and q in n(t)) for q in kp))):
            m=max(2,round((b[3]-b[1])*.08));d.rectangle([b[0]-m,b[1]-m,b[2]+m,b[3]+m],fill=bg(b))
    for q,o in zip(pins,was):
        if q!=o:d.line([o[0]*w,o[1]*h,q[0]*w,q[1]*h],fill=(40,40,40),width=max(1,round(w/700)))
    os.makedirs(f'{R}/img/ospe/{key.split("/")[0]}',exist_ok=True)
    for q,s in ((lab,'_L'),(im,'')) if labs else ((im,''),):
        q=q.copy();q.thumbnail((1100,1250));q.save(f'{R}/img/ospe/{key}{s}.jpg',quality=80,optimize=True,progressive=True)
    P[key]={'w':q.size[0],'h':q.size[1],'pins':pins}
    if miss:print('MISS',key,miss)
json.dump(P,open(H+'/pins.json','w'),ensure_ascii=False,indent=0)
print(len(P),'figures')
