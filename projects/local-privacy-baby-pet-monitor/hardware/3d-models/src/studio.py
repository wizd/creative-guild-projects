"""Soft-box illustration from the GLB. Added lens and IR domes depict bought parts only.
Usage: cadpython studio.py path/to/build path/to/output 1440
MIT • Creative Guild Contributors, 2026
"""
import sys,json,math
from pathlib import Path
import numpy as np
import trimesh as tm
from numba import njit
from PIL import Image, ImageFilter

root=Path(sys.argv[1]); out=Path(sys.argv[2]); size=int(sys.argv[3]); (out/'renders').mkdir(exist_ok=True,parents=True)
p=json.loads((root/'params.json').read_text()); h=p['height']-p['ball_r']; face=-p['face_at']-p['back_t']-p['mask_t']
def norm(v): return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def axes(n):
    n=norm(np.array(n)); u=norm(np.cross([0,0,1],n)); return np.array([u,np.cross(n,u),n])

@njit(cache=True)
def raster(points,w,ht,shading):
    buf=np.full((ht,w),-1.e6,np.float32); ids=np.full((ht,w),-1,np.int32)
    for j in range(len(points)):
        a,b,c=points[j]; dx1=b[0]-a[0]; dx2=c[0]-a[0];dy1=b[1]-a[1];dy2=c[1]-a[1]
        det=dx1*dy2-dx2*dy1
        if det<1.e-8: continue
        for y in range(max(0,math.ceil(min(a[1],b[1],c[1]))),min(ht,math.floor(max(a[1],b[1],c[1]))+1)):
            for x in range(max(0,math.ceil(min(a[0],b[0],c[0]))),min(w,math.floor(max(a[0],b[0],c[0]))+1)):
                s=((x-a[0])*dy2-(y-a[1])*dx2)/det
                t=(-(x-a[0])*dy1+(y-a[1])*dx1)/det
                if s>=-1e-6 and t>=-1e-6 and s+t<=1.000001:
                    z=a[2]+s*(b[2]-a[2])+t*(c[2]-a[2])
                    if z>buf[y,x]:
                        buf[y,x]=z
                        if shading: ids[y,x]=j
    return buf,ids

@njit(cache=True,fastmath=True)
def illuminate(points,norms,basis,pix,shadow,accum,energy):
    res=len(shadow)
    for i in range(len(points)):
        nx,ny,nz=norms[i]; dot=nx*basis[2,0]+ny*basis[2,1]+nz*basis[2,2]
        if dot<=0: continue
        ox,oy,oz=points[i]; x=ox+.14*nx; y=oy+.14*ny; z=oz+.14*nz
        u=int(.5+res/2+pix*(x*basis[0,0]+y*basis[0,1]+z*basis[0,2]));v=int(.5+res/2+pix*(x*basis[1,0]+y*basis[1,1]+z*basis[1,2]))
        dz=shadow[v,u]-(x*basis[2,0]+y*basis[2,1]+z*basis[2,2])
        accum[i]+=energy*dot*(1. if dz<.015 else .028)

def scene(closed):
    objects=tm.load(root/'assembly.glb').geometry
    for name,g in objects.items():
        g.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        if name=='shutter' and closed:g.apply_translation([-p['slide'],0,0])
    def optic(name,r,y0,y1,x=0,z=h):
        objects[name]=tm.creation.cylinder(radius=r,segment=[[x,y0,z],[x,y1,z]],sections=128)
    def dome(name,r,d,y,x,z):
        g=tm.creation.icosphere(subdivisions=4);g.apply_scale([r,d,r]);g.apply_translation([x,y,z]);objects[name]=g
    optic('body',6,-21.42,-13.8);optic('trim',5.6,-21.5,-21.42);optic('inner',5.18,-21.53,-21.5)
    dome('glass',4.78,1.12,-21.46,0,h)
    for i in (-1,1):
        for j in (-1,1):
            x=i*p['ir_x']; z=h+j*p['ir_z']; name=str(i)+str(j)
            optic('ir'+name,2.5,face+.85,face+6,x,z); dome('led'+name,2.48,.79,face+.86,x,z)
    return objects

palette={'grip':'407971','base':'F7ECD9','cap':'F7ECD9','halo':'FFE9A0','pebble':'FFF6E3',
         'turntable':'85BCB2','trunnion':'F89369','right':'8CC8BA','left':'8CC8BA','carrier':'13232D',
         'mask':'1C3444','shutter':'FF8C57','trim':'85A7AD','glass':'0A1926','inner':'141D29','body':'1B2530'}

def photo(w,ht,az,el,scale,center,closed,nlights):
    objects=scene(closed); triangles=[]; normals=[]; tags=[]; colors=[]
    for k,(name,g) in enumerate(objects.items()):
        c=palette.get(name,'384050' if name.startswith('led') else '131721')
        colors.append((np.array(list(bytes.fromhex(c)))/255.)**2.2)
        tri=g.triangles.copy();tri[:,:,-1]-=52;triangles.append(tri)
        vn=g.vertex_normals[g.faces];fn=g.face_normals[:,None,:];vn=np.where((vn*fn).sum(axis=-1,keepdims=True)>.925,vn,fn)
        normals.append(vn);tags.extend([k]*len(tri))
    tri=np.vstack(triangles); vn=np.vstack(normals); tags=np.array(tags); colors=np.array(colors)
    az,el=np.radians([az,el]); basis=axes([np.sin(az),-np.cos(az),np.tan(el)]); eye=basis[2]
    pix=ht/scale; ctr=np.array(center)-[0,0,52]
    pts=(tri-ctr)@basis.T*[pix,pix,1]+[w/2,ht/2,0]
    buf,ids=raster(pts,w,ht,True); del pts
    iy,ix=np.where(ids>=0); idx=ids[iy,ix]; tag=tags[idx]; del ids
    pos=(np.stack([(ix-w/2)/pix,(iy-ht/2)/pix,buf[iy,ix]],axis=1)@basis+ctr)
    bary=tm.triangles.points_to_barycentric(tri[idx],pos)
    n=norm(np.einsum('ijk,ij->ik',vn[idx],bary)).astype('f'); del vn,bary
    L=np.zeros(len(idx),'f'); res=1090; pp=res/141
    # Nearly uniform spherical quadrature. Broad key from the upper left, narrower edge light, floor bounce.
    dirs=[]; weights=[]
    for j in range(nlights):
        z=1-2*(j+.5)/nlights;t=j*2.399963;rho=np.sqrt(1-z*z);d=np.array([rho*np.cos(t),rho*np.sin(t),z]);dirs.append(d)
        weights.append((.25+.15*z+2.45*max(0,d@norm(np.array([-.56,-.72,.91])))**7+2.5*max(0,d@norm(np.array([.45,.65,.62])))**12+.55*max(0,d@norm(np.array([1.,-.6,.3])))**4)*4/nlights)
    pos=pos.astype('f')
    for d,en in zip(dirs,weights):
        B=axes(d); shadow,_=raster(tri@B.T*[pp,pp,1]+[res/2,res/2,0],res,res,False)
        illuminate(pos,n,B,pp,shadow,L,en)
    from scipy.ndimage import gaussian_filter
    for name in ['turntable','left','right','pebble','base']:
        pick=np.where(tag==list(objects).index(name))[0]
        if len(pick)==0:continue
        u,v=iy[pick],ix[pick]; u=u-u.min(); v=v-v.min(); field=np.zeros((u.max()+1,v.max()+1),dtype='f')
        field[u,v]=L[pick]; smooth=gaussian_filter(field,pix*.51)[u,v]; field[u,v]=1
        mix=np.where((pos[pick,1]>21)&(pos[pick,2]<-30) | (pos[pick,2]>48),.04,.88)
        L[pick]=(1-mix)*L[pick]+mix*smooth/gaussian_filter(field,pix*.51)[u,v]
    L=np.where(L<.8,L,.8+(L-.8)*.51)
    col=colors[tag]*(.065+L[:,None]*1.09);view=(n@eye).clip(0,1);refl=2*n*view[:,None]-eye
    def shine(direction,k):return (np.maximum(0,refl@norm(np.array(direction)))**k)
    key=shine([-.8,-.62,1.1],7);rim=shine([.38,.85,.8],16);fill=shine([1.,-.65,.4],12)
    names=list(objects);sel=lambda s:tag==names.index(s)
    fres=(1-view)**3
    col+=(.031*key+.042*fill+.095*rim+.075*fres)[:,None]*L[:,None]
    mask=sel('mask'); col[mask]+=(.029*key[mask]+.013*(n[mask,2]+1)+.012*(pos[mask,2]-18)/26)[:,None]*np.array([.56,.72,.92])
    halo=sel('halo'); col[halo]=[1.14,.77,.34]+.39*np.cos((pos[halo,2:3]+27.75)*.86)*np.array([.52,.58,.86])
    spill=np.exp(-np.abs(pos[:,2]+27.75)/1.7); col[~halo]+=spill[~halo,None]*[.24,.10,.033]
    for tagid,name in enumerate(objects):
        if not (name=='glass' or name.startswith('led')):continue
        q=tag==tagid
        if not q.any():continue
        c=objects[name].bounds.mean(axis=0);cx=c[0];cy=c[2]-52
        x=pos[q,0]-cx;y=pos[q,2]-cy;r=4.78 if name=='glass' else 2.48
        x/=r; y/=r;rad=np.hypot(x,y); pupil=np.exp(-((rad-.79)/.105)**2);inner=np.exp(-((rad-.5)/.037)**2)
        spec=np.exp(-((x+.25)**2/.095+(y-.45)**2/.028))+.23*np.exp(-((x-.35)**2/.26+(y+.56)**2/.024))
        if name=='glass':
            col[q]=np.array([.003,.006,.017])+pupil[:,None]*[.009,.054,.097]+inner[:,None]*[.055,.024,.067]+spec[:,None]*[.27,.47,.68]
            col[q]+=(np.exp(-((x+.33)**2+(y-.36)**2)/.006))[:,None]*[.91,.91,.94]
        else:col[q]=[.021,.025,.045]+.046*pupil[:,None]+spec[:,None]*[.32,.37,.48]+(y[:,None]+1)*[.012,.017,.019]
    xx=(np.arange(w,dtype='f')[None,:]-w/2)/pix; yy=(np.arange(ht,dtype='f')[:,None]-ht/2)/pix
    rad2=(xx/scale)**2+(yy/scale)**2
    bg=(.5+yy/scale)[:,:,None]*np.array([-.211,.013,.047],dtype='f')+np.array([.99,.887,.805],dtype='f')-.062*rad2[:,:,None]
    if scale>100:
        y0=-(52+ctr[2])*np.cos(el);rr=np.hypot(xx,(yy-y0)/np.sin(el));sh=np.exp(-np.maximum(0,rr-30)/5.6)*.34
        sh+=np.exp(-((xx-8)/41)**2-((yy-y0-1)/10)**2)*.17+np.exp(-((xx-20)/54)**2-((yy-y0-6)/15)**2)*.093
        bg*=1-sh[:,:,None]
    bg[iy,ix]=col; del col
    img=Image.fromarray(np.uint8(255*np.clip(bg[::-1],0,1)**(1/2.2)))
    if halo.any():
        a=np.zeros((ht,w),np.uint8); a[iy[halo],ix[halo]]=255
        bloom=Image.fromarray(a[::-1]).filter(ImageFilter.GaussianBlur(radius=pix*1.7))
        img=Image.composite(Image.new('RGB',img.size,(255,236,180)),img,bloom.point(lambda v: int(v*.37)))
    return img

if __name__=='__main__':
    im=photo(size*4//3,size,26,13,132,[0,0,50],False,320)
    if size>1440: im=im.resize((1920,1440),Image.Resampling.LANCZOS)
    im.save(out/'thumbnail.png');print('cover',im.size,flush=True)
    side=size//2
    comp=Image.new('RGB',(side*2+6,side),'#fffaf3')
    for i in range(2):comp.paste(photo(side,side,0,0,60,[0,0,h],bool(i),100),((side+6)*i,0))
    comp.save(out/'renders'/'privacy.png')
    photo(1200,1200,153,18,135,[0,0,51],False,152).save(out/'renders'/'rear.png')
