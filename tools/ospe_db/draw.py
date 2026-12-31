"""Own drawings for Third Year (charts and simple diagrams, no copied art). Usage: draw.py   (needs playwright)
Writes img/ospe/y3/own_*.jpg and their numbered points into pins.json."""
import json,os,math,io
from playwright.sync_api import sync_playwright
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H));O={}
T=lambda x,y,s,a='middle',z=22,c='#222',x2='':f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{z}" fill="{c}" {x2}>{s}</text>'
L=lambda x1,y1,x2,y2,c='#333',w=2,d='':f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" {"stroke-dasharray=%r"%d if d else ""}/>'
def pyr(vals):
    s=T(300,34,'Male')+T(620,34,'Female');ages=['0-4','5-9','10-14','15-19','20-24','25-29','30-34','35-39','40-44','45-49','50-54','55-59','60-64','65-69','70-74','75-79','80+']
    for i,(a,v) in enumerate(zip(ages,vals)):
        y=560-i*31;w=v*38;s+=f'<rect x="{425-w}" y="{y}" width="{w}" height="27" fill="#4f7ea8"/><rect x="495" y="{y}" width="{w*.97}" height="27" fill="#b5566b"/>'+T(460,y+20,a,z=16)
    for k in range(0,11,2):s+=T(425-k*38,612,k,z=16)+T(495+k*38,612,k,z=16)
    return s+T(460,640,'Percentage of the population',z=18),920,655
O['pyr1']=pyr([9.3,8.6,7.7,6.8,5.9,5,4.3,3.6,3,2.5,2,1.6,1.2,.9,.6,.4,.2])+([],)
O['pyr2']=pyr([5.6,5.6,5.5,5.5,5.5,5.4,5.4,5.3,5.2,5.1,4.9,4.6,4.2,3.6,2.8,1.9,1.2])+([],)
O['pyr3']=pyr([2.4,2.7,3,3.3,3.7,4.3,5,5.6,5.9,6.2,6.5,6.4,5.9,5.1,4.1,3,2.2])+([],)
def axes(w,h,xl,yl):return L(110,40,110,h-90)+L(110,h-90,w-40,h-90)+T((w+70)/2,h-30,xl)+T(0,0,yl,x2=f'transform="translate(44,{(h-50)/2}) rotate(-90)"')
def sig(x0,top,base,w,h,mid,k=.022,col='#7a1f2b',bot=None):
    p=[];y0=h-90
    for x in range(110,w-60,6):v=base+(top-base)/(1+math.exp(-k*(x-mid)));p.append(f'{x},{y0-v*(y0-60)/100:.1f}')
    return f'<polyline points="{" ".join(p)}" fill="none" stroke="{col}" stroke-width="5"/>'
def dose(cs,pins,xl='Log dose of drug',yl='Response (%)'):
    w,h=900,620;s=axes(w,h,xl,yl)
    for v in (0,50,100):y=h-90-v*(h-150)/100;s+=L(102,y,110,y)+T(94,y+7,v,'end',18)
    for c in cs:s+=sig(0,*c[:2],w,h,*c[2:])
    return s,w,h,[[x/w,y/h,n] for x,y,n in pins]
C1,C2,C3,C4='#7a1f2b','#2f6690','#3a7d44','#c77d1e'
def act():   # activity of one receptor with four kinds of ligand
    w,h=900,620;s=axes(w,h,'Log concentration of ligand','Receptor activity');b=30;s+=T(122,h-90-b*(h-150)/100-12,'resting activity','start',16,'#666')
    for t,c in ((100,C1),(65,C2),(b,C3),(3,C4)):s+=sig(0,t,b,w,h,430,.022,c)
    f=lambda v:(h-90-v*(h-150)/100)/h
    return s,w,h,[[.91,f(100),'Full agonist'],[.91,f(65),'Partial agonist'],[.91,f(b),'Neutral antagonist'],[.91,f(3),'Inverse agonist']]
O['dose1']=act()
O['dose2']=dose([(100,0,270,.024,C1),(100,0,470,.024,C2),(48,0,330,.024,C3)],[(270,300,'Agonist alone'),(470,300,'Agonist with a competitive antagonist'),(780,310,'Agonist with a non-competitive antagonist')])
O['dose3']=dose([(100,0,250,.026,C1),(100,0,470,.026,C2),(52,0,640,.026,C3)],[(250,300,'Drug A'),(470,300,'Drug B'),(800,310,'Drug C')])
def shell():
    import random
    r=random.Random(4);s='<rect x="150" y="60" width="200" height="560" rx="6" fill="#e9d9b5" stroke="#444" stroke-width="4"/><rect x="138" y="520" width="224" height="112" rx="4" fill="#c9a040" stroke="#444" stroke-width="4"/><rect x="162" y="66" width="176" height="26" fill="#cdb68a" stroke="#444"/>'
    for a in range(9):
        for b in range(8):s+=f'<circle cx="{174+b*22+(a%2)*7}" cy="{106+a*21}" r="9.5" fill="#8f949a" stroke="#444"/>'
    s+='<rect x="162" y="304" width="176" height="96" fill="#a7825a" stroke="#444" stroke-width="2"/>'+''.join(L(162,316+q*14,338,316+q*14,'#7d5d3d',1) for q in range(6))
    s+='<rect x="162" y="402" width="176" height="200" fill="#55585c" stroke="#444"/>'+''.join(f'<circle cx="{r.randint(168,332)}" cy="{r.randint(408,596)}" r="2.4" fill="#c4c8cc"/>' for _ in range(330))+'<rect x="226" y="592" width="48" height="40" fill="#e8e2d0" stroke="#333" stroke-width="3"/>'
    p=[[190,'Pellets (shot)'],[352,'Wad'],[500,'Propellant (gunpowder)'],[612,'Primer (percussion cap)'],[79,'Top closure disc']]
    e={190:330,352:338,500:338,612:274,79:338}
    for y,n in p:s+=L(e[y],y,460,y)
    s+=L(150,250,80,250);return s,540,690,[[475/540,y/690,n] for y,n in p]+[[66/540,250/690,'Case (tube)']]
O['shell']=shell()
def rnd():
    import random
    r=random.Random(2);s='<path d="M170 300 L170 210 Q180 90 240 50 Q300 90 310 210 L310 300 Z" fill="#b8733a" stroke="#333" stroke-width="4"/><rect x="158" y="230" width="164" height="370" rx="4" fill="#d9b65c" stroke="#333" stroke-width="4"/><path d="M172 300 L172 232 L308 232 L308 300 Z" fill="#a5642f"/><rect x="176" y="302" width="128" height="262" fill="#55585c" stroke="#444"/>'
    s+=''.join(f'<circle cx="{r.randint(182,298)}" cy="{r.randint(308,558)}" r="2.6" fill="#c4c8cc"/>' for _ in range(260))+'<rect x="146" y="600" width="188" height="22" fill="#c9a040" stroke="#333" stroke-width="4"/><rect x="214" y="578" width="52" height="42" fill="#e8e2d0" stroke="#333" stroke-width="3"/>'
    p=[(110,268,'Bullet'),(430,304,'Propellant (gunpowder)'),(596,266,'Primer (percussion cap)'),(520,322,'Cartridge case')]
    for y,x,n in p[:3]:s+=L(x,y,440,y)
    s+=L(158,520,80,520);return s,520,680,[[456/520,y/680,n] for y,x,n in p[:3]]+[[64/520,520/680,'Cartridge case']]
O['round']=rnd()
def bore():
    s=''
    for cx,rf in ((230,1),(630,0)):
        s+=f'<circle cx="{cx}" cy="230" r="170" fill="#8d9298" stroke="#333" stroke-width="4"/><circle cx="{cx}" cy="230" r="{104 if rf else 112}" fill="#17191b"/>'
        if rf:
            for k in range(6):
                a=k*math.pi/3;b=a+math.pi/6.2;P=lambda t,r:f'{cx+r*math.cos(t):.1f},{230+r*math.sin(t):.1f}'
                s+=f'<path d="M{P(a,100)} L{P(a,126)} A126 126 0 0 1 {P(b,126)} L{P(b,100)} Z" fill="#17191b"/>'
            s+=L(cx+118*math.cos(.25),230+118*math.sin(.25),430,330,'#c33',3)
            s+=L(cx+107*math.cos(-.78),230+107*math.sin(-.78),430,90,'#c33',3)
    return s+T(230,440,'A')+T(630,440,'B'),860,470,[[.5,90/470,'Land'],[.5,335/470,'Groove']]
O['bore']=bore()
def wound():
    import random
    r=random.Random(7);s='<rect width="760" height="600" fill="#e8bd9a"/><circle cx="330" cy="300" r="150" fill="#6b5a52" opacity=".35"/><circle cx="330" cy="300" r="120" fill="#4a3f3a" opacity=".35"/>'
    for _ in range(330):
        a=r.random()*6.283;d=88+abs(r.gauss(0,75));x,y=330+d*math.cos(a),300+d*math.sin(a)
        if d<250:s+=f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r.choice([2.5,3,3.6])}" fill="#5d1d1d"/>'
    s+='<circle cx="330" cy="300" r="82" fill="#b5533f"/><circle cx="330" cy="300" r="58" fill="#5b5754"/><circle cx="330" cy="300" r="40" fill="#2a0c0c"/>'
    p=[(330,300,120,'Entrance hole'),(330+50*.7,300-50*.7,220,'Grease (dirt) collar'),(330+71,300,320,'Abrasion collar'),(330+112*.85,300+112*.55,420,'Blackening (soot)'),(330+185*.75,300+185*.66,520,'Tattooing (powder)')]
    s+=''.join(L(x,y,690,z) for x,y,z,n in p);return s,760,600,[[708/760,z/600,n] for x,y,z,n in p]
O['wound']=wound()
def torso():
    s='<rect width="640" height="620" fill="#fff"/><path d="M255 20 L255 85 Q250 115 180 130 Q95 145 82 215 L58 420 L118 430 L140 290 Q150 400 138 500 L132 610 L508 610 L502 500 Q490 400 500 290 L522 430 L582 420 L558 215 Q545 145 460 130 Q390 115 385 85 L385 20" fill="#f0cfb2" stroke="#6b4a36" stroke-width="4"/><path d="M200 152 Q270 160 314 172 M440 152 Q370 160 326 172" fill="none" stroke="#a87c5e" stroke-width="3"/><circle cx="235" cy="285" r="7" fill="#a87c5e"/><circle cx="405" cy="285" r="7" fill="#a87c5e"/><ellipse cx="312" cy="498" rx="5" ry="8" fill="#a87c5e"/>'
    s+='<path d="M165 150 Q250 215 320 235 Q390 215 475 150 M320 235 L320 480 Q334 498 320 516 L320 606" fill="none" stroke="#b3261e" stroke-width="5" stroke-dasharray="14 9"/>';return s,640,620,[]
O['incis']=torso()
def fp():
    s=''
    arc='';lp='';wh=''
    for k in range(9):y=300-k*24;arc+=f'<path d="M40 {y} Q90 {y} 130 {y-38-k*2} Q150 {y-50-k*2} 170 {y-38-k*2} Q210 {y} 260 {y}"/>'
    for k in range(8):r=9+k*13;lp+=f'<path d="M{370-r} 320 L{442-r} 190 A{r} {r*1.15} 0 0 1 {442+r} 190 L{370+r} 320"/>'
    for k in range(9):r=6+k*12;wh+=f'<ellipse cx="750" cy="190" rx="{r*.86}" ry="{r*1.12}"/>'
    return f'<g fill="none" stroke="#222" stroke-width="5" stroke-linecap="round">{arc}{lp}{wh}</g>'+T(150,380,'A')+T(450,380,'B')+T(750,380,'C'),900,400,[]
O['fprint']=fp()
P=json.load(open(H+'/pins.json'))
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome');g=b.new_page(device_scale_factor=1.25)
    for k,(s,w,h,pins) in O.items():
        g.set_viewport_size({'width':w,'height':h});g.set_content(f'<style>*{{margin:0}}text{{font-family:Arial,sans-serif}}</style><svg width="{w}" height="{h}" style="background:#fff">{s}</svg>')
        im=Image.open(io.BytesIO(g.screenshot())).convert('RGB');im.save(f'{R}/img/ospe/y3/own_{k}.jpg',quality=88,optimize=True);P[f'y3/own_{k}']={'w':im.size[0],'h':im.size[1],'pins':[[round(a,4),round(c,4),n] for a,c,n in pins]}
    b.close()
json.dump(P,open(H+'/pins.json','w'))
