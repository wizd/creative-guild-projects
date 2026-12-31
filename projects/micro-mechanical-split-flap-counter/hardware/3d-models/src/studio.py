"""CPU studio renderer for the assembled and exploded CAD (requires numba, Pillow, trimesh, scipy)."""
import os,sys,math as M
from pathlib import Path
import numpy as np, trimesh as tm
from numba import njit,prange,set_num_threads
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw,ImageFont
set_num_threads(min(4,len(os.sched_getaffinity(0))))
O=Path(sys.argv[1]);mode=sys.argv[2];W=int(sys.argv[3]);spp=int(sys.argv[4]);H=W*3//4
scene=tm.load(O/'assembly.glb',process=False)

def unit(a):return a/np.linalg.norm(a)
def arrange(key):
    group=key.split('_paint')[0]
    if mode=='exploded':
        if group=='hood':return (0,14,110)
        if group=='floor':return (0,0,-54)
        if group=='fascia':return (0,-86,-19)
        if group in ('paddle','pushcap','stop_pin'):return (25,0,3)
        if 'click' in group:return (0,18,14)
        if 'transfer' in group or 'tower' in group:return (0,31,7)
    if mode=='drum':
        if group=='transfer_1' or group=='tower_1':return (-34,14,0)
        if group=='U_index' or group=='U_stud':return (-34,0,0)
        if group=='U_collar':return (-49,0,0)
        if group=='U_wheel':return (27,0,0)
        if group=='paddle':return (58,0,0)
        if group=='pushcap':return (58,-11,0)
        if group=='stop_pin':return (71,0,0)
        if group=='U_click':return (-34,2,10)
        if group=='U_leaf_8':return (0,-10,16)
        if 'U_leaf' not in group:return None
    if mode=='open' and group in ('hood','fascia'):return None
    return (0,0,0)
# One material per triangle; construction data always comes from the assembly.
tris=[];colors=[]
for key,mesh in scene.geometry.items():
    offset=arrange(key)
    if offset is None:continue
    p=mesh.triangles[:,:,[0,2,1]].copy();p[:,:,1]*=-1;p+=offset
    col=np.asarray(mesh.visual.material.baseColorFactor[:3],float)/255
    tris.append(p);colors.append(np.tile(col**2.2,(len(p),1)))
tri=np.vstack(tris);rgb=np.vstack(colors);mid=tri.mean(1)
normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normal/=np.maximum(1e-14,np.linalg.norm(normal,axis=1)[:,None]);bbox=tri.min(1),tri.max(1)
# Depth-first bounding volume tree with escape indices for stack-free traversal.
tree=[];order=[]
def build(ix):
    j=len(tree);tree.append(None);a=bbox[0][ix].min(0);b=bbox[1][ix].max(0);start=len(order);count=0
    if len(ix)<=6:order.extend(ix);count=len(ix)
    else:
        ax=np.argmax(np.ptp(mid[ix],axis=0));split=len(ix)//2;ii=ix[np.argpartition(mid[ix,ax],split)]
        build(ii[:split]);build(ii[split:])
    tree[j]=[*a,*b,start,count,len(tree)]
build(np.arange(len(mid)));tree=np.array(tree);T=tri[order];T[:,1]-=T[:,0];T[:,2]-=T[:,0];N=normal[order];C=rgb[order]
@njit(fastmath=True)
def hit(B,T,x,y,z,u,v,w,dist,first):
    invx=1/(u+1e-17);invy=1/(v+1e-17);invz=1/(w+1e-17);i=0;win=-1
    while i<len(B):
        x0=(B[i,0]-x)*invx;x1=(B[i,3]-x)*invx;y0=(B[i,1]-y)*invy;y1=(B[i,4]-y)*invy;z0=(B[i,2]-z)*invz;z1=(B[i,5]-z)*invz
        if max(min(x0,x1),min(y0,y1),min(z0,z1),0.)>min(max(x0,x1),max(y0,y1),max(z0,z1),dist):i=int(B[i,8]);continue
        for j in range(int(B[i,6]),int(B[i,6]+B[i,7])):
            px=v*T[j,2,2]-w*T[j,2,1];py=w*T[j,2,0]-u*T[j,2,2];pz=u*T[j,2,1]-v*T[j,2,0]
            det=px*T[j,1,0]+py*T[j,1,1]+pz*T[j,1,2]
            if abs(det)<1e-10:continue
            dx=x-T[j,0,0];dy=y-T[j,0,1];dz=z-T[j,0,2];al=(px*dx+py*dy+pz*dz)/det
            if al<0 or al>1:continue
            qx=dy*T[j,1,2]-dz*T[j,1,1];qy=dz*T[j,1,0]-dx*T[j,1,2];qz=dx*T[j,1,1]-dy*T[j,1,0];be=(qx*u+qy*v+qz*w)/det
            if be<0 or be+al>1:continue
            d=(qx*T[j,2,0]+qy*T[j,2,1]+qz*T[j,2,2])/det
            if d>.00001 and d<dist:
                dist=d;win=j
                if first:return win,dist
        i+=1
    return win,dist
@njit(fastmath=True,parallel=True)
def render(B,T,N,C,lut,W,H,base,unitx,unity,eye,aim,size,spp,floor):
    im=np.zeros((H,W,6))
    for j in prange(H):
        np.random.seed(j+12)
        for i in range(W):
            px=base[0]+unitx[0]*i+unity[0]*j;py=base[1]+unitx[1]*i+unity[1]*j;pz=base[2]+unitx[2]*i+unity[2]*j
            u=px-eye[0];v=py-eye[1];w=pz-eye[2];l=1/M.sqrt(u*u+v*v+w*w);u*=l;v*=l;w*=l
            tag,d=hit(B,T,eye[0],eye[1],eye[2],u,v,w,2000.,False)
            x=eye[0]+d*u;y=eye[1]+d*v;z=eye[2]+d*w
            if tag<0:
                im[j,i,5]=1
                if not floor:continue
                d=-eye[2]/w;x=eye[0]+d*u;y=eye[1]+d*v;z=0.;nx=0.;ny=0.;nz=1.
                if w>=0: continue
            else:
                nx=N[tag,0];ny=N[tag,1];nz=N[tag,2]
                for k in range(3):im[j,i,k]=C[tag,k]
            x+=nx*.002;y+=ny*.002;z+=nz*.002
            ao=0.;li=0.;seed=np.random.randint(0,4096)
            for q in range(spp):
                ix=(seed+q)%4096
                # Uniform sphere plus surface normal gives a cosine-weighted sample.
                a=lut[ix,0]+nx;b=lut[ix,1]+ny;c=lut[ix,2]+nz;ln=1/M.sqrt(a*a+b*b+c*c+1e-16);a*=ln;b*=ln;c*=ln
                k,L=hit(B,T,x,y,z,a,b,c,80.,True)
                if k>=0:ao+=1./(1.+.048*L)
                elif floor and c<0 and tag>=0:ao+=.45/(1.-.045*z/c)
                a=lut[ix,3];b=lut[ix,4];c=lut[ix,5];ndl=nx*a+ny*b+nz*c
                if ndl>0 and hit(B,T,x,y,z,a,b,c,250.,True)[0]<0:li+=ndl
            im[j,i,3]=ao/spp;im[j,i,4]=li/spp
            if tag>=0:
                facing=max(0.,-nx*u-ny*v-nz*w);band=max(0.,nx*.72+ny*.29+nz*.64)
                sparkle=max(0.,-.27*nx-.85*ny+.46*nz)**32
                fill=.50+.09*nz-.09*ny+.17*band
                spec=.012*sparkle+.046*band**10+.033*(1.-facing)**4
                for k in range(3):im[j,i,k]=im[j,i,k]*fill+spec
    return im
az,el,distance,span,floor={'hero':(10,12,875,214,True),'exploded':(25,14,1350,445,False),'drum':(-23,23,700,236,False),'open':(158,39,640,226,False),'front':(0,1,1400,198,False)}[mode]
view=unit(np.array([M.sin(M.radians(az)), -M.cos(M.radians(az)),M.tan(M.radians(el))]));horiz=unit(np.cross([0,0,1],view));up=unit(np.cross(view,horiz))
center=(tri.min((0,1))+tri.max((0,1)))/2
if mode=='hero':center+=[0,-3,-1]
if mode=='exploded':center+=[0,3,1]
if mode=='open':center+=[0,0,4]
eye=center+view*distance;step=span/W
base=center-horiz*span/2+up*step*H/2
rng=np.random.default_rng(27);lut=rng.normal(size=(4096,6));lut[:,3:]*=.385;lut[:,3:]+=[-.53,-.78,1.05];lut[:,:3]/=np.linalg.norm(lut[:,:3],axis=1)[:,None];lut[:,3:]/=np.linalg.norm(lut[:,3:],axis=1)[:,None]
print('Tracing',mode,W,H,len(T),flush=True)
a=render(tree,T,N,C,lut,W,H,base,horiz*step,-up*step,eye,center,span,spp,floor)
mask=a[:,:,5];shade=a[:,:,3];light=a[:,:,4]
# Denoise illumination only, keeping all unsmoothed CAD edges and lettering.
for val in (shade,light):
    fg=gaussian_filter(val*(1-mask),1.45)/(gaussian_filter(1-mask,1.45)+1e-9)
    bg=gaussian_filter(val*mask,W/230)/(gaussian_filter(mask,W/230)+1e-9)
    val[:]=np.where(mask>.5,bg,.84*fg+.16*val)
body=a[:,:,:3]*(1+1.04*light[:,:,None])*(1-.72*shade[:,:,None])**1.5
if floor:
    basecol=np.asarray([.76,.805,.802]) if mode=='hero' else np.array([.84,.838,.799]); grad=np.linspace(.90,1.12,H)[:,None]
    bg=(grad*(1-.78*shade)**1.3*(.83+.32*light))[:,:,None]*basecol
else:bg=np.array([.918,.902,.86])
arr=np.where(mask[:,:,None]>.5,bg,body);arr=(np.clip(arr,0,1)**(1/2.2)*255).astype(np.uint8)
img=Image.fromarray(arr);img.save(O/'renders'/(mode+'.png'))
