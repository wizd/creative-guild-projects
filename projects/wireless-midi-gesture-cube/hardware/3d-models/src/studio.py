"""CPU studio render of the release GLB. Orthographic raster + dome shadow maps, MIT."""
from pathlib import Path
import sys, math
import numpy as np
import trimesh
from PIL import Image,ImageFilter

from numba import njit

@njit
def raster(v,f,h,w,ids):
    depth=np.full((h,w),-1.e5,np.float32)
    for i in range(len(f)):
        a,b,c=f[i]; x,y,z=v[a]; x1,y1,z1=v[b]; x2,y2,z2=v[c]
        dx=x1-x; dy=y1-y; u=x2-x; t=y2-y; det=dx*t-dy*u
        if det>=-1.e-8: continue
        for iy in range(max(0,math.ceil(min(y,y1,y2))),min(h,1+int(max(y,y1,y2)))):
            r=iy-y
            for ix in range(max(0,math.ceil(min(x,x1,x2))),min(w,1+int(max(x,x1,x2)))):
                s=ix-x; alpha=(s*t-r*u)/det; beta=(r*dx-s*dy)/det
                if alpha>=-1.e-6 and beta>=-1.e-6 and alpha+beta<=1.000001:
                    d=z+(z1-z)*alpha+(z2-z)*beta
                    if d>depth[iy,ix]:
                        depth[iy,ix]=d
                        if ids.size>1: ids[iy,ix]=i
    return depth

def unit(v): return np.asarray(v)/np.linalg.norm(v)
def view(eye):
    right=unit(np.cross([0.,0.,1.],eye)); down=np.cross(right,eye)
    return np.array([right,down,eye],dtype=np.float32)

@njit
def exposure(pos,norm,sm,M,light,ao,weight,fac):
    half=sm.shape[0]/2
    for i in range(len(pos)):
        x,y,z=pos[i]; a,b,c=norm[i]; nd=a*M[2,0]+b*M[2,1]+c*M[2,2]
        if nd<.001: continue
        u=int(half+.5+fac*(M[0,0]*x+M[0,1]*y+M[0,2]*z))
        v=int(half+.5+fac*(M[1,0]*x+M[1,1]*y+M[1,2]*z))
        d=M[2,0]*x+M[2,1]*y+M[2,2]*z
        weight[i]+=nd*light
        if v<0 or u<0 or u>=sm.shape[0] or v>=sm.shape[0] or sm[v,u]-d<.023+.65/(fac*nd):
            ao[i]+=nd*light

@njit
def colorize(pos,norm,material,ao,weight,eye,noise,bc):
    out=np.empty((len(pos),3),np.float32)
    for i in range(len(pos)):
        x,y,z=pos[i]; a,b,c=norm[i]; tag=material[i]; occ=ao[i]/max(.0001,weight[i]); r=noise[i]
        if tag==6:
            t=.94+.001*y-.0007*x
            for k in range(3): out[i,k]=(bc[tag,k]*t+r*.001)*(occ**1.55)
            continue
        nd=max(0,a*eye[0]+b*eye[1]+c*eye[2]); u=2*a*nd-eye[0]; v=2*b*nd-eye[1]; w=2*c*nd-eye[2]
        edge=(1.-nd)**3
        left=max(0,-a*.71-b*.32+c*.63)
        right=max(0,a*.57+b*.76+c*.3)
        light=.16+.63*left+.26*right+.26*max(0.,c)+.09*max(0.,-b)
        gloss=(.16*max(0.,-.72*u-.2*v+.664*w)**10+.12*max(0.,.48*u+.796*v+.362*w)**18+
               .22*max(0.,-.3*u+.94*v+.16*w)**18+.14*max(0.,.9*u-.25*v+.358*w)**16)
        spec=(.003+.042*edge+gloss)*(.63 if tag in (3,5) else 1.)
        warm=1.+.0027*y-.0024*x
        for k in range(3):
            base=bc[tag,k]
            # Optional pale paint-fill on the recessed custom wordmark.
            if tag==2 and -24.6<y<-20.45 and abs(x)<13.2 and abs(z-9.02)<.005 and c>.99: base=.78+.045*k
            tint=(1.+.12*(k-1)*right)
            if tag==5: light*=1.65
            val=(base*light*warm+spec*tint)*occ**1.4
            if tag==1:
                glow=(.72+.24*math.cos(.26*(x+y))**2)*(.8+.3*nd)
                val=(base*glow+gloss+.05+.13*(1-nd))*occ**.45
            elif tag in (0,2):
                val+=math.exp(-abs(z+1.)*1.35)*[.0,.17,.14][k]*min(1.,occ+.18)
            val=val*(1.+r*.039)+r*.00045
            out[i,k]=max(0.,val)
    return out

root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
width=int(sys.argv[2]) if len(sys.argv)>2 else 2048
mode=sys.argv[3] if len(sys.argv)>3 else 'cover'
scene=trimesh.load(root/'assembly.glb')
order=['tray','halo','deck','pad','shield','key']; parts=[]; tags=[]
for i,name in enumerate(order):
    if mode=='inside' and name not in ('tray','halo'): continue
    m=scene.geometry[name].copy(); v=m.vertices[:,[0,2,1]].copy();v[:,1]*=-1; v[:,2]-=12
    if mode=='base': v[:,1:]*=-1
    m.vertices=v; parts.append(m);tags.extend([i]*len(m.faces))
mesh=trimesh.util.concatenate(parts); tags=np.array(tags+[6],np.int32)
V=np.array(mesh.vertices,np.float32); F=np.array(mesh.faces,np.int32)
N=np.array(np.vstack([mesh.face_normals,[0,0,1]]),np.float32)
W=int(width*1.4);H=int(W*.75); scale=W/(93 if mode=='cover' else 93)
cam=unit([.57,-1,.94] if mode=='cover' else [.35,-1,1.8]); M=view(cam)
xy0=np.array([W*.5,H*.486,0.],np.float32)
ids=np.full((H,W),-1,np.int32)
Z=raster((V@M.T)*[scale,scale,1]+xy0,F,H,W,ids)
y,x=np.mgrid[:H,:W].astype('f');x=(x-xy0[0])/scale;y=(y-xy0[1])/scale
Z[ids<0]=((-12-y*M[1,2])/cam[2])[ids<0]
pos=np.stack([x,y,Z],axis=-1).reshape(-1,3)@M;norm=N[ids.ravel()];material=tags[ids.ravel()]
del x,y,Z
# Cosine-weighted visibility from a spherical Fibonacci set of area lights.
steps=84 if width>=1500 else 36
size=1500 if width>=1500 else 900
fac=size/77
occ=np.zeros(len(pos),np.float32);wt=occ.copy()
for i in range(steps):
    z=1-2*(i+.5)/steps; a=i*2.39996323; r=np.sqrt(1-z*z);s=unit([r*np.cos(a),r*np.sin(a),z]);L=view(s)
    light=.56+3.5*max(0,s@unit([-.72,-.35,1.]))**6+max(0,z)*.42
    sm=raster((V@L.T)*[fac,fac,1]+[size/2,size/2,0],F,size,size,np.empty((1,1),np.int32))
    exposure(pos,norm,sm,L,light,occ,wt,fac)
    if z<0:
        # Ground blocks lower directions in the studio.
        occ-=np.maximum(0.,norm@L[2])*light*.64
occ=np.maximum(occ,0)
# Approximate area-light penumbra with softened projections of the footprint.
ground=ids<0
floor=pos.reshape(H,W,3); gx,gy=floor[:,:,0],floor[:,:,1]; shade=np.zeros_like(gx)
for dx,dy,blur,power in [(0.,0.,.48,.29),(.7,.35,2.3,.3),(5.,2.4,5.8,.28),(8.,2.,9.,.13)]:
    ax=np.abs(gx-dx); ay=np.abs(gy-dy)
    footprint=Image.fromarray((((ax<27)&(ay<27)&(ax+ay<45))*255).astype('uint8'))
    shade+=np.asarray(footprint.filter(ImageFilter.GaussianBlur(scale*blur)),dtype='f')*(power/255)
occ.reshape(H,W)[ground]=wt.reshape(H,W)[ground]*(1-shade)[ground]
bc=np.array([[.025,.036,.054],[.005,1.14,.98],[.043,.061,.089],[1.075,.105,.022],[.2,.27,.32],[1.04,.111,.02],[.81,.85,.9]])
noise=np.random.default_rng(59).normal(size=len(pos)).astype('f')
img=colorize(pos,norm,material,occ,wt,cam,noise,bc).reshape(H,W,3)
lens=Image.fromarray(((material==1).reshape(H,W)*255).astype('uint8'))
for radius,power in [(.42,.18),(1.8,.075)]:
    g=np.asarray(lens.filter(ImageFilter.GaussianBlur(scale*radius)),dtype='f')/255
    img+=g[:,:,None]*np.array([.02,1,.94])*power
img=Image.fromarray((np.clip(img,0,1)**(1/2.2)*255+.5).astype('uint8')).resize((width,round(width*.75)),Image.Resampling.LANCZOS)
img.save(root/('thumbnail.png' if mode=='cover' else 'renders/'+mode+'.png'))
