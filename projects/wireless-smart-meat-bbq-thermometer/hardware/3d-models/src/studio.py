"""RoastProbe studio | MIT. Orthographic CAD rasterizer and soft shadow maps.
Usage: cadpython studio.py build_dir release_dir width [hero|back|inside]
The probes, cloth, food styling, pin, potting & display print are presentation only.
"""
from pathlib import Path
import math, sys, json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import trimesh as tm
from scipy.ndimage import gaussian_filter, map_coordinates
from numba import njit
from concurrent.futures import ThreadPoolExecutor

src,dst=map(Path,sys.argv[1:3]); W=int(sys.argv[3]); mode=sys.argv[4] if len(sys.argv)>4 else 'hero'
H=W*3//4; rng=np.random.default_rng(107)
params=json.loads((src/'params.json').read_text()); test=json.loads((dst/'checks/validation.json').read_text())
def norm(a): return a/np.maximum(1e-12,np.linalg.norm(a,axis=-1,keepdims=True))
def vec(l): return norm(np.array(l,float))
def basis(z,up):
    z=vec(z); x=vec(np.cross(up,z));return np.array([x,np.cross(z,x),z])
def ink():
    s=32;im=Image.new('RGB',(63*s,42*s),(10,24,28)); dr=ImageDraw.Draw(im)
    def text(x,y,label,h,col,bold=True):
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',round(s*h))
        dr.text((x*s,y*s),label,col,font,anchor='mm')
    def line(x,y,x1,y1,t,col): dr.line((x*s,y*s,x1*s,y1*s),col,max(1,int(s*t)))
    mint='#83E2C4';white='#E9F9EC'; orange='#FF9052';gray='#92A8A6'
    text(31.5,5,'R O A S T P R O B E',2.6,'#CED8CF')
    line(31.5,10.0,31.5,32,.14,'#466163')
    for x,n,id,col in [(19.5,'63','A',orange),(43.5,'74','B',mint)]:
        dr.rounded_rectangle([(x-4)*s,9.3*s,(x+4)*s,13.1*s],1.6*s,col)
        text(x,11.1,id,3.3,'#10282B')
        for off,ch in enumerate(n):
            u=x-9.5+8.45*off; y=15.1; a=7.4; b=7.1;t=1.38
            def seg(cx,cy,vert):
                g=(b if vert else a)/2-.12;v=t/2
                pts=[(-g,0),(-g+v,v),(g-v,v),(g,0),(g-v,-v),(-g+v,-v)]
                if vert:pts=[(j,i) for i,j in pts]
                dr.polygon([((cx+i)*s,(cy+j)*s) for i,j in pts],white)
            for ix,(uu,vv,vert) in enumerate([(.5,0,0),(1,.5,1),(1,1.5,1),(.5,2,0),(0,1.5,1),(0,.5,1),(.5,1,0)]):
                if ix in {'6':[0,2,3,4,5,6],'3':[0,1,2,3,6],'7':[0,1,2],'4':[1,2,5,6]}[ch]:seg(u+a*uu,y+b*vv,vert)
        text(x+9.6,16.2,'°C',2.9,white)
    text(31.5,36.6,'D U A L    /    B L E',2.05,gray)
    for x in [12,51]:line(x-3,36.6,x+3,36.6,.17,'#587271')
    return im
screen=ink(); assembly=tm.load(src/'assembly.glb'); models=assembly.geometry
if mode=='hero':
    screen.save(dst/'renders'/'lens_art.png')
    m=models['glass'];uv=(m.vertices[:,:2]-[-51.5,-21])/[63,42]
    m.visual=tm.visual.TextureVisuals(uv=uv,material=tm.visual.material.PBRMaterial(baseColorTexture=screen,metallicFactor=0,roughnessFactor=.23))
    # Vertex colors for the pad's second silicone shot and its ink-filled engraving.
    k=models['keymat']; x,y,z=k.vertices.T
    co=np.tile([26,58,62,255],(len(x),1));co[y<0]=[224,89,35,255];co[(abs(z-25.52)<.01)]=[245,241,219,255]
    k.visual=tm.visual.ColorVisuals(mesh=k,vertex_colors=co.astype('uint8'))
    assembly.export(dst/'assembly.glb')

# Same local variables as model.py, with extra styling objects only in still renders.
objs=[]
def obj(mesh,name): objs.append((mesh,name))
def rod(a,b,r0,r1,kind,segments=56):
    a=np.array(a);b=np.array(b); length=np.linalg.norm(b-a)
    mesh=tm.creation.revolve(np.array([[0,0],[r0,0],[r1,length],[0,length]]),sections=segments)
    mesh.apply_transform(tm.geometry.align_vectors([0,0,1],(b-a)/length));mesh.apply_translation(a);obj(mesh,kind)
def ball(center,r,kind):
    g=tm.creation.icosphere(subdivisions=3,radius=r);g.vertices*=rng.uniform(.94,1.05,(len(g.vertices),1));obj(g.apply_translation(center),kind)
if mode=='back':
    pivot=test['swing']['axis'];models['rocker'].apply_transform(tm.transformations.rotation_matrix(np.pi/4,[1,0,0],pivot))
    for x in [-41,41]:
        for y in [-12.5,12.5]:rod([x,y,.08],[x,y,3.37],5.05,5.05,'potting')
    rod([-21,10.5,3.2],[21,10.5,3.2],1,1,'metal')
if mode=='inside': models={n:m for n,m in models.items() if n in ['tray','bearing_L','bearing_R','rocker']}
for name,m in models.items(): obj(m,name)
if mode=='hero':
    camera=vec([.41,.58,1]);up=vec([.02,1,0]);center=np.array([0,-12,12]);span=162.
    # Two stainless food probes with matching strain reliefs, resting on the counter.
    for j in range(2):
        start=np.array([-65+j*10,-53-j*9,1.65]); vec1=vec([1,.03-.024*j,.014]);
        def probe(a,b,r,t,label):rod(start+a*vec1,start+b*vec1,r,t,label)
        probe(0,7,.075,1.5,'metal'); probe(7,100,1.5,1.5,'metal')
        for off in range(3):probe(23+off*1.25,23.3+off*1.25,1.514,1.514,'etch')
        probe(100,101,2.4,3.05,'boot');probe(101,120,3.05,3.05,'boot');probe(120,126,3.05,1.45,'boot')
        for a,b in [(103,106),(108,109)]:probe(a,b,3.08,3.08,'cap_B' if j else 'cap_A')
        for off in range(4):probe(113+off*1.7,113.6+off*1.7,3.15,3.15,'boot')
        probe(126,175,1,1,'braid')
    for x,y in [(-69,-25),(-73,-20),(-79,-24),(-73,-32),(57,44),(64,39),(63,48),(69,45),(71,36)]:
        r=rng.uniform(1.45,2.2);ball([x,y,r],r,'pepper')
elif mode=='back':
    camera=vec([1.06,1.6,-1.25]);up=[0,1,0];center=np.array([0,0,4]);span=156.
else:
    camera=vec([-.24,-.42,1]);up=[0,1,0];center=np.array([0,0,9]);span=149.
R=basis(camera,up)
if mode=='back':
    a,b,c=test['table']['table_normal'];floor=np.array([a,b,c]); floor_d=-test['table']['height_origin_mm']
else:floor=vec([0,0,1]);floor_d=0.
# Split smooth normals at mechanical creases.
vs=[];fs=[];ns=[];mat=[];materials=[];total=0
for mesh,name in objs:
    if name not in materials:materials.append(name)
    faces=mesh.faces; v=mesh.vertices; n=mesh.face_normals; smooth=mesh.vertex_normals[faces].copy()
    smooth=np.where((smooth*n[:,None,:]).sum(2,keepdims=True)<.94,n[:,None,:],smooth)
    vs.append(v);fs.append(faces+total);total+=len(v);ns.append(smooth);mat.extend([materials.index(name)]*len(faces))
V=np.vstack(vs);F=np.vstack(fs).astype(np.int32);N=np.vstack(ns).astype('f');mat=np.array(mat)
@njit(nogil=True)
def raster(v,faces,ww,hh,full):
    zbuf=np.full((hh,ww),-1e4,np.float32); ids=np.full((hh,ww),-1,np.int32); weights=np.zeros((hh,ww,2),np.float32)
    for idx in range(len(faces)):
        i,j,k=faces[idx]; x,y,z=v[i];x2,y2,z2=v[j];x3,y3,z3=v[k]
        a=x2-x;b=x3-x;c=y2-y;d=y3-y;det=a*d-b*c
        if abs(det)<1e-10:continue
        for py in range(max(0,math.ceil(min(y,y2,y3))),min(hh,int(max(y,y2,y3))+1)):
            for px in range(max(0,math.ceil(min(x,x2,x3))),min(ww,int(max(x,x2,x3))+1)):
                u=((px-x)*d-b*(py-y))/det;t=(a*(py-y)-(px-x)*c)/det
                if u>=-1e-6 and t>=-1e-6 and u+t<=1.000001:
                    h=z+(z2-z)*u+(z3-z)*t
                    if h>zbuf[py,px]:
                        zbuf[py,px]=h
                        if full:ids[py,px]=idx;weights[py,px,0]=u;weights[py,px,1]=t
    return zbuf,ids,weights

def proj(v,b,w,h,s):return np.ascontiguousarray((v@b.T)*[w/s,-w/s,1]+[w/2,h/2,0])
z,ids,weights=raster(proj(V-center,R,W,H,span),F,W,H,True)
Y,X=np.indices((H,W),dtype='f'); X=(X-W/2)*(span/W);Y=(H/2-Y)*(span/W)
base=center+X[:,:,None]*R[0]+Y[:,:,None]*R[1];mask=ids>=0
z[~mask]=(floor_d-base[~mask]@floor)/(camera@floor);P=(base+z[:,:,None]*camera).astype('f'); del base
normal=np.zeros_like(P);normal[:]=floor; a,b=weights[mask].T
normal[mask]=norm((N[ids[mask]]*np.c_[1-a-b,a,b][:,:,None]).sum(1));del weights
index=np.where(mask,mat[ids],-1)
@njit(nogil=True)
def sample(P,n,m,sm,dim,scale):
    buf=np.zeros(P.shape[:2],np.float32)
    for j in range(len(P)):
        for i in range(P.shape[1]):
            x,y,z=P[j,i];u,v,w=n[j,i];co=u*m[2,0]+v*m[2,1]+w*m[2,2]
            if co<=0:continue
            a=int(.5+dim*.5+(x*m[0,0]+y*m[0,1]+z*m[0,2])*scale)
            b=int(.5+dim*.5-(x*m[1,0]+y*m[1,1]+z*m[1,2])*scale)
            depth=x*m[2,0]+y*m[2,1]+z*m[2,2]
            if a<0 or b<0 or b>=dim or a>=dim or depth+.054+.108/max(.035,co)>=sm[b,a]:buf[j,i]=co
    return buf

def light(par):
    d,weight=par;m=basis(d,[0,1,0]);dim=1250
    sm=raster(proj(V,m,dim,dim,193),F,dim,dim,False)[0]
    return sample(P,normal,m,sm,dim,dim/193)*weight
lamps=[];scale=1 if W>1400 else .45
key=vec([-.78,.95,1.22]) if mode!='back' else vec([-.35,1,-.72]); side=vec([1,.55,.65]) if mode!='back' else vec([1,.65,-.32])
for direction,power,count,width in [(key,.98,48,.76),(side,.32,22,.91),(floor,.40,42,2.5)]:
    count=int(count*scale);trans=basis(direction,[1,0,0])
    for i in range(count):
        angle=i*2.39996;r=width*math.sqrt((i+.5)/count)
        lamps.append((vec(direction+r*(math.cos(angle)*trans[0]+math.sin(angle)*trans[1])),power/count))
shade=np.zeros((H,W),'f')
with ThreadPoolExecutor(4) as pool:
    for q in pool.map(light,lamps):shade+=q
shade=.09+shade
# Local contrast for short contact shadows in the recesses.
for r,c in ((.27,.24),(.82,.18),(2.5,.12)):
    sigma=r*W/span
    delta=gaussian_filter(z,sigma)-z
    shade*=1-c*np.clip(delta/r,0,1)*mask

def rgb(hex):return (np.array(list(bytes.fromhex(hex)))/255.)**2.2
palette=dict(tray='193940',fascia='E9DEC8',glass='0F2226',rocker='457269',bearing_L='1B393B',bearing_R='1B393B',cap_A='F56732',cap_B='5EC1A4',cap_USB='254449',keymat='1C3D41',metal='A0ACB1',etch='435055',boot='253739',pepper='40261B',braid='858F8B',potting='162325')
C=np.empty_like(P);C[:]=rgb('DFD5C4') if mode=='hero' else rgb('E7E5DF');spec=np.zeros_like(shade)+.003
refl=2*normal*(normal@camera)[:,:,None]-camera
px,py,pz=P.transpose(2,0,1)
for i,name in enumerate(materials):
    sel=index==i
    if not sel.any():continue
    C[sel]=rgb(palette[name]);spec[sel]=.026
    if name=='keymat':
        C[sel&(py<0)]=rgb('E85925');C[sel&(abs(pz-25.52)<.035)]=rgb('FFF1D5')
    if name=='glass':
        sx=np.clip(((px[sel]+51.5)*32).astype(int),0,screen.width-1);sy=np.clip(((21-py[sel])*32).astype(int),0,screen.height-1)
        C[sel]=(np.array(screen)[sy,sx]/255.)**2.2;shade[sel]=1.02
        spec[sel]=.21
        sweep=(px[sel]-.55*py[sel]);C[sel]+=(.002+.017*np.exp(-((sweep+51)/15)**2))[:,None]
    if name in ['metal','braid']:
        d=refl[sel,1];e=refl[sel,2]; val=.11+.24*(d+1)/2+.58*np.exp(-((d-.37)/.28)**2)+.69*np.exp(-((d+.68)/.2)**2)-.1*(e<0)
        C[sel]=np.clip(val,.035,1.3)[:,None]*[.98,1,1.015];shade[sel]=1
    if name=='potting':spec[sel]=.012
# Honed stone and a folded striped linen edge, in table coordinates.
if mode=='hero':
    stone=np.zeros_like(shade)
    for s,f in [(1,.034),(3,.028),(13,.018),(42,.028),(108,.025)]:
        tex=rng.normal(size=(s*4+24,s*4+24));stone+=map_coordinates(tex,[py/(s*.15)+.5*s,px/(s*.15)+.75*s],mode='wrap',order=1)*f
    C[~mask]*=np.clip(1+stone[~mask,None],.7,1.15)
    cloth=(py-.64*px-71)/1.187; bound=cloth+.16*np.sin(px*.55)+.06*np.sin(px*2.7); on=(bound>0)&~mask
    C[on]=rgb('42605B');C[on&((abs(cloth-6)<.8)|(abs(cloth-8.3)<.39)|(abs(cloth-11.3)<.34))]=rgb('D6BC90')
    C[on]*=(1+.11*np.cos(cloth[on]*15)+.09*np.sin((px[on]+.64*py[on])*10)+.12*np.cos(px[on]*.33)+.14*np.sin(py[on]*.23))[:,None]
    shade[~mask]*=(1-.40*np.exp(-abs(bound[~mask]+.1)/.91)-.16*np.exp(-abs(bound[~mask])/4))
    shade[on]*=1+.3*np.exp(-((bound[on]-1.)/.6)**2)
    shade[~mask]*=np.clip(.97-.0018*px[~mask],.78,1.2)
L=shade*.865;L+=.018*(normal@camera)
output=C*L[:,:,None]
for direction,rough,gain in [(key,11,.9),(side,20,.76),(vec([-1,.4,.1]),24,.6),(vec([-.05,-.92,.1]),11,.26)]:
    output+=(gain*spec*np.clip(refl@direction,0,1)**rough)[:,:,None]
output+=((1-np.clip(normal@camera,0,1))**4*spec*1.75)[:,:,None]
output*=np.array([1.025,1.008,.974]);output*=np.clip(1.03-.095*((X/(span*.6))**2+(Y/(span*.53))**2),.78,1.05)[:,:,None]
noise=rng.normal(size=(H,W)).astype('f')*(np.where(mask,.77,1.23));im=Image.fromarray(np.clip(255*np.maximum(output,0)**(1/2.22)+noise[:,:,None],0,255).astype('uint8'))
if W>2000:im=im.resize((1920,1440),Image.Resampling.LANCZOS)
im.save(dst/'thumbnail.png' if mode=='hero' else dst/'renders'/(mode+'.png'))
