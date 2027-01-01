"""Studio views from the exported GLB. Orthographic rasterization, area lights.
2026 Creative Guild Contributors. MIT. No external textures or fonts.
"""
import numpy as np, trimesh as tm, sys
from pathlib import Path
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter,zoom
from numba import njit,prange

@njit(cache=True)
def raster(v,f,w,h,main):
    z=np.full((h,w),-1.e6,np.float32);ids=np.full((h,w),-1,np.int32) if main else np.empty((1,1),np.int32)
    for i in range(f.shape[0]):
        ia,ib,ic=f[i];x,y,d=v[ia];a,b,c=v[ib];u,l,k=v[ic]
        lo=max(int(np.ceil(min(x,a,u))),0);hi=min(int(max(x,a,u)),w-1)
        top=max(int(np.ceil(min(y,b,l))),0);bot=min(int(max(y,b,l)),h-1)
        a-=x;b-=y;u-=x;l-=y;det=a*l-b*u
        if det>=-1.e-9:continue
        for yy in range(top,bot+1):
            for xx in range(lo,hi+1):
                r=((xx-x)*l-(yy-y)*u)/det;s=((yy-y)*a-(xx-x)*b)/det
                if r>=-1e-6 and s>=-1e-6 and r+s<=1.000001:
                    zz=d+(c-d)*r+(k-d)*s
                    if zz>z[yy,xx]:
                        z[yy,xx]=zz
                        if main:ids[yy,xx]=i
    return z,ids

@njit(cache=True,parallel=True)
def gather(pos,norm,r,L,D,U,pix,S,B,vis,wt,group):
    for j in prange(pos.shape[0]):
        x,y,z=pos[j];a,b,c=norm[j];dl=a*L[0]+b*L[1]+c*L[2]
        if dl<=0:continue
        den=wt*dl
        vis[group+3,j]+=den
        x+=a*.075;y+=b*.075;z+=c*.075
        xx=int((x*D[0]+y*D[1]+z*D[2])*pix+S/2+.5);yy=int((x*U[0]+y*U[1]+z*U[2])*pix+S/2+.5)
        if 0<=xx<S and 0<=yy<S and B[yy,xx]>x*L[0]+y*L[1]+z*L[2]+.026:continue
        vis[group,j]+=den

def unit(x):return np.asarray(x)/np.linalg.norm(x)
def axes(L):
    right=unit(np.cross([0.,0.,1.],L));return np.array([right,np.cross(right,L),L])

def getgeom(root,mode):
    sc=tm.load_scene(root/'assembly.glb');vv=[];ff=[];cols=[];offs=0;mat=[]
    for n,g in sc.geometry.items():
        ish=n.startswith(('hub_','gw_','light_'))
        if mode!='hero' and ish:continue
        g=g.copy();g.apply_scale(1000);g.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        if mode=='hero':
            if ish:g.apply_translation([1,6,0])
            else:g.apply_translation([9,-16,0])
        if mode=='inside':
            if n.startswith(('lid_screw','drip','puck_eptfe','puck_lid','touch_pad','sensor_pcb','puck_piezo')):continue
        if mode=='layers':
            if n.startswith(('lid_screw','drip','puck_eptfe','puck_lid','touch_pad')):g.apply_translation([0,0,59 if not n.startswith('lid_screw') else 71])
            if n.startswith(('sensor_pcb','puck_piezo')):g.apply_translation([0,0,26])
            if n=='face_seal':g.apply_translation([0,0,9])
        if mode=='base':g.apply_transform(tm.transformations.rotation_matrix(np.pi,[1,0,0]));g.apply_translation([0,0,21])
        c=np.array(g.visual.material.baseColorFactor[:3])/255.
        if n in ('hub_face','light_mask','puck_lid'):c=np.array([.965,.980,.976])
        if n in ('puck_base','hub_back'):c=np.array([.085,.218,.301])
        if n in ('puck_eptfe','gw_mesh'):c=np.array([.028,.058,.094])
        if n=='light_lens':c=np.array([.045,.85,.818])
        if n=='touch_pad':c=np.array([.01,.72,.712])
        m=2 if n=='light_lens' else (1 if n.startswith(('drip','lid_screw','M3','gw_type')) else 0)
        vv.append(g.vertices);ff.append(g.faces+offs);offs+=len(g.vertices);cols.append(np.tile(c,(len(g.faces),1)));mat.extend([m]*len(g.faces))
    return np.vstack(vv),np.vstack(ff),np.vstack(cols),np.array(mat)

def render(root,mode,W,count):
    V,F,C,M=getgeom(root,mode);H=int(W*.75)
    L=unit([.44,-1,.72]);fill=.855
    if mode in ('inside','base'):L=unit([.32,-.48,1.03]);fill=.80
    if mode=='layers':L=unit([.56,-1,.56]);fill=.88;H=int(W*1.32)
    R=axes(L);center=(V.max(0)+V.min(0))/2;V-=center;P=V@R.T;box=np.ptp(P,axis=0);scale=min(W/box[0],H/box[1])*fill
    off=np.array([W/2,H*.49])-(P.max(0)+P.min(0))[:2]*scale/2;P[:,:2]=P[:,:2]*scale+off
    z,ids=raster(P,F,W,H,True);mask=ids>=0;idx=ids[mask];normal=tm.triangles.normals(V[F])[0]
    # Vectors on smooth fillets are interpolated by angle-weighted vertex normals.
    geo=tm.Trimesh(V,F,process=False);vn=geo.vertex_normals
    yy,xx=np.indices((H,W),dtype=np.float32);xx=(xx-off[0])/scale;yy=(yy-off[1])/scale
    z[~mask]=(-center[2]-yy[~mask]*R[1,2])/L[2];pos=(np.stack([xx,yy,z],axis=-1).reshape(-1,3)@R).astype('f')
    norm=np.zeros_like(pos);norm[:,2]=1
    indices=np.flatnonzero(mask)
    for start in range(0,len(idx),150000):
        sub=indices[start:start+150000];fi=ids.flat[sub];n=normal[fi];tri=F[fi]
        bary=tm.triangles.points_to_barycentric(V[tri],pos[sub]);vn1=vn[tri];choose=np.einsum('ijk,ik->ij',vn1,n)>.945
        nn=np.einsum('ij,ijk->ik',bary,np.where(choose[:,:,None],vn1,n[:,None,:]));norm[sub]=nn/np.linalg.norm(nn,axis=1)[:,None]
    vis=np.zeros((6,len(pos)),np.float32);rng=np.random.default_rng(21);S=1550;pix=S/(np.linalg.norm(box)*1.06)
    for i in range(count):
        angle=i*2.39996323
        if i<count*.5:
            alt=(i+.5)/(count*.5)*2-1;rad=np.sqrt(max(0,1-alt*alt));light=np.array([np.sin(angle)*rad,np.cos(angle)*rad,alt]);group=0
        else:
            group=1 if i<count*.85 else 2;dr=unit([-.62,-.7,1.08] if group==1 else [.65,.65,.85]);J=axes(dr);rad=np.sqrt(rng.random())*(.54 if group==1 else .38);light=unit(dr+rad*(np.cos(angle)*J[0]+np.sin(angle)*J[1]))
        T=axes(light);proj=V@T.T;proj[:,:2]=proj[:,:2]*pix+S/2
        B,_=raster(proj,F,S,S,False);gather(pos,norm,L,light,T[0],T[1],pix,S,B,vis,1.,group)
    color=np.empty_like(pos);mflat=mask.ravel();vis[:3]/=np.maximum(vis[3:],.001)
    def blurmap(weights,sigma):
        # Low-frequency penumbra, normalized at silhouette boundaries.
        step=max(1,int(sigma/3));arr=weights.reshape(H,W)[::step,::step]
        return zoom(gaussian_filter(arr,sigma/step),step,order=1)[:H,:W].ravel()
    floor=(~mflat).astype('f');sig=W*.017;den=blurmap(floor,sig)
    for channel in vis[:3]:
        shade=blurmap(channel*floor,sig)/np.maximum(.002,den)
        local=blurmap(channel*floor,W*.003)/np.maximum(.005,blurmap(floor,W*.003))
        channel[~mflat]=np.minimum((shade*.92+local*.08)[~mflat],(.8*local+.2*shade+.06)[~mflat])
    for region in [(norm[:,2]>.998)&mflat,(norm[:,1]<-.998)&mflat,(norm[:,0]>.998)&mflat]:
        field=region.astype('f');den=blurmap(field,W*.009)
        sm=blurmap(vis[0]*field,W*.009)/np.maximum(.001,den)
        select=region&(den>.2)
        vis[0,select]=sm[select]*.85+vis[0,select]*.15
    for start in range(0,len(pos),150000):
        sl=slice(start,start+150000);n=norm[sl];a,b,r=vis[:3,sl];obj=mflat[sl];p=pos[sl];id_=ids.ravel()[sl]
        base=C[id_]**2.2;metal=M[id_]==1;glow=M[id_]==2
        k=np.maximum(0,n@unit([-.62,-.7,1.08]));rim=np.maximum(0,n@unit([.65,.65,.85]));bounce=np.maximum(0,n@unit([1,-1,.05]))
        illum=(.35+.037*n[:,2]+.105*bounce)*a**1.4+.60*k*b+.16*rim*r
        rgb=base*illum[:,None]*[.984,1.,1.022];refl=2*(n@L)[:,None]*n-L
        soft=np.maximum(0,refl@unit([-.35,-.6,1]))**9*.058+np.maximum(0,refl@unit([.72,.4,.4]))**12*.085+np.maximum(0,refl@unit([-.95,.1,.3]))**14*.06
        rgb+=((soft+.06*(1-n@L)**4)*a)[:,None]
        rgb[metal]=base[metal]*(.23+np.clip(.35+refl[metal,2]*.7,.0,.84)+.22*np.sin(refl[metal,0]*16))[:,None]*a[metal,None]+soft[metal,None]*3
        rgb[glow]+=np.array([.005,.27,.235])*(.65+.35*np.cos((p[glow,0]-4)*.2))[:,None]
        if mode=='hero':
            dist=np.sqrt(((p[:,0]+20)/160)**2+((p[:,1]-32)/135)**2)
            ground=np.array([.782,.891,.907])-(np.clip(dist,0,1.6)**1.4)[:,None]*[.227,.17,.143]
        else:ground=np.array([[.82,.88,.89]])
        floorlight=.22*a**2+.19*a+.43*b+.16*r
        if mode=='hero':
            xyz=p+center
            dp=np.maximum(0,np.hypot(xyz[:,0]-9,xyz[:,1]+16)-31.8)
            dg=np.hypot(np.maximum(0,np.abs(xyz[:,0]+76)-24),np.maximum(0,np.abs(xyz[:,1]-24)-12))
            floorlight*=1-.55*np.exp(-dp/2.5)-.64*np.exp(-dg/2.7)
            facet=(xyz[:,2]>19.98)&(xyz[:,2]<21.001)&(xyz[:,0]>-25)&(n[:,2]>.9)
            rgb[facet]*=np.clip(1-(21-xyz[facet,2])*.105,.88,1.)[:,None]
        rgb[~obj]=(ground*floorlight[:,None])[~obj]
        color[sl]=rgb
    arr=(np.clip(color.reshape(H,W,3),0,1)**(1/2.2)*255+.5).astype('uint8');im=Image.fromarray(arr);out=root/('thumbnail.png' if mode=='hero' else 'renders/'+mode+'.png')
    im=im.resize((int(W*.75),int(H*.75)),Image.Resampling.LANCZOS).filter(ImageFilter.UnsharpMask(1,60,3));im.save(out)
    print(out,im.size,flush=True)

if __name__=='__main__':
    for view in sys.argv[4:]:render(Path(sys.argv[1]),view,int(sys.argv[2]),int(sys.argv[3]))
