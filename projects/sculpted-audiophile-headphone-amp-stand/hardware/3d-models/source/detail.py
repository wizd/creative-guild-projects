# SPDX-License-Identifier: MIT
# Optional editable demonstration. Cable is 2,000 mm between strain reliefs.
# Seven turns about extended D01, D02. Cable XY pitch and cap heights follow
# measured hook geometry. Tangent leads join the plug reliefs at their axes.
import bpy, math,sys,numpy as np
from mathutils import Vector, Matrix
from pathlib import Path
s=bpy.context.scene;coll=bpy.data.collections.new('04    /    DEMO ONLY    •    2 m AUX');s.collection.children.link(coll)
for o in list(s.objects):
    if o.name.startswith(('D01','D02')):o.location.y+=.018
pi=math.pi;r=11.6;z1=189-math.sqrt((r-1.06)**2-16);z0=262-z1;turn=2*(z1-z0)+2*pi*r
coords=[]
for i in range(7*320+1):
    t=i/320;d=(t*turn+116-z0)%turn
    if d<z1-z0:x=-r;z=z0+d
    elif d<z1-z0+pi*r:
        a=(d-z1+z0)/r;x=-r*math.cos(a);z=z1+r*math.sin(a)
    elif d<2*(z1-z0)+pi*r:x=r;z=z1-(d-z1+z0-pi*r)
    else:
        a=(d-2*(z1-z0)-pi*r)/r;x=r*math.cos(a);z=z0-r*math.sin(a)
    coords.append([-28+x,49.46+2.18*t,z])
a=np.array(coords);length=lambda p:np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
def tail(p,h,L):
    t=np.linspace(0,1,91);u=(1-np.cos(t*pi))/2
    return p+np.stack((-30*u,(14*u*u if h<0 else 6*u),h*L*t),axis=1)
lo=tail(a[0],-1,49);start=0;end=100
for k in range(30):
    mid=(start+end)/2;hi=tail(a[-1],1,mid)
    if length(lo)+length(hi)+length(a)<2000:start=mid
    else:end=mid
pts=np.vstack((lo[:0:-1],a,hi[1:]));print('LOOM mm',length(pts),'loops',length(a),'return radius',r)
m=bpy.data.materials.new('AUX | paprika');p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.38,.063,.018,1);p.inputs['Roughness'].default_value=.48;m.diffuse_color=(.38,.063,.018,1)
mat={m.name[:2]:m for m in bpy.data.materials}
profile=[(0,1.62,'01'),(5,2.38,'01'),(6,2.38,'01'),(6.5,3.5,'03'),(7.5,3.5,'01'),(7.6,3.6,'01'),(19,3.6,'01'),(19.4,3.4,'03'),(20,3.4,'01'),(20,2.3,'01'),(21,2.3,'03'),(21,1.75,'03'),(28,1.75,'01'),(29,1.75,'03'),(32,1.75,'01'),(33,1.75,'03'),(34,1.43,'03'),(35,1.74,'03'),(36,1.2,'03')]
# Transport one circular section along the whole line, including jack shoulders.
centers=[(lo[-1]-np.array([0,0,h]),rad,code) for h,rad,code in profile[::-1]]
centers.extend((v,1.05,'AU') for v in pts[1:-1]);centers.extend((hi[-1]+np.array([0,0,h]),rad,code) for h,rad,code in profile)
vs=[];fs=[];ms=[];N=24;side=Vector((1,0,0));keys=['01','03','AU']
for j,(base,rad,code) in enumerate(centers):
    tangent=Vector(centers[j+1][0]-centers[j-1][0]).normalized() if len(profile)<=j<len(centers)-len(profile) else Vector((0,0,1))
    cross=tangent.cross(side).normalized();side=cross.cross(tangent).normalized()
    for i in range(N):
        ang=math.tau*i/N;vs.append((Vector(base)+rad*(side*math.cos(ang)+cross*math.sin(ang)))*.001)
        if j:
            a=N*(j-1)+i;b=N*(j-1)+(i+1)%N;fs.append((a,b,b+N,a+N));ms.append(code if j<=len(profile) else centers[j-1][2])
fs.extend([tuple(range(N))[::-1],tuple(range(len(vs)-N,len(vs)))]);ms+=['03','03']
me=bpy.data.meshes.new('AUX lead');me.from_pydata(vs,[],fs);me.update()
for k in keys:me.materials.append(mat[k])
for f,key in zip(me.polygons,ms):f.material_index=keys.index(key);f.use_smooth=key=='AU' or abs(f.normal.z)<.6
coll.objects.link(bpy.data.objects.new('AUX  /  2000 mm',me))
s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith('02'))
s.camera.location=(-.59,.585,.398);s.camera.rotation_euler=(Vector((-.006,.021,.122))-s.camera.location).to_track_quat('-Z','Y').to_euler();s.camera.data.lens=72
s.render.filepath='//renders/winding.png';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(sys.argv[-1]).resolve()/'02_winding.blend'),compress=True)
