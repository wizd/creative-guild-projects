"""OrigamiScope. Run with Python 3.11+, Pillow, numpy, shapely. All dimensions in mm.
Sheet coordinates run downwards. Flight coordinates use +Z up, -Y forward.
"""
import json, math, random, zlib, itertools, sys
from pathlib import Path
from functools import lru_cache
from math import cos,sin,pi,hypot,sqrt
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from shapely import orient_polygons
W=Path('work'); OUT=Path('output'); ART=W/'art'
for d in (W,ART,OUT):d.mkdir(parents=True,exist_ok=True)
D=300/25.4
INK='#112039'; NAVY='#172942'; ICE='#96eadf'; SKY='#578ea7'; GOLD='#ffbe46'; PAPER='#ffffff'; LILAC='#abb0e5'; DARK='#0b1229'
SANS='/usr/share/fonts/truetype/liberation/LiberationSans-'
CJK='/usr/share/fonts/opentype/noto/NotoSansCJK-'
@lru_cache(None)
def font(size,bold,zh):
    return ImageFont.truetype((CJK if zh else SANS)+('Bold' if bold else 'Regular')+('.ttc' if zh else '.ttf'),size,index=2 if zh else 0)
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def ngon(x,y,r,n=6,a=0):return [(x+r*cos(a+i*2*pi/n),y+r*sin(a+i*2*pi/n)) for i in range(n)]
def rgb(c):return ImageColor.getrgb(c) if isinstance(c,str) else c
def tint(a,b,f):return tuple(round(s+(t-s)*f) for s,t in zip(rgb(a),rgb(b)))
class Pen:
    def __init__(self,img,offset=(0,0),bw=False):
        self.img=img; self.draw=ImageDraw.Draw(img); self.o=offset; self.bw=bw
    def pt(self,p):return tuple(round((x+y)*D) for x,y in zip(p,self.o))
    def poly(self,pts,fill=None,edge=None,w=.18):
        if fill and self.bw:fill=PAPER
        if edge and self.bw:edge='#555555'
        self.draw.polygon([self.pt(p) for p in pts],fill=fill,outline=edge,width=max(1,round(w*D)))
    def line(self,pts,c=INK,w=.2,dash=(),raw=False):
        if self.bw and not raw:c='#666666'
        if not dash:
            self.draw.line([self.pt(p) for p in pts],fill=c,width=max(1,round(w*D)),joint='curve');return
        for a,b in zip(pts,pts[1:]):
            d=math.dist(a,b); i=0; t=0
            while t<d:
                u=min(t+dash[i%len(dash)],d)
                if i%2==0:self.line([tuple(x+(y-x)*v/d for x,y in zip(a,b)) for v in [t,u]],c,w,raw=True)
                t=u;i+=1
    def text(self,x,y,s,size=2.5,c=INK,bold=True,anchor='mm',raw=False):
        if self.bw and not raw:c='#252525'
        self.draw.text(self.pt((x,y)),str(s),fill=c,font=font(round(size*D),bold,any(ord(a)>255 for a in str(s))),anchor=anchor)
    def grad(self,pts,stops,angle=(.8,.2)):
        if self.bw:return self.poly(pts,PAPER)
        xy=np.array([self.pt(p) for p in pts]); xmin,ymin=xy.min(axis=0); xmax,ymax=xy.max(axis=0);w,h=xmax-xmin+1,ymax-ymin+1
        m=Image.new('L',(w,h));ImageDraw.Draw(m).polygon([tuple(p) for p in (xy-[xmin,ymin]).tolist()],fill=255)
        ramp=np.linspace(0,1,1024); colors=np.array([rgb(c) for _,c in stops]); key=[t for t,c in stops]
        lut=np.stack([np.interp(ramp,key,k) for k in colors.T],axis=-1).astype('uint8')
        f=angle[0]*np.linspace(0,1,w)[None,:]+angle[1]*np.linspace(0,1,h)[:,None]
        self.img.paste(Image.fromarray(lut[(1023*f.clip(0,1)).astype(int)]),(int(xmin),int(ymin)),m)
    def star(self,x,y,r,c=PAPER):
        self.poly([(x+cos(i*pi/4)*r*(1 if i%2==0 else .23), y+sin(i*pi/4)*r*(1 if i%2==0 else .23)) for i in range(8)],c,INK if self.bw else None,.1)
parts=[]; surfaces=[]; tabs={}; targets={}; hinges=[]
class Part:
    def __init__(self,id,page,x,y,group=None):
        self.id=id;self.page=page;self.pos=(x,y);self.group=group or id; self.cells=[];self.creases=[]; self.mark=[]; self.shapes=[];self.paints=[]; self.nt=0;self.faces=0
        parts.append(self)
    def face(self,pts,fn,col=NAVY,detail=False):
        self.cells.append(Polygon(pts));self.faces+=1
        xyz=[list(fn(x,y)) for x,y in pts]; s=dict(id=self.id,group=self.group,uv=pts,xyz=xyz,color=col,detail=detail)
        self.shapes.append(s);surfaces.append(s)
    def fold(self,a,b,k='M'):self.creases.append((a,b,k))
    def tab(self,a,b,delta,no,kind='M',taper=1):
        l=math.dist(a,b);p,q=[(x-y)*min(taper,l*.21)/l for x,y in zip(b,a)];dx,dy=delta
        v=[a,b,(b[0]+dx-p,b[1]+dy-q),(a[0]+dx+p,a[1]+dy+q)];self.cells.append(Polygon(v));self.fold(a,b,kind)
        assert no not in tabs; tabs[no]=self.id;self.nt+=1
        self.mark.append((no,(a[0]+b[0]+dx)/2,(a[1]+b[1]+dy)/2,v))
    def target(self,no,x,y,w=5,h=4):
        assert no not in targets; targets[no]=self.id; self.mark.append((no,x,y,rect(x-w/2,y-h/2,w,h)))
    def finish(self):
        self.outline=unary_union(self.cells);assert self.outline.geom_type=='Polygon' and not self.outline.interiors and self.outline.is_valid,self.id
        assert abs(self.outline.area-sum(p.area for p in self.cells))<1e-5,self.id
        self.xy=np.array(self.outline.bounds[:2]);self.wh=np.array(self.outline.bounds[2:])-self.xy
        self.origin=np.array(self.pos)-self.xy
        from shapely.affinity import translate
        self.placed=translate(self.outline,*self.origin)
        for a,b,k in self.creases: assert self.outline.buffer(.001).covers(LineString([a,b])),self.id
        for no,x,y,pp in self.mark:assert self.outline.buffer(.001).covers(Polygon(pp)),(self.id,no)
        for s in self.shapes:s['uv']=[((x-self.xy[0]+1)/(self.wh[0]+2),1-(y-self.xy[1]+1)/(self.wh[1]+2)) for x,y in s['uv']]
    def paint(self,fn):self.paints.append(fn)
    def draw(self,img,bw):
        p=Pen(img,self.origin,bw)
        ox,oy=p.pt(self.xy); ex,ey=p.pt(self.xy+self.wh)
        region=Image.new('RGB',(ex-ox+1,ey-oy+1),PAPER); r=Pen(region,-self.xy,bw)
        for fn in self.paints:fn(r)
        mask=Image.new('L',region.size);ImageDraw.Draw(mask).polygon([r.pt(t) for t in self.outline.exterior.coords],fill=255)
        img.paste(region,(ox,oy),mask)
        if not bw:
            tex=Image.new('RGB',tuple(np.round((self.wh+2)*D).astype(int)),NAVY);q=Pen(tex,1-self.xy);q.preview=True
            for fn in self.paints:fn(q)
            tex.save(ART/(self.id+'.png'))
        for no,x,y,poly in self.mark:
            p.poly(poly,'#f1f4f7','#8696aa',.12);p.text(x,y,str(no),2.05,INK)
        for a,b,k in self.creases:foldline(p,a,b,k)
        p.line(list(self.outline.exterior.coords),'#101010',.26,raw=True)
def foldline(p,a,b,k):
    p.line([a,b],PAPER,.43,raw=True);p.line([a,b],('#181818' if p.bw else ('#b32e50' if k=='M' else '#006780')),.21,(2,.95) if k=='M' else (2,.75,.42,.75),True)
def starfield(p,w,h):
    r=random.Random(44)
    for i in range(122):
        x=r.uniform(1,w-1);y=r.uniform(1,h-1)
        if i%9==0:p.star(x,y,r.uniform(.45,1.1),GOLD if i%3==1 else PAPER)
        elif not p.bw:p.poly(ngon(x,y,r.uniform(.07,.23),8),r.choice([PAPER,ICE,LILAC]))
    for radius in (26,32,36):
        p.line([(w/2+radius*1.08*cos(i*.025),h/2+radius*.91*sin(i*.025)) for i in range(253)],'#49617f',.1)
    p.poly(rect(w/2-22,h/2-18,44,36),DARK,ICE);p.text(w/2,h/2,'P2   /   BUS',3,PAPER)
def panel(p,x,y,w,h):
    p.poly(rect(x,y,w,h),NAVY);p.poly(rect(x+.8,y+.8,w-1.6,h-1.6),'#2b4362',SKY,.16)
    for t in np.arange(x+3,x+w-2,4):p.line([(t,y+2),(t,y+h-2)],ICE,.3)
    p.line([(x+1,y+h-1),(x+w-1,y+h-1)],GOLD,.5)
# A box uses one continuous belt, two end panels and seven seam tabs.
def carton(id,page,x,y,w,d,h,z,k):
    a=Part(id,page,x,y); X=lambda x:x-w/2
    a.face(rect(0,0,w,d),lambda x,y:(X(x),d/2-y,z+h));a.face(rect(0,-h,w,h),lambda x,y:(X(x),d/2,z+h+y))
    a.face(rect(0,d,w,h),lambda x,y:(X(x),-d/2,z+h+d-y));a.face(rect(0,d+h,w,d),lambda x,y:(X(x),y-1.5*d-h,z))
    for v in (0,d,d+h):a.fold((0,v),(w,v))
    for i,s in enumerate((-1,1)):
        u=i*w;a.face(rect(u if i else -h,0,h,d),lambda x,y:(X(u),d/2-y,z+h-s*(x-u)))
        a.fold((u,0),(u,d));a.tab((u,-h),(u,0),(5*s,0),k+i*3);a.tab((u,d),(u,d+h),(5*s,0),k+i*3+1);a.tab((u,d+h),(u,2*d+h),(5*s,0),k+i*3+2)
        for j,t in enumerate((3,d-3,d/2)):a.target(k+i*3+j,u+s*h*.55,t,4.8,4)
    a.tab((0,2*d+h),(w,2*d+h),(0,5),k+6);a.target(k+6,w/2,-h+2.5)
    @a.paint
    def art(p):
        p.grad(rect(0,0,w,d),[(0,DARK),(.6,'#263961'),(1,'#1e2252')]);p.poly(rect(0,d+h,w,d),NAVY)
        for u in (-h,w):panel(p,u,0,h,d)
        panel(p,0,-h,w,h);panel(p,0,d,w,h)
        if id=='P1':
            starfield(p,w,d);p.poly(rect(14,d+.55,w-28,h-1.1),DARK,GOLD);p.text(w/2,d+h/2,'O R I G A M I S C O P E    /    4 4',3.2,PAPER)
        else:p.text(w/2,d/2,'P3   /   01',3,PAPER)
        p.text(w/2,d+h+d/2,id+'    +    44',3.6,ICE)
carton('P1',1,12,34,86,76,9,0,1);carton('P2',1,126,34,44,36,13,9,8)
def spacer(k):
    a=Part('S'+str(k),k-1,14,239,'P'+str(k));z=22+4*(k-3)
    for j,(u,w) in enumerate([(0,44),(44,4),(48,44),(92,4)]):
        def xyz(x,y):return [(x-22,18-y,z+4),(22,18-y,z+48-x),(70-x,18-y,z),(-22,18-y,z+x-92)][j]
        a.face(rect(u,0,w,36),xyz,'#4d557c')
        if j:a.fold((u,0),(u,36))
    a.tab((96,0),(96,36),(6,0),12+k);a.target(12+k,3,18)
    @a.paint
    def art(p):
        p.poly(rect(0,0,96,36),'#444d79');p.text(22,17,a.id+'   /   4 mm',3.2,PAPER);p.text(22,23,'P%d  +  P%d'%(k,k+1),2.3,ICE)
        p.text(70,18,'44  ×  36',3,PAPER)
# A shallow crease at each tip keeps the central registration rectangle planar.
def shield(k):
    i=k-3; scale=1-i*.027;z=22+4*i; a=Part('P'+str(k),k-1,105-72.5*scale,25+(1-scale)*105)
    body=Polygon([(x*scale,y*scale) for x,y in [(6,-97),(72.5,-6),(72.5,6),(6,113),(-6,113),(-72.5,6),(-72.5,-6),(-6,-97)]])
    core=body;patches=[]
    for j,(dim,s,b,knd) in enumerate([(1,1,52,'V'),(1,-1,50,'V'),(0,1,52,'M'),(0,-1,52,'M')]):
        t=b*scale; limit=box(t,-200,200,200) if not dim else box(-200,t,200,200)
        if s==-1:limit=box(-200,-200,-t,200) if not dim else box(-200,-200,200,-t)
        tip=core.intersection(limit);core=core.difference(limit);edge=list(core.intersection(tip).coords);a.fold(edge[0],edge[-1],knd)
        pts=list(tip.exterior.coords)[:-1];patches.append(pts)
        def xyz(x,y):
            v=[x,y];d=v[dim]*s-t;v[dim]=s*(t+d*cos(pi/36));return (v[0],-v[1],z+d*sin(pi/36)*(1 if knd=='V' else -1))
        a.face(pts,xyz,'#a09acb')
    a.face(list(core.exterior.coords)[:-1],lambda x,y:(x,-y,z),'#bdbfee')
    if k==7:
        a.target(19,0,-16,12,12)
        for side in [-1,1]:a.target(21 if side==-1 else 23,side*15,-20,6,20)
    @a.paint
    def art(p):
        outline=list(body.exterior.coords)[:-1];cols=['#65629e','#8177bc','#938bd2','#a7a3df','#c7c8ef'];mid=cols[i]
        for j,(v,u) in enumerate(zip(outline,outline[1:]+outline[:1])):
            light=['#b4dbf0','#eff8ff','#b3a4de','#f1eeff'][j%4]
            p.grad([(0,0),u,v],[(0,mid),(.25,tint(mid,light,.57)),(.41,light),(.68,mid),(.85,tint(mid,light,.65)),(1,mid)],(.7,.3) if j%2 else (.33,.67))
            p.line([(0,0),v],'#7b75ab',.14)
        for r,c,w in ((.984,'#4b4778',.55),(.966,PAPER,.26),(.935,'#7273a3',.17),(.79,'#9393b4',.11)):
            p.line([(x*r,y*r) for x,y in outline+[outline[0]]],c,w)
        for j in (0,2,4,6):
            v=np.array(outline[j]);u=np.array(outline[(j+1)%8]);
            for m in range(1,16):
                pt=v+(u-v)*m/16;p.line([pt*.965,pt*(.92 if m%4==0 else .947)],'#434e7d',.19)
        for s in (-1,1):
            p.poly(ngon(s*60*scale,0,3.3),NAVY,ICE,.24);p.poly(ngon(s*60*scale,0,1.8),GOLD)
        p.poly(ngon(0,89*scale,4.1),NAVY,ICE,.24);p.text(0,89*scale,'0'+str(i+1),2.6,PAPER)
        p.line([(-2,96*scale),(0,99*scale),(2,96*scale)],NAVY,.55)
        if k<7:
            p.poly(rect(-22,-18,44,36),'#e4e5f8','#635787');p.text(0,0,'S'+str(k)+'   /   TOP',3.1,NAVY)
        else:
            p.line([(-10,-10),(10,-10)],INK,.45)
            for s in [-1,1]:
                p.line([(s*12,-10),(s*12,-30)],INK,.25)
                p.line([(s*9,0),(s*29,0),(s*38,9),(s*38,22)],'#5b5890',.38)
                for y in [5,10,15]:p.poly(ngon(30*s,y,1.1),GOLD,INK,.13)
            p.text(0,27,'O S    /    4 4',3.2,NAVY);p.star(0,37,3,NAVY)
for k in range(3,8):
    shield(k)
    if k<7:spacer(k)
# Mirror coordinates are relative to the optical axis. The y coordinate goes down the page.
Z=86.5; R=10.46;H=27.3; PITCH=19.05
centers=[(x,t*PITCH) for x,tt in [(0,[-2,-1,1,2]),(-16.5,[-1.5,-.5,.5,1.5]),(16.5,[-1.5,-.5,.5,1.5]),(-38.25,[-1,0,1]),(38.25,[-1,0,1])] for t in tt]
assert len(centers)==18
anchors=[0,7,11]
def foil(p,x,y,i):
    q=ngon(x,y,R);p.poly(q,'#9d5819',INK,.14)
    palette=[('#cb6d10','#fac347','#ffed9a'),('#b46214','#eea521','#ffe886'),('#da8313','#ffc641','#fff3aa'),('#b75b0b','#ffae23','#ffe899')]
    dk,mi,br=palette[(3*i+i//5)%4];t=.23+.12*(i%5)
    p.grad(ngon(x,y,R-.33),[(0,dk),(t*.65,mi),(t,br),(t+.09,tint(mi,br,.5)),(.95,mi),(1,dk)],(.63,.37))
    q=ngon(x,y,R-.66);p.line(q+[q[0]],'#fff2ab',.14);p.line(q[:4],'#ae6429',.23)
    for j in [0,2,4]:p.poly(ngon(x+8.86*cos(j*pi/3),y+8.86*sin(j*pi/3),.25,8),'#8b4e15','#744520',.1)
    if i in anchors and not getattr(p,'preview',False):
        r=hypot(*centers[i]);u,v=[s/r for s in centers[i]]
        p.poly([(x+u*d-v*e,y+v*d+u*e) for d,e in [(0,-2),(0,2),(-5,2),(-5,-2)]],'#f9edd1',INK,.1);p.text(x-2.5*u,y-2.5*v,str(27+2*anchors.index(i)),1.8)
def frame():
    a=Part('P8',7,13,34)
    # Split the two long edges to give the hinges their own endpoints.
    core=[(-6,-48.5),(6,-48.5),(H,-36),(H,-29),(H,29),(H,36),(6,48.5),(-6,48.5),(-H,36),(-H,29),(-H,-29),(-H,-36)]
    def plane(x,y):return (x,10,Z-y)
    a.face(core,plane);a.tab((-6,48.5),(6,48.5),(0,12),19)
    for s in (-1,1):
        wing=[(s*x,y) for x,y in [(H,-29),(44,-29),(50,-19),(50,19),(44,29),(H,29)]];a.face(wing,plane);a.fold((s*H,-29),(s*H,29),'V' if s==1 else 'M')
    # Placement under the detector base. Back gusset flaps have printed alignment templates on the rear skin.
    for j,s in enumerate([-1,1]):a.target(25+j,s*8.5,0,5,9)
    for j,i in enumerate(anchors):targets[27+j*2]='P8 / P9.%02d'%(i+1)
    @a.paint
    def art(p):
        p.poly(list(a.outline.exterior.coords),NAVY)
        for i,(x,y) in enumerate(centers):foil(p,x,y,i)
        for s in (-1,1):
            p.line([(s*28.6,-27),(s*28.6,27)],ICE,.3)
            for y in [-23,0,23]:p.poly(rect(s*28-.65,y-2,1.3,4),SKY)
        p.poly(rect(-6,-6,12,12),DARK,ICE);p.text(0,0,'P10',2.4,PAPER)
    for i,(x,y) in enumerate(centers):
        b=Part('P9.%02d'%(i+1),7,15+31*(i%6),166+31*(i//6),'P9')
        b.face(ngon(0,0,R),lambda u,v:(x+u,9.7,Z-y-v),GOLD,True)
        b.paint(lambda p,i=i:foil(p,0,0,i))
frame()
# Printed side of each knee points outboard, feet fold away from the centre.
for j,s in enumerate([-1,1]):
    a=Part('P8'+('L' if j==0 else 'R'),7,122+j*38,34,'P8'); tri=[(0,0),(0,40),(20,40)]
    a.face(tri,lambda x,y:(s*12,10+x,78-y));a.tab((0,0),(0,32),(-6,0),20+j*2,'M' if j==0 else 'V');a.tab((0,40),(20,40),(0,6),21+j*2,'M' if j==0 else 'V')
    a.paint(lambda p,j=j:(p.poly(tri,NAVY),p.line([(2,9),(2,38),(16,38),(2,9)],ICE,.42),p.text(6.5,33,'LR'[j],3,GOLD)))
# The narrow rear spine is a separate laminate. It also locates both braces.
a=Part('P8B',7,131,89,'P8')
back=[(-19,0),(19,0),(19,42),(6,50),(-6,50),(-19,42)];a.face(back,lambda x,y:(-x,10.22,88-y),'#243556',True)
a.target(20,15,26,6,32);a.target(22,-15,26,6,32)
a.paint(lambda p:(p.poly(back,NAVY),p.line([(0,2),(8,10),(8,41),(0,48),(-8,41),(-8,10),(0,2)],SKY,.45),p.text(0,26,'P8B',3,ICE)))
# Central open-back sensor housing, with a lidded front.
def optic(p,x,y,r):
    for f,c in [(1,NAVY),(.89,GOLD),(.75,DARK),(.6,SKY),(.43,'#103354'),(.3,ICE),(.21,'#147fa8')]:p.poly(ngon(x,y,r*f,12),c,INK if p.bw else None,.1)
    p.star(x-r*.17,y-r*.19,r*.17,PAPER)
a=Part('P10',8,16,39)
for i in range(4):
    def tube(x,y):
        u=x-12*i-6;xx,zz=[(u,6),(6,-u),(-u,-6),(-6,u)][i];return (xx,y-6,Z+zz)
    a.face(rect(i*12,0,12,16),tube)
    if i:a.fold((i*12,0),(i*12,16))
a.face(rect(0,-12,12,12),lambda x,y:(x-6,-6,Z+y+6));a.fold((0,0),(12,0))
a.tab((48,0),(48,16),(5,0),24);a.target(24,2.5,9);a.tab((36,16),(48,16),(0,5),25,'V');a.tab((12,16),(24,16),(0,5),26,'V')
for j,(v,u,d) in enumerate([((12,-12),(12,0),(4,0)),((0,-12),(12,-12),(0,-4)),((0,-12),(0,0),(-4,0))]):
    a.tab(v,u,d,33+j);a.target(33+j,18+j*12,2)
a.paint(lambda p:([panel(p,x,0,12,16) for x in range(0,48,12)],p.poly(rect(0,-12,12,12),NAVY),optic(p,6,-6,5.65)))
for j,i in enumerate(anchors):
    x,y=centers[i];r=hypot(x,y);u=x/r;v=y/r;dr=r-8.5;length=hypot(dr,63.7)
    a=Part('P'+str(11+j),8,19+j*30,112)
    def beam(t,l):
        rho=8.5+dr*l/length-max(abs(t)-2,0)*63.7/length
        offset=max(abs(t)-2,0)*dr/length
        t=max(-2,min(2,t))
        return (rho*u-t*v,-54+63.7*l/length+offset,Z-rho*v-t*u)
    a.face(rect(-2,0,4,length),beam,'#c1e4ef')
    for s in (-1,1):
        a.face([(s*2,0),(s*5.5,3.5),(s*5.5,length-3.5),(s*2,length)],beam,NAVY);a.fold((s*2,0),(s*2,length))
    a.tab((-2,length),(2,length),(0,5),27+j*2,'M',.35);a.tab((-2,0),(2,0),(0,-5),28+j*2,'M',.35)
    def beamart(p,j=j,L=length):
        p.poly(rect(-5.5,0,11,L),NAVY);p.poly(rect(-2,0,4,L),'#a6c7d6');p.poly(rect(-1,0,2,L),'#e3f2f8');p.line([(0,1),(0,L-1)],SKY,.36)
        for y in (5,L-7):p.poly(rect(-5.5,y,11,2),GOLD)
        for s in (-1,1):
            for y in range(10,int(L-12),6):p.line([(s*2.6,y),(s*4.9,y+3),(s*2.6,y+6)],ICE,.23)
        p.text(0,L/2,str(j+1),3,INK)
    a.paint(beamart)
    hinges.append(dict(id=a.id,web_mm=length,angle_deg=math.degrees(math.atan2(63.7,dr))))
a=Part('P14',8,106,43);a.face(ngon(0,0,11.6),lambda x,y:(x,-54.23,Z-y),NAVY);a.paint(lambda p:(p.poly(ngon(0,0,11.6),NAVY),optic(p,0,0,9.7)))
a=Part('P14B',8,148,43,'P14');a.face(ngon(0,0,11.6),lambda x,y:(-x,-54,Z-y),NAVY,True)
a.paint(lambda p:p.poly(ngon(0,0,11.6),NAVY))
for j,i in enumerate(anchors):
    x,y=centers[i];r=hypot(x,y);u=-x/r;v=y/r;n=28+2*j;targets[n]=a.id
    a.mark.append((n,6*u,6*v,[(u*d-v*e,v*d+u*e) for d,e in [(3.5,-2),(3.5,2),(8.5,2),(8.5,-2)]]))
for a in parts:a.finish()
assert set(tabs)==set(targets)==set(range(1,36))
for s in surfaces:
    a=next(p for p in parts if p.id==s['id']);uv=np.array(s['uv'])*np.array([a.wh[0]+2,a.wh[1]+2]);xyz=np.array(s['xyz']);
    assert max(abs(math.dist(uv[i],uv[j])-math.dist(xyz[i],xyz[j])) for i,j in itertools.combinations(range(len(uv)),2))<1e-5,s['id']
(W/'geometry.json').write_text(json.dumps(surfaces,indent=1))
print(len(parts),'cuts',sum(len(s['xyz'])-2 for s in surfaces if not s['detail']),'base triangles')
