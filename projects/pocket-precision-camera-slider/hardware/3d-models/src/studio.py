"""Orthographic product rendering. CPU rasterization, sampled sky and softboxes."""
import sys, math
from pathlib import Path
import numpy as np
import trimesh as tm
from numba import njit,prange
from PIL import Image
from scipy.ndimage import gaussian_filter
from verify import read

@njit(cache=True)
def raster(proj,faces,depth,ids):
    h,w=depth.shape
    for i in range(len(faces)):
        a,b,c=faces[i]; x,y,z=proj[a]; bx,by,bz=proj[b]; cx,cy,cz=proj[c]
        xmin=max(0,math.ceil(min(x,bx,cx)));xmax=min(w-1,math.floor(max(x,bx,cx)))
        ymin=max(0,math.ceil(min(y,by,cy)));ymax=min(h-1,math.floor(max(y,by,cy)))
        dx=bx-x;dy=by-y; ex=cx-x;ey=cy-y; det=dx*ey-ex*dy
        if det>=-1e-10:continue
        for v in range(ymin,ymax+1):
            for u in range(xmin,xmax+1):
                f=((u-x)*ey-(v-y)*ex)/det;g=((v-y)*dx-(u-x)*dy)/det
                if f>=-1e-7 and g>=-1e-7 and f+g<=1.0000001:
                    d=z+f*(bz-z)+g*(cz-z)
                    if d>depth[v,u]:
                        depth[v,u]=d
                        if ids.shape[0]>1:ids[v,u]=i

@njit(parallel=True,cache=True,fastmath=True)
def shade(points,ids,norm,light,proj,depth,fac,buf,bias,ratio):
    half=depth.shape[0]*.5
    for i in prange(len(points)):
        k=ids[i]; x,y,z=points[i]; a,b,c=norm[k]; ct=a*light[0]+b*light[1]+c*light[2]
        if ct<=0:continue
        u=int(x*proj[0,0]+y*proj[0,1]+z*proj[0,2]+half+.5)
        v=int(x*proj[1,0]+y*proj[1,1]+z*proj[1,2]+half+.5)
        nd=x*light[0]+y*light[1]+z*light[2]
        if u>=0 and v>=0 and u<depth.shape[1] and v<depth.shape[0]:
            delta=depth[v,u]-nd
            if delta>bias*(1.0+.85/ct):
                if ratio==0:continue
                ct*=ratio*(delta/(delta+30.))
        buf[i,0]+=ct*fac[0];buf[i,1]+=ct*fac[1];buf[i,2]+=ct*fac[2]

def unit(v):return np.array(v)/np.linalg.norm(v)
def camera(v):
    n=unit(v);right=unit(np.cross([0,0,1],n));return np.array([right,np.cross(right,n),n])

def group(k):
    for g,names in enumerate([['rail','rail_B','ref_tripod','ref_bumper','ref_anchor_insert','ref_joint_insert'],['beam','foot','ref_anchor','ref_leg_insert','ref_stud','ref_rubber'],['sled','ref_lining','ref_camera','ref_jaw_insert'],['jaw','ref_draw'],['pinion','ref_axle','ref_lower_thrust'],['dial','ref_dial_washer','ref_drag','ref_locknut'],['cradle','ref_cushion0','ref_clamp_insert'],['crown','thumb','ref_rod','ref_clamp_screw','ref_cushion1'],['bridge','ref_joint']]):
        if any(k.startswith(n) for n in names):return g
    raise ValueError(k)

def render(src,dest,w,h,view=(.66,-1,.49),samples=60,padding=.9,mode='hero',crop=None):
    ms=read(src); allm=[];colors=[];metal=[];cam=camera(view)
    for key,m in ms.items():
        g=group(key)
        if mode=='join' and g not in [0,8]:continue
        if mode=='drive' and g not in [0,2,3,4,5]:continue
        if mode=='explode':
            dx,dy,dz=[(0,0,0),(0,0,-20),(0,0,27),(32,0,27),(0,-30,6),(0,-30,45),(0,0,51),(0,0,78)][g]
            m.apply_translation((dx,dy,dz))
        if mode=='join' and g==8:m.apply_translation([0,0,-16])
        color=m.visual.material.baseColorFactor[:3]/255
        c=np.tile(color,(len(m.faces),1));x,y,z=m.triangles_center.T
        if key.startswith('rail'):
            c[(np.isclose(y,-21.45,atol=.001)|np.isclose(y,-21.54,atol=.001))&(z>7.5)]=[.88,.96,1]
        if key=='cradle': c[np.isclose(y,-16.35,atol=.001)]=[.08,.23,.3]
        if key=='dial':c[np.isclose(z,38.7,atol=.001)]=[.31,.095,.04]
        if key=='sled':c[np.isclose(y,-19.45,atol=.001)]=[1,.93,.74]
        colors.append(c);metal.append(np.full(len(m.faces),key.startswith('ref') and tuple(m.visual.material.baseColorFactor[:3]) in [(158,171,184),(222,170,87)]));allm.append(m)
    obj=tm.util.concatenate(allm); vert=obj.vertices.copy();faces=obj.faces.copy(); col=np.vstack(colors)**2.2;metal=np.concatenate(metal); norm=obj.face_normals.copy()
    orig=vert@cam.T; mid=(orig.max(axis=0)+orig.min(axis=0))/2; span=orig.max(axis=0)-orig.min(axis=0)
    sc=min(w/span[0],h/span[1])*padding; cen=mid@cam
    if crop:cen=np.array(crop[0]);sc=w/crop[1]
    vert-=cen; norm=np.vstack([norm,[0,0,1]]).astype('float32'); proj=(vert@cam.T)*[sc,sc,1]+[w/2,h/2,0]
    ids=np.full((h,w),-1,'int32');depth=np.full((h,w),-1e6,'float32');raster(proj,faces,depth,ids)
    canvas=np.ones((h,w,3),'float32'); yy,xx=np.mgrid[:h,:w].astype('float32');shadebg=1-.045*(xx/w)-.05*(yy/h)
    bg=shadebg[:,:,None]*np.array([.976,.986,1.0],'float32'); canvas[:]=bg
    ground=mode=='hero'; valid=(ids!=-1)
    if ground:
        floor=vert[:,2].min(); depth[~valid]=((floor-((yy[~valid]-h/2)/sc)*cam[1,2])/cam[2,2]); valid|=(yy>h*.36)
    ix=ids[valid]; local=np.column_stack([(xx[valid]-w/2)/sc,(yy[valid]-h/2)/sc,depth[valid]])
    pos=(local@cam).astype('float32'); nx=norm[ix]; bgmask=ix==-1
    lighting=np.zeros_like(pos); ids_floor=(ids==-1);del local,xx,yy,depth,ids
    N=int(min(3000,max(1200,w*1.45))); empty=np.zeros((1,1),'int32');sh=np.empty((N,N),'float32'); rr=np.linalg.norm(vert,axis=1).max(); sf=(N*.49)/rr
    def light(v,clr,ratio):
        mat=camera(v);mat[:2]*=sf; vs=vert@mat.T;vs[:,:2]+=N/2;sh.fill(-1e6);raster(vs,faces,sh,empty)
        shade(pos,ix,norm,mat[2].astype('float32'),mat.astype('float32'),sh,np.array(clr,'float32'),lighting,.64/sf,ratio)
    for i in range(samples):
        z=(i+.5)/samples;phi=2.39996323*i;rr0=np.sqrt(1-z*z);v=[rr0*np.cos(phi),rr0*np.sin(phi),z]
        light(v,np.array([.81,.91,1.03])*1.15/samples,.57)
    for axis,r,clr,nn in [((-.65,-.75,1.32),.58,[.82,.775,.70],samples//2),((.95,.36,.62),.5,[.46,.49,.51],samples//4)]:
        orient=camera(axis)
        for i in range(nn):
            phi=2.39996323*i;rr0=r*np.sqrt((i+.5)/nn);v=unit(np.array([rr0*np.cos(phi),rr0*np.sin(phi),1])@orient)
            light(v,np.array(clr)/nn,.02)
    mask=~bgmask; nn=nx[mask]; diff=lighting[mask]; albedo=col[ix[mask]].astype('float32'); met=metal[ix[mask]][:,None]
    towards=(nn@cam[2]).clip(0,1)[:,None];reflect=2*nn*towards-cam[2];rx,ry,rz=reflect.T
    rim=np.minimum(1,(1-towards)**3);spec=(.026+.075*rim)*(.24+diff)
    band=(.42*np.exp(-((rx+.47)/.20)**2)+.6*np.exp(-((ry+.52)/.18)**2)+.52*np.exp(-((rz-.67)/.19)**2))[:,None]
    lightval=(.062+diff+.041*(1-nn[:,2,None])); color=albedo*lightval+spec*(.1+band*1.2)+rim*.026
    color=np.where(met,albedo*(.09+band*1.48+np.maximum(0,rz[:,None])*.43)*(.24+diff),color)
    color=np.maximum(0,color);color=np.where(color>.76,.76+.24*(1-np.exp(-np.maximum(0,color-.76)/.32)),color)**(1/2.2)
    res=canvas[valid];res[mask]=color
    if ground:
        v=lighting[bgmask];weight=np.clip(1-(v.mean(axis=1)-.08)/1.15,0,1)
        taper=np.minimum(1,np.maximum(0,(pos[bgmask,1]-40)*.008))
        shadow=np.zeros((h,w),np.float32); floor=valid&(ids_floor); shadow[floor]=weight*(1-taper)
        shadow=gaussian_filter(shadow,sc*1.55)
        res[bgmask]*=(1-.51*shadow[floor,None])
    canvas[valid]=res
    img=Image.fromarray(np.uint8(np.clip(canvas*255+.5,0,255)));img.save(dest)
    print(dest,cen,sc,flush=True)
if __name__=='__main__':
    render(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),int(sys.argv[3])*3//4,samples=int(sys.argv[4]))
