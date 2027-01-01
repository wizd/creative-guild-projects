"""MIT • Offline studio renderer, no external art. Usage: python src/studio.py build 1920 hero desk tray"""
import sys,json,math
from pathlib import Path
import numpy as np
from numba import njit,prange
import trimesh as tm
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
import props

@njit(cache=True)
def raster(V,F,N,C,W,H,shadow):
    depth=np.full((H,W),-1.e6,np.float32);buf=np.zeros((H,W,6) if not shadow else (1,1,1),np.float32)
    for idx in range(len(F)):
        i,j,k=F[idx];x,y,z=V[i];bx,by,bz=V[j];cx,cy,cz=V[k]
        dx=bx-x;dy=by-y;ex=cx-x;ey=cy-y; area=dx*ey-dy*ex
        if area>=-1.e-10:continue
        x1=max(0,math.ceil(min(x,bx,cx)));x2=min(W-1,math.floor(max(x,bx,cx)))
        y1=max(0,math.ceil(min(y,by,cy)));y2=min(H-1,math.floor(max(y,by,cy)))
        for yy in range(y1,y2+1):
            for xx in range(x1,x2+1):
                u=((xx-x)*ey-(yy-y)*ex)/area;v=((yy-y)*dx-(xx-x)*dy)/area
                if u<-.000001 or v<-.000001 or u+v>1.000001: continue
                t=1-u-v;zz=t*z+u*bz+v*cz
                if zz<=depth[yy,xx]:continue
                depth[yy,xx]=zz
                if not shadow:
                    for a in range(3):
                        buf[yy,xx,a]=N[i,a]*t+N[j,a]*u+N[k,a]*v;buf[yy,xx,3+a]=C[idx,a]
    return depth,buf

@njit(parallel=True,cache=True)
def light(P,N,A,depth,M,L,col,half,shine):
    w=depth.shape[0]
    for i in prange(P.shape[0]):
        a,b,c=N[i];nd=a*L[0]+b*L[1]+c*L[2]
        if nd<=0:continue
        x,y,z=P[i];u=int(x*M[0,0]+y*M[0,1]+z*M[0,2]+w/2+.5);v=int(x*M[1,0]+y*M[1,1]+z*M[1,2]+w/2+.5)
        if 0<=u<w and 0<=v<w:
            delta=depth[v,u]-x*L[0]-y*L[1]-z*L[2]
            if delta>.28+.34/max(.08,nd):continue
        sp=shine*max(0.,a*half[0]+b*half[1]+c*half[2])**36
        for k in range(3):
            A[i,k]+=nd*col[k];A[i,k+3]+=sp*col[k]


def unit(x):return np.array(x)/np.linalg.norm(x)


def view(direction):
    v=unit(direction);x=unit(np.cross([0,0,1],v));y=np.cross(x,v)
    return np.float32([x,y,v])


def data(group):
    vertices=[];normals=[];faces=[];colors=[];count=0
    for g,c in group:
        poly=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(np.float32(g.vertices),deep=True));poly.SetPoints(pts)
        cell=vtk.vtkCellArray();cell.SetData(3,numpy_to_vtkIdTypeArray(np.array(g.faces,np.int64).ravel(),deep=True));poly.SetPolys(cell)
        filt=vtk.vtkPolyDataNormals();filt.SetInputData(poly);filt.SetFeatureAngle(42);filt.SplittingOn();filt.ConsistencyOff();filt.Update();out=filt.GetOutput()
        verts=vtk_to_numpy(out.GetPoints().GetData()).copy();vertices.append(verts)
        normals.append(vtk_to_numpy(out.GetPointData().GetNormals()).copy())
        faces.append(vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3)+count);count+=len(verts)
        colors.append(np.tile([int(c[i:i+2],16)/255 for i in [1,3,5]],(len(g.faces),1)))
    return np.float32(np.vstack(vertices)),np.int32(np.vstack(faces)),np.float32(np.vstack(normals)),np.float32(np.vstack(colors))


def render(root,w,mode):
    scene=tm.load(root/'assembly.glb'); desk=mode=='desk'; tray=mode=='tray'; loaded=mode in ('desk','loaded')
    palette=dict(chassis='#202938',column_A='#263044',column_B='#263044',deck='#C5D1DD',arch='#D8E3EC',cradle_A='#DBE4EB',cradle_B='#DBE4EB')
    group=[]
    for name,g in scene.geometry.items():
        if tray and name not in ('chassis','drawer'):continue
        props.rotate(g,[1,0,0],90)
        if name=='drawer':g.apply_translation([0,-(43 if tray else 0 if loaded else 31),0])
        group.append((g,palette.get(name,'#FF581F')))
    if loaded:group+=props.headset()+props.pad(98,False)+props.pad(209,True)+props.equipment()
    if desk:group+=props.peripherals()
    if tray:
        for s in (-1,1):
            for k in (0,1):
                for n in range(6):group.append((props.disc(s*(18+28*k),-27,3+2.6*n,12,2.5,.27),'#8292A3'))
        group.append((props.block((0,75,13),(80,26,17),4),'#485268'))
        for x in (-22,0,22):group.append((props.block((x,61,13),(14,6,7),1),'#1C263C'))
        for i in range(3):
            x=(i-1.5)*30.9;group.append((props.block((x,-118,8),(21,31,4),1),'#212D44'))
            group.append((props.block((x,-117,10),(17,20,.6),.2),['#FB7032','#64BACA','#8396BD'][i]))
    V,F,N,C=data(group); print('Rendering',mode,len(F),flush=True)
    h=round(w*(9/16 if desk else 3/4));center=np.float32([0,-4,147]);direction=[.61,-1,.46];height=450
    if loaded:direction=[.74,-1,.53];center=np.float32([-32,-3,149] if desk else [7,-3,149]);height=457
    if tray:center=np.float32([0,-20,14]);direction=[.46,-1,1.55];height=302
    cam=view(direction);pix=h/height;V-=center;screen=V@cam.T;screen[:,:2]*=pix;screen[:,:2]+=[w/2,h/2]
    Z,B=raster(screen,F,N,C,w,h,False);floor=Z<-1e4
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);u=(xx-w/2)/pix;v=(yy-h/2)/pix
    Z[floor]=(-center[2]-v[floor]*cam[1,2])/cam[2,2]
    P=((u[:,:,None]*cam[0]+v[:,:,None]*cam[1]+Z[:,:,None]*cam[2])).reshape(-1,3)
    B[floor,:3]=[0,0,1];B[floor,3:]=[.17,.195,.285] if desk else [.775,.821,.87]
    norms=np.ascontiguousarray(B[:,:,:3].reshape(-1,3));norms/=np.maximum(np.linalg.norm(norms,axis=1)[:,None],1.e-5)
    rgba=B[:,:,3:].reshape(-1,3);A=np.zeros((w*h,6),np.float32)
    rng=np.random.default_rng(25);sz=1500 if w<1100 else 2450
    # Three large softboxes and a diffuse sky. Re-rasterize a depth map for each area-light sample.
    sources=[([-1,-1.3,2.2],.84,[.98,.96,.93],24),([1.7,-.4,.85],.72,[.47,.56,.68],14),([.34,1.6,1.4],.68,[.64,.79,.96],18)]
    if desk:sources=[([-1,-1.4,1.65],.65,[.95,.88,.9],24),([1.7,-.1,.8],.63,[.33,.43,.94],14),([-.7,1.1,1.5],.54,[.19,.83,1.25],18),([1,1,.6],.4,[.9,.16,.46],10)]
    lights=[]
    for direction,radius,tint,num in sources:
        num=num if w>1100 else max(num//4,3);axes=view(direction)
        for j in range(num):
            a=j*2.39996;R=radius*math.sqrt((j+.5)/num);L=unit(axes[2]+R*(axes[0]*math.cos(a)+axes[1]*math.sin(a)))
            lights.append((L,np.float32(tint)/num,.145))
    num=32 if w>1100 else 10
    for j in range(num):
        z=(j+.5)*2/num-1;R=math.sqrt(1-z*z);lights.append(([R*math.cos(j*2.39996),R*math.sin(j*2.39996),z],np.float32([.58,.61,.69])/num,0.))
    for L,tint,spec in lights:
        M=view(L);M[:2]*=sz/540;U=V@M.T;U[:,:2]+=sz/2
        D,_=raster(U,F,N,C,sz,sz,True);light(P,norms,A,D,M,M[2],tint,np.float32(unit(M[2]+cam[2])),spec)
    ambient=np.array([.085,.09,.12],np.float32) if desk else np.array([.148,.16,.18],np.float32)
    rgb=((rgba**2.14)*(ambient+A[:,:3])+A[:,3:]*.48).reshape(h,w,3)
    pts=P.reshape(h,w,3)+center
    if desk:
        for x,y,c in [(-200,101,[.11,.19,.75]),(180,141,[.45,.035,.18]),(90,-162,[.04,.12,.26])]:
            glow=np.exp(-((pts[:,:,0]-x)**2+(pts[:,:,1]-y)**2)/27000)
            rgb[floor]+=glow[floor,None]*c
        rgb*=.90
    else:
        dist=((xx/w-.35)**2+(yy/h-.34)**2)
        rgb[floor]*=(.84-.35*dist[floor,None]);rgb+=.009
    # Filter the scattered floor samples without bleeding object colors across silhouettes.
    mask=floor.astype(np.float32)
    smooth=lambda g,s:gaussian_filter(g,s,mode='nearest',truncate=2.5)
    radius=max(2,w/105)
    filtered=smooth(rgb*mask[:,:,None],(radius,radius,0))/np.maximum(.001,smooth(mask,radius))[:,:,None]
    blend=np.clip(np.sqrt((pts[:,:,0]/103)**2+(pts[:,:,1]/107)**2)-.85,0,1)
    blend=.36+.60*blend if not desk else .22+.58*blend
    rgb[floor]=rgb[floor]*(1-blend[floor,None])+filtered[floor]*blend[floor,None]
    # Soft highlight shoulder without clipping bright product edges.
    high=rgb>.65;rgb[high]=.65+.35*(1-np.exp(-2.2*(rgb[high]-.65)))
    rgb=np.clip(rgb,0,1)**(1/2.18)
    if desk:
        layer=gaussian_filter(rgb,[max(w/460,1),max(w/460,1),0]);blur=np.clip((-Z-55)/135,0,1)[:,:,None]
        rgb=rgb*(1-blur)+layer*blur
        glow=gaussian_filter(np.maximum(rgb-.65,0),[w/110,w/110,0]);rgb+=glow*.24
    rgb+=rng.normal(0,.003,(h,w,1));im=Image.fromarray(np.uint8(np.clip(rgb*255+.5,0,255)))
    dest=root/('thumbnail.png' if mode=='loaded' else f'renders/{mode}.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest)
    (root/'renders').mkdir(exist_ok=True)
    print(dest,im.size,flush=True)


if __name__=='__main__':
    for mode in sys.argv[3:]:render(Path(sys.argv[1]),int(sys.argv[2]),mode)
