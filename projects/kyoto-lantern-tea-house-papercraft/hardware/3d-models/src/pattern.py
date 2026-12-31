"""MachiyaGlow. Flat coordinates in mm, XYZ in mm, front faces -Y. Run from project root."""
import math, json, random, itertools, functools, sys
from math import cos,sin,pi,hypot,sqrt
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from shapely import Polygon, unary_union, constrained_delaunay_triangles
OUT=Path('output'); W=Path('work'); W.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
S=300/25.4
cream='#ffedc5'; ink='#30212a'; wood='#713d30'; light='#ae6240'; red='#be3a24'; gold='#efb45a'; slate='#344254'; moss='#596447'; navy='#143451'
A=np.array
@functools.lru_cache(None)
def font(size,serif=False):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/'+('NotoSerifCJK-Bold.ttc' if serif else 'NotoSansCJK-Regular.ttc'),size,index=2)
def R(x,y,w,h): return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def pt(x,y): return round((X+x)*S),round((Y+y)*S)
def stroke(c): return '#555555' if bw else c
def line(p,c=ink,w=.2,force=False):
    d.line([pt(*q) for q in p],fill=c if force else stroke(c),width=max(1,round(S*w)),joint='curve')
def poly(p,c,b=None,w=.2,lit=None):
    pts=[pt(*q) for q in p]; d.polygon(pts,fill='white' if bw else c)
    if b or bw: line(p+[p[0]],b or '#555555',w)
    if lit: em.polygon(pts,fill=lit)
def rect(x,y,w,h,*args,**kw):poly(R(x,y,w,h),*args,**kw)
def text(x,y,t,h,c=ink,anchor='mm',serif=False,force=False):
    d.text(pt(x,y),str(t),font=font(round(S*h),serif),fill=c if force else stroke(c),anchor=anchor)
def dot(x,y,r,c,b=None):
    d.ellipse([pt(x-r,y-r),pt(x+r,y+r)],fill='white' if bw else c,outline=stroke(b or c) if b or bw else None,width=2)
def dash(a,b,valley=False):
    vec=A(b)-a; L=np.linalg.norm(vec); vec=vec/L; s=0
    line([a,b],'white',.44,True)
    while s<L:
        for k in ([2.7,.45] if valley else [1.45]):
            if s<L: line([A(a)+vec*s,A(a)+vec*min(s+k,L)],'#151515' if bw else ('#145f89' if valley else '#9b311d'),.235,True)
            s+=k+.76
def start(i,x,y,tag,tx,ty):
    global X,Y,part
    X,Y=x,y;part=dict(i=i,x=x,y=y,page=page,faces=[],tabs=[],cuts=[],folds=[],marks=[],labels=[(tx-x,ty-y,'P%d  '%i+tag)])
    parts.append(part)
def face(p,o,u,v,c,b=None):
    shape=Polygon(p); assert shape.is_valid,(part['i'],shape)
    part['faces'].append((shape,A(o),A(u),A(v),c));poly(p,c,b)
def panel(x,y,w,h,o,u,v,c):face(R(x,y,w,h),o-A(u)*x-A(v)*y,u,v,c)
def fold(a,b,valley=False): part['folds'].append((a,b,valley))
def cut(*p):part['cuts'].append(list(p))
def mark(n,x,y):part['marks'].append((str(n),x,y))
def tab(n,a,b,depth=5,valley=False,trim=1.3):
    # Right normal in Cartesian space. A clockwise screen contour puts the tab outside.
    a,b=A(a,dtype=float),A(b,dtype=float); t=(b-a)/np.linalg.norm(b-a);v=A([t[1],-t[0]])*depth
    p=[a,b,b+v-trim*t,a+v+trim*t]; part['tabs'].append((str(n),Polygon(p)));poly(p,'#f4ede1');fold(a,b,valley)
def base(i,x,y,z,w,h,t,c,n,tx,ty,name):
    start(i,x,y,name,tx,ty); a,b=(0,0) if i==1 else centers[i];o=A([a-w/2,b+h/2,z]);u=A([1,0,0]);v=A([0,-1,0]);down=A([0,0,-1]);
    panel(0,0,w,h,o,u,v,c);panel(-t,0,t,h,o+t*down,-down,v,c);panel(w,0,t,h,o+w*u,down,v,c)
    panel(0,-t,w,t,o+t*down,u,-down,c);panel(0,h,w,t,o+h*v,u,down,c)
    for a,b in zip(R(0,0,w,h),R(0,0,w,h)[1:]+[(0,0)]):fold(a,b)
    for j,(a,b,xp,yp) in enumerate([((0,0),(0,-t),-t/2,2.4),((w,-t),(w,0),w+t/2,2.4),((w,h),(w,h+t),w+t/2,h-2.4),((0,h+t),(0,h),-t/2,h-2.4)]):
        tab(n+j,a,b,min(5,t-.4),trim=1);mark(n+j,xp,yp)
    if i==1:
        for yy in [-t,h]:
            rect(0,yy,w,t,'#323340');rect(0,yy+1,w,.6,gold);rect(0,yy+t-2,w,.45,light)
            for xx in range(5,155,10):diamond(xx,yy+4,1.4,gold)
        for xx in [-t,w]:rect(xx,0,t,h,'#333745');rect(xx+3,0,.6,h,gold)
    else:
        for yy in [-t,h]:rect(0,yy,w,t,'#686065');rect(0,yy+.55,w,.55,'#c5b9a1')
        for xx in [-t,w]:rect(xx,0,t,h,'#797275');rect(xx+.55,0,.45,h,'#bfb7a8')
        rect(.6,.6,w-1.2,h-1.2,c,'#6d6662',.25)
def diamond(x,y,r,c):poly([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],c)
def maple(x,y,r,c,angle=0):
    p=[]
    for i,k in enumerate([1,.44,.9,.37,.87,.39,.62,.17,.62,.39,.87,.37,.9,.44]):
        a=angle-pi/2+i*2*pi/14;p.append((x+cos(a)*r*k,y+sin(a)*r*k))
    poly(p,c);line([(x,y),(x-sin(angle)*r,y+cos(angle)*r)],wood,.14)
def garden():
    base(1,27.5,43,8,155,130,8,'#b2a488',1,19.5,29,'庭台  /  Hinged deck')
    for k in range(1050):
        x=rng.uniform(1,154);y=rng.uniform(1,129)
        if (17<x<138 and 11<y<85) or bw:continue
        dot(x,y,rng.uniform(.12,.47),rng.choice(['#e4d5b7','#89775f','#c7b997']))
    for a,b,r in [(23,106,19),(122,110,19),(140,93,11),(8,80,6),(147,28,6)]:
        for j in range(14):
            x=a+rng.uniform(-.69,.69)*r;y=b+rng.uniform(-.61,.61)*r
            dot(x,y,min(x-.4,154.6-x,129.6-y,rng.uniform(.21,.55)*r),rng.choice([moss,'#777849','#93914e']))
    for j in range(2):
        for k in range(3):
            x,y=58+k*13+(j%2)*3,101+13*j; poly([(x,y+2),(x+9,y),(x+12,y+7),(x+10,y+11),(x+2,y+11),(x-1,y+8)],'#8f8b83','#e9dbb6',.55)
    for k in range(38):maple(rng.uniform(4,151),rng.uniform(88,126),rng.uniform(1.2,3.1),rng.choice([red,'#dc7829','#8b3225']),k)
    rect(16.5,11,122,74,'#554136',ink);rect(22,16,111,64,'#e8cd98')
    # Hatch opens downward, the rear long edge stays attached.
    cut((47.5,18),(47.5,78),(107.5,78),(107.5,18));fold((47.5,18),(107.5,18))
    dot(77.5,48,19,'#f5e8c9',wood);text(77.5,46,'Ø38 LED',4,wood);text(77.5,52,'无明火  /  LED ONLY',2.5,wood)
    for j in range(8):
        a=j*pi/4; u=cos(a);v=sin(a);line([(77.5+20.5*u-8.49*v,48+20.5*v+8.49*u),(77.5+20.5*u+8.49*v,48+20.5*v-8.49*u)],wood,.3)
        if j%2==0:mark(6+j//2,77.5+23*u,48+23*v)
    for n,x,y in [(10,77.5,82.5),(11,77.5,13.5),(12,19,48),(13,136,48),(51,125.5,113.5),(52,129,112)]:mark(n,x,y)
    for x,y,w,h in [(59.5,85,36,14),(7.5,101,20,20)]:rect(x,y,w,h,'#807463','#eed19b',.25)
    line([(121.5,110),(129.5,110)],cream,.4);line([(125.5,106),(125.5,114)],cream,.4)
    start(2,34,194,'灯圈  /  LED collar',34,189);s=41*math.tan(pi/8)
    for j in range(8):
        a=j*pi/4;u=A([-sin(a),cos(a),0]);o=A([20.5*cos(a),17+20.5*sin(a),16])-s/2*u
        panel(j*s,0,s,8,o,u,[0,0,-1],wood);rect(j*s,1,s,.55,gold)
        if j:fold((j*s,0),(j*s,8))
        if j%2==0:tab(6+j//2,((j+1)*s,8),(j*s,8),5,True)
    tab(5,(8*s,0),(8*s,8));mark(5,2.6,4)
    base(3,33,234,13,36,14,5,'#b4aca0',21,28,223,'下阶  /  Lower step');base(4,107,234,18,31,10,5,'#cac0ad',25,102,223,'上阶  /  Upper step')
    note(22,265,'台面三边实线切开，后边虚线留作铰链。灯圈四脚外翻，贴在八角线外。')
    note(22,272,'Cut three sides of the hatch. Fold the four collar feet out. Secure hatch underneath with tape.')
ex=[1,0,0];dn=[0,0,-1];south=[0,-1,0]
centers={3:(0,-27),4:(0,-25),17:(-60,-46),18:(-60,-46),19:(-60,-46)}
def beam(x,y,w,h):
    rect(x,y,w,h,ink); a=.45
    if min(w,h)>1:rect(x+a,y+a,w-2*a,h-2*a,wood)
    if w>h:line([(x+.3,y+.6),(x+w-.3,y+.6)],light,.34)
    else:line([(x+.6,y+.3),(x+.6,y+h-.3)],light,.34)
def window(x,y,w,h,n,m,cuttable=False):
    rect(x-1.5,y-1.5,w+3,h+3,wood,ink,.5);rect(x,y,w,h,ink)
    for i in range(n):
        for j in range(m):
            a,b=x+w/n*i+.8,y+h/m*j+.85;ww=w/n-1.6;hh=h/m-1.7
            rect(a,b,ww,hh,['#ffdb91','#ffdfa0','#ffe9b3'][j%3],ink,.18,'#ff9c39')
            if cuttable:
                holes.append((part['i'],a,b,ww,hh));
                for off in [0,1]:line([(a+ww/2-.65,b+hh/2+off*1.3-.65),(a+ww/2+.65,b+hh/2-off*1.3+.65)],'#b38655',.14)
    beam(x-2,y+h+1,w+4,2)
def planks(x,y,w,h):
    rect(x,y,w,h,wood)
    for k in range(0,int(w)-2,4):
        rect(x+k,y,min(3.65,w-k),h,['#995138','#854732','#a65f3f'][k%3],ink,.18)
        if not bw:line([(x+k+1,y+.5),(x+k+1.3,y+h*.6),(x+k+.8,y+h-.35)],light,.2)
def facade(i,y):
    front=i==5;start(i,22,y,'正面  /  Front' if front else '背面  /  Rear',151,y+4)
    panel(0,0,122,125,[-61,-20,133] if front else [61,54,133],ex if front else [-1,0,0],dn,'#e6c493')
    planks(0,105,122,20);planks(0,43,122,17)
    for x in [0,40,78,118]:beam(x,0,4,125)
    for yy,h in [(0,5),(9,2),(43,4),(56,6),(105,3),(120,5)]:beam(0,yy,122,h)
    for k in range(15):
        x=4+k*7.7;rect(x,0,3.1,6,light,ink,.32);diamond(x+1.55,3,1.08,gold)
    for x in [7,45,83]:window(x,14,32,26,4,3,False)
    if front:
        for x in [7,83]:window(x,66,32,36,4,4,True)
        planks(44,62,34,58);window(46,64,30,36,6,3);beam(60,62,2,58)
        for x in [47,63]:rect(x,104,12,13,wood,ink,.45);dot(x+6,110,1,gold)
        mark(20,61,48)
    else:
        for x in [9,47,85]:window(x,71,28,25,3,3)
        for k in range(3):
            x=22+38*k;dot(x,52,3.6,ink);maple(x,52,3,gold)
    for j,x in enumerate([2.5,119.5]):mark(([14,16] if front else [17,15])[j],x,59)
    tab(i+5,(122,125),(0,125),5,trim=5)
    for j,s in enumerate((['×  只挖下层两侧窗格','Cut marked panes only','背贴 38 × 42 mm','Vellum, two pieces','20  雨棚上沿朝上','Fold awning tab up'] if front else ['背墙印花可完整保留。','Leave rear panes intact.','14–17  侧墙舌贴背面','Glue side tabs inside.','10–13  墙脚向内折','Fold wall feet inward.'])):note(151,y+16+j*7,s,2.65)
def side(i,x):
    left=i==7;start(i,x,36,'左山墙  /  Left' if left else '右山墙  /  Right',x-5,26)
    p=[(0,30),(37,0),(74,30),(74,155),(0,155)]
    face(p,[-61,54,163] if left else [61,-20,163],south if left else [0,1,0],dn,'#edcfa1')
    for j in range(1,8):
        xx=37+(j-4)*7;top=abs(xx-37)*30/37+2;beam(xx-1.2,top,2.4,30-top)
    for a,b in zip(p[:2],p[1:3]):line([a,b],ink,1.2)
    dot(37,19,7.8,wood,ink);dot(37,19,6.3,'#f4d196');maple(37,19,6,red)
    planks(0,120,74,35);planks(0,74,74,16)
    for xx in [0,35,70]:beam(xx,30,4,125)
    for yy,h in [(30,5),(74,4),(86,6),(120,4),(150,5)]:beam(0,yy,74,h)
    for xx in [8,43]:window(xx,44,23,25,3,3);window(xx,98,23,18,3,2)
    for j in range(6):diamond(7+12*j,82,2.3,gold)
    tab(i+5,(74,155),(0,155),5,trim=5);tab(15 if left else 16,(0,155),(0,30),5);tab(14 if left else 17,(74,30),(74,155),5)
    for k,(a,b) in enumerate(zip(p[:2],p[1:3])):
        u=(A(b)-a)/hypot(37,30);tab(([18,19] if left else [29,30])[k],A(a)+u*2,A(b)-u*2,5,trim=2)
def tiles(w,h):
    rect(0,0,w,h,slate);m=round(w/7);n=round(h/6.5)
    for j in range(n):
        y=h*j/n;sy=h/n
        for i in range(m):
            x=i*w/m;s=w/m;col=['#475365','#3b475b','#515e6d','#435162'][(i*3+j*7+i*j)%4]
            poly([(x,y),(x+s,y),(x+s,y+sy-.8),(x+s*.75,y+sy-.25),(x+s*.24,y+sy-.25),(x,y+sy-.8)],col,'#252a38',.21)
            if not bw:line([(x+.55,y+sy-1.15),(x+s*.35,y+sy-.65),(x+s*.67,y+sy-.65),(x+s-.55,y+sy-1.15)],'#8090a0',.25)
    for i in range(m+1):
        x=min(w-.68,max(.68,i*w/m));rect(x-.6,0,1.2,h,'#253144');line([(x-.23,.12),(x-.23,h-.15)],'#7e8d9b',.32)
def canopy():
    global Y
    start(9,38,216,'门廊瓦檐  /  Awning',38,205);l=hypot(20,9);v=A([0,-20,-9])/l
    panel(0,0,134,l,[-67,-20,82],ex,v,slate);tiles(134,l);panel(0,l,134,6,[-67,-40,73],ex,dn,wood)
    fold((0,l),(134,l));tab(20,(6,0),(128,0),6,True)
    for j in range(19):diamond(4+j*7,l+3,2,gold)
    mark(31,67,l*.8-2.175);cut((36,l*.7-.9),(36,l*.7+.9))
    note(28,259,'屋顶背面配对见第 4 页。雨棚左侧短实线穿棉线，吊起 P11。')
    note(28,266,'See sheet 4 for roof seams. Pass the lantern thread through the short slit in P9.')
    note(28,273,'两侧山墙的斜舌向屋内折。 Fold sloping tabs inward.')
def roof():
    global Y
    L=hypot(37,30);l=47*L/37;v=A([0,-37,-30])/L
    start(12,30,38+l,'双坡屋面  /  Main roof',30,26)
    panel(0,0,150,l,[-75,17,163],ex,v,slate);panel(0,-l,150,l,[-75,64,163-47*30/37],ex,[0,-37/L,30/L],slate)
    tiles(150,l); Y-=l;tiles(150,l);Y+=l
    fold((0,0),(150,0))
    for j,s in enumerate([-1,1]):
        panel(0,l if s==1 else -l-5,150,5,[-75,17-47*s,163-47*30/37-(5 if s==-1 else 0)],ex,[0,0,-s],ink);fold((0,l*s),(150,l*s));mark(35 if s==-1 else 34,75,s*(l+2.5))
    for n,x,y in [(18,16.5,-25),(19,16.5,25),(29,133.5,25),(30,133.5,-25)]:mark(n,x,y)
    mark(32,75,-10);mark(33,75,10)
    a=158+5-6*30/37; sec=[(-11,163-11*30/37),(-6,a),(-3,165),(3,165),(6,a),(11,163-11*30/37)]
    start(13,30,184,'脊瓦  /  Ridge cap',30,177);y=0
    for j,((r,z),(r2,z2)) in enumerate(zip(sec,sec[1:])):
        h=hypot(r2-r,z2-z);panel(0,y,150,h,[-75,17-r,z],ex,[0,(r-r2)/h,(z2-z)/h],['#344150','#576578','#263043','#4e5b6b','#344150'][j]);
        for k in range(15):rect(k*10+.2,y,.65,h,'#1d2635');line([(k*10+1,y),(k*10+1,y+h)],'#919ca5',.26)
        if j:fold((0,y),(150,y),j in (1,4))
        y+=h
    mark(32,75,3);mark(33,75,y-3)
    for i,yy,s in [(14,231,1),(15,252,-1)]:
        start(i,30,yy,'前桁  /  Front trim' if i==14 else '后桁  /  Rear trim',30,yy-5)
        pts=[(0,0),(150,0),(150,6)]
        for x in range(150,0,-10):pts.extend([(x-2,6),(x-5,9),(x-8,6),(x-10,6)])
        face(pts,[-75*s,17-47.15*s,163-47*30/37],[s,0,0],dn,wood);rect(0,.5,150,.75,gold)
        for k in range(15):
            x=k*10+5;diamond(x,4.5,3.3,ink);diamond(x,4.5,2.45,gold);diamond(x,4.5,1.25,wood);dot(x-4,3.5,.55,cream);dot(x+4,3.5,.55,cream)
        mark(i+20,75,2.6)
    note(25,270,'18 / 19 / 29 / 30  在屋面背面粘山墙斜舌。34 / 35  桁条背贴檐口。')
    note(25,277,'Transfer numbers to underside. Glue ridge wings only. Front slope faces the bottom of this sheet.')
