"""Offline orthographic studio renders. Usage: python src/studio.py OUTPUT hero 2400 100
Sample caps, spindle pin, O-ring and sample switches are props for scale only.
"""
from pathlib import Path
import os,sys,json
import numpy as np
import trimesh as tm
import cadquery as cq
from numba import njit
from PIL import Image,ImageFilter
from model import box,cyl,grid

folder=Path(sys.argv[1]); view=sys.argv[2]; width=int(sys.argv[3]); count=int(sys.argv[4])
p=json.loads((folder/'src/params.json').read_text()); cfg=json.loads((folder/'cad-check.json').read_text())['parts']

def unit(v): return np.array(v)/np.linalg.norm(v)
def basis(v):
    v=unit(v); a=unit(np.cross([0,0,1],v)); return np.array([a,np.cross(v,a),v])

@njit(cache=True)
def draw(v,f,z,idx,write):
    h,w=z.shape
    for k in range(len(f)):
        i,j,l=f[k]; ax,ay,az=v[i]; bx,by,bz=v[j]; cx,cy,cz=v[l]
        ux,uy,uz=bx-ax,by-ay,bz-az; vx,vy,vz=cx-ax,cy-ay,cz-az
        A=ux*vy-uy*vx
        if A<=1e-9: continue
        x0=max(0,int(np.ceil(min(ax,bx,cx)))); x1=min(w,int(max(ax,bx,cx))+1)
        for y in range(max(0,int(np.ceil(min(ay,by,cy)))),min(h,int(max(ay,by,cy))+1)):
            m=(y-ay)*vx; n=(y-ay)*ux
            for x in range(x0,x1):
                s=((x-ax)*vy-m)/A; t=(n-(x-ax)*uy)/A
                if s>=-1e-6 and t>=-1e-6 and s+t<=1.000001:
                    d=az+s*uz+t*vz
                    if d>z[y,x]:
                        z[y,x]=d
                        if write:idx[y,x]=k

@njit(cache=True,fastmath=True)
def accumulate(index,depth,sm,mat,energy,c,center,scale,bias):
    h,w=index.shape; q=sm.shape[0]; o=q/2
    for y in range(h):
        for x in range(w):
            i=index[y,x]; e=energy[i]
            if e<=0: continue
            a=x-w/2; b=y-h/2; d=depth[y,x]
            u=a*mat[0,0]+b*mat[0,1]+d*mat[0,2]+o
            v=a*mat[1,0]+b*mat[1,1]+d*mat[1,2]+o
            r=int(u+.5);s=int(v+.5)
            if 0<=r<q and 0<=s<q:
                diff=sm[s,r]-(a*mat[2,0]+b*mat[2,1]+d*mat[2,2])
                if diff>bias[i]:continue
            c[y,x]+=e

def cad(obj):
    v,f=obj.val().tessellate(.025,.18);return tm.Trimesh([i.toTuple() for i in v],f,process=False)
def rgb(color):return (np.array(list(bytes.fromhex(color[1:])))/255.)**2.2
objects=[];colors=[]
def add(obj,color,shift=(0,0,0),paint=None):
    m=obj.copy() if isinstance(obj,tm.Trimesh) else cad(obj)
    m.apply_translation(shift); objects.append(m)
    arr=np.tile(rgb(color),(len(m.faces),1))
    if paint is not None: arr[paint(m.triangles_center)]=rgb('#233D4F')
    colors.append(arr)

def keycap():
    def loop(sw,z,r):
        return box(0,0,z-1,sw,sw,1,r).faces('>Z').wires().val()
    shell=cq.Workplane(obj=cq.Solid.makeLoft([loop(18,0,1.8),loop(14.8,7.8,2.4)],ruled=True))
    dish=cq.Workplane('XY',origin=(0,0,54.2)).sphere(47.)
    shell=shell.cut(dish).edges('>Z').fillet(.7)
    return cad(shell)

def stem():
    return cad(box(0,0,0,5.5,5.5,1.5,.35).union(box(0,0,1,4,1.2,4)).union(box(0,0,1,1.2,4,4)))

def load():
    scene=tm.load(folder/'assembly.glb'); R=tm.transformations.rotation_matrix(np.pi/2,[1,0,0])
    for n,m in scene.geometry.items():
        m.apply_transform(R); shift=(0,0,0); paint=None
        if view=='press' and n.endswith('_arm'):
            m.apply_transform(tm.transformations.rotation_matrix(np.radians(81),[1,0,0],[0,p['pivot_y'],p['height']+p['contact']+p['arm_h']/2]))
        if view=='dies' and n not in ('mx','box'):continue
        if view=='index' and n not in ('dial','pawl','collet'):continue
        if view=='index' and n in ('dial','collet'): shift=(0,0,10 if n=='dial' else 17)
        if view=='dock' and n in ('tester','tester_plate'):shift=(0,0,22)
        if n=='deck':paint=lambda v:(np.abs(v[:,1]-p['engrave'])<.001)&(v[:,2]>8)&(v[:,2]<20)
        if n.endswith('_arm') and view!='press':paint=lambda v: (np.abs(v[:,2]-(p['height']+p['contact']+p['arm_h']-p['engrave']))<.001)&(v[:,1]<114)
        add(m,cfg[n]['color'],shift,paint)
    if view not in ('index','dies'):
        pin=cq.Workplane('YZ',origin=(123,p['pivot_y'],p['height']+p['contact']+p['arm_h']/2)).circle(1.5).extrude(56)
        add(pin,'#9CA7B1')
    if view in ('hero','dock'):
        cap=keycap(); s=stem(); sub=cad(box(0,0,0,15.5,15.5,1.2,.65).union(box(0,0,1.2,13.4,13.4,3,.75)))
        palette=['#15A59E','#7CE3CF','#FFAD3C','#F9F6EB','#F8F3E9','#79DCC9','#2F475C','#FCF8EC','#1DA9A1']
        for i,(x,y) in enumerate(grid(p,True)):
            z=p['height']-p['dock']+p['test_h']+(22 if view=='dock' else 0)
            add(sub,'#374858',(x,y,z));add(cap,palette[i],(x,y,z+4.2))
        if view=='hero':
            lower=cad(box(0,0,0,15.5,15.5,2.,.7).cut(box(0,0,.2,13.2,13.2,3.,.5)).union(cyl(0,0,0,2.3,1.8)))
            path=cq.Wire.makeHelix(1.2,5.3,1.95)
            spring=cad(cq.Workplane('XZ',origin=(1.95,0,0)).circle(.20).sweep(path,isFrenet=True))
            for j in [18,19,20,12,13]:
                x,y=grid(p)[j];z=p['height']
                if j in (18,19,12):
                    add(sub,'#40586A',(x,y,z));add(s,'#FFA941' if j==18 else '#66E3C6',(x,y,z+4.2))
                else:
                    add(lower,'#A5B6BF',(x,y,z));add(spring,'#E1AF62',(x,y,z+1.9))
        if view=='dock':
            for i in (-1,1):
                for z in (17.925,42.075): add(cyl(p['test_x']+i*p['test_mag'],p['test_y'],z,3.,2.),'#8596A2')
    if view in ('hero','index','press'):
        z=p['height']+p['wheel_h']+p['finger_h']-p['band_drop']+(17 if view=='index' else 0)
        add(cq.Workplane(obj=cq.Solid.makeTorus(4.3,.55,(p['wheel_x'],p['wheel_y'],z))),'#273543')

views={'hero':([.43,-1.,1.07],[90,63,21],237,4/3,'thumbnail.png'),
       'plain':([-.32,-1,1.45],[90,63,21],229,4/3,'renders/empty.png'),
       'press':([.47,1,1.18],[150,99,49],129,4/3,'renders/press.png'),
       'dies':([.41,-1,.86],[151,100,26],60,4/3,'renders/dies.png'),
       'dock':([.68,-1,.75],[145,42,44],137,4/3,'renders/dock.png'),
       'index':([.43,1,.47],[114,105,42],82,4/3,'renders/index.png')}

def render():
    eye,center,span,aspect,out=views[view];cam=basis(eye); h=round(width/aspect);scale=width/span
    load(); base={'index':22.35,'dies':22.35}.get(view,-.05)
    add(tm.creation.box((1500,1500,1.)),'#DDE5EB',(0,0,base-.5))
    mesh=tm.util.concatenate(objects); colors0=np.concatenate(colors); verts=np.ascontiguousarray(mesh.vertices-center); faces=np.ascontiguousarray(mesh.faces)
    normals=np.ascontiguousarray(mesh.face_normals); depth=np.full((h,width),-1e5,'f');idx=np.full((h,width),-1,'i'); direct=np.zeros_like(depth)
    def project(mat,fac,w,h):return np.ascontiguousarray(verts@(mat.T*fac)+[w/2,h/2,0])
    draw(project(cam,scale,width,h),faces,depth,idx,True)
    assert idx.min()>=0
    size=2048 if width<1700 else 3072;ss=size/(span*1.54);sm=np.empty((size,size),'f')
    rng=np.random.default_rng(13);sun=unit([-.65,-.72,1.38]); glossy=np.zeros(len(normals)); gain=0.
    for j in range(count):
        # A broad key and hemisphere fill, stratified for repeatable shadows.
        z=(j+.5)/count;phi=j*2.399963
        v=unit([np.cos(phi)*np.sqrt(1-z*z),np.sin(phi)*np.sqrt(1-z*z),z]); weight=.64
        if j%2==1:
            v=unit(sun+.42*(basis(sun)[:2].T@np.array([np.cos(phi),np.sin(phi)]))*np.sqrt(z));weight=.92
        mat=basis(v); sm.fill(-1e5);draw(project(mat,ss,size,size),faces,sm,idx,False)
        cosine=normals@v;energy=np.maximum(0,cosine)*weight
        bias=np.minimum(4.,.9/np.maximum(.01,cosine))+.08
        gain+=weight*v[2];glossy+=np.maximum(0,normals@unit(v+cam[2]))**30*weight
        accumulate(idx,depth,sm,mat@cam.T*(ss/scale),energy,direct,0.,0.,bias)
    direct/=gain; glossy/=gain
    # Blue diffuse bounce below the horizon, softened highlights at the bevels.
    lit=colors0[idx].astype('f'); sheen=(.045*glossy+.06*(1-np.clip(normals@cam[2],0,1))**4).astype('f')
    lit*=((.14+.88*direct)[:,:,None]);lit+=((.2+direct)*sheen[idx])[:,:,None]
    lit+=rng.normal(0,.0016,(h,width,1)).astype('f')
    img=Image.fromarray(np.rint(np.clip(lit,0,1)**(1/2.2)*255).astype('uint8')[::-1])
    if width>1600: img=img.resize((width*3//4,h*3//4),Image.Resampling.LANCZOS)
    img=img.filter(ImageFilter.UnsharpMask(radius=1.15,percent=35,threshold=3));img.save(folder/out)
    print(out,img.size)
if __name__=='__main__': render()
