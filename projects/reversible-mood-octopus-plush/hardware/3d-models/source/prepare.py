from pathlib import Path
import numpy as np,json
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq
from shapely.geometry import Polygon
W=Path('work')
def load(n):return json.loads((W/n).read_text())
def save(n,d): (W/n).write_text(json.dumps(d,ensure_ascii=False,indent=1))
def length(p):return float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
def mirror(p):return p*np.array([-1,1])
def sym(p):return (p+mirror(p[::-1]))*.5
def spline(p,n):return CubicSpline(np.linspace(0,1,len(p)),p)(np.linspace(0,1,n+1))
def path(*ps):return np.vstack([a[:-1] for a in ps])
def soft(p):
    a=p.copy(); a[1:-1]=.25*(p[:-2]+p[2:])+.5*p[1:-1];return a
s=load('slim.json')['islands'];a=load('abf.json')['islands'];h=np.array(s[0]['boundary_mm']);h=h[([*range(1,100),0,1])];h-=h[0].copy();h[:,1]*=-1
right=(h[:35]+mirror(h[::-1][:35]))/2;bottom=sym(h[34:67][::-1]);bottom[:,1]-=bottom[:,1].min();bottom[:,1]+=right[-1,1]-bottom[0,1];bottom[:,0]*=right[-1,0]/bottom[-1,0]
f=np.array(a[4]['boundary_mm'])[:,::-1];f-=((f[33]+f[117])/2).copy();inner=sym(f[[*range(117,148),*range(34)]]);outer=sym(f[43:108][::-1]);l=(f[117:106:-1]+mirror(f[33:44]))*.5
print('original',right[-1],bottom[0],inner[0],outer[0],inner[32],outer[32]);assert np.linalg.norm(l[0]-inner[0])<.01
# Reconcile the diameter at 118 mm per net quarter. Preserve head volume above the join.
scale=np.array([.96,1.03]);w=118
bottom=spline(bottom,64);bottom[:,0]*=brentq(lambda t:length(soft(bottom*scale*[t,1]))-w,.7,1.2)
right[:,0]+=np.linspace(0,1,35)**5*(bottom[-1,0]-right[-1,0]);right=spline(right,102);left=mirror(right)
inner=spline(inner,192);outer=spline(outer,256);l=spline(l,30)
fac=2*w/length(soft(inner*scale));inner*=fac;l*=fac;outer*=fac
# Progressively fair out tight return curves and tips, retaining mirror parity.
for _ in range(10):outer=soft(outer)
print('dims',fac,inner[0],outer[0],inner[96],outer[128]);assert np.linalg.norm(l[-1]-outer[0])<.01
shapes=[path(left,bottom,right[::-1]),path(l,outer,mirror(l)[::-1],inner[::-1])]
for b in shapes: assert Polygon(b).is_valid and Polygon(b).exterior.is_ccw
names=['Smile','Side A','Back A','Side A','Front 4A','Rear 4A','Frown','Side B','Back B','Side B','Front 4B','Rear 4B'];data=[]
for i in range(12):
 foot=i%6>=4; b=shapes[int(foot)];p=(a if foot else s)[i].copy();p.update(name=names[i],boundary_mm=b.tolist(),source_method='ANGLE_BASED' if foot else 'MINIMUM_STRETCH');data.append(p)
save('patterns_raw.json',dict(islands=data,island_count=12,object='PlushBody',seam_pairs=[]))
if not (W/'revise.json').exists():save('revise.json',{'global':{'weft_scale':1.0,'warp_scale':1.0},'pieces':{}})
