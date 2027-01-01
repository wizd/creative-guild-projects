"""MIT. Orthographic CPU studio for the MagVent Pro assembly, no network or assets.
Run: python src/studio.py <output dir> hero|exploded|vent|dash|detail [width].
The fasteners, trim, magnet, phone and vehicle are illustrations, not printable parts.
"""
from pathlib import Path
import sys,math,os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
import trimesh as tm
import cadquery as cq
from numba import njit
from PIL import Image
from scipy.ndimage import gaussian_filter
from math import pi,cos,sin,sqrt

@njit(cache=True)
def raster(v,f,n,c,w,h,draw):
    z=np.full((h,w),-1e5,np.float32)
    g=np.zeros((h if draw else 1,w if draw else 1,4),np.float32)
    for i in range(len(f)):
        a,b,d=f[i];x,y,t=v[a]; X,Y,T=v[b]; U,V,D=v[d]
        dx=X-x;dy=Y-y;du=U-x;dv=V-y;det=dx*dv-du*dy
        if det>-1.e-9: continue
        for r in range(max(0,math.ceil(min(y,Y,V))),min(h,1+math.floor(max(y,Y,V)))):
            for j in range(max(0,math.ceil(min(x,X,U))),min(w,1+math.floor(max(x,X,U)))):
                p=((j-x)*dv-(r-y)*du)/det;q=((r-y)*dx-(j-x)*dy)/det
                if p>=-1.e-6 and q>=-1.e-6 and p+q<=1.000001:
                    u=1-p-q; depth=u*t+p*T+q*D
                    if depth>z[r,j]:
                        z[r,j]=depth
                        if draw:
                            for k in range(3):g[r,j,k]=u*n[a,k]+p*n[b,k]+q*n[d,k]
                            g[r,j,3]=c[i]
    return z,g

@njit(cache=True)
def expose(xyz,n,m,uv,depth,light,scale,kind):
    for i in range(len(xyz)):
        nx,ny,nz=n[i]; dot=nx*light[0]+ny*light[1]+nz*light[2]
        if dot<=0: continue
        x,y,z=xyz[i];u=int(round(uv[0,0]*x+uv[0,1]*y+uv[0,2]*z+uv[0,3]));v=int(round(uv[1,0]*x+uv[1,1]*y+uv[1,2]*z+uv[1,3]))
        mask=1.
        if 0<=u<depth.shape[1] and 0<=v<depth.shape[0]:
            dz=depth[v,u]-(x*light[0]+y*light[1]+z*light[2]); bias=scale*(.5+.82/max(.05,dot))
            if dz>bias: mask=0. if kind else .08+.45*min(1,dz/45)
        m[i,kind]+=mask*dot
        m[i,2+kind]+=dot

def norm(v):return np.array(v,dtype=float)/np.linalg.norm(v)
def axes(direction):
    v=norm(direction);u=norm(np.cross([0,0,1],v));w=np.cross(v,u)
    return np.stack([u,-w,v])

def geometry(shape):
    v,f=shape.val().tessellate(.025,.09)
    return tm.Trimesh([i.toTuple() for i in v],f)

def rounded(size,r,pos):
    return geometry(cq.Workplane('XY').box(*size).edges('|Y').fillet(r)).apply_translation(pos)

def ring(ri,ro,y,depth):
    return tm.creation.annulus(ri,ro,depth,sections=192).apply_transform(tm.transformations.rotation_matrix(-pi/2,[1,0,0])).apply_translation([0,y,0])

def post(r,y,l,x,z):
    return tm.creation.cylinder(r,l,sections=48).apply_transform(tm.transformations.rotation_matrix(-pi/2,[1,0,0])).apply_translation([x,y,z])

root=Path(sys.argv[1]); mode=sys.argv[2]; w=int(sys.argv[3]) if len(sys.argv)>3 else 2048
preview=w<1400; h=round(w*(.75 if mode in ['hero','detail'] else .625))
scene=tm.load_scene(root/'assembly.glb');parts=[m.copy().apply_transform(tm.transformations.rotation_matrix(pi/2,[1,0,0])) for m in scene.geometry.values()]
ink='293a4b'; slate='485f71'; amber='f78028'; nickel='94a6b1'; black='14212b'; silver='91a6b0'; soft='9fb2bc';rubber='111a21'
colors=[ink,slate,amber,ink,amber,nickel,slate,ink]; items=[]; palette=[]
def add(m,col,offset=(0,0,0),spec=.38):
    key=(col,spec)
    if key not in palette:palette.append(key)
    items.append((m.copy().apply_translation(offset),palette.index(key)))

def magnet(delta=(0,0,0)):
    add(ring(23,28,-16.35,2.2),'aebfc7',delta,.88)
    add(ring(23.55,27.45,-17.52,.16),'354856',delta,.54)
    add(ring(24,27,-17.61,.04),'1b2c36',delta,.35)

def silicone(y):
    seal=tm.creation.torus(9,1.75,major_sections=100,minor_sections=36).apply_transform(tm.transformations.rotation_matrix(pi/2,[1,0,0]))
    add(seal,rubber,(0,y,0),.25)

def screw(x,y,z,length):
    add(post(1.47,y-length/2,length,x,z),silver,spec=.72)
    add(post(2.9,y+.94,1.88,x,z),nickel,spec=.72)
    add(post(1.27,y+1.89,.04,x,z),black)

def pads(dy=0):
    for x in [-26.5,26.5]:add(rounded((10,1.5,10),2,(x,56.75+dy,-15)),rubber)
    add(rounded((14,1.5,4),1,(0,56.75+dy,-5.7)),rubber)

def head():
    for i in range(3):add(parts[i],colors[i])
    magnet();silicone(4.905)
    for x in [-10.5,10.5]:screw(x,-5.3,-68,10)

def vent():
    for i in range(3,7):add(parts[i],colors[i])
    pads()
    for z in [-18,18]:screw(0,53.8,z,14)

if mode=='hero':
    direction=(1.03,-1,.57);head();vent()
    add(parts[7],ink,(-19,32,-33)); margin=1.17
elif mode=='exploded':
    direction=(1,-.53,.44);margin=1.13
    shifts=[(0,-59,0),(0,-59,-21),(0,-10,0),(0,29,0),(0,79,0),(0,161,0),(0,111,0),(-141,89,-95)]
    for i,o in enumerate(shifts):add(parts[i],colors[i],o)
    magnet((0,-91,0));silicone(10.5);pads(120)
    for z in [-18,18]:screw(0,189,z,14)
    for x in [-10.5,10.5]:screw(x,-41,-89,10)
elif mode=='detail':
    direction=(1,.75,.39);margin=1.15
    head();vent()
elif mode=='vent':
    direction=(1,-.69,.27);margin=1.; head();vent()
    add(rounded((440,36,164),22,(0,108,-4)),'141d24')
    for wid,dep,ht,rad,Y,col in [(360,28,152,24,76,ink),(317,12,118,18,61,silver),(312,11,113,16,60,black),(304,6,105,14,58,'0a0e12')]:
        panel=cq.Workplane('XY').box(wid,dep,ht).edges('|Y').fillet(rad)
        cut=cq.Workplane('XY').box(wid-10,dep+4,ht-10).edges('|Y').fillet(rad-4)
        add(geometry(panel.cut(cut)),col,(0,Y,0))
    for i in range(-3,4):
        z=-4.1+i*14.9
        add(geometry(cq.Workplane('XY').box(299,20,2.4).edges('|X').fillet(.93)),slate,(0,67.5,z))
        add(rounded((287,.35,.75),.3,(0,57.47,z)),'84949f')
    for j in [-124,-84,-43,43,84,124]:add(rounded((3,10,96),1,(j,85,0)),ink)
    add(rounded((760,48,267),18,(0,137,0)),'26303b')
    for z in [-108,103]:add(rounded((720,52,87),11,(0,87,z)),'374551')
    add(rounded((720,3,3),1,(0,60,-73)),amber)
    for x in [-99,94]:add(rounded((37,7,9),3,(x,54,-4.1)),silver)
    focus=(0,24,-24);span=254
elif mode=='dash':
    direction=(1,-.60,.32);margin=1.;head();add(parts[7],ink,(-80,0,0))
    def surface(radius,y,length,z,tape=False):
        curved=cq.Workplane('XZ',origin=(0,y,z)).circle(radius).extrude(-length)
        block=cq.Workplane('XY').box(410,length+1,180).translate((0,y+length/2,-81))
        if tape: block=cq.Workplane('XY').box(56,49,8).edges('|Z').fillet(9.5).translate((0,y+length/2,-41))
        return geometry(curved.intersect(block))
    add(surface(220,4,490,-259),'344553')
    add(surface(220,17,50,-257.6,True),black)
    add(rounded((76,9.95,153.5),11,(0,-22.65,0)),'98acb9',spec=.78)
    add(rounded((75,1.4,152.5),10.5,(0,-27.3,0)),'0a141f',spec=.55)
    add(rounded((70.5,.4,148),9,(0,-28,0)),'1b3848',spec=.48)
    add(rounded((22,.3,5.4),2.6,(0,-28.32,67.8)),black)
    add(rounded((25,.2,1.2),.55,(0,-28.3,-71)),soft)
    for z,col,ht in [(-61,black,7),(-66,silver,2),(-73,ink,12),(-88,black,18),(-99,slate,4),(-124,ink,45)]:
        add(rounded((211,6,ht),min(1,ht*.45),(0,6,z)),col)
    for i in range(-8,9):add(rounded((1.6,3,16),.6,(i*12,2,-88)),slate)
    focus=(0,17,-3);span=308
else:raise ValueError(mode)

verts=[];faces=[];norms=[];mats=[];index=0
for mesh,ci in items:
    smooth=tm.graph.smooth_shade(mesh,angle=.43,facet_minarea=None)
    verts.append(smooth.vertices);faces.append(smooth.faces+index);norms.append(smooth.vertex_normals);mats.append(np.full(len(smooth.faces),ci,np.int32));index+=len(smooth.vertices)
v=np.vstack(verts);f=np.vstack(faces).astype(np.int32);n=np.vstack(norms).astype('f');c=np.concatenate(mats)
cam=axes(direction);vv=v@cam.T
if mode in ('vent','dash'):
    origin=cam@focus; scale=w/span
else:
    origin=(vv.min(0)+vv.max(0))/2;scale=min(w/np.ptp(vv[:,0]),h/np.ptp(vv[:,1]))/margin
vv[:,:2]=(vv[:,:2]-origin[:2])*scale+[w/2,h/2]
z,g=raster(vv,f,n,c,w,h,True)
y,x=np.where(z>-1e4);xyz=np.c_[(x-w/2)/scale+origin[0],(y-h/2)/scale+origin[1],z[y,x]]@cam
N=g[y,x,:3];N/=np.maximum(.00001,np.linalg.norm(N,axis=1,keepdims=True));idx=g[y,x,3].astype(int)
acc=np.zeros((len(x),4),dtype='f'); vec=cam[2];up=-cam[1];right=cam[0]
key=norm(vec*.68-right*.62+up*1.12);rim=norm(-vec*.55+right*.9+up*.7)
size=1024 if preview else 1800
for kind,count in [(0,30 if preview else 72),(1,10 if preview else 24)]:
    for j in range(count):
        q=(j+.5)/count;r=sqrt(q);ang=j*2.39996323
        if kind==0:L=norm([2*r*sqrt(1-q)*cos(ang),2*r*sqrt(1-q)*sin(ang),1-2*q])
        else:L=norm(key+.42*r*(cos(ang)*right+sin(ang)*vec))
        light=axes(L);pv=v@light.T; sc=(size-3)/np.ptp(pv[:,:2],axis=0).max();off=1-pv[:,:2].min(0)*sc
        pv[:,:2]=pv[:,:2]*sc+off
        depth,_=raster(pv,f,n,c,size,size,False)
        expose(xyz,N,acc,np.c_[light[:2]*sc,off],depth,L,1/sc,kind)

def blur(v,sigma):
    m=np.zeros((h,w),dtype='f');m[y,x]=v
    return gaussian_filter(m,sigma)[y,x]/np.maximum(.001,den)
spread=w/1024
mask=np.zeros((h,w),dtype='f');mask[y,x]=1;den=gaussian_filter(mask,spread*1.45)[y,x]
ao=blur(acc[:,0]/np.maximum(.001,acc[:,2]),spread*1.45);vis=blur(acc[:,1]/np.maximum(.001,acc[:,3]),spread*1.45)
color=np.array([[int(col[i:i+2],16)/255 for i in (0,2,4)] for col,s in palette],dtype='f')[idx]**2.2
shine=np.array([s for col,s in palette],dtype='f')[idx];facing=np.clip(N@vec,0,1)
def lum(d):return np.clip(N@d,0,1)
light=(.43+.26*lum(up)+.15*lum(right))*ao**1.54+.83*lum(key)*vis+.46*lum(rim)*ao
spec=(lum(norm(key+vec))**24*.29*vis+lum(norm(rim+vec))**32*.6*ao+lum(norm(vec+right*.95))**48*.16*ao+.24*(1-facing)**3*ao)*shine
rng=np.random.default_rng(96); grain=rng.normal(0,.008,len(x))
rgb=np.clip(color*light[:,None]+spec[:,None]*[.98,1,1.05],0,1)**(1/2.2)+grain[:,None]
xx,yy=np.meshgrid(np.linspace(-1,1,w,dtype='f'),np.linspace(-1,1,h,dtype='f'))
background=np.clip(.972-.045*xx-.033*yy-.028*(xx**2+yy**2),.74,1.)
if mode in ('vent','dash'):background=.79-.11*yy+.07*xx-.11*np.exp(-((yy+.08+.41*xx)/.12)**2)
if mode=='hero':
    for px,py,sz in [(-.52,.876,.30),(.49,.665,.28)]:
        background-=.135*np.exp(-((xx-px)/sz)**2-((yy-py)/.083)**2)
if mode=='detail':background-=.123*np.exp(-((xx+.33)/.32)**2-((yy-.84)/.084)**2)
img=background[:,:,None]*np.array([.965,.987,1],dtype='f');img[y,x]=rgb
out=Image.fromarray(np.clip(img*255,0,255).astype('uint8'))
if not preview:out=out.resize((round(w*.8),round(h*.8)),Image.Resampling.LANCZOS)
path=(root/'thumbnail.png' if mode=='hero' else root/'renders'/(mode+'.png')) if not preview else Path('work')/(mode+'.png')
out.save(path);print(path,out.size)
