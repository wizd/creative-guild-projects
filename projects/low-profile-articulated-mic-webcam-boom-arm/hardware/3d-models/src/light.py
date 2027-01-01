"""Small orthographic studio renderer for CAD assemblies. MIT."""
import numpy as np
from numba import njit
from PIL import Image
from math import ceil,floor,pi

def unit(v):return v/np.linalg.norm(v)
def basis(v):
    d=unit(np.asarray(v)); r=unit(np.cross([0,0,1],d));return np.array([r,np.cross(d,r),d])

@njit(cache=True)
def raster(v,f,w,h,main):
    depth=np.full((h,w),-1e8,np.float32); ids=np.full((h,w),-1,np.int32) if main else np.empty((0,0),np.int32)
    for i in range(len(f)):
        a,b,c=f[i]; x,y,z=v[a]; u,q,r=v[b]; j,k,l=v[c]
        det=(u-x)*(k-y)-(j-x)*(q-y)
        if det<1e-7:continue
        x0=max(0,ceil(min(x,u,j)));x1=min(w-1,floor(max(x,u,j)))
        y0=max(0,ceil(min(y,q,k)));y1=min(h-1,floor(max(y,q,k)))
        for iy in range(y0,y1+1):
            for ix in range(x0,x1+1):
                t=((ix-x)*(k-y)-(iy-y)*(j-x))/det; s=((iy-y)*(u-x)-(ix-x)*(q-y))/det
                if t>=-1e-6 and s>=-1e-6 and t+s<=1.000001:
                    zz=z+(r-z)*t+(l-z)*s
                    if zz>depth[iy,ix]:
                        depth[iy,ix]=zz
                        if main:ids[iy,ix]=i
    return depth,ids

@njit(cache=True)
def shade(P,N,light,z,u,v,w,dx,dy,sc,acc,weight):
    for i in range(len(P)):
        dot=N[i,0]*w[0]+N[i,1]*w[1]+N[i,2]*w[2]
        if dot<.03:continue
        a=P[i,0];b=P[i,1];c=P[i,2];x=int(round((a*u[0]+b*u[1]+c*u[2])*sc+dx));y=int(round((a*v[0]+b*v[1]+c*v[2])*sc+dy))
        dist=z[y,x]-(a*w[0]+b*w[1]+c*w[2]); vis=1.
        if dist>max(.035,.74/sc/dot):vis=.05+.52*min(1.,dist/120.)
        acc[i,0]+=dot*vis*weight;acc[i,1]+=dot*weight

def paint(objects,view,res,fill=.9,quality=32,background=(234,239,242),shadow=True):
    verts=[];faces=[];materials=[];normals=[];start=0
    for ob,color,metal in objects:
        verts.append(ob.vertices);faces.append(ob.faces+start);start+=len(ob.vertices)
        rgb=list(bytes.fromhex(color[1:]));materials.append(np.tile([*rgb,metal],(len(ob.faces),1)));normals.append(ob.face_normals)
    V=np.vstack(verts);F=np.vstack(faces).astype(np.int32);C=np.vstack(materials);N=np.vstack(normals)
    cam=basis(view); W,H=res; v=V@cam.T; xy=v[:,:2]; center=(xy.max(0)+xy.min(0))/2;scale=fill*min(np.array(res)/np.ptp(xy,axis=0));xy[:]=(xy-center)*scale+np.array(res)/2
    depth,ids=raster(v,F,W,H,True); y,x=np.where(ids>=0);fi=ids[y,x]
    P=(np.column_stack(((x-W/2)/scale+center[0],(y-H/2)/scale+center[1],depth[y,x])))@cam
    n=N[fi];acc=np.zeros((len(P),2));rng=np.random.default_rng(87)
    for j in range(quality):
        t=(j+.5)/quality; a=j*pi*(3-5**.5); light=unit([np.cos(a)*2*(t*(1-t))**.5,np.sin(a)*2*(t*(1-t))**.5,2*t-1]); weight=.48+.32*light[2]
        mat=basis(light); p=V@mat.T; lo=p[:,:2].min(0);hi=p[:,:2].max(0);sc=(2100 if quality>=25 else 1180)/max(hi-lo);w,h=np.ceil((hi-lo)*sc).astype(int)+6
        dx,dy=2-lo*sc;p[:,:2]=p[:,:2]*sc+[dx,dy];z,_=raster(p,F,w,h,False);shade(P,n,light,z,*mat,dx,dy,sc,acc,weight)
    ao=np.clip(acc[:,0]/np.maximum(acc[:,1],1e-4),0,1)**1.3
    xy=n@cam.T; d=np.abs(xy[:,2]);albedo=(C[fi,:3]/255)**2.15; metal=C[fi,3]; linear=(.30+.26*n[:,2])[:,None]*np.array([.9,.98,1.14]);spec=np.zeros(len(fi))
    for vec,strength,gloss,amp in [([-.7,-.65,1],.68,30,.055),([.6,-1,.2],.31,24,.03),([.1,.8,1.1],.64,34,.16),([-1,.1,.04],.24,36,.07)]:
        L=unit(vec); D=np.maximum(n@L,0);linear+=D[:,None]*strength;spec+=np.maximum(0,n@unit(L+cam[2]))**gloss*amp
    spec*=1+metal*2.4; spec+=(.14+.18*metal)*(1-d)**4
    rgb=(linear*albedo+spec[:,None])*ao[:,None]+.002
    rgb=np.minimum(rgb,.60)+.36*(1-np.exp(-np.maximum(0,rgb-.60)/.47))
    pixels=np.clip(rgb,0,1)**(1/2.15)*255
    image=np.zeros((H,W,3),dtype=np.uint8); xgrid=np.linspace(-1,1,W,dtype=np.float32)[None,:];ygrid=np.linspace(-1,1,H,dtype=np.float32)[:,None]
    lum=6*ygrid-4*xgrid-5*(xgrid*xgrid)+3
    if shadow:
        xc=np.median(x[y<y.min()+H*.04]);yc=y.min()
        lum-=26*np.exp(-((xgrid+1-2*xc/W)/.21)**2-((ygrid+1-2*yc/H)/.044)**2)
    for j in range(3):image[:,:,j]=np.clip(background[j]+lum,0,255)
    image[y,x]=np.clip(pixels+rng.normal(0,.95,(len(x),1)),0,255).astype(np.uint8)
    return Image.fromarray(image[::-1])
