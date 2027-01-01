"""MIT | CPU product preview from actual GLB. Optional illustrative inserts, paint and OLED.
Usage: python studio.py <release directory> <output.png> [--width 2400] [--view hero|inside|base|back]
"""
import argparse, json, math
from pathlib import Path
import numpy as np
import trimesh as tm
from numba import njit,prange
from PIL import Image, ImageFilter
import cadquery as cq
from model import block,pin,slope,top_z,PARAMS
from release import mesh

# Linear shading of photographic swatches specified in sRGB.
colors=['#334659','#ebeeeb','#152330','#344556','#28edce','#ffaf35','#5a6974','#c7dadf','#d9e7e9','#0c131c','#aebbc2','#f0ffff','#86ffe5','#1b2430','#6a8595']


def complete(root,view,p):
    s=tm.load_scene(root/'assembly.glb')
    tilt=np.deg2rad(p['angle'])
    rot=tm.transformations.rotation_matrix(math.pi/2,[1,0,0])
    for m in s.dump():
        n=m.metadata['name']
        if view=='inside' and n!='tray':continue
        m.apply_transform(rot)
        c=m.triangles_center
        z=(c[:,2]-top_z(p))*np.cos(tilt)-c[:,1]*np.sin(tilt)
        if n=='deck':
            col=np.where(abs(z+p['mark_depth'])<.0003,6,1)
        elif n=='tray':
            col=np.where((abs(c[:,1]+p['depth']/2-p['mark_depth'])<.0003)|(abs(c[:,0]-p['width']/2+p['mark_depth'])<.0003),7,0)
        elif n=='lens':col=2
        elif n.startswith('key_'):col=np.where(abs(z-p['guide_top']-p['key_t']+p['power_cut'])<.0003,8,3)
        else:col=5 if n=='guide_3' else 4
        yield m,col
    if view!='hero':return
    # Recessed purchased connector faces for illustration only. Omitted from manufacturing geometry.
    interface=json.loads((root/'MECHANICAL_INTERFACE.json').read_text())
    for j,q in enumerate(interface['connectors']):
        def port(obj):
            obj=obj.rotate((0,0,0),(1,0,0),90)
            if j>=4:obj=obj.rotate((0,0,0),(0,0,1),90)
            return mesh(obj.translate(tuple(q['center'])).val())
        yield port(block(13,10,-10,-6,1)),9
        if q['interface'].startswith('USB'):
            yield port(block(9.5,3.65,-6,-2.92,1.8).cut(block(8.74,2.94,-7,-2,1.45))),9
            yield port(block(9.5,3.65,-2.92,-2.90,1.8).cut(block(8.74,2.94,-3,-2,1.45))),10
            yield port(block(6.55,.75,-6,-3.05,.33)),14
        else:
            yield port(pin(0,0,9.7,-6,-2.9).cut(pin(0,0,6.1,-7,-2))),13
            yield port(pin(0,0,6.65,-2.91,-2.85).cut(pin(0,0,5.75,-7,-2))),10
            yield port(pin(0,0,6.65,-6,-2.91).cut(pin(0,0,5.75,-7,-2))),9
            yield port(pin(0,0,2.1,-6,-3.35).edges('>Z').fillet(.42)),10
    yield mesh(block(144,46,9,10.6).val()),13
    # Simulated total, not a measurement. Display text belongs to the cover preview only.
    for text,x,y,sz,col in [('38.6',-2.05,0,5.95,11),('W',8.05,-.90,3.0,12)]:
        digits=cq.Workplane('XY').text(text,sz,.03,font='DejaVu Sans',kind='bold',combine=True).translate((p['screen_x']+x,y,.01))
        yield mesh(slope(digits,p,top_z(p)).val()),col
    for i in range(4):
        a=block(4,.48,.01,.04,.19,p['screen_x']-7.5+5*i,-4.52)
        yield mesh(slope(a,p,top_z(p)).val()),5 if i==2 else 12


def tree(objects):
    tri=[];idx=[];nr=[]
    for m,c in objects:
        m.merge_vertices(merge_tex=True,merge_norm=True)
        t=m.triangles.copy()
        tri.append(t);idx.append(np.broadcast_to(c,len(t)))
        # Smooth the tessellated fillets without smoothing over hard edges.
        faces=m.face_normals
        vn=m.vertex_normals[m.faces].copy()
        vn=np.where((np.sum(vn*faces[:,None,:],axis=2)>.975)[:,:,None],vn,faces[:,None,:])
        nr.append(vn)
    t=np.concatenate(tri);centers=t.mean(axis=1);lo=t.min(1);hi=t.max(1)
    nodes=[];order=[]
    def rec(ids):
        low=lo[ids].min(0);high=hi[ids].max(0)
        row=[*low,*high,-1,0,0];nodes.append(row)
        n=len(ids)
        if n<=9:
            row[6]=len(order);row[7]=n;order.extend(ids)
        else:
            axis=np.argmax(np.ptp(centers[ids],axis=0))
            s=ids[np.argpartition(centers[ids,axis],n//2)]
            rec(s[:n//2]);rec(s[n//2:])
        row[8]=len(nodes)
    rec(np.arange(len(t)))
    t[:,1:]-=t[:,:1]
    return np.array(nodes),np.ascontiguousarray(t[order]),np.concatenate(nr)[order],np.concatenate(idx)[order]


@njit(fastmath=True,cache=True)
def ray(nodes,tri,x,y,z,a,b,c,limit,shadow):
    ia=1/(a+1.e-17);ib=1/(b+1.e-17);ic=1/(c+1.e-17)
    node=0;hit=-1;u=0.;v=0.
    while node<len(nodes):
        n=nodes[node]
        x0=(n[0]-x)*ia;x1=(n[3]-x)*ia
        y0=(n[1]-y)*ib;y1=(n[4]-y)*ib
        z0=(n[2]-z)*ic;z1=(n[5]-z)*ic
        if max(0.,min(x0,x1),min(y0,y1),min(z0,z1))>min(limit,max(x0,x1),max(y0,y1),max(z0,z1)):
            node=int(n[8]); continue
        node+=1
        if n[6]<0: continue
        for j in range(int(n[6]),int(n[6]+n[7])):
            e=tri[j,1];f=tri[j,2];o=tri[j,0]
            px=b*f[2]-c*f[1];py=c*f[0]-a*f[2];pz=a*f[1]-b*f[0]
            den=px*e[0]+py*e[1]+pz*e[2]
            if abs(den)<1e-11:continue
            qx=x-o[0];qy=y-o[1];qz=z-o[2]
            uu=(qx*px+qy*py+qz*pz)/den
            if uu<0 or uu>1:continue
            sx=qy*e[2]-qz*e[1];sy=qz*e[0]-qx*e[2];sz=qx*e[1]-qy*e[0]
            vv=(a*sx+b*sy+c*sz)/den
            if vv<0 or uu+vv>1:continue
            t=(f[0]*sx+f[1]*sy+f[2]*sz)/den
            if t>.0001 and t<limit:
                limit=t;hit=j;u=uu;v=vv
                if shadow:return hit,u,v,limit
    return hit,u,v,limit


@njit(parallel=True,fastmath=True,cache=True)
def raster(nodes,t,nr,idx,rgb,cam,horiz,vert,w,h,scale,samples,center):
    out=np.zeros((h,w,4),dtype=np.uint8)
    a,b,c=cam
    for j in prange(h):
        np.random.seed(j+41)
        for i in range(w):
            dx=(i-w*.5)*scale;dy=(h*.5-j)*scale
            x,y,z=center+cam*280+horiz*dx+vert*dy
            hit,u,v,dist=ray(nodes,t,x,y,z,-a,-b,-c,600.,False)
            if hit<0:continue
            mat=idx[hit]
            x-=a*dist;y-=b*dist;z-=c*dist
            nx,ny,nz=nr[hit,0]*(1-u-v)+nr[hit,1]*u+nr[hit,2]*v
            r=1/math.sqrt(nx*nx+ny*ny+nz*nz+1e-15)
            nx*=r;ny*=r;nz*=r
            nv=max(.001,a*nx+b*ny+c*nz)
            rx=2*nv*nx-a;ry=2*nv*ny-b;rz=2*nv*nz-c
            # Cosine-weighted near-field occlusion using an offset uniform sphere.
            ao=0.
            for s in range(samples):
                lz=np.random.random()*2.-1.
                angle=(s+np.random.random())*6.283185/samples
                rr=math.sqrt(1-lz*lz)
                lx=math.cos(angle)*rr+nx;ly=math.sin(angle)*rr+ny;lz+=nz
                inv=1/math.sqrt(lx*lx+ly*ly+lz*lz+1e-20)
                _,_,_,depth=ray(nodes,t,x+.007*nx,y+.007*ny,z+.007*nz,lx*inv,ly*inv,lz*inv,8.,True)
                ao+=min(1.,depth*.125)
            ao=.22+.78*ao/samples
            key=max(0.,-.52*nx-.48*ny+.70*nz)
            rim=max(0.,.24*nx+.77*ny+.59*nz)
            intensity=(.32+.68*key+.31*rim+.05*nz)*ao
            spec=(.15*max(0.,-.55*rx-.52*ry+.65*rz)**14+.23*max(0.,.15*rx+.88*ry+.445*rz)**26+.04*max(0.,rx)**6+.095*(1.-nv)**4)*ao
            if mat==2:
                spec=.014+.036*math.exp(-((x+.55*y+63.)/7.)**2)
                intensity=.65
            if mat==10:spec+=.36*(.5+.5*rz)**4*ao
            if mat in (4,5,11,12):intensity=1.07;spec=.025
            if mat in (6,7,8):intensity=.75+.25*ao;spec=0.
            for channel in range(3):
                val=rgb[mat,channel]*intensity+spec
                out[j,i,channel]=min(255,int(255*max(val,0.)**(1/2.2)+.5))
            out[j,i,3]=255
    return out


def render(root,path,view,width,samples):
    p=PARAMS.copy()
    for src in (root/'params.json',root/'src/params.json'):
        if src.exists():p.update(json.loads(src.read_text()))
    objects=list(complete(root,view,p))
    verts=np.vstack([m.vertices for m,_ in objects])
    params=tree(objects)
    def norm(v):return v/np.linalg.norm(v)
    cam=norm(np.array(dict(hero=[.45,-1.,.88],inside=[.34,-1.,1.9],base=[-.36,-1.,-1.6],back=[-.46,1.,.80])[view]))
    hor=norm(np.cross([0,0,1],cam));up=np.cross(cam,hor)
    w=round(width*1.4);h=round(w*9/16)
    X=verts@hor;Y=verts@up
    center=(X.max()+X.min())/2*hor+(Y.max()+Y.min())/2*up
    scale=max(np.ptp(X)/(.875*w),np.ptp(Y)/(.79*h))
    center-=up*scale*h*.017
    rgb=np.array([list(bytes.fromhex(s[1:])) for s in colors],dtype=float)/255
    pixels=raster(*params,rgb**2.2,cam,hor,up,w,h,scale,samples,center)
    fg=Image.fromarray(pixels)
    yy,xx=np.ogrid[:h,:w]
    bg=(.92+.064*(yy/h)-.014*(xx/w)-.03*((xx/w-.5)**2+(yy/h-.5)**2))[:,:,None]*np.array([236.,243.,250.])
    if view!='base':
        from PIL import ImageDraw
        for length,blur,opacity,shift in [(1.,.95,.42,.18),(1.015,4.6,.31,1.7),(1.08,10.,.22,5.9)]:
            mask=Image.new('L',(w,h));pts=[]
            for x,y,ang in [(71,22,0),(-71,22,90),(-71,-22,180),(71,-22,270)]:
                for theta in np.radians(np.arange(ang,ang+91,5)):
                    q=np.array([(x+7*math.cos(theta))*length+shift,(y+7*math.sin(theta))*length+shift*.5,0])-center
                    pts.append((w/2+q@hor/scale,h/2-q@up/scale))
            ImageDraw.Draw(mask).polygon(pts,fill=255)
            bg*=1.-np.asarray(mask.filter(ImageFilter.GaussianBlur(float(blur/scale))))[:,:,None]*opacity/255.
    img=Image.fromarray(np.uint8(bg));img.paste(fg,(0,0),fg)
    img.resize((width,round(width*9/16)),Image.Resampling.LANCZOS).save(path)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('root',type=Path);ap.add_argument('png',type=Path)
    ap.add_argument('--width',type=int,default=2400);ap.add_argument('--samples',type=int,default=12)
    ap.add_argument('--view',default='hero',choices=['hero','inside','base','back']);args=ap.parse_args()
    render(args.root,args.png,args.view,args.width,args.samples)
