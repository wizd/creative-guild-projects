"""Offline CPU product photography from assembly.glb. MIT, 2026 Creative Guild.
python src/studio.py output-directory hero|section|service width samples
"""
import numpy as np, trimesh as tr, manifold3d as mf, math,sys,json
from PIL import Image
from pathlib import Path
from numba import njit,prange

@njit(cache=True)
def hit(ox,oy,oz,dx,dy,dz,tree,tri,lim):
    ax=1/(dx+1e-18);ay=1/(dy+1e-18);az=1/(dz+1e-18)
    i=0;idx=-1; U=0.;V=0.
    while i<len(tree):
        t=tree[i];x=(t[0]-ox)*ax; X=(t[3]-ox)*ax
        y=(t[1]-oy)*ay; Y=(t[4]-oy)*ay; z=(t[2]-oz)*az; Z=(t[5]-oz)*az
        if max(min(x,X),min(y,Y),min(z,Z),0.)>min(max(x,X),max(y,Y),max(z,Z),lim):
            i=int(t[6]);continue
        i+=1
        for j in range(int(t[7]),int(t[8])):
            a=tri[j]; px=dy*a[8]-dz*a[7];py=dz*a[6]-dx*a[8];pz=dx*a[7]-dy*a[6]
            det=a[3]*px+a[4]*py+a[5]*pz
            if abs(det)<1e-12:continue
            x=ox-a[0];y=oy-a[1];z=oz-a[2];u=(x*px+y*py+z*pz)/det
            if u<0 or u>1:continue
            qx=y*a[5]-z*a[4];qy=z*a[3]-x*a[5];qz=x*a[4]-y*a[3]
            v=(dx*qx+dy*qy+dz*qz)/det
            if v<0 or v+u>1:continue
            length=(a[6]*qx+a[7]*qy+a[8]*qz)/det
            if .002<length<lim:idx=j;lim=length;U=u;V=v
    return idx,lim,U,V

@njit(cache=True,parallel=True)
def trace(w,h,samples,tree,tri,pal,normal,cam,step,up,ray,mode):
    img=np.zeros((h,w,3),np.uint8); dx,dy,dz=ray
    for iy in prange(h):
        np.random.seed(111+iy)
        for ix in range(w):
            org=cam+step*(ix-w*.5)+up*(h*.5-iy);ox,oy,oz=org
            j,dist,u,v=hit(ox,oy,oz,dx,dy,dz,tree,tri,2000.)
            ground=j<0
            if ground:
                dist=-oz/dz; nx,ny,nz=0.,0.,1.;nx0,ny0,nz0=nx,ny,nz
            else:
                n=normal[j];nx0,ny0,nz0=n[9:12]
                nx,ny,nz=n[:3]*(1-u-v)+n[3:6]*u+n[6:9]*v
                length=math.sqrt(nx*nx+ny*ny+nz*nz)+1e-20;nx/=length;ny/=length;nz/=length
            x=ox+dist*dx+.015*nx0;y=oy+dist*dy+.015*ny0;z=oz+dist*dz+.015*nz0
            occ=0.;shadow=0.;nray=samples
            if ground and (mode==1 or abs(x)>380 or y< -500 or y>400):nray=0
            for i in range(nray):
                # cosine distributed diffuse bounce, close contacts weighted most heavily
                a=np.random.random()*6.283185; k=np.random.random()*2-1;r=math.sqrt(1-k*k)
                bx=nx+math.cos(a)*r;by=ny+math.sin(a)*r;bz=nz+k
                inv=1./math.sqrt(bx*bx+by*by+bz*bz+1e-20);bx*=inv;by*=inv;bz*=inv
                radius=125. if ground else 66.
                _,d,_,_=hit(x,y,z,bx,by,bz,tree,tri,radius)
                if not ground and bz<0:d=min(d,-z/bz)
                occ+=(1.-d/radius)**2
                if nx*.45-ny*.64+nz*.78>-.1:
                    ax=.45+np.random.random()*.98-.49;ay=-.64+np.random.random()*.98-.49;az=.78+np.random.random()*.5-.25
                    ll,ds,_,_=hit(x,y,z,ax,ay,az,tree,tri,800.)
                    if ll>=0:shadow+=1. if not ground else max(0.,1.-ds/420.)
            occ/=samples;shadow/=samples
            if ground:
                g=.92-.105*(1.-iy/h)-.045*((ix/w-.5)*2)**2
                if mode==1:g=.925
                light=g*(1.-.74*occ-.26*shadow)
                rr=light*.965;gg=light*.987;bb=light*1.01
            else:
                co=pal[j]; dot=max(0.,-nx*dx-ny*dy-nz*dz)
                key=max(0.,nx*.417-ny*.58+nz*.699); fill=max(0.,nx*.73+ny*.48+nz*.49)
                rim=max(0.,-nx*.78+ny*.4+nz*.47)
                reflx=dx+2*nx*dot;refly=dy+2*ny*dot;reflz=dz+2*nz*dot
                spec=max(0.,reflx*.413-refly*.59+reflz*.693)**14*.086+max(0.,-reflx*.72+refly*.61+reflz*.33)**10*.19+max(0.,reflx*.345+refly*.88+reflz*.32)**18*.11
                spec+=.05*(1-dot)**4
                if co[3]<.8:spec=spec*2.1+.05*(1-dot)**2
                amb=(.42+.11*nz+.17*fill+.36*rim)*(1.-.87*occ)
                main=.69*key*(1.-.9*shadow)*(1.-.28*occ)
                if mode==1:amb+=.17*(1.-occ)
                spec*=1.-.85*occ
                rr=co[0]*(main*1.03+amb*.96)+spec;gg=co[1]*(main+amb)+spec;bb=co[2]*(main*.96+amb*1.06)+spec*1.04
                if mode==2 and co[0]>.99 and co[2]>.6 and nz>.9 and abs(x)<55 and abs(y+161)<55:
                    pleat=.73+.26*abs(math.sin(x*.9));rr*=pleat;gg*=pleat;bb*=pleat
                if mode==2 and abs(co[0]-.0303)<.002 and abs(y+161)<61:
                    grain=.72+np.random.random()*.54;rr*=grain;gg*=grain;bb*=grain
                if co[3]<.8:
                    # Thin tinted shell. Skip the second wall and shade the backdrop.
                    xx=x;yy=y;zz=z;back=.72
                    for b in range(10):
                        jj,dd,_,_=hit(xx+.05*dx,yy+.05*dy,zz+.05*dz,dx,dy,dz,tree,tri,800.)
                        if jj<0:break
                        if pal[jj,3]>.9:
                            back=.055+pal[jj,1]*.52;break
                        xx+=dx*(dd+.05);yy+=dy*(dd+.05);zz+=dz*(dd+.05)
                    mix=.52*dot**.4*(1-occ)
                    rr=rr*(1-mix)+mix*back*.73;gg=gg*(1-mix)+mix*back*.9;bb=bb*(1-mix)+mix*back+spec*.23
            noise=(np.random.random()-.5)*1.4
            for ic,ch in enumerate((rr,gg,bb)):
                if ch>.85:ch=.85+.15*(1-math.exp(-6.666*(ch-.85)))
                img[iy,ix,ic]=min(255.,max(0.,255*max(ch,0.)**.45455+noise))
    return img

def bvh(verts):
    lo=verts.min(1);hi=verts.max(1);mid=(lo+hi)*.5;nodes=[]; order=[]
    def rec(ix):
        low=lo[ix].min(0);high=hi[ix].max(0); key=len(nodes);row=[*(low-1e-5),*(high+1e-5),0,0,0];nodes.append(row)
        if len(ix)<=7:
            row[7]=len(order);order.extend(ix);row[8]=len(order)
        else:
            a=mid[ix];axis=np.argmax(np.ptp(a,axis=0)); k=len(ix)//2; ids=ix[np.argpartition(a[:,axis],k)];rec(ids[:k]);rec(ids[k:])
        row[6]=len(nodes)
    rec(np.arange(len(lo)));return np.array(nodes),np.array(order)

def cut(m,x,step=None):
    obj=mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32))).trim_by_plane([-1,0,0],-x)
    if step is not None:
        obj=obj-mf.Manifold.cube((200,200,300)).translate((step,-234,0))
    if obj.is_empty():return None
    a=obj.to_mesh();return tr.Trimesh(a.vert_properties[:,:3],a.tri_verts)

def prepare(folder,mode):
    scene=tr.load_scene(folder/'assembly.glb');scene.apply_transform(tr.transformations.rotation_matrix(np.pi/2,(1,0,0)))
    verts=[];pal=[];normal=[]; params=json.loads((folder/'src/params.json').read_text())
    for n in scene.graph.nodes_geometry:
        mat,g=scene.graph[n];obj=scene.geometry[g].copy().apply_transform(mat); color=obj.visual.material.baseColorFactor/255.
        isarm=n.startswith(('link_','inlet','bell','REF_tie'))
        if mode==1:
            plane=-params['eccentric'] if isarm else 0.
            obj=cut(obj,plane,-params['eccentric'] if n=='cyclone' else None)
            if obj is None:continue
            color[3]=1.
        if mode==2:
            if n.startswith(('cheek','sole','pod','dash','cup','collar','cyclone','finder','REF_DC','REF_control','REF_dial','REF_pointer','REF_ink','REF_cup')) or isarm:continue
            if n.startswith(('drawer','fascia','pull','REF_thumb','REF_door','REF_media','REF_carbon','REF_HEPA','REF_tray')):
                obj.apply_translation([0,-161,0])
                if n=='REF_carbon':obj.apply_translation([0,0,51])
                if n=='REF_HEPA':obj.apply_translation([0,0,22])
            if n.startswith(('crown','REF_M4')):obj.apply_translation([0,0,46])
            elif n.startswith(('REF_axial','REF_rotor')):obj.apply_translation([0,0,20])
            obj.apply_translation([0,0,-params['deck']])
        xyz=obj.triangles;verts.append(xyz);c=np.tile(color,(len(xyz),1));c[:,:3]**=2.2
        if mode==1:
            mask=np.max(abs(xyz[:,:,0]-plane),axis=1)<.0002
            if n=='cyclone':mask |= np.max(abs(xyz[:,:,0]+params['eccentric']),axis=1)<.0002
            if not n.startswith('REF_'):c[mask,:3]=[.92,.33,.087] if isarm else [.07,.47,.49]
            c[mask,3]=1
        pal.append(c)
        flat=obj.face_normals; smooth=obj.vertex_normals[obj.faces].copy();bad=(smooth*flat[:,None,:]).sum(2)<.95
        smooth[bad]=np.broadcast_to(flat[:,None,:],smooth.shape)[bad];normal.append(np.c_[smooth.reshape(-1,9),flat])
    xyz=np.concatenate(verts);tree,seq=bvh(xyz);raw=xyz.reshape(-1,3)
    tri=np.c_[xyz[:,0],xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]]
    return raw,tree,tri[seq],np.concatenate(pal)[seq],np.concatenate(normal)[seq]

def render(folder,kind,w,samples):
    mode=['hero','section','service'].index(kind);raw,tree,tri,pal,normal=prepare(folder,mode)
    h=int(w*[.75,.8,.75][mode]);az,el=np.deg2rad([(53,16),(89.99,.01),(36,26)][mode]);
    vec=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]);right=np.array([np.cos(az),np.sin(az),0]);up=np.cross(vec,right)
    xx,yy=raw@right,raw@up; unit=max(np.ptp(xx)/w,np.ptp(yy)/h)*1.15
    cam=(xx.max()+xx.min())*.5*right+(yy.max()+yy.min())*.5*up+vec*800
    pixels=trace(w,h,samples,tree,tri,pal,normal,cam,right*unit,up*unit,-vec,mode)
    im=Image.fromarray(pixels)
    if w>=3000:im=im.resize((w//2,h//2),Image.Resampling.LANCZOS)
    (folder/'renders').mkdir(exist_ok=True)
    target=folder/'renders'/(kind+'.png');im.save(target)
    if not mode:im.save(folder/'thumbnail.png')
if __name__=='__main__':render(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
