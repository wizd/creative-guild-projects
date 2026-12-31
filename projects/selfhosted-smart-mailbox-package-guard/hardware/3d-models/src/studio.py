"""CPU orthographic studio renderer. Usage: cadpython src/studio.py BUILD [hero|inside|rear|covers] [width].
Render finish options (paint and purchased screws) are not added to the printable mesh.
"""
import math,sys
from pathlib import Path
import numpy as np
import trimesh as tm
import cadquery as cq
from numba import njit
from PIL import Image
from model import disc,along_x,slab,PARAMS,mounts,corners,postmark
root=Path(sys.argv[1]); mode=sys.argv[2] if len(sys.argv)>2 else 'hero'
width=int(sys.argv[3]) if len(sys.argv)>3 else 2400
scene=tm.load_scene(root/'assembly.glb'); p=PARAMS
covers=mode=='covers';inside=mode=='inside' or covers; rear=mode=='rear'; pieces=[]; palette=[]

def color(c): return np.array([int(c[i:i+2],16) for i in (1,3,5)])/255

def mesh(s):
    a,f=s.val().tessellate(.015,.06)
    return tm.Trimesh([v.toTuple() for v in a],f)

def place(m,unit,tint,material='satin',offset=(0,0,0)):
    if not isinstance(m,tm.Trimesh):m=mesh(m)
    if inside:
        angle,point=[(-12,(-47,0,0)),(12,(47,0,0))][unit]
    elif rear:
        angle,point=[(155,(-48,2,24)),(204,(45,2,0))][unit]
        if not unit: m.apply_transform(tm.transformations.rotation_matrix(np.pi,(1,0,0)))
    else: angle,point=[(19,(-49,-9,0)),(-41,(45,6,0))][unit]
    m.apply_translation(offset);m.apply_transform(tm.transformations.rotation_matrix(math.radians(angle),(0,0,1)));m.apply_translation(point)
    rgb=color(tint); gloss={'satin':.055,'metal':.32,'glass':.19,'light':.076,'paint':.02}[material]
    pieces.append(m);palette.append([*rgb,gloss,material=='light',material=='glass'])

for name,m in scene.geometry.items():
    unit=int(not (name.startswith('field') or name=='window_pattern'))
    m=m.copy(); m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,(1,0,0)));m.apply_translation([(1-2*unit)*43,0,0])
    if covers:
        if name not in ['field_cap','dock_hood','reset_key','key_keeper']:continue
        m.apply_transform(tm.transformations.rotation_matrix(np.pi,(1,0,0)));m.apply_translation((0,0,38 if unit else 24))
    elif inside and name not in ['field_tray','window_pattern','dock_base']:continue
    if rear and name=='signal_flag':m.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0],[34,-11,21]))
    pigment={'dock_hood':'#FFEBCB','mail_door':'#105355','field_cap':'#FFEBCB','field_tray':'#165A5B','window_pattern':'#0D202B','reset_key':'#FF942C','signal_flag':'#F53726','slot_diffuser':'#FF9818'}.get(name,p['pine'])
    place(m,unit,pigment,{'slot_diffuser':'light','window_pattern':'glass'}.get(name,'satin'))

# Optional enamel infill is bounded by actual grooves in the part.
if not inside:
    place(postmark(p,24).translate((0,0,-1.14)),0,'#205455','paint')
    place(postmark(p,0,p['stamp_scale']).translate((0,0,-1.11)).rotate((0,0,0),(1,0,0),90).translate((0,-32,15)),1,'#F4C67C','paint')
    for x,y in mounts(p,'field'):
        bolt=disc(x,y,22.82,23.98,4.05).edges('>Z').fillet(.35)
        slot=cq.Workplane('XY',origin=(x,y,23.52)).polygon(6,1.95).extrude(1)
        place(bolt.cut(slot),0,'#8D999E','metal');place(slot.translate((0,0,-.94)),0,'#263342')
    for delta,size,rad in [(0,4.4,1.8),(8,2.6,1.15),(12,2.6,1.15)]:
        z=21+delta if not rear else 21; y=-11 if not rear else -11+delta
        head=along_x(37,37.8,y,z,size).edges('>X').fillet(.32)
        slot=cq.Workplane('YZ',origin=(37.43,y,z)).polygon(6,rad).extrude(1)
        place(head.cut(slot),1,'#B9ADA0','metal');place(slot.translate((-.94,0,0)),1,'#34404C')
    place(along_x(32.3,34,-11,21,9.8),1,'#334250')
if rear:
    for x,y in corners(22,12): place(disc(x,y,.06,3.06,10).edges('<Z').fillet(.22),0,'#9DA8B1','metal')
    place(slab(10,5,9,12.7,x=0,y=28.5).edges('|Y').fillet(1.5).cut(slab(8.9,6,9.5,12.2,y=29).edges('|Y').fillet(1.1)),1,'#A5B2BD','metal')
    place(slab(6,3,10.5,11.2,y=29),1,'#252E34')

@njit(cache=True)
def raster(coords,faces,nx,ny,details):
    depth=np.full((ny,nx),-1.e5,np.float32)
    ids=np.full((ny if details else 1,nx if details else 1),-1,np.int32)
    for k in range(len(faces)):
        u,v,w=faces[k]; x,y,z=coords[u]; a,b,c=coords[v];d,e,f=coords[w]
        ax=a-x; ay=b-y; bx=d-x; by=e-y; det=ax*by-ay*bx
        if det>=-1e-10:continue
        for j in range(max(0,int(math.ceil(min(y,b,e)))),min(ny,int(max(y,b,e))+1)):
            for i in range(max(0,int(math.ceil(min(x,a,d)))),min(nx,int(max(x,a,d))+1)):
                t=((i-x)*by-(j-y)*bx)/det;s=(ax*(j-y)-ay*(i-x))/det
                if min(t,s,1-t-s)<-.000005:continue
                zz=z+(c-z)*t+(f-z)*s
                if zz>depth[j,i]:
                    depth[j,i]=zz
                    if details:ids[j,i]=k
    return depth,ids

@njit(cache=True)
def shade(samples,norms,light,trans,depth,acc,scale,sz,weight):
    for k in range(len(samples)):
        a,b,c=norms[k]; cos=a*light[0]+b*light[1]+c*light[2]
        if cos<0:continue
        x,y,z=samples[k]; x+=a*.115; y+=b*.115;z+=c*.115
        i=int((x*trans[0,0]+y*trans[1,0]+z*trans[2,0])*scale+sz/2+.5)
        j=int((x*trans[0,1]+y*trans[1,1]+z*trans[2,1])*scale+sz/2+.5)
        if i<0 or j<0 or i>=sz or j>=sz or x*light[0]+y*light[1]+z*light[2]+.06>=depth[j,i]:acc[k]+=cos*weight

def basis(n):
    ux=np.cross([0,0,1],n);ux/=np.linalg.norm(ux)
    return np.stack([ux,np.cross(ux,n),n],axis=1)

verts=[]; faces=[]; materials=[];count=0
for i,m in enumerate(pieces):
    faces.append(m.faces+count);materials.extend([i]*len(m.faces));count+=len(m.vertices);verts.append(m.vertices)
verts=np.vstack(verts);faces=np.vstack(faces); materials=np.array(materials)
normal=tm.triangles.normals(verts[faces])[0]
elev=math.radians(56 if inside else (30 if rear else 19));eye=np.array([0.,-math.cos(elev),math.sin(elev)])
axes=basis(eye); pos=verts@axes
W=width; H=round(width*(.64 if inside else .5625)); factor=min(W/(np.ptp(pos[:,0])*1.13),H/(np.ptp(pos[:,1])*1.19))
shift=np.array([W/2,H*.49])-(pos[:,:2].min(0)+pos[:,:2].max(0))*factor/2
pos[:,:2]=pos[:,:2]*factor+shift
dep,ids=raster(pos,faces,W,H,True);floor=ids<0
jj,ii=np.indices((H,W),dtype=np.float32);xx=(ii-shift[0])/factor;yy=(jj-shift[1])/factor
dep[floor]=-yy[floor]*axes[2,1]/eye[2];samples=(np.stack([xx,yy,dep],axis=-1).reshape(-1,3)@axes.T).astype(np.float32)
norms=normal[ids.ravel()].astype(np.float32);norms[floor.ravel()]=[0,0,1]
# Stratified sky fill and area key, with geometric contact and self-shadowing.
N=108 if width>=1800 else 44;sz=1800;scale=sz/232; sky=np.zeros(len(norms),np.float32);key=sky.copy()
for i in range(N):
    az=i*2.3999632;z=(i+.5)/N;rho=np.sqrt(1-z*z)
    for iskey in (0,1):
        light=np.array([rho*math.sin(az),rho*math.cos(az),z]);acc=sky;weight=2/N
        if iskey:
            light=light*.6+np.array([-.68,-.6,.73]);light/=np.linalg.norm(light);acc=key;weight=1/N
        t=basis(light);pv=verts@t;pv[:,:2]=pv[:,:2]*scale+sz/2
        shadow,_=raster(pv,faces,sz,sz,False);shade(samples,norms,light,t,shadow,acc,scale,sz,weight)

@njit(cache=True)
def finish(norms,eye,sky,key,ids,materials,palette,samples,W,H):
    out=np.empty((W*H,3),np.float32)
    for k in range(len(norms)):
        nx,ny,nz=norms[k];i=k%W;j=k//W; leaf=ids[k]
        if leaf<0:
            var=.98-.035*(j/H)-.045*((i/W-.35)**2+(j/H-.35)**2)
            power=(.20+.64*sky[k]+.16*key[k]/.59)**.67*var
            out[k,0]=.912*power;out[k,1]=.946*power;out[k,2]=.958*power;continue
        mat=palette[materials[leaf]];v=max(0.,nx*eye[0]+ny*eye[1]+nz*eye[2]);lux=.19+.56*sky[k]+.67*key[k]+.17*max(0.,nx*.8-ny*.5+nz*.3)
        spec=(max(0.,-.36*nx-.71*ny+.6*nz)**18+.64*max(0.,.82*nx-.4*ny+.41*nz)**12)*mat[3]+.14*(1-v)**4
        if mat[5]:spec+=.11*max(0.,1-abs(samples[k,2]-14)/3)**2
        for u in range(3):
            signal=mat[u]*lux**.53+spec*(.3+sky[k])
            if mat[4]:signal=mat[u]+(.37 if u else .12)*max(0.,1-abs(samples[k,2]-26.2)/2.35)
            out[k,u]=min(1.,signal)
    return out
rgb=finish(norms,eye,sky,key,ids.ravel(),materials,np.array(palette),samples,W,H).reshape(H,W,3)
from scipy.ndimage import gaussian_filter
radius=W/205
weights=gaussian_filter(floor.astype(np.float32),radius)
for j in range(3):
    layer=rgb[:,:,j]; layer[floor]=gaussian_filter(layer*floor,radius)[floor]/np.maximum(weights[floor],1e-6)
image=Image.fromarray(np.uint8(np.clip(rgb*255+.5,0,255)))
if W>=1800:image=image.resize((1920,1229 if inside else 1080),Image.Resampling.LANCZOS)
image.save(root/('thumbnail.png' if mode=='hero' else 'renders/'+mode+'.png'))
