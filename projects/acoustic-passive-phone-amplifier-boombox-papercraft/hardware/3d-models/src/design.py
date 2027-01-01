"""BoomHorn Retro #113 | MIT | dimensions in mm, x right, y back, z up.
Run from a new build directory with work/ and output/ as siblings.
"""
from pathlib import Path
import math as m, json, itertools, zlib, functools, struct
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon, LineString, box
from shapely import constrained_delaunay_triangles, unary_union
import numpy as np
W=Path('work'); O=Path('output'); A=W/'art'; A.mkdir(exist_ok=True,parents=True);O.mkdir(exist_ok=True)
S=300/25.4; pi=m.pi; D='#0C2334'; N='#183C49'; B='#215467'; T='#27BCB3'; Y='#FFB937'; R='#F4613C'; C='#FFF0CA'; K='#091421'; F='#FEFCF6'; G='#9BD9CF'; black='#20232A'; white='#FFFFFF'
fonts=Path('/usr/share/fonts/truetype/liberation'); cn='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
@functools.lru_cache(None)
def font(style,p):
 if style=='zh':return ImageFont.truetype(cn,p,index=2)
 return ImageFont.truetype(str(fonts/('Liberation'+{'b':'Sans-Bold','i':'Sans-BoldItalic','m':'Mono-Bold','r':'Sans-Regular','n':'SansNarrow-Bold'}[style]+'.ttf')),p)
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def ring(x,y,a):return [(x+a*m.cos((i+.5)*pi/6)/m.cos(pi/12),y+a*m.sin((i+.5)*pi/6)/m.cos(pi/12)) for i in range(12)]
def add(p,q):return tuple(a+b for a,b in zip(p,q))
def lerp(p,q,t):return tuple(a+(b-a)*t for a,b in zip(p,q))
class Ink:
 def __init__(self,img,x=0,y=0,bw=False): self.d=ImageDraw.Draw(img);self.x=x;self.y=y;self.bw=bw
 def xy(self,p):return round((p[0]+self.x)*S),round((p[1]+self.y)*S)
 def poly(self,ps,c,edge=None,w=.18):
  xy=[self.xy(p) for p in ps];self.d.polygon(xy,white if self.bw else c)
  if edge or self.bw:self.d.line(xy+[xy[0]],black if self.bw else edge,round(w*S),joint='curve')
 def line(self,ps,c,w=.2):self.d.line([self.xy(p) for p in ps],black if self.bw else c,max(1,round(w*S)))
 def sq(self,x,y,w,h,c,r=0,edge=None,l=.18):
  self.d.rounded_rectangle([self.xy((x,y)),self.xy((x+w,y+h))],r*S,white if self.bw else c,black if self.bw else edge,max(1,round(l*S)))
 def circ(self,x,y,r,c,edge=None,w=.2):
  self.d.ellipse([self.xy((x-r,y-r)),self.xy((x+r,y+r))],white if self.bw else c,black if self.bw else edge,max(1,round(w*S)))
 def txt(self,x,y,s,size,c=D,style='b',anc='mm',angle=0):
  f=font(style,round(size*S));c=black if self.bw else c
  if not angle:self.d.text(self.xy((x,y)),s,c,f,anchor=anc);return
  l,t,r,b=f.getbbox(s);tmp=Image.new('RGBA',(r-l+8,b-t+8));ImageDraw.Draw(tmp).text((4-l,4-t),s,c,f);tmp=tmp.rotate(angle,expand=True,resample=Image.Resampling.BICUBIC);u,v=self.xy((x,y));self.d._image.paste(tmp,(u-tmp.width//2,v-tmp.height//2),tmp)
 def dash(self,p,q,v=False):
  L=m.dist(p,q);u=0;pat=(2,.52,.35,.52) if v else (1.5,.75)
  for i,b in enumerate(itertools.cycle(pat)):
   if i%2==0:self.line([lerp(p,q,u/L),lerp(p,q,min(1,(u+b)/L))],black if self.bw else ('#CC4645' if v else '#325477'),.17)
   u+=b
   if u>L:break
parts=[];links={};faces=[];stats=[]
class Part:
 def __init__(self,id,pg,x,y):
  self.id=id;self.pg=pg;self.x=x;self.y=y;self.f=[];self.tabs=[];self.folds=[];self.notes=[];self.art=[];self.n=0;parts.append(self)
 def panel(self,ps,c,fn,holes=(),art=None):
  poly=Polygon(ps,holes);assert poly.is_valid,(self.id,ps,holes);self.f.append(poly);self.art.append((ps,c,holes,art));self.n+=1
  if not bw and fn:
   for tri in constrained_delaunay_triangles(poly).geoms:
    t=list(tri.exterior.coords)[:3];a=[fn(*p) for p in t];
    for i in range(3):assert abs(m.dist(a[i-1],a[i])-m.dist(t[i-1],t[i]))<1.e-6,(self.id,t,a)
    faces.append([self.id,self.pg,[(p[0]+self.x,p[1]+self.y) for p in t],a])
 def fold(self,p,q,v=False):self.folds.append((p,q,v))
 def note(self,x,y,s,sz=2.1,c=D,ang=0):self.notes.append((x,y,s,sz,c,ang))
 def tab(self,p,q,k,depth=7,v=False,taper=None,at=.5):
  dx,dy=q[0]-p[0],q[1]-p[1];l=m.hypot(dx,dy);dx/=l;dy/=l;t=min(l*.19,depth*.5) if taper==None else taper
  pts=[p,q,add(q,(depth*dy-t*dx,-depth*dx-t*dy)),add(p,(depth*dy+t*dx,-depth*dx+t*dy))];self.tabs.append((pts,str(k).zfill(2)));self.fold(p,q,v);ang=-m.degrees(m.atan2(dy,dx));ang=(ang+90)%180-90
  mx,my=lerp(p,q,at);self.note(mx+depth*.53*dy,my-depth*.53*dx,str(k).zfill(2),min(2.45,depth*.47,l*1.06/len(str(k))),D,ang)
  assert str(k) not in links,k;links[str(k).zfill(2)]=self.id
 def finish(self):
  allp=self.f+[Polygon(t) for t,k in self.tabs];self.shape=unary_union(allp);diff=sum(p.area for p in allp)-self.shape.area
  assert diff<1.e-5,(self.id,diff);self.bounds=tuple(round(a+b,2) for a,b in zip(self.shape.bounds,(self.x,self.y)*2));assert self.bounds[0]>=8 and self.bounds[1]>=18 and self.bounds[2]<=289 and self.bounds[3]<=191,(self.id,self.bounds)
  for p in parts:
   if p==self:break
   if p.pg==self.pg:
    from shapely.affinity import translate
    gap=translate(self.shape,self.x-p.x,self.y-p.y).distance(p.shape);assert gap>=1.5,(self.id,p.id,gap)
 def paint(self,z,marks):
  if not marks:
   for ps,c,holes,art in self.art:
    z.poly(ps,c)
    if art:art(z)
    for h in holes:z.poly(h,white)
   return
  for t,k in self.tabs:z.poly(t,'#E3EEE8')
  for poly in getattr(self.shape,'geoms',[self.shape]):
   for r in [poly.exterior,*poly.interiors]:
    z.d.line([z.xy(p) for p in r.coords],white,5);z.line(list(r.coords),K,.205)
  for p,q,v in self.folds:
   z.d.line([z.xy(p),z.xy(q)],white,5);z.dash(p,q,v)
  for x,y,s,sz,c,ang in self.notes:z.txt(x,y,s,sz,c,'m',angle=ang)

def stripes(z,x,y,w,h,sl=0):
 for i,c in enumerate((Y,R,T)):
  a=y+h*i/3;z.poly([(x-sl*i/3,a),(x+w-sl*i/3,a),(x+w-sl*(i+1)/3,a+h*.29),(x-sl*(i+1)/3,a+h*.29)],c)
def screw(z,x,y):
 z.circ(x,y,1.55,K);z.circ(x,y,1.13,'#94B7B7');z.line([(x-.6,y+.6),(x+.6,y-.6)],D,.34)
def badge(z,x,y):
 for i,c in enumerate((T,Y,R)):
  u=x+i*3.4;z.poly([(u,y),(u+2.7,y),(u+5.7,y-7),(u+3,y-7)],c)
def front(z):
 z.sq(0,0,210,115,D);z.sq(1.6,1.6,206.8,111.8,N,3,G,.35);z.sq(3,3,204,109,D,2.4)
 z.sq(4.8,4.8,200.4,18.8,C,1.55);badge(z,8,16.2);z.txt(22,12.4,'BOOMHORN',7.9,D,'i','lm');z.txt(22,19.2,'R E T R O    /    B H - 1 1 3',2.48,N,'m','lm');z.sq(75,6.8,111,14.8,D,.9)
 z.txt(81,11.1,'FM',3.25,Y,'i');z.txt(81,17.1,'MHz',2.1,C,'m')
 for i in range(101):
  u=87+i*.94;z.line([(u,18.6),(u,18.6-(4.8 if i%10==0 else 3.2 if i%5==0 else 1.7))],G if i%5 else C,.28)
 for i in range(11):z.txt(87+i*9.4,10.8,str(88+i*2),2.8,C,'m')
 z.sq(142.3,7.4,.85,13.7,R);z.poly([(141,7.4),(144.5,7.4),(142.7,10)],R)
 for r,c in [(7.5,N),(6.6,K),(5.8,R),(4.8,Y)]:z.circ(195.7,14.2,r,c)
 z.line([(195.7,14.2),(199,10.9)],D,.92)
 for x in (42,168):
  for r,c in [(38.35,K),(37.55,T),(36.8,D),(35.85,C),(34.6,R),(33.8,Y)]:z.circ(x,64,r,c)
  for i in range(60):
   a=i*pi/30;u,v=m.cos(a),m.sin(a);z.line([(x+36.1*u,64+36.1*v),(x+37.45*u,64+37.45*v)],Y if i%5==0 else D,.48)
  z.poly(ring(x,64,32.7),N)
  for i in range(6):
   a=pi*(i+.5)/3;screw(z,x+36.2*m.cos(a),64+36.2*m.sin(a))
  z.sq(x-34,104,68,4.7,N,.6);stripes(z,x-33,104.7,13,3.45);stripes(z,x+20,104.7,13,3.45);z.txt(x,106.45,('L    /    ' if x==42 else 'R    /    ')+'EXP 3 • 64',2.55,C,'m')
 # centre control column fits between the polygonal horns
 z.sq(81,27,48,81,N,2);z.sq(82,28,46,9,K,1);z.circ(86,32.5,1.8,R);z.txt(105.8,32.5,'T A P E    /    8 6',3.6,C,'i');z.poly([(124.5,30.5),(124.5,34.5),(121,32.5)],Y)
 z.sq(82,38,46,35,K,1);z.sq(83,39,44,33,B);z.txt(105,55,'P11    61-64',3,C,'m')
 z.sq(82,74,46,32.8,D,.85)
 for i,(x,y) in enumerate(zip([91,105,119],[84,92,87])):
  z.txt(x,102,['LOW','MID','HIGH'][i],2.9,C,'m');z.sq(x-1,77.5,2,21,K,.75)
  for j in range(9):
   for s in (-1,1):z.line([(x+s*2,78+j*2.5),(x+s*(4.9 if not j%4 else 3.7),78+j*2.5)],T if j!=4 else Y,.35)
  z.sq(x-5,y-2.5,10,5,B);z.txt(x,y,str(65+2*i),1.8,C,'m')
 for x in (4,206):
  for y in (4,111):screw(z,x,y)
 stripes(z,0,110,210,4.95)

def side(z):
 z.sq(0,0,85,115,N);z.sq(3,3,79,105,D,3,B,.6);z.sq(5,5,75,18.5,C,1.5);badge(z,12,17.5);z.txt(50,14.1,'BH / 113',8,D,'i');stripes(z,0,110,85,4.95)
 for j in range(12):
  w=48 if j in (0,11) else 60 if j in (1,10) else 66;z.sq(42.5-w/2,30+5*j,w,3.1,B,1.45);z.sq(42.5-w/2,30+5*j,w,2.42,K,1.15)
 stripes(z,10,93,68,8,3)
 for x in [4,81]:
  for y in [4,105]:screw(z,x,y)

def back(z):
 z.sq(2,2,206,111,N,3,B,.7);stripes(z,0,110,210,4.95);z.sq(58,17,94,53,D,2,G,.35);badge(z,67,34);z.txt(110,30.5,'BOOMHORN',8.7,C,'i');z.txt(105,42,'P A S S I V E    /    N O    P O W E R',3,T,'m');z.line([(68,49),(142,49)],B,.45);z.txt(105,56,'CREATIVE GUILD    +    113     /     MIT',3.1,C,'m');z.txt(105,63,'PAPER SERIES      •      2026',2.7,G,'m')
 for x in (11,160):
  for j in range(13):z.sq(x,16+j*5,39,2.5,K,1.1)
 z.sq(87,81,36,27,K,1.8);z.txt(105,86,'CABLE',3.4,Y,'m');
 for x in [6,204]:
  for y in [6,105]:screw(z,x,y)

def roof(z):
 z.sq(2,2,206,81,N,2.5);z.sq(4,4,202,13,D,1.5);stripes(z,5,76,200,5);z.sq(58,10,94,22,K,2,Y,1);z.txt(105,36,'▼    S P E A K E R    D O W N    ▼',3.3,C,'m')
 for x in [34,176]:
  for i in range(6):z.sq(x-19,10+i*3.7,38,2,K,1)
 for x in [42,158]:z.sq(x,39,10,7,B);z.txt(x+5,42.5,'71' if x==42 else '72',2.3,C,'m')
 for i in range(6):
  x=61+15*i;z.sq(x,54,13,14,K,1.3);z.sq(x+.4,54.4,12.2,11.6,[R,C,C,C,Y,T][i],1);z.txt(x+6.5,60,['●','◀◀','▶▶','▶','■','II'][i],4,D,'zh')
 for x in [8,202]:
  for y in [8,71]:screw(z,x,y)

def tape(z):
 z.sq(.6,.6,42.8,31.8,C,1.6);z.sq(2,2,40,22,D,1.5);stripes(z,2.1,3,39.8,5);z.sq(4,9,36,12,'#102331',1,G,.4);z.sq(13,12,18,6,B,.8);z.sq(18,13,8,4,K)
 for x in [11.5,32.5]:
  for r,c in [(5.6,K),(4.5,C),(3.2,N),(1.62,K)]:z.circ(x,15,r,c)
  for i in range(6):
   a=i*pi/3;z.line([(x+2.2*m.cos(a),15+2.2*m.sin(a)),(x+3.4*m.cos(a),15+3.4*m.sin(a))],C,1)
 z.poly([(5,31),(7,25),(37,25),(39,31)],Y);z.txt(22,28.2,'A   /   MIX  •  86',3.5,D,'i');screw(z,3,28.6);screw(z,41,28.6)

# Each facet is mapped isometrically to the assembled object. The dodecagon
# starts at the bottom of its right-hand flat, looking into the horn.
rad=[9*(32/9)**(i/3) for i in range(4)]
def horn(side,j,pg,x,y):
 a,b=rad[j:j+2];l=m.hypot(b-a,16);f=m.atan((b-a)*m.tan(pi/12)/l);r=l*a/(b-a);s=r+l;xc=42+126*side
 def xy(i,u):return (u*m.sin((2*i-12)*f)/m.cos(f),-u*m.cos((2*i-12)*f)/m.cos(f))
 def xyz(i,u):
  t=(i+.5)*pi/6;return (xc+u*m.cos(t)/m.cos(pi/12),48-16*(j+(u==b)),51-u*m.sin(t)/m.cos(pi/12))
 id='P'+str(5+side)+'abc'[j];p=Part(id,pg,x,y);k=11+side*4+j
 for i in range(12):
  ps=[xy(i,s),xy(i+1,s),xy(i+1,r),xy(i,r)];xyzs=[xyz(i,b),xyz(i+1,b),xyz(i+1,a),xyz(i,a)]
  def mat(u,v):
   mat2=(np.array(ps)[1:3]-ps[0]).T;w=np.linalg.solve(mat2,np.array((u,v))-ps[0]);return (np.array(xyzs[0])+w@(np.array(xyzs[1:3])-xyzs[0])).tolist()
  def facet(z,ps=ps):
   for t0,t1,c in ([(0,.18,T),(.89,1,Y)] if j==0 else [(0,.13,Y),(.13,.19,C)] if j==1 else [(0,.09,C),(.09,.25,R),(.25,.31,Y),(.84,.93,T)]):
    z.poly([lerp(ps[0],ps[3],t0),lerp(ps[1],ps[2],t0),lerp(ps[1],ps[2],t1),lerp(ps[0],ps[3],t1)],c)
  p.panel(ps,[[K,D],[D,N],[N,B]][j][i%2],mat,art=facet)
  if i:p.fold(ps[0],ps[3],True)
  # One paired seam per facet. Tabs bend out of the printed air path.
  p.tab(ps[0],ps[1],str(k+1)+chr(65+i),[3.3,3.8,5][j],False,taper=.82 if j<2 else 1.4)
  if not j:p.tab(ps[2],ps[3],str(k)+chr(65+i),3.4,False,taper=.69)
  if j:p.note(*lerp(lerp(ps[2],ps[3],.5),lerp(ps[0],ps[1],.5),.083),str(k)+chr(65+i),1.55,C,-m.degrees((2*i-11)*f))
 p.tab(xy(0,r),xy(0,s),21+side*3+j,3.5,False,taper=1.1);p.note(*lerp(lerp(xy(12,r),xy(12,s),.5),lerp(xy(11,r),xy(11,s),.5),.22),str(21+side*3+j),1.9,C)
 p.finish()

def panels():
 p=Part('P1',1,43,27);p.panel(rect(0,0,210,85),D,lambda x,y:(210-x,85-y,0))
 for i in range(4):p.tab(rect(0,0,210,85)[i],rect(0,0,210,85)[(i+1)%4],[1,4,3,2][i],8)
 p.note(105,43,'P1  /  BASE   +   INSIDE UP AFTER TURNING OVER',3.7,C);p.note(105,79,'FRONT  03',3,C);p.finish()
 p=Part('P2',2,17,29)
 for i,(y,h,fn) in enumerate([(0,38,lambda u,v:(u+22,49,38-v)),(38,30,lambda u,v:(u+22,49+v-38,0)),(68,38,lambda u,v:(u+22,79,v-68)),(106,30,lambda u,v:(u+22,79-v+106,38))]):
  holes=[rect(73,68+10,20,16)] if i==2 else [rect(74,114,18,14)] if i==3 else []
  p.panel(rect(0,y,166,h),G if i%2 else B,fn,holes)
  if i:p.fold((0,y),(166,y))
 p.tab((166,136),(0,136),5);p.note(83,4,'05',2.7,C);p.note(83,20,'P2    /    FRONT     166 x 30 x 38',4,C);p.note(83,53,'BASE   /   P1     x 22    y 49',3.5);p.note(40,87,'BACK   /   CABLE',3,C);p.note(40,121,'TOP   /   P3',3.2);p.finish()
 p=Part('P3',3,65,18);ports=[rect(50,146,20,12),rect(74,145,18,14),rect(96,146,20,12)]
 for i,(y,h,fn) in enumerate([(0,52,lambda u,v:(u+22,48,90-v)),(52,32,lambda u,v:(u+22,48+v-52,38)),(84,52,lambda u,v:(u+22,80,v-84+38)),(136,32,lambda u,v:(u+22,80-v+136,90))]):
  holes=[ring(x,39,9) for x in (20,146)] if i==0 else [rect(74,61,18,14)] if i==1 else ports if i==3 else []
  p.panel(rect(0,y,166,h),[D,G,B,C][i],fn,holes)
  if i:p.fold((0,y),(166,y))
 p.tab((166,168),(0,168),6,5);p.note(83,3,'06',2.3,C);p.note(83,20,'P3    /    TWIN FEED     166 x 32 x 52',3.3,C);p.note(83,38,'11 A-L    /    FRONT    /    15 A-L',2.85,C)
 for ii,u in enumerate([20,146]):
  for j in range(12):
   ang=(j+1)*pi/6;p.note(u+11*m.cos(ang),39+11*m.sin(ang),chr(65+j),1.85,C)
 p.note(39,68,'P2    /    FLOOR',3.1);p.note(83,107,'BACK   /   SEAL BOTH ENDS',3.4,C);p.note(24,152,'TOP    /    P4',3.15)
 for i in range(2):
  x=-32 if i==0 else 166;p.panel(rect(x,84,32,52),N,lambda u,v:(22+i*166,80-abs(u-i*166),v-84+38));p.fold((i*166,84),(i*166,136))
  for j in range(3):
   k=31+i*3+j;t=[(x,84),(x+32,84)] if not j else [(x+32,136),(x,136)] if j==1 else [(x,136),(x,84)] if not i else [(x+32,84),(x+32,136)];p.tab(*t,k,6);p.note(3+160*i,[68,152,22][j],str(k),2.3,[D,D,C][j]);
 p.finish()
 # Sleeve, exterior printed. Bottom and top flanges turn outward.
 p=Part('P4',1,45,133)
 for i,(x,w,fn) in enumerate([(0,86,lambda u,v:(62+u,56,115-v)),(86,16,lambda u,v:(148,56+u-86,115-v)),(102,86,lambda u,v:(148-u+102,72,115-v)),(188,16,lambda u,v:(62,72-u+188,115-v))]):
  p.panel(rect(x,0,w,25),N,fn);p.tab((x,0),(x+w,0),41+i,5,True);p.tab((x+w,25),(x,25),45+i,5,True)
  if i:p.fold((x,0),(x,25))
 p.tab((204,0),(204,25),40,5);p.note(4,13,'40',2.4,C);p.note(43,12,'P4  /  FRONT',3.75,C);p.note(145,12,'BACK',3.6,C);p.finish()
 p=Part('P4r',1,105,171);p.panel(rect(0,0,86,16),N,lambda u,v:(62+u,72-v,90.25),[rect(10,2,20,12),rect(34,1,18,14),rect(56,2,20,12)]);p.finish()
 # Outer walls, right and left are mirrored in depth
 for i in range(2):
  p=Part('P9'+'LR'[i],[2,4][i],[197,20][i],[41,18][i]);p.panel(rect(0,0,85,115),D,lambda u,v:(210*i,u if i else 85-u,115-v),art=side);p.finish()
 p=Part('P7',5,44,19);p.panel(rect(0,0,210,115),D,lambda u,v:(u,0,115-v),[ring(x,64,32) for x in (42,168)],front);p.tab((0,115),(0,0),51,8);p.tab((210,0),(210,115),52,8)
 for i,x in enumerate((42,168)):
  for j in range(12):
   a=(j+1)*pi/6;p.note(x+28*m.cos(a),64+28*m.sin(a),str(14+4*i)+chr(65+j),2.3)
  p.note(x,64,'P7  /  CUT OUT',3.45)
 p.finish()
 p=Part('P8',6,44,20);p.panel(rect(0,0,210,115),D,lambda u,v:(210-u,85,115-v),[rect(95,89,20,16)],back);p.tab((0,115),(0,0),53,8);p.tab((210,0),(210,115),54,8);p.note(105,97,'P8',3);p.finish()
 p=Part('P10',7,44,27);p.panel(rect(0,0,210,85),D,lambda u,v:(u,85-v,115),[rect(63,14,84,14)],roof)
 for i in range(4):p.tab(rect(0,0,210,85)[i],rect(0,0,210,85)[(i+1)%4],55+i,7)
 p.note(105,21,'P10    /   84 x 14    /    CUT',3);p.finish()
 # cassette and raised folded fader caps. Mount by feet folded inward.
 p=Part('P11',7,38,142);p.panel(rect(0,0,44,33),D,lambda u,v:(u+83,-5,76-v),art=tape)
 for i,(x,y,w,h,fn) in enumerate([(0,-5,44,5,lambda u,v:(83+u,-5-v,76)),(44,0,5,33,lambda u,v:(127,u-49,76-v)),(0,33,44,5,lambda u,v:(83+u,v-38,43)),(-5,0,5,33,lambda u,v:(83,-5-u,76-v))]):
  p.panel(rect(x,y,w,h),N,fn);p.fold(rect(0,0,44,33)[i],rect(0,0,44,33)[(i+1)%4]);p.tab(rect(x,y,w,h)[i],rect(x,y,w,h)[(i+1)%4],61+i,4)
 p.finish()
 for i,(x,y) in enumerate([(91,84),(105,92),(119,87)]):
  p=Part('P12'+'abc'[i],6,227+i*20,157);c=[Y,R,T][i];p.panel(rect(0,0,10,5),c,lambda u,v:(x-5+u,-3,117.5-y-v),art=lambda z:z.sq(.65,2,8.7,1,K,.2))
  p.panel(rect(0,-3,10,3),N,lambda u,v:(x-5+u,-3-v,117.5-y));p.panel(rect(0,5,10,3),D,lambda u,v:(x-5+u,v-8,112.5-y));p.fold((0,0),(10,0));p.fold((0,5),(10,5));p.tab((0,-3),(10,-3),65+2*i,2.4);p.tab((10,8),(0,8),66+2*i,2.4);p.finish()
 p=Part('P13',7,124,138);u=[(0,35),(0,0),(126,0),(126,35),(116,35),(116,10),(10,10),(10,35)]
 def grip(z):
  z.sq(1,1,124,8,C,1);stripes(z,3,2.2,31,5.7);stripes(z,92,2.2,31,5.7);z.txt(63,5,'B O O M H O R N',4,D,'i');
  for i in [0,116]:
   for j in range(5):z.sq(i+1,13+3.8*j,8,1.85,B,.3)
 p.panel(u,D,lambda u,v:(42+u,46,150-v),art=grip)
 for i in range(2):p.tab((10+116*i,35),(116*i,35),71+i,7,False)
 p.finish()
 for i in range(2):
  horn(i,0,6,60+98*i,191);horn(i,1,5,81+134*i,195);horn(i,2,4,207,84+84*i)
 p=Part('P3s',4,25,135)
 for i,(x,w,fn) in enumerate([(0,20,lambda u,v:(95+u,56,90-v)),(20,16,lambda u,v:(115,56+u-20,90-v)),(36,20,lambda u,v:(115-u+36,72,90-v)),(56,16,lambda u,v:(95,72-u+56,90-v))]):
  p.panel(rect(x,0,w,52),G,fn);p.tab((x+w,52),(x,52),81+i,3.8,True)
  if i:p.fold((x,0),(x,52))
 p.tab((72,0),(72,52),80,4);p.note(2.4,26,'80',2.2);p.note(11,26,'P3s   /   FRONT',3,D,90);p.note(46,26,'REAR   20 x 16',2.8,D,90);p.finish()


