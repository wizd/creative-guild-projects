from math import sin,cos,tan,asin,atan2,pi,hypot,dist,sqrt,radians,degrees
import numpy as np, json,itertools
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from shapely import affinity,constrained_delaunay_triangles
from pathlib import Path
W=14; A=7/tan(pi/12); R=7/sin(pi/12); B=5/sin(pi/12); Z=36
parts=[]; pairs={}; tests=[]
def xy(x,y):return np.array([x,y],float)
def rect(x,y,w,h):return [xy(x,y),xy(x+w,y),xy(x+w,y+h),xy(x,y+h)]
def ring(i,r,z):
 t=(i-6)*pi/6;return [sin(t)*r,-cos(t)*r,Z+z]
def xyz(p):return np.array([*p,0])
def mid(a,b):return (a+b)/2
class Net:
 def __init__(self,i,name,s,x,y):
  self.i=i;self.name=name;self.s=s;self.o=xy(x,y);self.faces=[];self.tabs=[];self.folds=[];self.ids=[];self.art=[];parts.append(self)
 def face(self,f,q):
  f=np.array(f,float);q=np.array(q,float);assert Polygon(f).is_valid
  tests.extend(abs(dist(a,b)-dist(u,v)) for (a,u),(b,v) in itertools.combinations(zip(f,q),2))
  self.faces.append((f,q))
 def fold(self,a,b,k='M'):self.folds.append((a,b,k))
 def label(self,n,p):
  assert n not in pairs or 'to' not in pairs[n];pairs.setdefault(n,{})['to']=self.i;self.ids.append((n,p,'to'))
 def tab(self,n,a,b,out,w=5.5,k='M',bev=1.7):
  assert n not in pairs or 'from' not in pairs[n];pairs.setdefault(n,{})['from']=self.i
  e=(b-a)/dist(b,a);v=np.array(out)*w;f=[a,b,b+v-e*bev,a+v+e*bev];self.tabs.append(f);self.fold(a,b,k);self.ids.append((n,mid(a,b)+v*.51,'tab'))
 def border(self):return unary_union([Polygon(f) for f,q in self.faces]+[Polygon(f) for f in self.tabs])
 def globalpoly(self):return affinity.translate(self.border(),*self.o)
p=Net(1,'箭身',1,17.5,42)
for i in range(12):
 x=14*i;f=rect(x,0,14,170);p.face(f,[ring(i,R,192),ring(i+1,R,192),ring(i+1,R,22),ring(i,R,22)])
 if i:p.fold(f[0],f[3])
 p.tab(i+2,f[0],f[1],(0,-1));p.tab(i+15,f[3],f[2],(0,1))
 if i%3==1:
  for j in range(2):p.label(28+2*(i//3)+j,xy(x+3.7+j*6.6,144))
p.tab(1,xy(168,0),xy(168,170),(1,0),6);p.label(1,xy(3.4,85))
p=Net(2,'整流罩',2,104,36);L=hypot(58,R);d=2*asin(7/L);tip=xy(0,0)
fan=[xy(L*sin((i-6)*d),L*cos((i-6)*d)) for i in range(13)]
for i,(a,b) in enumerate(zip(fan,fan[1:])):
 p.face([tip,a,b],[[0,0,286],ring(i,R,192),ring(i+1,R,192)])
 if i:p.fold(tip,a)
 p.label(i+2,mid(a,b)*.95)
a=fan[12];p.tab(14,tip,a,xy(a[1],-a[0])/L,5.5,bev=5);p.label(14,fan[0]*.57+xy(1,3))
p=Net(3,'喷口',4,104,34);g=hypot(22,A*2/7);T=hypot(g*3.5,7);dt=2*asin(7/T)
def fr(i,t):return xy(t*sin((i-6)*dt),T-t*cos((i-6)*dt))
for i in range(12):
 a,b,c,e=fr(i,T),fr(i+1,T),fr(i+1,T*5/7),fr(i,T*5/7);p.face([a,b,c,e],[ring(i,R,22),ring(i+1,R,22),ring(i+1,B,0),ring(i,B,0)])
 if i:p.fold(a,e)
 p.label(15+i,mid(a,b)+(xy(0,T)-mid(a,b))*.04)
p.tab(27,b,c,xy(c[1]-b[1],b[0]-c[0])/g);p.label(27,mid(fr(0,T),fr(0,T*5/7))+xy(1.6,-2.5))
D=54-A
for i in range(4):
 p=Net(4+i,'尾翼 '+str(i+1),2,60+90*(i%2),104+80*(i//2));th=(i*3-4.5)*pi/6
 for j,s in enumerate([-1,1]):
  f=[xy(s*D,0),xy(0,48),xy(0,74),xy(s*14,74),xy(s*D,52),xy(s*D,50),xy(s*D,2)]
  p.face(f,[[sin(th)*(54-abs(x)),-cos(th)*(54-abs(x)),Z+74-y] for x,y in f]);p.tab(28+2*i+j,f[-1],f[-2],(s,0),6,'V')
 p.fold(xy(0,48),xy(0,74))
p=Net(8,'格栅甲板',3,30,46);p.face(rect(0,0,150,150),[[-75,75,36],[75,75,36],[75,-75,36],[-75,-75,36]])
for i in range(4):
 def rot(x,y):
  for j in range(i):x,y=150-y,x
  return xy(x,y)
 a,b,c,e=[rot(*v) for v in rect(0,-12,150,12)];p.face([a,b,c,e],[[x-75,75-y,z] for (x,y),z in zip([e,c,c,e],[24,24,36,36])]);p.fold(e,c);p.tab(36+i,b,c,(b-a)/150,6,bev=2);p.label(36+(i-1)%4,rot(4,-6))
 for j in range(2):p.label(41+3*i+j,xy((10 if i in (0,3) else 140),([9,28,118,118][i]))+xy((1 if i in (0,3) else -1)*(j*9-4),0))
 p.label(53+i,rot(75,69))
for j in range(3):p.label(58+j,[xy(132.5,20.7),xy(127.5,12),xy(137.5,12)][j])
for j in range(3):p.label(61+j,xy(75,130.5+6*j))
for i in range(4):
 p=Net(9+i,'支柱 '+str(i+1),4,16+92*(i%2),98+46*(i//2));a,b=[(-74,74),(54,74),(54,-54),(-74,-54)][i];q=[(a,b),(a+20,b),(a+20,b-20),(a,b-20)]
 for j in range(4):
  f=rect(j*20,0,20,36);p.face(f,[[*q[j],36],[*q[(j+1)%4],36],[*q[(j+1)%4],0],[*q[j],0]])
  if j:p.fold(f[0],f[3])
  if j in [0,2]:p.tab(41+3*i+j//2,f[0],f[1],(0,-1),6)
 p.tab(40+3*i,xy(80,0),xy(80,36),(1,0),6);p.label(40+3*i,xy(3.5,18))
p=Net(13,'定位框',1,18,234)
for i in range(4):
 a,b=rect(-9,-9,18,18)[i],rect(-9,-9,18,18)[(i+1)%4];f=rect(i*18,0,18,10);p.face(f,[[a[0],-a[1],46],[b[0],-b[1],46],[b[0],-b[1],36],[a[0],-a[1],36]])
 if i:p.fold(f[0],f[3])
 p.tab(53+i,f[3],f[2],(0,1),5,bev=5)
p.tab(52,xy(72,0),xy(72,10),(1,0));p.label(52,xy(3,5))
p=Net(14,'避雷针',3,24,218);M=110;H=150;h=11*sqrt(3)/2
# Triangular column laid sideways, tip at left. Bottom end closed by short triangles.
q=[(63,57),(52,57),(57.5,57+h)]
for i in range(3):
 f=rect(H-M,11*i,M,11);a,b=q[i],q[(i+1)%3];p.face(f,[[*a,146],[*a,36],[*b,36],[*b,146]])
 if i:p.fold(f[0],f[1])
 p.tab(58+i,f[1],f[2],(1,0),5.5,'V',bev=1.3)
f=[xy(40,11),xy(35,13),xy(4,15),xy(0,16.5),xy(4,18),xy(35,20),xy(40,22)];p.face(f,[[52+(y-11)/2,57+h*(y-11)/11,186-x] for x,y in f]);p.tab(57,xy(40,33),xy(150,33),(0,1));p.label(57,xy(95,3))
# Three separate scalloped upright strips. Each scallop is a short, straight-edged paper arc.
clouds=[]
for i,(width,base,depth,profile) in enumerate([(142,209,58,[12,25,22,14,10,13,19,27,15]),(130,236,64,[10,15,19,11,7,14,17,12]),(112,258,70,[7,11,9,6,9,14,8])]):
 p=Net(15+i,'烟雾 '+str(i+1),4,105,base);f=[xy(-width/2,0)];n=len(profile)
 for k,amp in enumerate(profile):
  for j in range(9):
   t=j/9;u=k+t;lo=min(amp,profile[k-1])*.62 if k else .16*amp;hi=min(amp,profile[(k+1)%n])*.62 if k<n-1 else .16*amp
   f.append(xy(width*(u/n-.5),-((1-t)*lo+t*hi+(amp-(lo+hi)/2)*sqrt(max(0,1-(2*t-1)**2)))))
 f.extend([xy(width/2,-.16*profile[-1]),xy(width/2,0)]);clouds.append(f);p.face(f,[[x,-depth,36-y] for x,y in f]);p.tab(61+i,f[0],f[-1],(0,1),5)
parts.sort(key=lambda p:p.i)
def check():
 assert all(set(v)=={'from','to'} for v in pairs.values()) and len(pairs)==63
 assert max(tests)<1e-8,max(tests); gaps=[];overlap=0
 for p in parts:
  P=p.globalpoly();print(p.i, np.round(P.bounds,2),P.geom_type);assert P.geom_type=='Polygon' and not P.interiors
  assert box(11,31,199,265).covers(P)
  polys=[Polygon(f) for f,q in p.faces]+[Polygon(t) for t in p.tabs]
  for a,b in itertools.combinations(polys,2):overlap=max(overlap,a.intersection(b).area)
  for r in parts[:p.i-1]:
   if p.s==r.s:gaps.append(P.distance(r.globalpoly()))
 assert overlap<1e-8 and min(gaps)>1,(overlap,min(gaps));print('min gap',min(gaps),'max error',max(tests));return min(gaps),overlap
if __name__=='__main__':
 check();data=[]
 for p in parts:
  tri=[]
  for f,q in p.faces:
   for t in constrained_delaunay_triangles(Polygon(f)).geoms:
    idx=[np.argmin(np.linalg.norm(f-v,axis=1)) for v in t.exterior.coords[:3]]
    tri.append((q[idx].tolist(),(f[idx]+p.o).tolist()))
  data.append(dict(i=p.i,s=p.s,tris=tri))
 print(sum(len(p['tris']) for p in data));Path('work/geometry.json').write_text(json.dumps(data))
