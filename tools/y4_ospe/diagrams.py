"""Own diagrams for the Fourth Year OSPE stations. Usage: python3 tools/y4_ospe/diagrams.py <folder for the .svg files>
The site uses JPG copies at double size: img/ospe/y4/<station>.jpg (rendered with headless Chrome)."""
import os,math,random,sys
O=sys.argv[1];os.makedirs(O,exist_ok=True)
def save(k,w,h,b):
    open(os.path.join(O,k+'.svg'),'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="Arial,Helvetica,sans-serif"><rect width="{w}" height="{h}" fill="#fff"/>{b}</svg>')
def T(x,y,s,z=18,a='middle',f='#222',w='normal',e=''):return f'<text x="{x}" y="{y}" font-size="{z}" text-anchor="{a}" fill="{f}" font-weight="{w}" {e}>{s}</text>'
def L(p,c='#222',w=3,d='',f='none'):return f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in p)}" fill="{f}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {"stroke-dasharray="+chr(34)+d+chr(34) if d else ""}/>'
def B(x,y,s,r=17):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#7a1f2b"/>'+T(x,y+6,s,18,f='#fff',w='bold')
def audio(k,air,bone):
    X=lambda i:110+i*95;Y=lambda d:70+(d+10)*3.4
    b=T(395,28,'Pure tone audiogram, right ear',19,w='bold')
    for d in range(-10,121,10):b+=L([(80,Y(d)),(710,Y(d))],'#d5d5d5',1)+T(70,Y(d)+5,d,14,'end')
    for i,f in enumerate(['250','500','1000','2000','4000','8000']):b+=L([(X(i),Y(-10)),(X(i),Y(120))],'#d5d5d5',1)+T(X(i),Y(-10)-10,f,14)
    b+=T(395,Y(120)+32,'Frequency (Hz)',16)+T(22,290,'Hearing level (dB)',16,e='transform="rotate(-90 22 290)"')
    b+=L([(X(i),Y(d)) for i,d in enumerate(air)],'#b3261e',3)
    b+=''.join(f'<circle cx="{X(i)}" cy="{Y(d)}" r="8" fill="#fff" stroke="#b3261e" stroke-width="3"/>' for i,d in enumerate(air))
    n=[(X(i),Y(d)) for i,d in enumerate(bone)];b+=L(n,'#1f4e9e',3,'3 8')
    b+=''.join(T(x-2,y+8,'&lt;',26,f='#1f4e9e',w='bold') for x,y in n)
    save(k,740,590,b)
audio('audiogram_snhl',[25,30,40,55,70,80],[25,30,38,53,68])
audio('audiogram_oto',[55,50,50,50,45,45],[5,5,10,25,10])
audio('audiogram_noise',[10,10,15,20,60,30],[10,10,12,18,58])
b=''
for n,(s,pk,h) in enumerate([('A',0,1),('B',None,0),('C',-220,.9)]):
    x0=30+n*290;X=lambda p:x0+20+(p+400)*220/600;Y=lambda v:290-v*190
    b+=L([(X(-400),290),(X(200),290)],w=2)+L([(X(0),290),(X(0),70)],'#bbb',1.5,'5 5')
    for p in(-400,-200,0,200):b+=T(X(p),312,p,13)
    b+=L([(X(p),Y(.12+(h*math.exp(-((p-pk)/75)**2) if pk is not None else .03*math.sin(p/150)))) for p in range(-400,201,8)],'#b3261e',3.5)+B(x0+130,40,s)
b+=T(450,345,'Ear canal pressure (daPa)',16)+T(18,190,'Compliance',16,e='transform="rotate(-90 18 190)"')
save('tympanogram',900,365,b)
# nephron
b='<circle cx="110" cy="110" r="46" fill="#f6dcdc" stroke="#b3261e" stroke-width="3"/>'
for r,q in((13,0),(13,2.1),(13,4.2)):b+=f'<circle cx="{110+15*math.cos(q):.0f}" cy="{110+15*math.sin(q):.0f}" r="{r}" fill="none" stroke="#b3261e" stroke-width="3"/>'
tube=lambda d,c,w=26:f'<path d="{d}" fill="none" stroke="#6b5a2a" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="{c}" stroke-width="{w-6}" stroke-linecap="round" stroke-linejoin="round"/>'
b+=tube('M500 90 L560 90 L560 560','#cfe0f5',34)
b+=tube('M250 170 L250 450 Q250 500 285 500 Q320 500 320 450 L320 360','#fbf3d0',14)
b+=tube('M320 360 L320 150','#f7c9a8')+tube('M320 150 Q320 60 370 60 Q400 60 400 100 Q400 140 440 140 Q470 140 470 100 L500 90','#cdeccd')
b+=tube('M156 110 Q180 60 200 100 Q215 150 235 90 Q250 60 250 110 L250 170','#fbe58a')
b+=B(205,55,1)+B(362,260,2)+B(435,55,3)+B(605,300,4)+T(110,185,'Glomerulus',16)+L([(20,330),(530,330)],'#999',1.5,'6 6')+T(24,322,'Cortex',14,'start','#666')+T(24,350,'Medulla',14,'start','#666')
save('nephron',660,590,b)
# refraction
b=''
for n,(s,fx) in enumerate([('A',-55),('B',70)]):
    y=140+n*250;cx=520;b+=f'<circle cx="{cx}" cy="{y}" r="95" fill="#f4f8fc" stroke="#444" stroke-width="3"/><ellipse cx="{cx-72}" cy="{y}" rx="13" ry="42" fill="#cfe0f5" stroke="#1f4e9e" stroke-width="2"/>'
    F=cx+95+fx
    for d in(-28,28):
        b+=L([(120,y+d),(cx-72,y+d)],'#b3261e',2.5)
        ex=cx+math.sqrt(95**2-0)-2;yy=lambda x:y+d*(1-(x-(cx-72))/(F-(cx-72)))
        if s=='A':b+=L([(cx-72,y+d),(cx+91,yy(cx+91))],'#b3261e',2.5)
        else:
            b+=L([(cx-72,y+d),(cx+93,yy(cx+93))],'#b3261e',2.5)+L([(cx+93,yy(cx+93)),(F,y)],'#b3261e',2,'5 6')
    b+=f'<circle cx="{F}" cy="{y}" r="5" fill="#222"/>'+B(60,y,s)
b+=T(230,250,'Parallel rays from a distant object',15)+T(640,60,'Retina',15,'start')+L([(636,60),(600,95)],'#666',1.5)
save('refractive_errors',760,510,b)
# visual pathway (seen from above)
b='';R='#b3261e';U='#1f4e9e'
for cx in(220,520):b+=f'<circle cx="{cx}" cy="80" r="50" fill="#f4f8fc" stroke="#444" stroke-width="3"/>'
b+=T(220,20,'Left eye',16)+T(520,20,'Right eye',16)
P=lambda d,c:f'<path d="{d}" fill="none" stroke="{c}" stroke-width="5"/>'
b+=P('M190 122 C205 200 330 215 345 250 C330 300 270 320 250 360',U)+P('M250 122 C262 190 355 205 372 240 C400 290 470 310 482 360',R)
b+=P('M550 122 C535 200 410 215 395 250 C410 300 470 320 490 360',R)+P('M490 122 C478 190 385 205 368 240 C340 290 270 310 258 360',U)
for x,c in((252,U),(488,R)):b+=f'<ellipse cx="{x}" cy="372" rx="26" ry="16" fill="#eee" stroke="#444" stroke-width="2.5"/>'
b+=P('M245 388 C130 400 110 500 300 590',U)+P('M258 388 C262 470 290 530 325 580',U)+P('M495 388 C610 400 630 500 440 590',R)+P('M482 388 C478 470 450 530 415 580',R)
b+='<path d="M285 600 Q330 560 365 600 L365 640 L300 640 Z" fill="#eee" stroke="#444" stroke-width="2.5"/><path d="M455 600 Q410 560 375 600 L375 640 L440 640 Z" fill="#eee" stroke="#444" stroke-width="2.5"/>'
b+=T(370,668,'Visual cortex',16)+T(520,378,'Lateral geniculate body',15,'start')
cut=lambda x1,y1,x2,y2:L([(x1,y1),(x2,y2)],'#111',6)
b+=cut(195,172,275,150)+B(172,180,1)+cut(370,205,370,285)+B(370,185,2)+cut(270,295,320,335)+B(250,290,3)+cut(110,470,170,450)+B(92,480,4)+cut(250,480,300,462)+B(322,452,5)
save('visual_pathway',740,685,b)
# epidermis
random.seed(4);b='';lay=[('A',40,80,'#e9c7a0'),('B',80,102,'#f7e6d8'),('C',102,160,'#e3b6c4'),('D',160,330,'#efc9d6'),('E',330,385,'#d79ab4')]
wave=lambda x:18*math.sin(x/60)
for s,y1,y2,c in lay:
    k1=lambda x:wave(x)*(y1-40)/345;k2=lambda x:wave(x)*(y2-40)/345
    b+=L([(x,y1+k1(x)) for x in range(60,641,10)]+[(x,y2+k2(x)) for x in range(640,59,-10)],'#a06a80',1.2,'',c)
for y in range(48,80,8):b+=L([(x,y+2*math.sin(x/17+y)) for x in range(60,641,12)],'#b98d5c',1.2)
def cell(x,y,rx,ry,n,g=0):
    s=f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rx}" ry="{ry}" fill="#f8e4ec" stroke="#a06a80" stroke-width="1.4"/><ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{n}" ry="{n*.8:.1f}" fill="#6a3d7c"/>'
    if g:s+=''.join(f'<circle cx="{x+random.uniform(-rx*.8,rx*.8):.0f}" cy="{y+random.uniform(-ry*.6,ry*.6):.0f}" r="1.8" fill="#3a1850"/>' for _ in range(9))
    return s
for r,y in enumerate((118,142)):b+=''.join(cell(x,y+wave(x)*.3,22,9,5,1) for x in range(84+r*20,625,46))
for r,y in enumerate((182,214,246,278,310)):b+=''.join(cell(x,y+wave(x)*(.4+r*.12),18,14,7) for x in range(82+(r%2)*19,625,39))
b+=''.join(cell(x,358+wave(x)*.93,9,20,7) for x in range(72,632,20))
b+=L([(x,385+wave(x)) for x in range(60,641,10)]+[(640,460),(60,460)],'#c98',1,'','#fbe3e3')
b+=T(350,440,'Dermis',17,f='#855')+''.join(B(675,(y1+y2)/2,s,13) for s,y1,y2,_ in lay)+''.join(L([(642,(y1+y2)/2),(660,(y1+y2)/2)],'#666',1.5) for _,y1,y2,_ in lay)
save('skin_layers',710,475,b)
