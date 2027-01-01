"""CPU orthographic product renderer. GLB input uses metres and Y up.
Usage: python studio.py assembly.glb thumbnail.png 2048 24 15 64
"""
from pathlib import Path
import trimesh as tm, numpy as np, sys,math
from PIL import Image
from numba import njit
@njit(cache=True)
def raster(P,F,w,h):
    depth=np.full((h,w),-1e5,np.float32);ids=np.full((h,w),-1,np.int32)
    for i in range(len(F)):
        a,b,c=F[i];x,y,z=P[a];u,v,j=P[b];s,t,k=P[c]
        x0=max(0,math.ceil(min(x,u,s)));x1=min(w,1+int(max(x,u,s)))
        y0=max(0,math.ceil(min(y,v,t)));y1=min(h,1+int(max(y,v,t)))
        u-=x;v-=y;s-=x;t-=y;det=u*t-v*s
        if abs(det)<1e-8:continue
        for py in range(y0,y1):
            for px in range(x0,x1):
                b1=((px-x)*t-(py-y)*s)/det;b2=((py-y)*u-(px-x)*v)/det
                if b1<0 or b2<0 or b1+b2>1:continue
                d=z+b1*(j-z)+b2*(k-z)
                if d>depth[py,px]:depth[py,px]=d;ids[py,px]=i
    return depth,ids
@njit(cache=True)
def lightmap(X,N,lit,D,M,sz,lamp,bias):
    for i in range(len(X)):
        x,y,z=X[i];a,b,c=N[i];dp=a*M[0,2]+b*M[1,2]+c*M[2,2]
        if dp<=0:continue
        px=int(x*M[0,0]+y*M[1,0]+z*M[2,0]+sz*.5+.5);py=int(x*M[0,1]+y*M[1,1]+z*M[2,1]+sz*.5+.5)
        f=1.
        if 0<=px<sz and 0<=py<sz:
            diff=D[py,px]-x*M[0,2]-y*M[1,2]-z*M[2,2]
            if diff>bias/max(.12,dp):f=0. if lamp else 1.-math.exp(-diff/14.)
        lit[i]+=f*dp

def norm(a):return a/np.linalg.norm(a)
def frame(d,s):
    d=norm(d);u=norm(np.cross([0,0,1],d)); v=np.cross(u,d)
    return np.column_stack((s*u,s*v,d)).astype('f')
def render(src,dst,width,az,el,samples):
    scene=tm.load_scene(src);tr=[];index=[];colors=[];names=[]
    for i,(name,m) in enumerate(scene.geometry.items()):
        tr.append(m);index.extend([i]*len(m.faces));colors.append(m.visual.material.baseColorFactor[:3]);names.append(name)
    m=tm.util.concatenate(tr);P=m.vertices[:,[0,2,1]]*np.array([1000,-1000,1000]); P=np.ascontiguousarray(P,dtype='f')
    F=np.asarray(m.faces,dtype='i');N=np.asarray(m.face_normals[:,[0,2,1]]*[1,-1,1],dtype='f')
    ang=np.radians(az);el=np.radians(el);eye=np.array([np.sin(ang)*np.cos(el),-np.cos(ang)*np.cos(el),np.sin(el)],dtype='f')
    w=int(width*1.5);h=w*3//4;scale=h*.827/np.ptp((P@frame(eye,1))[:,1]); C=frame(eye,scale)
    xyz=P@C; pos=(xyz.min(0)+xyz.max(0))/2; shift=np.array([w*.5-pos[0],h*.485-pos[1],0],dtype='f')
    D,ids=raster(xyz+shift,F,w,h); iy,ix=np.indices(D.shape,dtype='f');valid=ids>=0
    # Limit receiver calculations to the soft shadow footprint.
    ground=P[:,2].min(); center=pos@np.linalg.inv(C); Cinv=np.linalg.inv(C)
    dz=(ground-(ix-shift[0])*Cinv[0,2]-(iy-shift[1])*Cinv[1,2])/eye[2]
    D[~valid]=dz[~valid]; X=(np.stack((ix,iy,D),axis=2).reshape(-1,3)-shift)@Cinv
    mat=np.array(index)[ids.ravel()];normal=N[ids.ravel()];normal[~valid.ravel()]=[0,0,1]
    cond=(np.sum(X[:,:2]**2,axis=1)<110**2)|valid.ravel(); X0=X[cond]-center;Ns=normal[cond]
    P0=P-center;lit=np.zeros(len(X0),'f');ao=lit.copy(); sz=1300; rng=np.random.default_rng(83)
    key=norm(np.array([-.56,-.68,1.]));fill=norm(np.array([.75,-.52,.46]));rim=norm(np.array([.4,.92,.8]))
    for k in range(samples*2):
        lamp=k<samples
        if lamp:d=norm(key+rng.normal(0,.245,3));d[2]=max(.15,d[2]);d=norm(d)
        else:
            t=(k-samples+.5)/samples;theta=k*2.399963
            d=np.array([math.cos(theta)*math.sqrt(1-t*t),math.sin(theta)*math.sqrt(1-t*t),t])
        M=frame(d,sz/155);buf,_=raster(P0@M+np.array([sz/2,sz/2,0],'f'),F,sz,sz)
        lightmap(X0,Ns,lit if lamp else ao,buf,M,sz,lamp,.097)
    sh=np.ones(len(X),'f')*key[2];amb=np.ones(len(X),'f');sh[cond]=lit/samples;amb[cond]=ao*2/samples
    env=np.clip(amb/(.54+.46*normal[:,2]),.02,1.05)
    rgb=np.empty((len(X),3),'f');v=valid.ravel();grid=iy.ravel()/h;grad=1.-.055*grid-.037*(ix.ravel()/w-.46)**2
    shadow=np.clip(.67+.13*sh/key[2]+.20*amb,.52,1.)
    from scipy.ndimage import gaussian_filter
    shadow=gaussian_filter(shadow.reshape(h,w),w/260).ravel()
    rgb[:]=(grad*shadow)[:,None]*np.array([216,227,234])+grid[:,None]*[17,14,9]
    n=normal[v];albedo=(np.array(colors,dtype='f')[mat[v]]/255.)**2.2
    nd=lambda d:np.clip(n@d,0,1)
    kd=sh[v]*.66+nd(fill)*.33+nd(rim)*.29+.275+.09*n[:,2]
    spec=.07*nd(norm(eye+key))**24+.065*nd(norm(eye+fill))**48+.14*nd(norm(eye+rim))**20+.085*(1-nd(eye))**3
    val=((albedo*kd[:,None]+spec[:,None])*env[v,None]**.83+.003)**(1/2.2)
    # Coating and softbox highlights on the reference objective only.
    if 'T_glass' in names and 'assembly' in str(src):
        glass=mat[v]==names.index('T_glass');x,y,z=X[v][glass].T; z-=78
        r=np.hypot(x,z);g=np.tile([.027,.045,.086],(len(r),1))
        for radius,sigma,col in [(4.95,.42,[.13,.22,.33]),(3.8,.19,[.06,.12,.21]),(2.8,.4,[.014,.05,.09]),(1.9,.14,[.08,.09,.13])]:
            g+=np.exp(-((r-radius)/sigma)**2)[:,None]*col
        for u,t,a,b,col in [(-2.3,2.1,1.5,.84,[.20,.34,.46]),(-2.9,2.65,.66,.36,[.52,.56,.60]),(2.2,-2.3,1.6,.58,[.03,.16,.22]),(1.1,.6,.44,.35,[.12,.10,.21])]:
            g+=np.exp(-((x-u)/a)**2-((z-t-.32*(x-u))/b)**2)[:,None]*col
        val[glass]=g
    rgb[v]=np.clip(val*252.,0,255)
    img=Image.fromarray(np.uint8(np.clip(rgb.reshape(h,w,3),0,255))).resize((width,width*3//4),Image.Resampling.LANCZOS)
    img.save(dst)
if __name__=='__main__':render(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:]))
