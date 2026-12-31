"""PocketBrew studio. CPU orthographic rasterizer with softbox and sky shadow maps. MIT."""
import numpy as np
from numba import njit, prange
from PIL import Image
from math import sin,cos,pi,sqrt,floor,ceil

@njit(cache=True,fastmath=True)
def draw(v,faces,depth,ids):
    rows,cols=depth.shape
    for k in range(len(faces)):
        i,j,l=faces[k]; x,y,z=v[i]; u,t,w=v[j]; a,b,c=v[l]
        lo=max(0,ceil(min(x,u,a)));hi=min(cols-1,floor(max(x,u,a)))
        low=max(0,ceil(min(y,t,b)));high=min(rows-1,floor(max(y,t,b)))
        if lo>hi or low>high: continue
        u-=x;t-=y;w-=z;a-=x;b-=y;c-=z;det=u*b-a*t
        if abs(det)<1.e-8: continue
        u/=det;t/=det;a/=det;b/=det
        for yy in range(low,high+1):
            for xx in range(lo,hi+1):
                q=(xx-x)*b-(yy-y)*a; m=(yy-y)*u-(xx-x)*t
                if q>=-1e-5 and m>=-1e-5 and q+m<=1.00001:
                    d=z+q*w+m*c
                    if d>depth[yy,xx]:
                        depth[yy,xx]=d
                        if ids.size>1: ids[yy,xx]=k

@njit(cache=True,parallel=True,fastmath=True)
def expose(positions,normals,mat,shadow,sun,weight,lit,mat_scale):
    sz=shadow.shape[0]; h=sz*.5
    for i in prange(len(positions)):
        nx,ny,nz=normals[i]; nl=nx*sun[0]+ny*sun[1]+nz*sun[2]
        if nl<=0: continue
        x,y,z=positions[i]
        sx=round(x*mat[0,0]+y*mat[0,1]+z*mat[0,2]+h)
        sy=round(x*mat[1,0]+y*mat[1,1]+z*mat[1,2]+h)
        vis=1.
        if sx>=0 and sy>=0 and sx<sz and sy<sz:
            dz=shadow[sy,sx]-(x*mat[2,0]+y*mat[2,1]+z*mat[2,2])
            if dz>0:
                vis=min(1.,max(0.,1.7-dz*nl*1.65))
                distance=dz/mat_scale
                vis=1-(1-vis)/(1+(distance/64.)**2)
        lit[i]+=nl*vis*weight

@njit(cache=True,parallel=True,fastmath=True)
def film(base,normal,eye,lit,pos,ids,rough,bg):
    for i in prange(len(lit)):
        if ids[i]<0:
            shade=.16+.84*lit[i]
            for j in range(3): base[i,j]=bg[j]*shade
            continue
        a,b,c=normal[i]; v=max(.0,a*eye[0]+b*eye[1]+c*eye[2]); x=2*v*a-eye[0]; y=2*v*b-eye[1]; z=2*v*c-eye[2]
        sheen=rough[i]; spec=(max(0.,(-x*.59+y*.64+z*.49))**12*.21+max(0.,(x*.81+y*.42+z*.408))**16*.32+max(0.,z)**16*.042)
        edge=(1-v)**4*.07
        for j in range(3):
            base[i,j]=base[i,j]*(lit[i]*.94+.107+.04*(1-c))+(spec*sheen+edge)*(.11+lit[i])

def norm(v):return v/np.linalg.norm(v)
def axis(v):
    side=norm(np.cross([0,0,1],v)); return np.array([side,np.cross(v,side),v],np.float32)

def render(objects,path,width,height,angle=28,span=None,offset=(0,0),quality=32,ss=1.4,bg=(247,242,231),az=0):
    vs=[];fs=[];ns=[];cs=[];rough=[];n=0
    for mesh,color,gloss in objects:
        vs.append(np.asarray(mesh.vertices));fs.append(mesh.faces+n);n+=len(mesh.vertices)
        ns.append(mesh.face_normals);cs.append(np.tile(np.array(list(bytes.fromhex(color.lstrip('#'))),float)/255,(len(mesh.faces),1)));rough.append(np.full(len(mesh.faces),gloss))
    v=np.vstack(vs); f=np.vstack(fs).astype('int32'); normals=np.vstack(ns).astype('float32');colors=np.vstack(cs).astype('float32')**2.2
    rough=np.concatenate(rough).astype('float32'); e=np.radians(angle); a=np.radians(az)
    eye=np.array([sin(a)*cos(e),-cos(a)*cos(e),sin(e)],np.float32); cam=axis(eye)
    w,h=round(width*ss),round(height*ss); pts=v@cam.T; vmin=pts.min(0);vmax=pts.max(0);center=(vmax+vmin)*.5
    center[:2]+=offset
    if span is None:span=max((vmax-vmin)[0],(vmax-vmin)[1]*w/h)*1.18
    sc=w/span;v-=center@cam;ground=-center@cam[:,2]; v=v.astype('float32')
    pts=v@cam.T*sc;pts[:,:2]+=[w*.5,h*.5]
    dep=np.full((h,w),-1e6,np.float32);ids=np.full((h,w),-1,'int32');draw(pts,f,dep,ids)
    ids=ids.ravel(); I,J=np.indices((h,w),dtype=np.float32); A=(J.ravel()-w*.5)/sc;B=(I.ravel()-h*.5)/sc
    C=dep.ravel()/sc; mask=ids<0;C[mask]=(ground-B[mask]*cam[1,2])/eye[2];orig=np.stack([A,B,C],axis=1)@cam
    del I,J,A,B,C,dep
    N=normals[ids];N[mask]=[0,0,1]; col=colors[ids]; gloss=rough[ids]; lit=np.zeros(w*h,np.float32)
    rng=np.random.default_rng(16); zero=np.empty((1,1),np.int32); size=int(min(3200,max(1270,w*1.15)));k=size/(max(np.linalg.norm(v,axis=1))*2.06)
    soft=quality//2; dome=quality-soft
    for j in range(quality):
        theta=2*pi*j*.618034
        if j<soft:
            radius=sqrt((j+.5)/soft);sun=norm(np.array([-.78+.49*radius*cos(theta),-.48+.48*radius*sin(theta),1.1]))
            weight=.62/(soft*sun[2])
        else:
            z=(j-soft+.5)/dome;radius=sqrt(1-z*z);sun=np.array([radius*cos(theta),radius*sin(theta),z]);weight=.76/dome
        m=axis(sun)*k;lamp=v@m.T;lamp[:,:2]+=size*.5
        shadow=np.full((size,size),-1e6,np.float32);draw(lamp,f,shadow,zero);expose(orig,N,m,shadow,sun,weight,lit,k)
    # Low-frequency bounce light and a warm seamless photographic sweep.
    from scipy.ndimage import gaussian_filter
    ground_shadows=lit.copy();ground_shadows[~mask]=.29
    lowpass=gaussian_filter(ground_shadows.reshape(h,w),sc*3.4).ravel()
    contact=gaussian_filter(ground_shadows.reshape(h,w),sc*.68).ravel()
    lit[mask]=(.64*lowpass+.36*contact)[mask]
    film(col,N,eye,lit,orig,ids,gloss,(np.array(bg)/255)**2.2)
    col=col.reshape(h,w,3)[::-1];col=np.maximum(col,0)**(1/2.2)
    col*=np.linspace(.97,1.015,h,dtype=np.float32)[:,None,None]
    col+=rng.standard_normal((h,w,1),dtype=np.float32)*.0038
    im=Image.fromarray(np.clip(col*255+.5,0,255).astype('uint8'))
    im.resize((width,height),Image.Resampling.LANCZOS).save(path)
    print('rendered',path,flush=True)
