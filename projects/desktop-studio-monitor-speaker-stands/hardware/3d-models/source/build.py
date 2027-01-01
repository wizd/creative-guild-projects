# SPDX-License-Identifier: MIT
# AcoustiTilt Pair | Blender 5.3 | see connections.md for mating datums
# Contact plan: continuous return joins both arms. Shoes engage 1.8 mm in
# pockets on x=+/-36, sharing floors over 26 x 114 minus corner radii.
# At rest n_top=0, z_sole=0. No intentional interference on removable parts.
import bpy, bmesh, os, sys, math, json
from math import sin,cos,radians,sqrt,pi
from mathutils import Vector, Matrix
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(exist_ok=True,parents=True)
ah=None
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER'])
    import assembly_helpers as ah
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
sc.name='AcoustiTilt | 15 degrees'
bpy.context.preferences.filepaths.save_version=0
S,C=sin(pi/12),cos(pi/12)
W=115; PITCH=7.30; GAP=.25
Y0,Z0=50,45

def D(u,n):return (Y0+u*C+n*S,Z0-u*S+n*C)
def deck(x,u,n):return (x,*D(u,n))
def mat(name,col,r):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1)
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=r
    return m
chalk=mat('01 | Chalk • PETG',(.76,.695,.57),.33)
orange=mat('02 | Persimmon • TPU',(.90,.112,.022),.51)
def collection(s):
    col=bpy.data.collections.new(s);sc.collection.children.link(col);return col
left=collection('01   /   Assembly A');right=collection('02   /   Assembly B')
def make(name,v,f,m=None,col=left):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    obj=bpy.data.objects.new(name,me);col.objects.link(obj)
    if m: me.materials.append(m)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    return obj
def sweep(name,parts,m=None):
    v=[];f=[]
    for p,a,b,func in parts:
        i=len(v);N=len(p)
        v.extend(func(x,y,z) for z in (a,b) for x,y in p)
        f.extend([list(range(i+N-1,i-1,-1)),list(range(i+N,i+2*N))])
        for k in range(N):
            j=i+k;l=i+(k+1)%N;f.append([j,l,l+N,j+N])
    return make(name,v,f,m)
def rr(x,y,w,h,r,steps=10):
    p=[]
    for i,(a,b) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for j in range(steps+1):
            t=(i+j/steps)*pi/2;p.append((x+a*(w/2-r)+r*cos(t),y+b*(h/2-r)+r*sin(t)))
    return p
def apply(o,md):
    with bpy.context.temp_override(object=o,active_object=o,selected_editable_objects=[o],selected_objects=[o]):
        assert bpy.ops.object.modifier_apply(modifier=md.name)=={'FINISHED'}
def cut(o,parts):
    tool=sweep('tool',parts);md=o.modifiers.new('Mill','BOOLEAN');md.operation='DIFFERENCE';md.solver='MANIFOLD';md.object=tool
    apply(o,md);bpy.data.objects.remove(tool,do_unlink=True)
def bevel(o,w,n,angle=35):
    md=o.modifiers.new('Radius','BEVEL');md.width=w;md.segments=n;md.limit_method='ANGLE';md.angle_limit=radians(angle);md.use_clamp_overlap=False
    apply(o,md)
def finish(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.012)
    bmesh.ops.dissolve_limit(bm,angle_limit=.00008,verts=list(bm.verts),edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method='BEAUTY',quad_method='BEAUTY')
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<radians(35)
    print(o.name,'V/F',len(bm.verts),len(bm.faces),'non-manifold',sum(not e.is_manifold for e in bm.edges),'volume',bm.calc_volume(signed=True))
    bm.to_mesh(o.data);bm.free();o.data.update()
    while len(o.data.materials)>1:o.data.materials.pop(index=1)
    norm=o.modifiers.new('Area normals','WEIGHTED_NORMAL');norm.keep_sharp=True;apply(o,norm)
    o.data.transform(Matrix.Scale(.001,4));o.data.update()
# Construct a continuous section in y,z. Tangent Beziers at the return, toes and lips.
p=[(-73.4,2.8),(52,2.8)]
def line(pt):p.append(pt)
def bez(a,b,c,N=12):
    q=p[-1]
    for j in range(1,N+1):
        t=j/N;k=1-t;p.append(tuple(q[i]*k**3+3*a[i]*k*k*t+3*b[i]*k*t*t+c[i]*t**3 for i in (0,1)))
bez((67,2.8),(77.5,10.5),(77.5,23),24)
bez((77.5,33),(66,38.5),D(11,3.6),24)
bez(D(9.5,5.97),D(8.7,6.4),D(7,6.4),9)
line(D(6,6.4));bez(D(4.73,6.4),D(3.7,5.37),D(3.7,4.1),8)
line(D(3.7,-1.0));bez(D(3.7,-2.1),D(3,-2.8),D(1.9,-2.8),8)
line(D(-116,-2.8));bez(D(-117.4,-2.8),D(-118,-2),D(-118,-.8),8)
line(D(-118,2.1));bez(D(-118,5.3),(-65.4,82),(-69,82),12)
line((-70,82));bez((-74.8,82),(-76.8,78.7),(-76.8,74.8),12)
line((-76.8,69.6));bez((-76.8,65.3),(-73.5,63.95),D(-117,-13.6),12)
line(D(-4,-13.6));bez(D(7,-13.6),(62.5,26.8),(62.5,21.4),18)
bez((62.5,14.3),(56,11),(45,11),20)
line((-73.4,11));bez((-75.67,11),(-77.5,9.17),(-77.5,6.9),12)
bez((-77.5,4.63),(-75.67,2.8),p[0],12);p.pop()
o=sweep('A.Frame',[(p,-W/2,W/2,lambda y,z,x:(x,y,z))],chalk)
bevel(o,1.48,6,50)
identity=lambda x,y,z:(x,y,z)
# Two matched pairs of pockets
cuts=[]
for x in (-36,36):
    cuts += [(rr(x,-57,26+2*GAP,114+2*GAP,8+GAP),-4.6,3,deck), (rr(x,-7.5,26+2*GAP,114+2*GAP,8+GAP),-2,4.6,identity)]
# Seven rounded sound-wave openings. Vary both ends equally about centerline.
for i,w in enumerate([14,24,35,21,29,18,10]):
    cuts.append((rr(0,-57+(i-3)*9,w,4.8,2.39,9),-17,2,deck))
# Rear snap-in cable keyways. Vertical through-path, no captive supports.
for x in (-12,12):
    a=math.acos(2.5/3.45)
    key=[(x+3.45*cos(a-i*(pi+2*a)/48),69+3.45*sin(a-i*(pi+2*a)/48)) for i in range(49)]
    key.extend([(x-2.5,75.3),(x-4.5,79),(x-4.5,81),(x+4.5,81),(x+4.5,79),(x+2.5,75.3)])
    cuts.append((key,-3,60,identity))
cut(o,cuts);finish(o)
# TPU: shallow solid membrane carries the adhesive and supports open cells.
pad=sweep('Shoe',[(rr(0,0,26,114,8),0,4.6,identity)],orange);bevel(pad,.38,3)
holes=[]
for j in range(-8,9):
    for i in ([-.5,.5] if j%2 else [-1,0,1]):
        h=[(i*PITCH+3.5*cos((k+.5)*pi/3),j*PITCH*sqrt(3)/2+3.5*sin((k+.5)*pi/3)) for k in range(6)]
        holes.append((h,.8,6,identity))
cut(pad,holes);finish(pad)
# Preserve identical printable tooling at origin in a separate file through array output.
import numpy as np
for tag,item in [('Frame',o),('Shoe',pad)]:
    v=np.array([v.co[:] for v in item.data.vertices],dtype='float64')*1000
    f=np.array([p.vertices[:] for p in item.data.polygons],dtype='int32');np.savez(out/(tag+'.npz'),vertices=v,faces=f)
items=[o]
for name,x in [('L',-36),('R',36)]:
    for top in (True,False):
        obj=pad.copy();obj.data=pad.data.copy();left.objects.link(obj);obj.name='A.'+('Deck.' if top else 'Foot.')+name
        pos=deck(x,-57,-4.6) if top else (x,-7.5,4.6)
        obj.data.transform(Matrix.Translation(Vector(pos)*.001)@Matrix.Rotation(-pi/12 if top else pi,4,'X'));items.append(obj)
bpy.data.objects.remove(pad,do_unlink=True)
for ob in items:
    ob.location.x=-.085
    dup=ob.copy();dup.data=ob.data.copy();dup.name=ob.name.replace('A.','B.');right.objects.link(dup);dup.location.x=.085
if ah:
    for ob in list(sc.objects):ah.finalize_object(ob)
    assert ah.audit_transforms()['ok']
    for group in (left,right):
        frame=next(b for b in group.objects if b.name.endswith('Frame'));print('Frame bounds',ah.world_bounds(frame))
        for item in group.objects:
            if item!=frame:
                for axis in 'xy':assert ah.check_overlap(frame,item,axis,.005)['ok']
                assert ah.check_overlap(frame,item,'z',.00179)['ok']
for ob in sc.objects:
    ob.select_set(False)
for m in list(bpy.data.meshes):
    if not m.users:bpy.data.meshes.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'01_product.blend'))
