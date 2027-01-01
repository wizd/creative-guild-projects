# SPDX-License-Identifier: MIT
"""CPU studio rendering and textured glTF. All artwork is drawn here, in lens-local coordinates."""
from pathlib import Path
import sys,json,math
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
import trimesh as tm
from numba import njit
from model import frame


def artwork(n):
    ink=[(255,77,93),(65,245,224),(102,176,255),(196,137,255),(255,189,67),(99,248,156)][n-1]
    a=Image.new('L',(512,512)); d=ImageDraw.Draw(a)
    def line(pts,w=23):
        d.line(pts,fill=255,width=w,joint='curve')
        for x,y in pts:d.ellipse((x-w/2,y-w/2,x+w/2,y+w/2),255)
    if n==1:
        d.ellipse((114,114,398,398),outline=255,width=21);d.ellipse((172,172,340,340),255)
    if n==2:
        d.rounded_rectangle((197,98,315,291),59,outline=255,width=23)
        d.arc((150,137,362,346),0,180,255,23);line([(256,342),(256,396)]);line([(201,396),(311,396)])
    if n==3:
        d.rounded_rectangle((100,162,317,350),38,outline=255,width=24)
        line([(309,227),(402,173),(402,339),(309,285)],23); d.ellipse((147,205,181,239),255)
    if n==4:
        line([(256,110),(402,189),(256,267),(110,189),(256,110)])
        for y in [254,321]:line([(110,y),(256,y+78),(402,y)])
    if n==5:
        line([(203,333),(203,157),(378,116),(378,295)],26)
        line([(203,211),(378,170)],25)
        for x,y in [(161,341),(336,300)]:d.ellipse((x-55,y-42,x+55,y+42),255)
    if n==6:
        line([(155,130),(155,382),(301,256),(155,130)],26);line([(369,141),(369,371)],29)
    y,x=np.mgrid[-1:1:512j,-1:1:512j]; rgb=np.array(ink)[None,None,:]
    lum=lambda image:np.asarray(image,dtype=float)[:,:,None]/255.
    glow=lum(a.filter(ImageFilter.GaussianBlur(19)))
    rad=(((x+.2)**2+(y+.14)**2)**.5)[:,:,None]
    bg=[9.,14.,26.]+rgb*(.025+.12*np.exp(-1.6*rad**2)+.31*glow)+np.maximum(0,.24-y[:,:,None]*.44-x[:,:,None]*.16)*[9,12,16]
    edge=np.hypot(np.maximum(abs(x)-.66,0),np.maximum(abs(y)-.66,0))
    bg+=np.exp(-((edge-.254)/.009)**2)[:,:,None]*rgb*.26
    bg+=np.maximum(0,(.24-y-x*.38))[:,:,None]*6
    img=bg*(1-lum(a))+rgb*lum(a)
    return Image.fromarray(np.clip(img,0,255).astype('uint8'))


def unit(v):return np.array(v)/np.linalg.norm(v)


def setup(path,params,exploded=False):
    s=tm.load_scene(path); y,z,c,k=frame(params)
    if exploded:
        from fit import gauges
        for name,q in gauges(params).items():
            if name not in ('pcb','weight','ips','usb'):continue
            points,faces=q.tessellate(.025,.15)
            v=np.array([p.toTuple() for p in points])[:,[0,2,1]]*[1,1,-1]
            s.add_geometry(tm.Trimesh(v,faces),node_name=name,geom_name=name)
    imgs=[artwork(i) for i in range(1,7)]
    materials={'hood':(234,231,220),'tray':(38,48,61),'bezel':(28,37,51),'foot':(38,43,51),'page':(255,102,50)}
    materials.update(pcb=(34,131,113),usb=(152,163,184),ips=(55,73,93),weight=(137,148,169))
    scene=tm.Scene(); tris=[]; normal=[]; codes=[]; tex=[]
    for name,m in s.geometry.items():
        m=m.copy();v=m.vertices.copy(); m.vertices=v[:,[0,2,1]]*[1,-1,1]
        f=m.faces;uv=np.zeros((len(v),2)); base=name.split('_')[0]; color=materials.get(base,(255,255,255))
        if base=='lens':
            num=int(name[-1]); code=num+4
            u=m.vertices[:,0]-((num-1)%3-1)*params['pitch_x']
            b=(m.vertices[:,1]-y)*c+(m.vertices[:,2]-z)*k-params['run']/2-(.5-(num-1)//3)*params['pitch_s']
            uv=np.clip(np.stack([u,b],axis=1)/(params['key']-2*params['cap_gap'])+.5,.001,.999)
            texmat=tm.visual.material.PBRMaterial(name=name,baseColorTexture=imgs[num-1],baseColorFactor=[255]*4,
                 emissiveTexture=imgs[num-1],emissiveFactor=[.55,.55,.55],roughnessFactor=.19,metallicFactor=.05)
        else:
            code=list(materials).index(base)
            if code>=5:code+=6
            texmat=tm.visual.material.PBRMaterial(name=name,baseColorFactor=[*((np.array(color)/255.)**2.2),1.],roughnessFactor=.52,metallicFactor=.04)
        m.visual=tm.visual.TextureVisuals(uv=uv,material=texmat)
        if exploded:
            shift={'hood':(0,0,124),'bezel':(0,-14,142),'lens':(0,-26,158),'page':(0,0,135),
                   'tray':(0,0,0),'foot':(0,0,0),'weight':(0,0,19),'pcb':(0,0,47),'usb':(0,0,47),'ips':(0,0,76)}[base]
            m.apply_translation(shift)
        tris.append(m.triangles.copy()); codes.extend([code]*len(f));tex.append(uv[f])
        fn=m.face_normals[:,None,:]; vn=m.vertex_normals[f]; ns=np.where(((fn*vn).sum(axis=-1)>.955)[:,:,None],vn,fn)
        normal.append(ns);m.vertices=v*.001
        scene.add_geometry(m,node_name=name,geom_name=name)
    return scene,np.concatenate(tris),np.concatenate(normal),np.array(codes),np.concatenate(tex),np.array([np.array(img) for img in imgs]),np.array(list(materials.values()),float)


def basis(eye):
    e=unit(eye); r=unit(np.cross([0,0,1],e)); return np.array([r,np.cross(e,r),e])


@njit(cache=True)
def raster(t,w,h,detail):
    depth=np.full((h,w),-1.e5,np.float32)
    index=np.full((h,w),-1,np.int32);weight=np.zeros((h,w,2),np.float32)
    for i in range(len(t)):
        a,b,c=t[i,0],t[i,1],t[i,2]; ux=b[0]-a[0]; uy=b[1]-a[1]; vx=c[0]-a[0]; vy=c[1]-a[1];det=ux*vy-vx*uy
        if abs(det)<1.e-10:continue
        for row in range(max(0,math.ceil(min(a[1],b[1],c[1]))),min(h,math.floor(max(a[1],b[1],c[1]))+1)):
            for col in range(max(0,math.ceil(min(a[0],b[0],c[0]))),min(w,math.floor(max(a[0],b[0],c[0]))+1)):
                dx=col-a[0]; dy=row-a[1]; u=(dx*vy-dy*vx)/det; v=(dy*ux-dx*uy)/det
                if u<0 or v<0 or u+v>1:continue
                d=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                if d>depth[row,col]:
                    depth[row,col]=d
                    if detail:
                        index[row,col]=i;weight[row,col,0]=u;weight[row,col,1]=v
    return depth,index,weight


@njit(cache=True)
def surface(t,n,st,ids,ww,cam,scale,cen):
    h,w=ids.shape; field=np.empty((h,w,8),np.float32)
    for y in range(h):
        for x in range(w):
            i=ids[y,x]; u,v=ww[y,x]; a=1-u-v
            if i<0:
                dy=(h/2-y)/scale;dx=(x-w/2)/scale
                d=(-cen[2]-dy*cam[1,2])/cam[2,2]
                for j in range(3):field[y,x,j]=cen[j]+cam[0,j]*dx+cam[1,j]*dy+cam[2,j]*d
                field[y,x,3:]=0;field[y,x,5]=1;continue
            for j in range(3):
                field[y,x,j]=a*t[i,0,j]+u*t[i,1,j]+v*t[i,2,j]
                field[y,x,3+j]=a*n[i,0,j]+u*n[i,1,j]+v*n[i,2,j]
            for j in range(2):field[y,x,6+j]=a*st[i,0,j]+u*st[i,1,j]+v*st[i,2,j]
    return field


@njit(cache=True,fastmath=True)
def shadow(field,buf,mat,sm,gain):
    size=len(sm);k=size/2
    for y in range(len(buf)):
        for x in range(buf.shape[1]):
            f=field[y,x];u=f[0];v=f[1];z=f[2]; nx=f[3];ny=f[4];nz=f[5]
            dot=nx*mat[2,0]+ny*mat[2,1]+nz*mat[2,2]
            if dot<=.02:continue
            i=round(u*mat[0,0]+v*mat[0,1]+z*mat[0,2]+k);j=round(u*mat[1,0]+v*mat[1,1]+z*mat[1,2]+k)
            if i<0 or i>=size or j<0 or j>=size:continue
            dist=sm[j,i]-(u*mat[2,0]+v*mat[2,1]+z*mat[2,2]);
            if dist*dot>.115:
                buf[y,x,0]+=dot*gain
                buf[y,x,1]+=dot*gain*math.exp(-.12*dist)


@njit(cache=True)
def shade(field,shad,idx,codes,inks,colors,cam,shade_gain,zpage):
    h,w=idx.shape;result=np.empty((h,w,3),np.uint8); np.random.seed(721)
    for y in range(h):
        for x in range(w):
            xx,yy,z,nx,ny,nz,s,t=field[y,x]; i=idx[y,x];occ,near=shad[y,x]
            noise=(np.random.random()-.5); glow=math.exp(-((x/w-.22)**2+(y/h-.24)**2)*2)
            if i==-1:
                lum=1.-.62*occ-.46*near
                for j in range(3):result[y,x,j]=max(0,min(255,lum*((176,190,201)[j]+glow*40)+noise*3))
                continue
            code=codes[i];facing=max(0,nx*cam[0]+ny*cam[1]+nz*cam[2]); fresnel=(1.-min(1.,facing))**4
            rx=2*facing*nx-cam[0];ry=2*facing*ny-cam[1];rz=2*facing*nz-cam[2]
            key=max(0.,-.57*nx-.36*ny+.74*nz); rim=max(0.,.17*nx+.81*ny+.55*nz)
            gloss=max(0.,-.72*rx-.2*ry+.665*rz)**18+max(0.,.5*rx+.79*ry+.34*rz)**35
            glint=math.exp(-((rx+.59)*13)**2)*max(0.,rz+.42)
            brightness=.605+.29*key+.2*nz+.105*rim-.37*occ-.69*near
            brightness=max(.075,brightness)
            for j in range(3):
                if 5<=code<=10:
                    ink=inks[code-5,round((1-t)*511),round(s*511),j]
                    fade=min(1.,max(0.,(nz*.766-ny*.643-.2)*1.27));
                    value=ink*(.32+.68*fade)+7+gloss*91+glint*53+fresnel*58+6*(1-s)*t
                    if fade<.98:value+=22*(1-fade)
                else:
                    value=colors[code if code<=4 else code-6,j]*brightness
                    value+=((34 if code==0 else 53)*gloss+glint*12+fresnel*19)*(1.-min(.9,occ))
                    if code==0:
                        value*=.966
                        value+=noise*3+(.87-brightness)*(-9,0,14)[j]
                        if abs(xx)<42 and yy>19 and yy<44 and z<47.99 and z>5:
                            value=value*.27+5
                        if abs(yy+36)<1.2 and abs(xx)<6.2 and z<zpage-.4 and z>zpage-.7:value=(42,53,64)[j] if abs(xx)>1.5 else (255,99,47)[j]
                    if code==4 and z<zpage+.5 and abs(abs(xx)-24)<2.6 and abs(yy+36)<2.5:value=(49,33,37)[j]
                result[y,x,j]=max(0,min(255,value))
    return result


def render(bundle,p,dest,w,samples,eye,span=202.,target=(0,-2,25)):
    _,t,n,codes,uv,inks,palette=bundle;h=w*3//4 if span<220 else w*3//2;cam=basis(eye);scale=w/span;cen=np.array(target,dtype=float)
    proj=(t-cen)@cam.T*[scale,-scale,1]+[w/2,h/2,0]
    _,idx,ww=raster(proj,w,h,True);field=surface(t,n,uv,idx,ww,cam,scale,cen)
    buf=np.zeros((h,w,2),np.float32);size=1536
    for i in range(samples):
        z=(i+.5)/samples;phi=2.39996323*i;r=math.sqrt(1-z*z);light=np.array([r*math.cos(phi),r*math.sin(phi),z])
        mat=basis(light)*np.array([size/215.,size/215.,1.])[:,None]
        if span>=220:mat[:2]*=.45
        sm,_,_=raster(t@mat.T+[size/2,size/2,0],size,size,False)
        gain=(.6+max(0.,light@np.array([-.58,-.38,.72]))**4*1.95)*2/samples
        shadow(field,buf,mat,sm,gain)
    from scipy.ndimage import gaussian_filter
    for a in range(2):
        broad=gaussian_filter(buf[:,:,a],scale*.75); small=gaussian_filter(buf[:,:,a],scale*.087)
        buf[:,:,a]=np.where(idx==-1,.83*broad+.17*small,.87*small+.13*broad)
    im=Image.fromarray(shade(field,buf,idx,codes,inks,palette,cam[2],1.,frame(p)[1]));im.save(dest)


if __name__=='__main__':
    root=Path(sys.argv[1]);p=json.loads((root/'src/params.json').read_text());path=root/'reference/cad_raw.glb'
    if len(sys.argv)==2 or sys.argv[2]=='explode':
        render(setup(path,p,True),p,root/'renders/exploded.png',1600,60,(.65,-1,.54),220.,(0,0,94))
        if len(sys.argv)>2:sys.exit(0)
    bundle=setup(path,p)
    if len(sys.argv)>2:
        render(bundle,p,sys.argv[2],1040,28,(.52,-1,.91))
    else:
        render(bundle,p,root/'thumbnail.png',2400,100,(.52,-1,.91))
        render(bundle,p,root/'renders/rear.png',1600,60,(-.63,1,.63),190.,(0,0,22))
        bundle[0].export(root/'assembly.glb')
        for i in range(1,7):artwork(i).save(root/'renders'/('icon_%d.png'%i))
