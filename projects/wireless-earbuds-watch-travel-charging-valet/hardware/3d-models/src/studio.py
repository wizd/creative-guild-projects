"""Orthographic CPU studio renderer for the delivered geometry. MIT.
Run `python src/studio.py .` after pack.py. No network or HDR files required.
"""
import sys, math
from pathlib import Path
import numpy as np
import trimesh as tm
from numba import njit,prange,set_num_threads,get_num_threads
from PIL import Image
set_num_threads(min(4,get_num_threads()))


def unit(a):return a/np.linalg.norm(a)

def view(n):
    z=unit(np.array(n,float)); x=unit(np.cross([0,0,1],z));return np.array([x,np.cross(z,x),z])

@njit(cache=True)
def raster(pts,faces,w,h,full):
    depth=np.full((h,w),-1.e6,np.float32)
    hit=np.full((h,w) if full else (1,1),-1,np.int32)
    blend=np.zeros((h,w,2) if full else (1,1,2),np.float32)
    for i in range(len(faces)):
        a,b,c=faces[i]; x,y,z=pts[a]; u,v,t=pts[b]; j,k,l=pts[c]
        left=max(0,math.ceil(min(x,u,j)));right=min(w-1,math.floor(max(x,u,j)))
        low=max(0,math.ceil(min(y,v,k)));high=min(h-1,math.floor(max(y,v,k)))
        u-=x; j-=x; v-=y; k-=y; t-=z;l-=z; det=u*k-v*j
        if det<=1.e-9: continue
        for iy in range(low,high+1):
            for ix in range(left,right+1):
                r=((ix-x)*k-(iy-y)*j)/det;s=(u*(iy-y)-v*(ix-x))/det
                if r>=-1e-6 and s>=-1e-6 and r+s<=1.000001:
                    q=z+t*r+l*s
                    if q>depth[iy,ix]:
                        depth[iy,ix]=q
                        if full:
                            hit[iy,ix]=i; blend[iy,ix,0]=r;blend[iy,ix,1]=s
    return depth,hit,blend

@njit(parallel=True,cache=True)
def surface(depth,hit,blend,tri,colors,m,center,scale):
    h,w=hit.shape; buf=np.zeros((h*w,9),np.float32)
    for i in prange(h*w):
        iy=i//w;ix=i%w;idx=hit[iy,ix]; r,s=blend[iy,ix]; q=depth[iy,ix]
        u=(ix-w/2)/scale;v=(iy-h/2)/scale
        if idx<0:q=-(center[2]+u*m[0,2]+v*m[1,2])/m[2,2]
        mag=0.
        for k in range(3):
            buf[i,k]=center[k]+u*m[0,k]+v*m[1,k]+q*m[2,k]
            if idx<0:
                buf[i,3+k]=1. if k==2 else 0.;buf[i,6+k]=1.
            else:
                f=tri[idx,0,k]*(1-r-s)+tri[idx,1,k]*r+tri[idx,2,k]*s
                buf[i,3+k]=f;mag+=f*f;buf[i,6+k]=colors[idx,k]
        if idx>=0:
            for k in range(3):buf[i,3+k]/=math.sqrt(mag)
    return buf

@njit(parallel=True,cache=True)
def illuminate(buf,lite,m,d,n,scale,cen,half,wt):
    for i in prange(len(buf)):
        x,y,z,nx,ny,nz=buf[i,:6]
        dp=nx*m[2,0]+ny*m[2,1]+nz*m[2,2]
        if dp<=0.:continue
        x-=cen[0];y-=cen[1];z-=cen[2]
        u=int(n*.5+.5+(x*m[0,0]+y*m[0,1]+z*m[0,2])*scale)
        v=int(n*.5+.5+(x*m[1,0]+y*m[1,1]+z*m[1,2])*scale)
        if 0<=u<n and 0<=v<n:
            q=x*m[2,0]+y*m[2,1]+z*m[2,2]
            if d[v,u]>q+.045+.85/(max(.08,dp)*scale):continue
        lite[i,0]+=dp*wt
        ndh=nx*half[0]+ny*half[1]+nz*half[2]
        if ndh>0:lite[i,1]+=wt*dp*ndh**48

@njit(cache=True,parallel=True)
def shade(buf,lite,hit,cam,total,h,w,grain):
    rgb=np.empty((h,w,3),np.uint8)
    for i in prange(h*w):
        iy=i//w;ix=i%w
        x,y,z,nx,ny,nz=buf[i,:6]; light=lite[i,0]/total
        v=max(0.,nx*cam[0]+ny*cam[1]+nz*cam[2]);fres=(1.-v)**4
        bg=hit[iy,ix]<0;noise=grain[iy,ix]
        for k in range(3):
            if bg:
                val=(.90+.018*k+.046*(iy/h-.55)-.04*(ix/w-.42)**2)*(.28+.72*light)
                out=255.*val**.47+noise*.39
            else:
                diffuse=.135+light*.99+max(-nz,0)*.14
                term=(.011+.15*fres)*min(1.,light+.28)+.29*lite[i,1]/total
                col=diffuse*buf[i,k+6]+term
                if col>.87:col=.87+.13*(1.-math.exp(-((col-.87)/.13)))
                out=255.*col**(1/2.2)+noise*1.45
            rgb[h-1-iy,ix,k]=int(max(0.,min(255.,out+.5)))
    return rgb


def render(scene,file,cam,width=1920,lights=96,ss=1.35,margin=.82):
    W=int(width*ss); H=int(W*.75);m=view(cam);rng=np.random.default_rng(11)
    verts=[];fac=[];norm=[];col=[];acc=0
    for key,t in scene.items():
        verts.append(t.vertices); fac.append(t.faces+acc);acc+=len(t.vertices)
        fn=t.face_normals[:,None,:];vn=t.vertex_normals[t.faces];
        norm.append(np.where((fn*vn).sum(axis=2)[:,:,None]>.94,vn,fn))
        c=np.array(t.visual.material.baseColorFactor[:3])/255.
        col.append(np.tile(c**2.2,(len(t.faces),1)))
    pts=np.vstack(verts); faces=np.vstack(fac); tri=np.vstack(norm).astype('f'); colors=np.vstack(col).astype('f')
    box=pts@m.T; center=(box.min(0)+box.max(0))*.5@m
    scale=margin*min(W/np.ptp(box[:,0]),H/np.ptp(box[:,1]))
    center-=m[1]*H/scale*.017
    v=(pts-center)@m.T;v[:,:2]=v[:,:2]*scale+[W*.5,H*.5]
    d,h,b=raster(v,faces,W,H,True);buf=surface(d,h,b,tri,colors,m,center,scale)
    lite=np.zeros((W*H,2),np.float32);total=0
    targets=[unit(m[2]*.62-m[0]*.95+np.array([0,0,1.18])),unit(-m[2]*.45+m[0]*1.28+np.array([0,0,1.26]))]
    n=int(np.clip(width,1000,1900));spread=np.linalg.norm(pts-center,axis=1).max()*2.035;ls=n/spread
    for i in range(lights):
        z=(i+.5)/lights; a=2.39996323*i;u=math.sqrt(1-z*z)
        direction=[u*math.cos(a),u*math.sin(a),z]; M=view(direction)
        wt=.62+10*max(0,M[2]@targets[0])**15+5.5*max(0,M[2]@targets[1])**20
        total+=wt*z; v=(pts-center)@M.T;v[:,:2]=v[:,:2]*ls+n*.5
        sd,_,_=raster(v,faces,n,n,False)
        illuminate(buf,lite,M,sd,n,ls,center,unit(m[2]+M[2]),wt)
    # Blend the distant penumbra at lower spatial frequency. Keep the part
    # and the contact shadow sharp using a normalized, masked blur.
    from scipy.ndimage import gaussian_filter, distance_transform_edt
    bg=h<0; floor=lite[:,0].reshape(H,W); mask=bg.astype('f'); sig=scale*2.8
    small=gaussian_filter(floor*mask,sig)/np.maximum(.0001,gaussian_filter(mask,sig))
    weight=np.minimum(1.,distance_transform_edt(bg)/(scale*5.))
    floor[:]=floor*(1-weight)+weight*small
    rgb=shade(buf,lite,h,m[2],total,H,W,rng.normal(size=(H,W)).astype('f'))
    im=Image.fromarray(rgb).resize((width,width*3//4),Image.Resampling.LANCZOS)
    im.save(file);print(file,flush=True)


def load(src,slide=0,flip=False):
    sc=tm.load(str(src),force='scene'); out={}
    for n,t in sc.geometry.items():
        t.apply_scale(1000); t.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        if n=='drawer':t.apply_translation([slide,0,0])
        if flip:t.apply_transform(tm.transformations.rotation_matrix(math.pi,[0,1,0]));t.apply_translation([0,0,22])
        out[n]=t
    return out

def fitted(root):
    from verify import gauges,PARAMS
    from pack import mesh,cq
    parts=load(root/'assembly.glb',55); test=cq.Assembly(name='Envelopes')
    for key,w in gauges(PARAMS).items():
        if key in ('adapter','tf1','tf2','sim_key'):w=w.translate((55,0,0))
        color={'case':'EFEBE2','phone':'273442','watch':'313C49','tf1':'21424D','tf2':'21424D','sim_key':'E8BC7A','adapter':'BFC8C8'}.get(key,'E7E3D9')
        c=bytes.fromhex(color);test.add(w,name=key,color=cq.Color(*(v/255 for v in c)))
        if key in ('phone','watch','case'):w=w.edges('not |Z').fillet(1.6) if key!='phone' else w.edges().fillet(1.3)
        t=mesh(w);t.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(baseColorFactor=[*c,255]));parts[key]=t
    test.export(str(root/'validation'/'gauges-drawer55.step'))
    return parts

if __name__=='__main__':
    root=Path(sys.argv[1]);r=root/'renders';r.mkdir(exist_ok=True)
    quick='--quick' in sys.argv; opts=(840,32,1) if quick else (1920,160,1.25)
    op=root/'assembly.glb';cl=root/'folded.glb'
    (root/'validation').mkdir(exist_ok=True)
    render(fitted(root),r/'fit.png',[1.55,.91,1.12],*opts)
    render(load(op,37),root/'thumbnail.png',[1.32,-1,.93],*opts)
    render(load(op),r/'open.png',[1.65,-1,.78],*opts)
    render(load(cl),r/'folded.png',[.86,-1,1.12],*opts)
    render(load(op,53),r/'rear.png',[1,1.42,1.44],*opts)
    render(load(cl,0,True),r/'underside.png',[-.52,1,1.96],*opts)
