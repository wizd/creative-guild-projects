"""BrewFlow studio. CPU orthographic rasterization, area-light shadow maps and hand-built props.
Usage: cadpython -I studio.py output 2400. No external assets. The OLED is illustrative.
"""
import sys, math, os
from pathlib import Path
import numpy as np
import trimesh as tm
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from numba import njit,prange,set_num_threads
from scipy.ndimage import gaussian_filter,map_coordinates
set_num_threads(4)
root=Path(sys.argv[1]); W=int(sys.argv[2]); H=W*3//4; width=236.; rng=np.random.default_rng(31)
inside='--inside' in sys.argv
view=math.radians(65 if inside else 39); yaw=math.radians(0 if inside else 27)
def unit(x): return np.array(x)/np.linalg.norm(x)
def basis(v):
    z=unit(v);x=unit(np.cross([0,0,1],z));y=np.cross(z,x); return np.array([x,-y,z])
cam=basis([math.sin(yaw)*math.cos(view),-math.cos(yaw)*math.cos(view),math.sin(view)])
center=np.array([0,0,9.]); objects=[]
def add(m,n):
    m.merge_vertices(merge_tex=True,merge_norm=True)
    m=tm.graph.smooth_shade(m,angle=np.radians(35))
    objects.append((m,n))
s=tm.load_scene(root/'assembly.glb')
for name in s.graph.nodes_geometry:
    mat,key=s.graph[name];m=s.geometry[key].copy();m.apply_transform(mat);m.apply_scale(1000);m.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[1,0,0]))
    if inside and (name in ['ripple','bridge'] or name.startswith('M4_') and '-' not in name): continue
    add(m,{'chassis':1,'bridge':2,'ripple':3,'lens':4,'stopper':5,'ink':6,'beam':12,'board':13,'battery':14,'usb':12}.get(name,2))
def prop(m,idx,xy):
    m.apply_translation([*xy,0]);add(m,idx)
def pos(x,y):return (cam[0,:2]*x-cam[1,:2]*y/math.sin(view)).tolist()
if not inside:
    # Wheel-thrown cup with foot ring, tapered bowl and rolled rim, filled with coffee.
    xy=pos(-99,50)
    profile=[[0,1.5],[17,1.5],[18,0],[19,0],[20,1.8],[22,2.6],[24,4],[25.5,7],[28,18],[30,29],[31,39],[30.8,40.2],[30.1,40.95],[29.2,41.1],[28.4,40.9],[27.8,40],[27.5,39],[26.5,30],[22,13],[20,9],[17,7],[0,7]]
    prop(tm.creation.revolve(profile,sections=192),7,xy)
    prop(tm.creation.revolve([[0,31],[27.3,31],[27.3,35.9],[27,35.9],[26.7,35.25],[26,35],[0,35]],sections=192),8,xy)
    # Woven napkin behind the brewer. One folded hem and two narrow stripes.
    for shift,z,n,length in [(0,2.4,10,210),(2.0,4.,10,206),(5,4.05,11,.85),(7,4.05,11,.35),(13,4.05,11,.65)]:
        angle=math.radians(-14); q=tm.creation.box([350,length,z]);q.apply_translation([0,106+shift+length/2,z/2]);q.apply_transform(tm.transformations.rotation_matrix(angle,[0,0,1]));add(q,n)
    # Parametric beans. The centre cut meanders, with the flanks bulging up around it.
    for i,(x,y,theta) in enumerate([(-94,-26,23),(-103,-20,117),(-87,-39,75),(-97,-42,-15),(96,50,12),(106,43,88)]):
        q=tm.creation.icosphere(subdivisions=5); X,Y,Z=q.vertices.T.copy();scale=rng.uniform(.91,1.1)
        q.vertices[:,0]=X*5.2*scale;q.vertices[:,1]=(Y+.06*np.sin(5*X))*3.4*scale
        q.vertices[:,2]=np.where(Z>0,(np.maximum(Z,0)**.7)*(1.45-1.05*np.exp(-((Y+.038*np.sin(X*7))/.11)**2)),Z*2.4)*scale+2.4*scale
        q.apply_transform(tm.transformations.rotation_matrix(np.radians(theta),[0,0,1]));prop(q,9,pos(x,y))
else:width=204.
V=[];N=[];T=[];ids=[];off=0
for m,j in objects:
    V.append(m.vertices);N.append(m.vertex_normals);T.append(m.faces+off);ids.extend([j]*len(m.faces));off+=len(m.vertices)
V=np.vstack(V)-center;N=np.vstack(N).astype('f');T=np.vstack(T).astype(np.int32);ids=np.array(ids,np.int32)
@njit(cache=True)
def raster(v,tri,normals,ids,w,h,full):
    Z=np.full((h,w),-1e4,np.float32);gb=np.zeros((h if full else 1,w if full else 1,4),np.float32)
    for i in range(len(tri)):
        a,b,c=tri[i]; ax,ay,az=v[a];bx,by,bz=v[b];cx,cy,cz=v[c]
        x0=max(0,int(math.ceil(min(ax,bx,cx))));x1=min(w-1,int(max(ax,bx,cx)))
        y0=max(0,int(math.ceil(min(ay,by,cy))));y1=min(h-1,int(max(ay,by,cy)))
        dx=bx-ax;dy=by-ay;ex=cx-ax;ey=cy-ay;det=dx*ey-dy*ex
        if det>=-1.e-10:continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                u=((x-ax)*ey-(y-ay)*ex)/det;v1=(dx*(y-ay)-dy*(x-ax))/det;l=1-u-v1
                if u>=-1e-6 and v1>=-1e-6 and l>=-1e-6:
                    sz=u*bz+v1*cz+l*az
                    if sz>Z[y,x]:
                        Z[y,x]=sz
                        if full:
                            for j in range(3):gb[y,x,j]=u*normals[b,j]+v1*normals[c,j]+l*normals[a,j]
                            gb[y,x,3]=ids[i]
    return Z,gb

def project(rot,w,h,S,full):
    v=(V@rot.T)*[S,S,1.]+[w/2,h/2,0];return raster(v.astype('f'),T,N,ids,w,h,full)
# Screen to world, including the infinite counter.
@njit(parallel=True,cache=True)
def world(Z,gb,C,scale):
    H,W=Z.shape
    P=np.empty((H,W,3),np.float32)
    for y in prange(H):
        for x in range(W):
            U=(x-W/2)/scale;v=(y-H/2)/scale
            if gb[y,x,3]==0:Z[y,x]=(-9.-v*C[1,2])/C[2,2];gb[y,x,2]=1.
            norm=math.sqrt(gb[y,x,0]**2+gb[y,x,1]**2+gb[y,x,2]**2)+1.e-8
            for i in range(3):P[y,x,i]=U*C[0,i]+v*C[1,i]+Z[y,x]*C[2,i];gb[y,x,i]/=norm
    return P
@njit(parallel=True,cache=True)
def light(P,G,O,lightmap,M,S,j,weight):
    h,w=lightmap.shape
    for y in prange(P.shape[0]):
        for x in range(P.shape[1]):
            a,b,c=P[y,x];nx,ny,nz,k=G[y,x];cost=nx*M[2,0]+ny*M[2,1]+nz*M[2,2]
            if cost<=0:continue
            X=int(w*.5+.5+S*(a*M[0,0]+b*M[0,1]+c*M[0,2]));Y=int(h*.5+.5+S*(a*M[1,0]+b*M[1,1]+c*M[1,2]));Z=a*M[2,0]+b*M[2,1]+c*M[2,2]
            blocked=0<=X<w and 0<=Y<h and lightmap[Y,X]>Z+(.8/S)/max(.14,cost)+.007
            if not blocked:O[y,x,j]+=weight*cost
Z,G=project(cam,W,H,W/width,True);P=world(Z,G,cam,W/width); O=np.zeros((H,W,2),'f');K=G[:,:,3].astype('i');print('visibility',np.unique(K),flush=True)
# Rectangular key from camera left, cosine-weighted skylight.
quality=1 if W<1600 else 2
for j,count in [(0,16*quality),(1,22*quality)]:
    S=9 if W<1600 else 12
    for i in range(count):
        az=2.4*i;rr=math.sqrt((i+.5)/count);dx=rr*math.cos(az);dy=rr*math.sin(az)
        v=cam[0]*(-.96+.54*dx)+np.array([-.045,.42+.61*dy,.97]) if j==0 else np.array([dx,dy,math.sqrt(1-rr**2)])
        M=basis(v);L,_=project(M,int(305*S),int(270*S),S,False);light(P,G,O,L,M,S,j,1/count)
print('lighting',flush=True)
# Soft surface transitions preserve CAD silhouettes. Colours are mixed in linear light.
for i in range(2):O[:,:,i]=gaussian_filter(O[:,:,i],.095*W/width)
base=np.array([[214,198,176],[188,152,116],[82,76,68],[50,48,45],[20,23,26],[70,59,50],[234,212,177],[230,217,195],[71,31,12],[83,45,27],[156,127,102],[70,56,48],[175,178,179],[39,104,92],[146,153,152]],'f')/255
im=np.zeros_like(P); font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
# Rasterize a 21.74 by 10.86 mm OLED demo, keep the rest of the smoked window dark.
led=Image.new('L',(1000,500));draw=ImageDraw.Draw(led)
for txt,x,y,size in [('285.2',418,171,285),('g',897,204,155),('02:14    4.8 g/s',500,402,112)]:
    draw.text((x,y),txt,font=ImageFont.truetype(font,size),fill=255,anchor='mm')
led=np.array(led,dtype='f')/255
# Honey limestone with multiscale grain, glaze specks and soft window reflections.
def texture(size):return rng.normal(0,1,(size,size)).astype('f')
tex=[texture(n) for n in (1152,460,183,53,16)]
for y0 in range(0,H,128):
    sl=np.s_[y0:y0+128,:];x,y,z=P[sl].transpose(2,0,1);z=z+9;nx,ny,nz,k=G[sl].transpose(2,0,1);k=K[sl];key,sky=O[sl].transpose(2,0,1)
    noise=rng.normal(0,1,x.shape).astype('f');grain=np.zeros_like(x)
    for tx,scale in zip(tex,(.038,.026,.018,.016,.018)):
        grain+=scale*map_coordinates(tx,[(x+y*.085)*len(tx)/200,y*len(tx)/203],order=1,mode='wrap')
    lit=.195+key*.685+sky*.60;lit*=1+.055*noise
    floor=k==0; wood=k==1;rubber=k==3;glass=k==4;coffee=k==8;pot=k==7;bean=k==9;linen=(k==10)|(k==11)
    lit[floor]*=(1+grain*.95-.19*(grain<-.085))[floor];lit[pot]*=(1+grain-.33*(grain<-.079))[pot]
    lit[linen]*=(1+grain+.075*np.sin(21*x+6*y)+.085*np.cos(24*y-6*x))[linen]
    lit[bean]*=(1+grain*2)[bean];lit[wood]*=1.22;lit[rubber]*=1.03
    nd=np.maximum(0,nx*cam[2,0]+ny*cam[2,1]+nz*cam[2,2]);rx=2*nd*nx-cam[2,0];ry=2*nd*ny-cam[2,1];rz=2*nd*nz-cam[2,2]
    fres=(1-np.clip(nd,0,1))**4;spec=(.008+.13*fres)*(.3+.7*sky)*(.55+.45*rx)
    window=np.exp(-((rx+.80)**2+(ry-.32)**2+(rz-.54)**2)*5)
    spec+=window*(.004+.052*rubber+.24*wood+.13*bean+.22*pot+.2*(k==12))
    spec[wood]+=(.037+.08*np.cos(y*.044))[wood].clip(.003,.12)
    spec[rubber]+=(.007*(x/130+.6)+.012*key**4)[rubber]
    spec[glass]=(.006+.024*np.exp(-((x+35)/28)**2)+.022*(x<-24+y*.52))[glass]
    spec[pot]+=(.53*window**5)[pot]
    if coffee.any():
        X=x-xy[0];Y=y-xy[1];rad=np.hypot(X,Y);q=X+.28*Y
        glint=.21*np.exp(-((q+13)/9)**8)*np.clip((Y+12)/28,0,1)**2
        spec[coffee]=(.004+glint+.11*(rz<.56)+.09*(rad>25.2)+.26*(rad>24.3)*(noise>1.28))[coffee]
    spec[rubber]+=(.045*window+.021*np.exp(-((x+41)/45)**2)*np.clip(-ny,0,1))[rubber]
    color=(base[k]**2.2)*lit[:,:,None]*[1.025,1.,.975]+spec[:,:,None]
    color[k==6]=[.94,.82,.65]
    if glass.any():
        u=x[glass];v=(y[glass]+54.68)*.9063078+(z[glass]-10.48)*.422618
        pixels=map_coordinates(led,[(.5-v/10.86)*500,(.5+u/21.74)*1000],order=1,mode='constant');color[glass]+=pixels[:,None]*[1.85,2.05,2.1]
    color*=np.clip(1.06-((x+8)**2+(y-36)**2)/145000,.65,1.02)[:,:,None]
    im[sl]=np.maximum(0,color)
# A slight falloff in focus at the edges of the still life.
img=Image.fromarray((np.minimum(1.,im**(1/2.2))*255+.5).astype('uint8'))
mask=Image.fromarray(((K==7)|(K==8)|((K==10)|(K==11))|(K==9)).astype('uint8')*255).filter(ImageFilter.GaussianBlur(W/260))
img=Image.composite(img.filter(ImageFilter.GaussianBlur(W/1250)),img,mask)
if W>2000:img=img.resize((2000,1500),Image.Resampling.LANCZOS)
img.save(root/('renders/interior.png' if inside else 'thumbnail.png'))
