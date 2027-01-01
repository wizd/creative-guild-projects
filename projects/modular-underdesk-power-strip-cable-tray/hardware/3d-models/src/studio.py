"""CPU studio renderer for BrickTidy Dock. Run: python src/studio.py . hero 1920 12
Modes hero, installed, reverse, seam. Props in installed are illustrative only.
"""
import numpy as np, trimesh, numba as nb, sys, math, os
from pathlib import Path
from PIL import Image, ImageFilter
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from math import sqrt,pi,sin,cos
root=Path(sys.argv[1]);mode=sys.argv[2];width=int(sys.argv[3]);samples=int(sys.argv[4]); height=width*3//4
scene=trimesh.load(root/'assembly.glb'); tris=[]; colors=[]
def put(g,clr):
    tris.append(g.triangles.astype('f'));rgb=np.frombuffer(bytes.fromhex(clr),dtype='uint8')/255
    colors.append(np.tile(rgb.astype('f'),(len(g.faces),1)))
for name,g in scene.geometry.items():
    g.apply_transform(trimesh.transformations.rotation_matrix(pi/2,[1,0,0]));tag=name.split('_')[0]
    if mode=='seam':
        if tag not in ['basket','splice']:continue
        g.apply_translation(({'basket_L':-19,'basket_R':19,'splice':0}[name],0,{'basket_L':22,'basket_R':0,'splice':-26}[name]))
    clr={'frame':'244658','shoe':'39515B','liner':'49656A','carrier':'278F8B','basket':'D9E2DE','leg':'27495C','comb':'FF7533','screw':'FF7C38','splice':'27495C'}[tag]
    put(g,clr)

def prop(pos,dim,clr,r=0):
    if r:
        import cadquery as cq
        b=cq.Workplane().box(*dim).edges().fillet(r).val();v,f=b.tessellate(.12,.18);g=trimesh.Trimesh([i.toTuple() for i in v],f)
    else:g=trimesh.creation.box(dim)
    put(g.apply_translation(pos),clr)
def wire(points,r,clr):
    points=np.array(points);u=np.r_[0,np.linalg.norm(np.diff(points,axis=0),axis=1).cumsum()];spl=CubicSpline(u,points,bc_type='natural');s=np.linspace(0,u[-1],140);c=spl(s);t=spl(s,1);t/=np.linalg.norm(t,axis=1)[:,None]
    q=np.array([0.,1.,0.]);v=[];f=[];n=18
    for i,(p,d) in enumerate(zip(c,t)):
        q=q-np.dot(q,d)*d;q/=np.linalg.norm(q);b=np.cross(d,q)
        for j in range(n):
            a=2*pi*j/n;v.append(p+r*(q*cos(a)+b*sin(a)));k=i*n+j;l=i*n+(j+1)%n
            if i: f.extend([(k-n,l-n,k),(k,l-n,l)])
    put(trimesh.Trimesh(v,f),clr)
if mode=='installed':
    prop((0,189,-15),(620,378,30),'DCAF80',2.5);prop((226,61,-298),(50,50,536),'75848A',3)
    prop((0,63,-169),(304,62,34),'3B4750',5)
    for x in [-110,-66,-22,22,66,110]:
        prop((x,63,-151.5),(36,38,2),'59636C',.9)
        for y in (57,69):prop((x-2,y,-150.4),(7,2.5,.5),'151E28')
        prop((x+9,63,-150.4),(4,4,.5),'19232A')
    prop((137,63,-151),(11,25,4),'EA7235',1.6)
    for s in (-1,1):
        x=82*s
        prop((x,152.85,-171.5),(130,58,33),'344251',4)
        for d in (-45,45):
            prop((x+d,152.85,-154.5),(11,58,1.2),'657881',.5)
            for y in (123.4,182.3):prop((x+d,y,-171),(11,1.2,34),'657881',.5)
    wire([(145,63,-166),(172,63,-166),(195,53,-166),(215,36,-172),(225,22,-193),(225,21,-257),(225,21,-450)],3.4,'2E3946')
    for i,c in enumerate(['293843','A6C7B6','304453']):
        z=-148-(i+.5)*8.8;y=7.65
        wire([(-119,32,-135+i*6),(-106,14,z+3),(-91,y,z),(-76,y,z),(-8,y,z),(8,y,z),(76,y,z),(91,y,z),(111,12,z+2),(128,27,z+2),(133,43,z+1)],2.35,c)
    for x in (-142,-20,20,142):
        for y in (37,89):
            deep=16 if abs(x)>100 else 6
            put(trimesh.creation.cylinder(4.9,.4,32).apply_translation([x,y,-186.1]),'AFB7B9')
            put(trimesh.creation.cylinder(5,.9,32).apply_translation([x,y,-192-deep-.45]),'9FA8AC')
            put(trimesh.creation.cylinder(4.7,5,6).apply_translation([x,y,-192-deep-3.4]),'89949B')
T=np.concatenate(tris);C=np.concatenate(colors);del tris,colors,scene
# Median-split hierarchy. Heap indices have implicit children.
def bvh(T,C):
    mid=T.mean(1);count=len(T);lvl=2**int(math.ceil(math.log2(count/8))); per=math.ceil(count/lvl)
    ids=np.arange(lvl*per,dtype=np.int32)%count;ids[len(T):]=len(T)-1
    ids=ids.reshape(1,-1)
    while len(ids)<lvl:
        q=mid[ids];axis=np.ptp(q,axis=1).argmax(1);keys=q[np.arange(len(q))[:,None],np.arange(q.shape[1]),axis[:,None]]
        ids=np.take_along_axis(ids,np.argpartition(keys,keys.shape[1]//2,axis=1),axis=1).reshape(len(ids)*2,-1)
    tri=T[ids.ravel()];col=C[ids.ravel()];bb=np.empty((2*lvl,6),dtype='f');pts=tri.reshape(lvl,-1,3);bb[lvl:,:3]=pts.min(1)-.0002;bb[lvl:,3:]=pts.max(1)+.0002
    n=lvl//2
    while n:
        bb[n:2*n,:3]=np.minimum(bb[2*n:4*n:2,:3],bb[2*n+1:4*n:2,:3]);bb[n:2*n,3:]=np.maximum(bb[2*n:4*n:2,3:],bb[2*n+1:4*n:2,3:]);n//=2
    tri[:,1:]-=tri[:,:1]; normals=np.cross(tri[:,1],tri[:,2]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1.e-20)
    return bb,tri,col,normals,per
@nb.njit(cache=True,fastmath=True)
def trace(b,t,per,ox,oy,oz,dx,dy,dz,limit,shadow,stack):
    ix=1/(dx+1.e-20);iy=1/(dy+1.e-20);iz=1/(dz+1.e-20);half=len(b)//2;hit=-1;top=1;stack[0]=1
    while top:
        top-=1;k=stack[top];a=(b[k,0]-ox)*ix;f=(b[k,3]-ox)*ix;d=(b[k,1]-oy)*iy;g=(b[k,4]-oy)*iy;e=(b[k,2]-oz)*iz;h=(b[k,5]-oz)*iz
        if max(0.,min(a,f),min(d,g),min(e,h))>min(limit,max(a,f),max(d,g),max(e,h)):continue
        if k<half:
            stack[top]=2*k;stack[top+1]=2*k+1;top+=2;continue
        first=(k-half)*per
        for j in range(first,first+per):
            ax=t[j,1,0];ay=t[j,1,1];az=t[j,1,2];bx=t[j,2,0];by=t[j,2,1];bz=t[j,2,2]
            px=dy*bz-dz*by;py=dz*bx-dx*bz;pz=dx*by-dy*bx;det=ax*px+ay*py+az*pz
            if abs(det)<1.e-12: continue
            sx=ox-t[j,0,0];sy=oy-t[j,0,1];sz=oz-t[j,0,2];u=(sx*px+sy*py+sz*pz)/det
            if u<0 or u>1:continue
            qx=sy*az-sz*ay;qy=sz*ax-sx*az;qz=sx*ay-sy*ax;v=(dx*qx+dy*qy+dz*qz)/det
            if v<0 or v+u>1:continue
            dist=(bx*qx+by*qy+bz*qz)/det
            if dist>.0001 and dist<limit:
                limit=dist;hit=j
                if shadow:return limit,hit
    return limit,hit
@nb.njit(parallel=True,fastmath=True,cache=True)
def paint(w,h,b,t,col,norm,per,cam,fw,right,up,span,dist,ns,floor,light,wood):
    img=np.empty((h,w,3),np.float32)
    for y in nb.prange(h):
        st=np.zeros(64,dtype=np.int32);np.random.seed(732+y)
        for x in range(w):
            u=(x+.5-w/2)*span/w;v=(h/2-y-.5)*span/w
            dx=fw[0]*dist+right[0]*u+up[0]*v;dy=fw[1]*dist+right[1]*u+up[1]*v;dz=fw[2]*dist+right[2]*u+up[2]*v
            d=sqrt(dx*dx+dy*dy+dz*dz);dx/=d;dy/=d;dz/=d
            td,j=trace(b,t,per,cam[0],cam[1],cam[2],dx,dy,dz,3000.,False,st)
            if j<0:
                bg=.943-.045*(x/w-.5)**2-.03*(y/h-.5)**2+.024*(y/h-.5)
                if dz<-.05:td=(floor-cam[2])/dz
                if dz>=-.05 or td<0 or td>dist+520:
                    img[y,x,0]=bg-.025;img[y,x,1]=bg;img[y,x,2]=bg+.008;continue
                nx=0.;ny=0.;nz=1.; r=bg-.025;g=bg;bl=bg+.008
            else:
                nx=float(norm[j,0]);ny=float(norm[j,1]);nz=float(norm[j,2]);r=float(col[j,0]);g=float(col[j,1]);bl=float(col[j,2])
                if nx*dx+ny*dy+nz*dz>0:nx=-nx;ny=-ny;nz=-nz
            ox=cam[0]+dx*td+nx*.015;oy=cam[1]+dy*td+ny*.015;oz=cam[2]+dz*td+nz*.015
            if wood and j>=0 and r>.8 and g>.6 and bl<.6:
                f=oy*1.5+oz*4+1.5*sin(ox*.02+oy*.15)+.6*cos(ox*.052+oy*.09); grain=.019*sin(f)+.01*sin(f*3.5)+.009*cos(f*.28);r+=grain;g+=grain;bl+=grain
            ao=0.;lit=0.;spec=0.;phase=np.random.random()*2*pi
            for i in range(ns):
                a=phase+i*2.399963;z=2*(i+np.random.random())/ns-1;rad=sqrt(max(0.,1-z*z));rx=rad*cos(a);ry=rad*sin(a)
                lx=nx+rx;ly=ny+ry;lz=nz+z;l=sqrt(lx*lx+ly*ly+lz*lz)+1.e-18;lx/=l;ly/=l;lz/=l
                lim=165. if j<0 else 50.;sd,sh=trace(b,t,per,ox,oy,oz,lx,ly,lz,lim,True,st)
                if sh>=0:ao+=(1-sd/lim)**1.6
                if j<0:continue
                lx=light[0]+rx*.48;ly=light[1]+ry*.48;lz=light[2]+z*.48;l=sqrt(lx*lx+ly*ly+lz*lz);lx/=l;ly/=l;lz/=l
                dot=nx*lx+ny*ly+nz*lz
                if dot>0:
                    sd,sh=trace(b,t,per,ox,oy,oz,lx,ly,lz,460.,True,st)
                    if sh<0:
                        lit+=dot;spec+=max(0.,(dot-nx*dx-ny*dy-nz*dz)/sqrt(2-2*(lx*dx+ly*dy+lz*dz)+1.e-12))**32
            ao/=ns;lit/=ns;spec/=ns
            if j<0:
                fac=1.-min(.37,ao*.57);gloss=0.
            else:
                sky=.55+.085*nz+.09*max(0.,-nx*light[0]-ny*light[1]+nz*.5);rim=(1-abs(nx*dx+ny*dy+nz*dz))**4
                fac=sqrt(max(.08,sky*(1-.84*ao)+.52*lit));gloss=.145*spec+(.035+.08*max(0.,nz))*rim+.017*(1-ao)
            img[y,x,0]=r*fac+gloss;img[y,x,1]=g*fac+gloss;img[y,x,2]=bl*fac+gloss
    return img

def unit(a):return a/np.linalg.norm(a)
settings={'hero':((19,62,-117),(-.68,-1,.68),584,1100,-232),'installed':((19,48,-102),(-.56,-1,.195),585,1150,-395),'reverse':((21,63,-108),(.54,1,.67),565,1150,-235),'seam':((0,61,-165),(.19,-1,1.25),274,610,-248)}
target,view,span,dist,floor=settings[mode];fw=-unit(view);cam=np.array(target)-fw*dist;right=unit(np.cross(fw,(0.,0.,1.)));up=np.cross(right,fw);light=unit(np.array([-.65,-.65 if mode!='reverse' else .65,1.]))
b,t,c,n,per=bvh(T,C);print(mode,len(T),width,'px',flush=True)
raw=paint(width,height,b,t,c,n,per,cam,fw,right,up,span,dist,samples,float(floor),light,mode=='installed');
@nb.njit(parallel=True,cache=True,fastmath=True)
def smooth(raw):
    h,w,_=raw.shape;out=raw.copy()
    for i in nb.prange(3,h-3):
        for j in range(3,w-3):
            a=0.;b=0.;c=0.;sm=0.
            for y in range(i-3,i+4):
                for x in range(j-3,j+4):
                    d=(raw[y,x,0]-raw[i,j,0])**2+(raw[y,x,1]-raw[i,j,1])**2+(raw[y,x,2]-raw[i,j,2])**2
                    f=math.exp(-d*52.-.13*((y-i)**2+(x-j)**2));a+=f*raw[y,x,0];b+=f*raw[y,x,1];c+=f*raw[y,x,2];sm+=f
            out[i,j,0]=a/sm;out[i,j,1]=b/sm;out[i,j,2]=c/sm
    return out
img=Image.fromarray(np.clip(smooth(raw)*255+.5,0,255).astype('uint8'))
if width>=2000:img=img.resize((width*2//3,height*2//3),Image.Resampling.LANCZOS)
img.save(root/'renders'/(mode+'.png'))
