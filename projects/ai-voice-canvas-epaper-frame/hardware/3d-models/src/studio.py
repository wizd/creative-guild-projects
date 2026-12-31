"""Software rasterizer for VoiceCanvas product views. Run after ink.py and verify.py."""
import sys, json, math
from pathlib import Path
import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import gaussian_filter
import trimesh as tm
root=Path(sys.argv[1]); out=root/'renders'
scene=tm.load(root/'assembly.glb'); p=json.loads((root/'src/params.json').read_text())
source=Image.open(out/'evening-ferry.png').convert('RGB'); picture=np.asarray(source)
base={k:v.copy() for k,v in scene.geometry.items()}

def screen():
    x=p['active_w']/2; h=p['active_h']/2; d=p['lip']+p['mat_t']+2*p['glue']
    plane=tm.Trimesh([[-x,-h,-d],[x,-h,-d],[x,h,-d],[-x,h,-d]],[[0,1,2],[0,2,3]],process=False)
    plane.visual=tm.visual.TextureVisuals(uv=np.array([[0,0],[1,0],[1,1],[0,1.]]),image=source)
    return plane

def box(c,extent): return tm.creation.box(extent).apply_translation(c)

def closed():
    g=dict(base); g['Paper']=screen()
    g['Glass']=box([0,0,-5.92],[170.2,111.2,2.2]);g['Port']=box([102.95,0,-9.5],[.1,8.8,3.0])
    preview=tm.Scene()
    for name,mesh in g.items():
        item=mesh.copy().apply_scale(.001)
        if name in ['Glass','Port']: item.visual.face_colors=[24,27,26,255]
        preview.add_geometry(item,geom_name=name,node_name=name)
    preview.export(root/'gallery.glb'); return g

@njit
def draw(points,indices,normal,ident,tag,depth,norm):
    height,width=tag.shape
    for f in range(len(indices)):
        a,b,c=indices[f]; ax,ay,az=points[a];bx,by,bz=points[b];cx,cy,cz=points[c]
        den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(den)<1.e-9: continue
        for y in range(max(0,int(min(ay,by,cy))),min(height,int(max(ay,by,cy))+1)):
            for x in range(max(0,int(min(ax,bx,cx))),min(width,int(max(ax,bx,cx))+1)):
                u=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/den
                v=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/den
                w=1-u-v
                if min(u,v,w)<-1.e-9: continue
                d=1/(u/az+v/bz+w/cz)
                if d<depth[y,x]:
                    tag[y,x]=ident;depth[y,x]=d
                    for i in range(3):norm[y,x,i]=normal[f,i]

def unit(a):return a/np.linalg.norm(a)

def rd(x,y,w,h,r):
    a=abs(x)-w+r; b=abs(y)-h+r
    return np.hypot(np.maximum(a,0),np.maximum(b,0))+np.minimum(0,np.maximum(a,b))-r

def sat(x):return np.clip(x,0,1)

def smooth(x):return sat(x)**2*(3-2*sat(x))

def wood(x,y,z):
    # Grain changes direction along the two mitres and continues onto the returns.
    top=106-abs(x)>77-abs(y); a=np.where(top,x,y); b=np.where(top,abs(y)-77,abs(x)-106)+.56*z
    b=b+.21*np.sin(a*.065+b*.3)+.33*np.sin(.027*a-b*.26)+np.sin(a*.0065)*.77
    stripe= .5+.5*np.cos(6*b+.9*np.sin(b*4)+.18*np.sin(1.33*a+.7*b))
    med=.52*np.cos(b*3+.5*np.sin(.04*a))+np.sin(1.23*b+np.sin(b*.5))+.65*np.cos(14.8*b+.4*np.sin(a*.33+2*b))
    return med*4.4-stripe**8*11+2.9*np.sin(27*b+np.cos(a*.68))

def render(g,eye,target,viewwidth,output,width=3200,height=2400,mode='wall'):
    eye=np.array(eye,dtype='f');target=np.array(target,dtype='f');delta=target-eye; forward=unit(delta)
    right=unit(np.cross(forward,np.array([0,1,0],dtype='f'))); up=unit(np.cross(right,forward));basis=np.array([right,up,forward])
    f=width*np.linalg.norm(delta)/viewwidth
    depth=np.full((height,width),1e6,dtype='f'); tag=np.zeros((height,width),dtype='uint8'); ns=np.zeros((height,width,3),dtype='f')
    rng=np.random.default_rng(72)
    for i,(name,m) in enumerate(g.items(),1):
        pts=(m.vertices-eye)@basis.T;pts[:,0]=width/2+f*pts[:,0]/pts[:,2];pts[:,1]=height/2-f*pts[:,1]/pts[:,2]
        draw(pts,m.faces,m.face_normals,i,tag,depth,ns)
    # Screen-space occlusion along silhouette steps and holes.
    oc=np.zeros_like(depth); mask=tag>0
    for scale in [1,3,8,17,34,65]:
        q=scale*width//2400
        for dy,dx in [(0,q),(0,-q),(q,0),(-q,0)]:
            other=np.roll(depth,(dy,dx),(0,1));gap=depth-other
            oc+=sat((gap-.07*q)/(.1*q+.05))*sat((30-gap)/12)*.016
    oc=gaussian_filter(oc,width/2400*1.4)
    result=np.zeros((height,width,3),dtype='uint8')
    for first in range(0,height,120):
        strip=slice(first,min(first+120,height));yy,xx=np.mgrid[strip,0:width].astype('f'); lab=tag[strip]
        screenx=(xx-width/2)/f;screeny=(height/2-yy)/f
        rays=forward+screenx[...,None]*right+screeny[...,None]*up
        surface=eye+rays*depth[strip,:,None]; noise=rng.normal(size=xx.shape).astype('f')
        if mode=='wall':
            wx,wy,_=np.moveaxis(eye+rays*((-18.4-eye[2])/rays[:,:,2])[...,None],2,0)
            # Soft cast shadows from a broad upper-left key on matte, warm plaster.
            shade=np.zeros_like(wx)
            for step,blur,strength in ((.5,1.8,.29),(2,3.7,.17),(8,6.8,.20),(15,10,.21)):
                distance=rd(wx-step*.63,wy+step*.91,105.5,76.5,4.)
                shade+=strength*smooth(.5-distance/(2*blur))
            sun=1-.075*(xx/width)-.035*(yy/height)+.035*np.cos(wx*.013+wy*.019)
            sun-=.098*smooth((wx*.75-wy-87)/58)+.05*smooth((-wx*.67+wy-127)/40)
            plaster=noise*2.9+gaussian_filter(noise,1.8)*6+gaussian_filter(noise,5.5)*12
            rgb=(np.array([241,235,221],dtype='f')*sun[:,:,None]+plaster[:,:,None])*(1-shade[:,:,None])
        else:
            rgb=np.ones((*xx.shape,3),dtype='f')*np.array([242,240,233],dtype='f')
            rgb-=((yy/height+xx/width)*6)[:,:,None]
            if mode=='desk':
                gx,_,gz=np.moveaxis(eye+rays*((floor-eye[1])/rays[:,:,1])[...,None],2,0)
                rgb-=((58*np.exp(-((gx/91)**2+((gz+23)/44)**2))+64*np.exp(-((gx/17)**2+((gz+42)/7)**2))+70*sat((110-abs(gx))/12)*np.exp(-((gz-18)/3)**2))*sat(-rays[:,:,1]*16))[...,None]
        for i,name in enumerate(g,1):
            where=lab==i
            if not where.any():continue
            x,y,z=surface[where].T; nx,ny,nz=ns[strip][where].T; gr=noise[where]
            light=np.maximum(0,-.47*nx+.64*ny+(.61 if mode!='desk' else -.61)*nz)
            gain=.63+.54*light+.08*ny
            if name=='Gallery':
                grain=wood(x,y,z)+gr*4.5
                color=np.array([130,77,46])+grain[:,None]*[1.12,.91,.64]
                gain+=.07*np.cos((x+y)*.021)+.1*sat(ny*2)
                gain*=1-.21*sat((-z-11)/4)
            elif name=='Passepartout':
                color=np.array([252,246,230])+gr[:,None]*2.75
                dist=np.minimum(95.2-abs(x),66.2-abs(y))
                gain=(.70+.45*light+.018*ny)*(1-.26*np.exp(-np.maximum(0,dist)/1.45))
            elif name=='Paper':
                ix=np.clip(((x/160+.5)*picture.shape[1]).astype(int),0,picture.shape[1]-1)
                iy=np.clip(((.5-y/96)*picture.shape[0]).astype(int),0,picture.shape[0]-1)
                color=picture[iy,ix].astype('f');gain=1-.15*np.exp(-np.maximum(0,np.minimum(80-abs(x),48-abs(y)))/1.1)
            elif name in ['Port','Glass']:color=np.array([19,24,25])
            elif name in ['Easel','Talk']:color=np.array([176,114,62])+gr[:,None]*2
            elif name.startswith('Bolt'):color=np.array([26,32,34]);gain+=.55*light**3
            elif name=='PCB':color=np.array([44,107,99])
            elif name=='Cell':color=np.array([190,188,169])
            else:color=np.array([62,73,78])+gr[:,None]*1.9
            if mode=='tray':gain=(.67+.95*light)*(1.36-.12*ny)
            gain*=1-oc[strip][where];gain*=1-.035*(xx[where]/width)+.022*(1-yy[where]/height)
            rgb[where]=color*gain[:,None]
        result[strip]=np.clip(rgb,0,255).astype('uint8')
    Image.fromarray(result).resize((width*2//3,height*2//3),Image.Resampling.LANCZOS).save(output)

render(closed(),[229,81,615],[4,-2,-6],265,root/'thumbnail.png',3600,2700)
opened=dict(base); opened['Easel']=opened['Easel'].copy().apply_transform(tm.transformations.rotation_matrix(math.radians(40),[1,0,0],[0,20,-15.4]))
for i,(x,y) in enumerate([(x*s,y*t) for x,y in [(100,68.5),(62,71.8)] for s in (-1,1) for t in (-1,1)]):
    opened[f'Bolt{i}']=tm.creation.cylinder(radius=2.4,height=1.4).apply_translation([x,y,-17.15])
lean=json.loads((root/'checks/verification.json').read_text())['lean_deg']
rot=tm.transformations.rotation_matrix(-math.radians(lean),[1,0,0])
opened={k:m.copy().apply_transform(rot) for k,m in opened.items()};floor=min(m.bounds[0,1] for m in opened.values())
render(opened,[-365,156,-490],[0,-7,-10],294,out/'easel.png',2700,2025,'desk')
tray={'Back':base['Back'],'Bridge':base['Bridge']}
render(tray,[195,141,700],[1,0,-13],264,out/'interior.png',2700,2025,'tray')
