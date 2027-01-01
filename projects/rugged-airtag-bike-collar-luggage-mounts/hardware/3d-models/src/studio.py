"""CPU product views. Shadows are accumulated from orthographic depth samples.
Usage: python src/studio.py . hero 2400 96
Creative Guild Contributors, 2026 • MIT
"""
from pathlib import Path
import sys,json,math
import numpy as np
from numba import njit
import trimesh as tm
from PIL import Image
import cadquery as cq
import model as M
from release import mesh

@njit(cache=False)
def raster(xyz,faces,depth,idx,ids):
    height,width=depth.shape
    for i in range(len(faces)):
        a,b,c=faces[i]
        x,y,z=xyz[a]; u,v,w=xyz[b]; l,m,n=xyz[c]
        left=max(0,math.ceil(min(x,u,l))); right=min(width-1,math.floor(max(x,u,l)))
        bot=max(0,math.ceil(min(y,v,m))); top=min(height-1,math.floor(max(y,v,m)))
        u-=x;v-=y;w-=z;l-=x;m-=y;n-=z
        det=u*m-v*l
        if abs(det)<1e-9:continue
        for j in range(bot,top+1):
            for k in range(left,right+1):
                s=((k-x)*m-(j-y)*l)/det
                if s< -1e-6 or s>1.000001: continue
                t=((j-y)*u-(k-x)*v)/det
                if t< -1e-6 or s+t>1.000001: continue
                d=z+s*w+t*n
                if d>depth[j,k]:
                    depth[j,k]=d
                    if ids:idx[j,k]=i

@njit(cache=False)
def lighting(buf,idx,depth,normals,trans,shadow,scale,off,weight,cam,viewscale):
    hh,ww=buf.shape; half=shadow.shape[0]/2
    for j in range(hh):
        v=(hh/2-j)/viewscale
        for i in range(ww):
            id=idx[j,i]; nx,ny,nz=normals[id]
            nd=nx*trans[0,2]+ny*trans[1,2]+nz*trans[2,2]
            if nd<0.0001: continue
            u=(i-ww/2)/viewscale; dep=depth[j,i]
            x=u+nx*off; y=v*cam[2]+dep*cam[1]+ny*off; z=v*(-cam[1])+dep*cam[2]+nz*off
            sx=round((x*trans[0,0]+y*trans[1,0]+z*trans[2,0])*scale+half)
            sy=round((x*trans[0,1]+y*trans[1,1]+z*trans[2,1])*scale+half)
            d=x*trans[0,2]+y*trans[1,2]+z*trans[2,2]
            if sx>=0 and sy>=0 and sx<2*half and sy<2*half and shadow[sy,sx]>d+off*0.35:continue
            buf[j,i]+=weight*nd

@njit(cache=False)
def finish(idx,light,norm,cam,colors,mat,noise):
    h,w=light.shape; dst=np.empty((h,w,3),np.uint8)
    for j in range(h):
        for i in range(w):
            id=idx[j,i]; n=norm[id]; shade=light[j,i]; m=mat[id]
            facing=max(0.,n[1]*cam[1]+n[2]*cam[2]); rx=2*n[0]*facing; ry=2*n[1]*facing-cam[1]; rz=2*n[2]*facing-cam[2]
            # Studio strips and microtexture on the printed surfaces.
            rim=math.exp(-((rx+0.67)**2+(ry-0.22)**2+(rz-0.71)**2)*6)
            rim+=0.6*math.exp(-((rx-0.72)**2+(ry-0.36)**2+(rz-0.6)**2)*9)
            if id<0:
                shade=(shade*.89+.11)*(1.01-.135*((i/w-.32)**2+(j/h-.35)**2))
                spec=0.;grain=noise[j,i]*0.35
            else:
                spec=(rim*.10+.15*(1-facing)**4+.005)*min(1.,shade*2)
                grain=noise[j,i]*1.7
                if m==1:
                    spec+=.22*(.45+.55*math.sin(i*.02+j*.013))*shade
                    spec+=.33*math.exp(-(rx-.32)**2*30)*shade
                shade=.025+.98*shade
            if id>=0 and m==1 and n[2]>.99 and rim<.08:
                spec*=0.65
            for k in range(3):
                val=(colors[id,k]*shade+spec)**(1/2.2)*255+grain
                dst[j,i,k]=min(255,max(0,round(val)))
    return dst

def unit(a):return np.asarray(a)/np.linalg.norm(a)

def studio(objects,width,span,alt,samples):
    height=width*3//4; pitch=np.deg2rad(alt); cam=np.array([0.,-np.cos(pitch),np.sin(pitch)])
    materials=[]; colors=[]
    for m,c,s in objects:
        colors.extend([bytes.fromhex(c)]*len(m.faces)); materials.extend([s]*len(m.faces))
    colors.append(bytes.fromhex('EDF2F5')); materials.append(0)
    colors=(np.frombuffer(b''.join(colors),np.uint8).reshape(-1,3)/255.)**2.2
    allmesh=tm.util.concatenate([a for a,c,s in objects]); v=np.array(allmesh.vertices); f=np.array(allmesh.faces)
    normals=np.vstack((allmesh.face_normals,[0.,0.,1.])); scale=width/span
    projection=v@np.array([[1,0,0],[0,-cam[2],cam[1]],[0,cam[1],cam[2]]]); projection[:,:2]*=scale
    projection[:,:2]+=[width/2,height/2]
    idx=np.full((height,width),-1,np.int32); depth=np.zeros_like(idx,dtype=np.float32)
    depth[:]=((height/2-np.arange(height))/scale*cam[1]/cam[2])[:,None]
    raster(projection,f,depth,idx,True)
    light=np.zeros_like(depth); length=int(width*.94); shscale=length/(span*1.12); shade=np.empty((length,length),np.float32)
    directions=[]
    for i in range(samples):
        theta=i*2.3999632; z=(i+.5)/samples; r=(1-z*z)**.5
        directions.append((np.array([r*np.cos(theta),r*np.sin(theta),z]),.86/samples))
    for i in range(samples//2):
        theta=i*2.3999632; r=.57*((i+.5)/(samples//2))**.5
        directions.append((unit([-.68+r*np.cos(theta),.5+r*np.sin(theta),1]),1.51/samples))
    for vec,weight in directions:
        xx=unit(np.cross(vec,[0.,0.,1.])); yy=np.cross(vec,xx); matrix=np.column_stack((xx,yy,vec))
        p=v@matrix; p[:,:2]=p[:,:2]*shscale+length/2; shade.fill(-999.)
        raster(p,f,shade,idx,False)
        lighting(light,idx,depth,normals,matrix,shade,shscale,.94/shscale,weight,cam,scale)
    noise=np.random.default_rng(98).standard_normal(light.shape,dtype=np.float32)
    return Image.fromarray(finish(idx,light,normals,cam,colors,np.array(materials),noise))

def arrange(root,style,p):
    objects=[]; ztop=p['floor']+p['tag_h']+p['axial_gap']+p['lid']
    def add(m,c,x=0,y=0,z=0,metal=0):
        m=m.copy();m.apply_translation([x,y,z]);m.apply_transform(tm.transformations.rotation_matrix(np.deg2rad(angle),[0,0,1]));m.apply_translation([dx,dy,0]);objects.append((m,c,metal))
    def part(role):return tm.load_mesh(root/'parts'/(M.NAMES[k]+'_'+role+'.stl'))
    bolt=cq.Workplane('XY').circle(2.5).extrude(1.2).edges('>Z').fillet(.14)
    bolt=bolt.cut(cq.Workplane('XY',origin=(0,0,.5)).polygon(6,2.3).extrude(1))
    head=mesh(bolt.val()); washer=mesh(M.annulus(p['sleeve_id']/2,(p['sleeve_od']-p['sleeve_id'])/2,0,ztop).edges('>Z').chamfer(.14).val())
    covers=['354251','16AB9E','5D7590','456782']; metal='8B99A8'
    # Display coordinates in mm. Each mount is rigidly posed as a unit.
    poses=[(-63,6,-18),(-10,-37,-12),(66,-9,-18),(5,30,-12)]
    if style=='open':poses=[(-65,1,-12),(-10,-35,-12),(65,-5,-12),(3,27,-12)]
    for k,(dx,dy,angle) in enumerate(poses):
        by=0 if k!=2 else -(p['bag_top']-p['bag_tail'])/2
        add(part('base'),'222F3E' if style=='hero' else '48586B')
        if style=='open' and k!=2:continue
        lid=part('lid')
        if k==0:
            lid.apply_transform(tm.transformations.rotation_matrix(math.pi,[1,0,0]))
            for s in (-1,1):add(washer,metal,0,s*p['cage_pitch']/2,0,1)
        add(lid,covers[k],z=ztop-lid.bounds[1,2])
        if k==2 and style!='open':add(part('shield'),'FFAB33',y=by+p['mask_y'],z=ztop)
        for x,y in M.bolts(k,p):
            if k==2 and y>0 and style=='open':continue
            face=ztop+(p['mask_h'] if k==2 and y>0 else 0.)
            add(head,metal,x,y+by,face-1.45,1)
    return objects

if __name__=='__main__':
    root=Path(sys.argv[1]); style=sys.argv[2]; width=int(sys.argv[3]); samples=int(sys.argv[4]); p=json.loads((root/'src/params.json').read_text())
    objects=arrange(root,style,p)
    img=studio(objects,width,205,53 if style=='hero' else 66,samples)
    path=root/('thumbnail.png' if style=='hero' else 'renders/interiors.png')
    img.save(path);print(path,img.size)
