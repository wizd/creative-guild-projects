"""Orthographic CPU studio renderer for the GridDock GLB. MIT, 2026 Creative Guild Contributors."""
from pathlib import Path
import sys
import math
import numpy as np
import trimesh as tm
from PIL import Image
from numba import njit, prange

@njit(cache=True)
def zbuf(v,faces,sx,sy):
    buf=np.full((sy,sx),-1e6,np.float32)
    idx=np.full((sy,sx),-1,np.int32)
    for i in range(len(faces)):
        a,b,c=faces[i]; x,y,z=v[a]; X,Y,Z=v[b]; u,t,w=v[c]
        dx=X-x; dy=Y-y; du=u-x; dt=t-y
        det=dx*dt-dy*du
        if det<=1e-9: continue
        x1=max(0,math.ceil(min(x,X,u))); x2=min(sx-1,math.floor(max(x,X,u)))
        y1=max(0,math.ceil(min(y,Y,t))); y2=min(sy-1,math.floor(max(y,Y,t)))
        inv=1/det
        for j in range(y1,y2+1):
            for k in range(x1,x2+1):
                aa=((k-x)*dt-(j-y)*du)*inv; bb=((j-y)*dx-(k-x)*dy)*inv
                if aa>=-1e-6 and bb>=-1e-6 and aa+bb<=1.000001:
                    h=z+aa*(Z-z)+bb*(w-z)
                    if h>buf[j,k]: buf[j,k]=h; idx[j,k]=i
    return buf,idx

@njit(parallel=True,cache=True)
def illuminate(P,N,depth,transform,off,energy,L,half,acc,spec):
    size=depth.shape[0]
    for i in prange(len(P)):
        x,y,z=P[i]; nx,ny,nz=N[i]
        dot=nx*L[0]+ny*L[1]+nz*L[2]
        if dot<=0:continue
        X=round(x*transform[0,0]+y*transform[1,0]+z*transform[2,0]+off[0]); Y=round(x*transform[0,1]+y*transform[1,1]+z*transform[2,1]+off[1])
        a=x*L[0]+y*L[1]+z*L[2]
        if X>=0 and X<size and Y>=0 and Y<size and depth[Y,X]>a+.175/max(dot,.08):continue
        acc[i]+=energy*dot
        hn=max(0,nx*half[0]+ny*half[1]+nz*half[2])
        spec[i]+=energy*dot*(hn**32)*.34


def unit(x):return x/np.linalg.norm(x)
def frame(l):
    x=unit(np.cross([0,0,1],l)); y=np.cross(l,x)
    return np.column_stack([x,y,l])


def render(root,name,az,el,width,height,samples=64):
    scene=tm.load_scene(root/'assembly.glb')
    pieces=[]; colours=[]
    for key,mesh in scene.geometry.items():
        code=key[0]
        m=mesh.copy().apply_scale(1000.).apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        if name=='rail' and code!='A':continue
        if name=='underside' and code!='A':continue
        if name=='detail' and code not in 'EFGH':continue
        if name=='underside':m.apply_transform(tm.transformations.rotation_matrix(np.pi,[1,0,0])).apply_translation([0,0,22])
        if name=='exploded':
            if code=='B':m.apply_translation([0,-56,25])
            elif code!='A':m.apply_translation([0,18,64] if code not in 'GD' else ([0,18,104] if code=='G' else [0,40,102]))
        if name=='travel' and (key.startswith(('B3','B5')) or code in 'FGI'):m.apply_translation([0,-15,0])
        pieces.append(m); colours.append(np.tile(mesh.visual.material.baseColorFactor[:3],(len(m.faces),1)))
    scene=tm.util.concatenate(pieces)
    V=scene.vertices.view(np.ndarray).astype('f'); F=scene.faces.view(np.ndarray).astype('i')
    normals=np.vstack([scene.face_normals,[0,0,1]]).astype('f')
    colours=(np.vstack(colours+[np.array([224,230,230])])/255.)**2.2
    a,e=np.deg2rad([az,el]); look=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
    M=frame(look); proj=V@M
    centre=(proj.max(0)+proj.min(0))/2; scale=.865*min(width/np.ptp(proj[:,0]),height/np.ptp(proj[:,1]))
    def view(p):return ((p-centre)*[scale,scale,1]+[width/2,height/2,0]).astype('f')
    depth,ids=zbuf(view(proj),F,width,height)
    yy,xx=np.indices(depth.shape,dtype='f'); u=(xx-width/2)/scale+centre[0]; v=(yy-height/2)/scale+centre[1]
    floor=ids<0; zz=np.where(floor,(-v*M[2,1]-u*M[2,0])/look[2],depth+centre[2])
    pts=(np.stack((u,v,zz),axis=-1).reshape(-1,3)@M.T).astype('f'); ids=ids.ravel(); floor=floor.ravel()
    N=normals[ids]; acc=np.zeros(len(ids),'f'); spec=acc.copy(); C=colours[ids].astype('f')
    del xx,yy,u,v,zz
    nmap=1900; key=unit(np.array([-.58,-.72,1.12])); rim=unit(np.array([.72,1,.55])); total=0
    for i in range(samples):
        h=(i+.5)/samples; z=1.25*h-.25; ang=i*2.399963; r=(1-z*z)**.5
        L=np.array([r*np.cos(ang),r*np.sin(ang),z]); M=frame(L); T=M*np.array([nmap/380,nmap/380,1]); off=np.array([nmap/2,nmap/2,0])-np.array([0,0,65])@T; off[2]=0
        energy=.26+max(0,key@L)**9*3.9+max(0,rim@L)**18*2.1
        total+=energy*max(z,0)
        dep,_=zbuf((V@T+off).astype('f'),F,nmap,nmap)
        illuminate(pts,N,dep,T,off,energy,L,unit(L+look),acc,spec)
    # Filter shadows separately on the sweep and on the printed surfaces.
    from scipy.ndimage import gaussian_filter
    def smooth(mask,sigma):
        weights=mask.reshape(height,width).astype('f')
        return (gaussian_filter(acc.reshape(height,width)*weights,sigma)/np.maximum(gaussian_filter(weights,sigma),.00001)).ravel()[mask]
    acc[floor]=.23*smooth(floor,4)+.77*smooth(floor,width/76)
    acc[~floor]=.6*acc[~floor]+.4*smooth(~floor,2)
    diffuse=.165+acc/total*.94+np.maximum(-N[:,2],0)*.14
    spec/=total
    light=diffuse[:,None]*C+spec[:,None]
    edge=np.clip((1-N@look)**4,0,1)
    light+=edge[:,None]*.052
    bg=.30+.78*acc[floor]/total
    light[floor]=bg[:,None]*C[floor]
    im=Image.fromarray((255*np.clip(light.reshape(height,width,3)[::-1],0,1)**(1/2.2)).astype('uint8'))
    im=im.resize((width*3//4,height*3//4),Image.Resampling.LANCZOS)
    im.save(root/'renders'/(name+'.png'))
    print(name,im.size,flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1]);(root/'renders').mkdir(exist_ok=True)
    views={'hero':(24,32,2560,1920,84),'travel':(-29,42,2400,1800,64),'exploded':(17,24,2200,2200,60),
           'rail':(25,53,2240,1400,56),'underside':(-25,48,2240,1400,56),'detail':(23,60,2048,1536,60)}
    for name in sys.argv[2:] or views:render(root,name,*views[name])
