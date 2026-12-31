"""Small deterministic CPU studio renderer for AirProbe. Input is the delivered GLB.
Usage: cadpython studio.py assembly.glb out.png hero|inside|plug|top|back [width]
MIT, 2026 Creative Guild Contributors.
"""
import sys,math
import trimesh as tm
import numpy as np
from numba import njit,prange
from PIL import Image,ImageFilter

@njit(cache=True)
def raster(v,f,w,h,camera):
    zbuf=np.full((h,w),-500.,np.float32); ids=np.full((h,w),-1,np.int32)
    for i in range(len(f)):
        a,b,c=f[i]; x,y,z=v[a]; dx,dy,dz=v[b,0]-x,v[b,1]-y,v[b,2]-z
        ex,ey,ez=v[c,0]-x,v[c,1]-y,v[c,2]-z
        det=dx*ey-ex*dy
        if det>=-1e-9:continue
        x0=max(0,math.ceil(x+min(0.,dx,ex))); x1=min(w-1,math.floor(x+max(0.,dx,ex)))
        y0=max(0,math.ceil(y+min(0.,dy,ey))); y1=min(h-1,math.floor(y+max(0.,dy,ey)))
        for j in range(y0,y1+1):
            for k in range(x0,x1+1):
                s=((k-x)*ey-(j-y)*ex)/det; t=((j-y)*dx-(k-x)*dy)/det
                if s>=-1e-6 and t>=-1e-6 and s+t<=1.000001:
                    d=z+dz*s+ez*t
                    if d>zbuf[j,k]:
                        zbuf[j,k]=d
                        if camera:ids[j,k]=i
    return zbuf,ids

@njit(cache=True,parallel=True)
def visibility(buf,pos,norm,light,scale,offset,acc,amt,mode):
    size=buf.shape[0]
    for j in prange(len(pos)):
        for i in range(pos.shape[1]):
            x,y,z=pos[j,i]; a,b,c=norm[j,i]; dot=light[2,0]*a+light[2,1]*b+light[2,2]*c
            if dot<=0:continue
            u=int(offset+.5+scale*(light[0,0]*x+light[0,1]*y+light[0,2]*z));v=int(offset+.5+scale*(light[1,0]*x+light[1,1]*y+light[1,2]*z))
            if 0<=u<size and 0<=v<size:
                dz=buf[v,u]-(light[2,0]*x+light[2,1]*y+light[2,2]*z)
                if dz*dot>1.04/scale:
                    if mode==0: acc[j,i]+=amt*dot
                    else: acc[j,i]+=amt*dot*(.4+.6*math.exp(-dz*.048))

def unit(x):return np.array(x)/np.linalg.norm(x)
def basis(front):
    z=unit(front); x=unit(np.cross([0,0,1],z)); return np.float32([x,np.cross(x,z),z])
def project(verts,mat,k,x,y):
    # Explicit products avoid BLAS contention on small machines.
    t=np.einsum('ij,kj->ik',verts,mat); t[:,:2]*=k; t[:,0]+=x; t[:,1]+=y;return t

def render(source,target,mode,W):
    cfg={'hero':(27,43,4/3,1.195),'plug':(22,38,4/3,1.2),'top':(0,89.999,16/10,1.13),'inside':(31,52,4/3,1.18),'back':(25,46,4/3,1.22)}
    az,el,ratio,pad=cfg[mode]; w=W*2;h=round(w/ratio); rng=np.random.default_rng(62)
    az,el=np.radians([az,el]);cam=basis([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)])
    scene=tm.load(source); verts=[];faces=[];cols=[];tags=[];normals=[];offset=0
    for name,m in scene.geometry.items():
        if (name in ('cable_clip','IDC10') or name.startswith('wire_')) and mode!='plug':continue
        if mode=='inside' and name not in ('tray','magnet_1','magnet_-1','screw_1','screw_-1'):continue
        if mode=='back' and name in ('ink','panel','paper','orange','gold'):continue
        m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]));m.apply_scale(1000)
        if mode=='back':m.apply_transform(tm.transformations.rotation_matrix(np.pi,[1,0,0]));m.apply_translation((0,0,17))
        color=m.visual.material.baseColorFactor[:3]/255.
        tag=0
        if name in ('power','wifi','trigger'):tag=1
        if name.startswith(('type_c','magnet','screw','pins')):tag=2
        if name in ('ink','orange','gold','paper','panel'):tag=3
        if name=='key':tag=4
        n=len(m.faces);verts.append(m.vertices);faces.append(m.faces+offset);offset+=len(m.vertices)
        normals.append(m.face_normals);cols.append(np.tile(color,(n,1)));tags.extend([tag]*n)
    v=np.float32(np.vstack(verts));f=np.int32(np.vstack(faces));normals=np.float32(np.vstack(normals+[[[0,0,1]]]))
    colors=np.float32(np.vstack(cols+[[[.725,.787,.846]]]));tags=np.int8(tags+[5]);v[:,2]-=.0001
    initial=project(v,cam,1,0,0);bounds=np.array([initial.min(0),initial.max(0)])
    k=min(w/np.ptp(initial[:,0]),h/np.ptp(initial[:,1]))/pad;cx,cy=bounds.mean(axis=0)[:2]
    x=w*.5-cx*k; y=h*.486-cy*k
    z,ids=raster(project(v,cam,k,x,y),f,w,h,True);del initial
    tx=(np.arange(w,dtype='f')-x)/k;ty=(np.arange(h,dtype='f')-y)/k
    bg=ids==-1; floor=-ty[:,None]*cam[1,2]/cam[2,2]; z=np.where(bg,floor,z)
    pos=np.empty((h,w,3),'f')
    for i in range(3):pos[:,:,i]=tx[None,:]*cam[0,i]+ty[:,None]*cam[1,i]+z*cam[2,i]
    norm=normals[ids];tag=tags[ids];base=colors[ids];del ids,z
    key=unit([-.54,-.66,1]); fill=unit([1,.65,.66]); face=cam[2]
    shadow=np.zeros((h,w),'f');ao=np.zeros((h,w),'f'); size=1570;sk=size/112
    nsoft=36 if W>=1500 else 22; nsky=52 if W>=1500 else 33
    axes=basis(key)
    for l in range(nsoft+nsky):
        angle=l*2.39996323
        if l<nsoft:
            r=.52*np.sqrt((l+.5)/nsoft); d=key+r*(math.cos(angle)*axes[0]+math.sin(angle)*axes[1]);acc=shadow;wt=1/nsoft;typ=0
        else:
            zz=(l-nsoft+.5)/nsky; rad=np.sqrt(1-zz**2);d=[rad*np.cos(angle),rad*np.sin(angle),zz];acc=ao;wt=2/nsky;typ=1
        light=basis(d);buf,_=raster(project(v,light,sk,size/2,size/2),f,size,size,False)
        visibility(buf,pos,norm,light,sk,size/2,acc,wt,typ)
    def dot(d):return np.clip(np.einsum('ijk,k->ij',norm,np.float32(d)),0,1)
    up=norm[:,:,2];sh=np.maximum(0,dot(key)-shadow);raking=dot(fill)
    amb=(.40+.145*up+.14*raking)*np.maximum(.14,1-ao*1.35)
    factor=amb+.546*sh+.035
    from scipy.ndimage import gaussian_filter
    floor_light=np.maximum(.16,1.-.54*shadow-.82*ao)
    weight=gaussian_filter(bg.astype('f'),k*.61,truncate=2.2)
    blur=gaussian_filter(floor_light*bg,k*.61,truncate=2.2)
    factor[bg]=(.1*floor_light+.9*blur/np.maximum(weight,.001))[bg]
    del weight,blur,floor_light
    factor[bg]*=np.broadcast_to(np.linspace(1.08,.86,h,dtype='f')[:,None],(h,w))[bg]
    factor[tag==3]=1.
    rim=(1-dot(face))**4
    s1=dot(unit(face+key));s2=dot(unit(face+fill));
    shine=(s1**32*.043+s2**42*.06+rim*.09)*np.maximum(.05,1.-ao)
    shine[bg|(tag==3)]=0
    shine[tag==2]=(.075+.54*s1**12+.55*s2**18+.15*rim)[tag==2]
    factor[tag==2]*=1.18
    lit=tag==1;shine[lit]+=(.16*rim+.7*s1**36+.5*s2**32)[lit];factor[lit]=1.25
    for label,xc,yc,r in [(1,5.6,11.,1.6),(1,15.,11.,1.6),(1,24.4,11.,1.6),(4,21.,-6.7,4.8)]:
        dx=(pos[:,:,0]-xc)/r;dy=(pos[:,:,1]-yc)/r;sel=(tag==label)&(dx**2+dy**2<1.001)
        if label==1:
            shine[sel]+=(.59*np.exp(-((dx[sel]+.33)**2+(dy[sel]-.41)**2)*14))
            factor[sel]*=1.-.42*(dx[sel]**2+dy[sel]**2)
        else:
            factor[sel]*=1.-.13*dx[sel]+.06*dy[sel]
    del dx,dy,sel
    noise=rng.normal(0.,.018,size=(h,w)).astype('f');noise[bg]*=.18
    arr=np.empty((h,w,3),'uint8')
    for i,tint in enumerate([1.,1.,1.012]):
        col=base[:,:,i]*(factor+noise)*tint+shine
        col[lit]+=.065
        arr[:,:,i]=np.clip(255*np.maximum(0,col)**(1/2.2),0,255).astype('uint8')
    im=Image.fromarray(arr).resize((W,round(W/ratio)),Image.Resampling.LANCZOS)
    im.filter(ImageFilter.UnsharpMask(1,48,2)).save(target)
if __name__=='__main__':render(*sys.argv[1:4],int(sys.argv[4]))
