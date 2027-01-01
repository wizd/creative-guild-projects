# SPDX-License-Identifier: MIT
# Copyright 2026 Creative Guild Contributors
# Connection plan (mm). Front -Y. Projected overlap is measured along a mating
# face for butt joints. Do not overlap solid volumes at a removable seam.
# A01/A02 z12 X>130. A02/F01 z17 X119. A02/B01,B02 z27 Y32.
# B01,B02/C01 z223 insert 13. C01/C02 bonded across Y46.
# B01/D01,D02 at z80/182 along Y, 30 closed / 12 extended. Side pins reach 5.
# A01/front fasteners into A02, rear fasteners through A02 into B01/B02.
# Run in a new file: blender -b --factory-startup -P arch.py -- /path/to/new-folder
import bpy, bmesh, os, sys, math, json
from math import pi, sin, cos, radians, sqrt
from mathutils import Vector, Matrix
from pathlib import Path
ah=None
if 'OVM_BLENDER' in os.environ:
    sys.path.insert(0,os.environ['OVM_BLENDER'])
    import assembly_helpers as ah
    ah.query_design_rules('snap fit wall thickness')
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'; s.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0
parts={}; materials={}
def col(n):
    c=bpy.data.collections.new(n); s.collection.children.link(c); return c
plastic=col('01    /    PRINT   •   8 parts'); trim=col('02    /    FELT + HARDWARE   •   reference')
def material(name,color,rough=.38,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.roughness=rough; m.metallic=metal
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for key,v in [('Base Color',(*color,1)),('Roughness',rough),('Metallic',metal)]:p.inputs[key].default_value=v
    materials[name]=m;return m
coal=material('01   Graphite | satin',(.025,.031,.038),.325)
wood=material('02   Walnut | long grain',(.295,.102,.037),.33)
brass=material('03   Champagne | pinstripe',(.69,.374,.136),.29,1)
pad=material('04   Carbon | elastomer',(.019,.021,.025),.595)
felt=material('05   Basalt | felt',(.055,.052,.052),.87)
steel=material('06   Black oxide | fixings',(.077,.075,.074),.33,1)

def norm(o,tri=False):
    bm=bmesh.new();bm.from_mesh(o.data)
    if tri:
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0101)
        bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.normal_update()
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    if tri:
        for f in bm.faces:f.smooth=True
        for e in bm.edges:e.smooth=e.calc_face_angle(pi)<radians(28)
    bm.to_mesh(o.data);bm.free();o.data.update();return o

def mesh(n,vs,fs,mat=coal,c=plastic):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update()
    o=bpy.data.objects.new(n,me);c.objects.link(o);o.data.materials.append(mat)
    return norm(o)

def loft(n,rings,mat=coal,c=plastic):
    N=len(rings[0]);vs=[v for r in rings for v in r];fs=[tuple(reversed(range(N))),tuple(range(len(vs)-N,len(vs)))]
    for k in range(0,len(vs)-N,N):
        for i in range(N):
            j=(i+1)%N;fs.append((k+i,k+j,k+j+N,k+i+N))
    return mesh(n,vs,fs,mat,c)

def rr(w,d,r,x=0,y=0,seg=16):
    out=[]
    for i,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(seg+1):
            t=(i+j/seg)*pi/2;out.append((x+a*(w/2-r)+r*cos(t),y+b*(d/2-r)+r*sin(t)))
    return out

def layers(n,sections,x=0,y=0,mat=coal,c=plastic):
    return loft(n,[[(a,b,z) for a,b in rr(w,d,r,x,y)] for z,w,d,r in sections],mat,c)

def extr(n,pts,a,b,axis='z',mat=coal,c=plastic):
    return loft(n,[[(p,q,h) if axis=='z' else (p,h,q) if axis=='y' else (h,p,q) for p,q in pts] for h in [a,b]],mat,c)

def circle(x,y,r,N=40):return [(x+r*cos(2*pi*i/N),y+r*sin(2*pi*i/N)) for i in range(N)]
def cyl(x,y,z0,z1,r,axis='z',n='cut',mat=coal,c=plastic):return extr(n,circle(x,y,r),z0,z1,axis,mat,c)
def boolop(o,t,op='DIFFERENCE'):
    t.data.materials[0]=o.data.materials[0]
    mod=o.modifiers.new('Machine','BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=t
    with bpy.context.temp_override(object=o,active_object=o):assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=mod.name)
    tm=t.data;bpy.data.objects.remove(t,do_unlink=True);bpy.data.meshes.remove(tm)
    return o

def pigment(o,m,choose):
    k=len(o.data.materials);o.data.materials.append(m)
    for p in o.data.polygons:
        if choose(*p.center):p.material_index=k

def finish(o):
    norm(o,True);o.data.transform(Matrix.Scale(.001,4));o.data.update()
    if ah:ah.finalize_object(o)
    parts[o.name[:3]]=o
    return o

def qarc(cx,cy,r,a,b,count):return [(cx+r*cos(radians(a+(b-a)*k/count)),cy+r*sin(radians(a+(b-a)*k/count))) for k in range(count+1)]
# Lower shell with waist and a colour-change lip. Top of shell opens for ballast.
a=layers('A01 • Ballast hull',[(0,134,115,17.5),(1,136,117,18.5),(2,137,117,19),(8.4,137,117,19),(9.35,135.1,115.1,18.05),(10,135.1,115.1,18.05),(10.45,136,116,18.5),(11.25,136,116,18.5),(11.65,135.2,115.2,18.1),(12,135.2,115.2,18.1)])
boolop(a,layers('well',[(2.8,114,65,10),(13,114,65,10)],0,-14))
for h in [-1,1]:
    for y in [31,47]:
        boolop(a,cyl(h*36,y,-1,13,2.25));boolop(a,cyl(h*36,y,-1,3.5,4.4))
    boolop(a,cyl(h*38,-54.5,-1,13,1.45));boolop(a,cyl(h*38,-54.5,-1,2.5,2.8))
pigment(a,brass,lambda x,y,z:10.46<z<11.24 and (abs(x)>64 or abs(y)>55))
finish(a)
Z0=round(ah.world_bounds(a)['z'][1]*1000,3) if ah else 12
rings=[(Z0,136,116,18),(13,138,118,19)]
for i in range(11):
    t=i*pi/20; inset=3*(1-cos(t));rings.append((24+3*sin(t),138-2*inset,118-2*inset,19-inset))
b=layers('A02 • Recess deck',rings,mat=wood)
well=[(17,120,70,11),(25.2,120,70,11)]
for i in range(1,9):
    t=i*pi/16;u=1.8*(1-cos(t));well.append((25.2+1.8*sin(t),120+2*u,70+2*u,11+u))
well.append((30,123.6,73.6,12.8));boolop(b,layers('tray',well,0,-15))
for h in [-1,1]:
    for y in [31,47]:boolop(b,cyl(h*36,y,11,28,2.25))
    boolop(b,cyl(h*38,-54.5,11,21,1.04))
finish(b)
finish(layers('F01 • Flock insert',[(17,119,69,10.5),(17.78,119,69,10.5),(18,118.56,68.56,10.28)],0,-15,felt,trim))
foot=round(ah.world_bounds(b)['z'][1]*1000,3) if ah else 27
# The rear bow is intentionally stationary at both sliding bearings.
# Stations: z, |x|, y, width, depth, corner radius, local torsion in degrees.
L=[(foot,36,39,24,32,6,0),(40,34.8,37,23.5,32,6.5,0),(60,28,30,22,36,4,0),(89,28,30,22,36,4,0),(131,15.2,26,13.5,25,5.8,46),(173,28,30,22,36,4,0),(191,28,30,22,36,4,0),(222,22,15,19.6,29,6,0),(223,22,15,19.6,29,6,0)]
R=[(foot,36,39,24,32,6,0),(43,35,38,23.5,32,6.5,0),(88,22,19,17,32,7,28),(129,14.5,13,14,29,6,54),(176,20,19,18,31,7,31),(220,22,15,19.6,29,6,0),(223,22,15,19.6,29,6,0)]
def rib(h,stations):
    rings=[]
    for p,q in zip(stations,stations[1:]):
        count=math.ceil((q[0]-p[0])/1.5)
        for i in range(count):
            u=i/count;v=.5-.5*cos(pi*u);z=p[0]+(q[0]-p[0])*u
            x,y,w,d,r,ang=[a+(b-a)*v for a,b in zip(p[1:],q[1:])];t=radians(ang)
            # One 0.8 mm painted line following the front tangent.
            outline=rr(w,d,r,seg=8); outline[27:27]=[(-.4,-d/2),(.4,-d/2)]
            rings.append([(h*x+a*cos(t)-b*sin(t),y+a*sin(t)+b*cos(t),z) for a,b in outline])
    rings.append([(x,y,223) for x,y,_ in rings[-1]])
    o=loft(('B01 • Port / sliders' if h<0 else 'B02 • Starboard'),rings)
    o.data.materials.append(brass)
    for i in range(len(rings)-1):o.data.polygons[2+i*len(rings[0])+27].material_index=1
    for yy in (31,47):boolop(o,cyl(36*h,yy,25,41,1.7))
    for side in [-1,1]:
        profile=[(22*h+side*dx,z) for dx,z in [(4,221),(6,221),(6,231.2),(6.9,232.2),(6.9,233.3),(5.6,236),(4,236)]]
        boolop(o,extr('barb',profile,9,21,'y'),'UNION')
    if h<0:
        for z,y in [(80,48),(182,48)]:
            boolop(o,extr('bearing',rr(12.5,14.5,2.25,-28,z,1),y-31.5,y+4,'y'))
            boolop(o,cyl(y-7,z,-41,-32,1.25,'x'))
    return finish(o)
left=rib(-1,L);right=rib(1,R)
# Arc is extruded along Y. The transverse hollow and longitudinal crown are
# generated from the same function for both mating parts. Ends have rolled edges.
seat=223
curve=lambda x,y:243.6-.0055*x*x+2*(y/23)**2
under=lambda x:seat-.012*max(0,abs(x)-34)**2

def arch(soft):
    rings=[];W=61.5 if soft else 64;D=23 if soft else 24;r=.86 if soft else 3.6
    # An evenly sampled X edge including the flat shoulder break.
    for j in range(49):
        y=D*(j/24-1);p=[]
        hi=lambda x:curve(x,y)+(2.4 if soft else 0)
        lo=lambda x:curve(x,y)+.16 if soft else under(x)
        for i in range(81):
            x=(W-r)*(i/40-1);p.append((x,y,lo(x)))
        for k in range(1,11):
            t=k*pi/20;x=W-r+r*sin(t);p.append((x,y,lo(x)+r*(1-cos(t))))
        for k in range(11):
            t=k*pi/20;x=W-r+r*cos(t);p.append((x,y,hi(x)-r*(1-sin(t))))
        for i in range(1,81):
            x=(W-r)*(1-i/40);p.append((x,y,hi(x)))
        for k in range(1,11):
            t=k*pi/20;x=-W+r-r*sin(t);p.append((x,y,hi(x)-r*(1-cos(t))))
        for k in range(10):
            t=k*pi/20;x=-W+r-r*cos(t);p.append((x,y,lo(x)+r*(1-sin(t))))
        rings.append([(x,y0+6,z) for x,y0,z in p])
    return loft('C02 • Comfort skin' if soft else 'C01 • Arched saddle',rings,pad if soft else wood)
crown=arch(False)
for h in [-1,1]:
    side=[(6.25,220),(6.25,231),(7.19,231.94),(7.19,233.6),(6.25,234.9),(6.25,236.6)]
    coords=[(h*22+x,z) for x,z in side]+[(h*22-x,z) for x,z in side[::-1]]
    boolop(crown,extr('catch',coords,8.72,21.28,'y'))
finish(crown);finish(arch(True))
# Lip flange faces the bed. Running fit 0.25 each side, closed gap 0.4.
for idx,(z,y,h) in enumerate([(80,48,-1),(182,48,1)]):
    name='D0%d • %s'%(idx+1,'Lower return' if idx==0 else 'Upper return')
    o=loft(name,[[ (x,y+dy,zz) for x,zz in rr(w,d,r,-28,z+h*5.5,10)] for dy,w,d,r in [(.4,17,27,5),(1.1,18.4,28.4,5.7),(4.5,18.4,28.4,5.7),(5.25,16.9,26.9,4.95)]],coal)
    boolop(o,extr('tongue',rr(12,14,2,-28,z,1),y-29.6,y+2,'y'),'UNION')
    boolop(o,extr('pin travel',rr(22.2,4.2,2.06,y-16,z,7),-36,-20,'x'))
    pigment(o,brass,lambda x,yy,zz:yy>y+4.51)
    finish(o)
# Hardware envelopes show pilot diameter, not threads. Heads are recessed below Z0 or side-mounted.
def fastener(n,x,y,z,r,H,R,th,side=False):
    rings=[]
    for a,rad in [(0,R-.35),(.35,R),(th,R),(th,r),(H,r)]:
        rings.append([(x+a,y+u,z+v) if side else (x+u,y+v,z+a) for u,v in circle(0,0,rad,32)])
    o=loft(n,rings,steel,trim)
    prof=[(-R*.67,-.38),(R*.67,-.38),(R*.67,.38),(-R*.67,.38)]
    boolop(o,extr('drive',[(y+u,z+v) if side else (x+u,y+v) for u,v in prof],x-1 if side else z-1,x+.67 if side else z+.67,'x' if side else 'z'))
    return finish(o)
for i,h in enumerate([-1,1]):
    for j,yy in enumerate([31,47]):fastener('H0%d • M4 shoulder'%(1+i*2+j),36*h,yy,.5,1.65,38,3.9,3)
    fastener('H0%d • M2.5 lid'%(5+i),38*h,-54.5,.7,1,17.8,2.35,1.8)
for i,(z,y) in enumerate([(80,48),(182,48)]):fastener('H0%d • M3 travel stop'%(7+i),-41.25,y-7,z,1.2,12.25,2.85,2.25,True)
# AABB checks use the real world scale. Exact intersections are independently tested after export.
pairs=[('A01','A02','x'),('A02','F01','x'),('C01','C02','y')]
for k in ['B01','B02']:pairs.extend([('A02',k,'y'),(k,'C01','z')])
for k in ['D01','D02']:pairs.append(('B01',k,'y'))
for i in range(1,9):
    for mate in (['A01','A02','B01' if i<3 else 'B02'] if i<=4 else ['A01','A02'] if i<=6 else ['B01','D0'+str(i-6)]):
        pairs.append(('H0'+str(i),mate,'z' if i<7 else 'x'))
if ah:
    checks=[ah.check_overlap(parts[x],parts[y],axis,.005) for x,y,axis in pairs]; audit=ah.audit_transforms()
    (root/'joints.json').write_text(json.dumps([audit,checks],indent=2))
    assert audit['ok'] and all(q['ok'] for q in checks),[q for q in checks if not q['ok']]
bpy.context.view_layer.update()
for obj in parts.values():
    center=sum((Vector(k) for k in obj.bound_box),Vector())/8
    center.z=min(k[2] for k in obj.bound_box)
    obj.data.transform(Matrix.Translation(-center));obj.location=center
    obj.data.update()
s['Project']='Headphone Arch  /  #102   •   Creative Guild   /   MIT'
s['Travel']='D01 & D02 move together by +0.018 m on world Y to open.'
for k in ['D01','D02']:
    ob=parts[k]; ob.lock_location=(True,False,True);m=ob.constraints.new('LIMIT_LOCATION');m.use_min_y=m.use_max_y=True;m.min_y=ob.location.y;m.max_y=ob.location.y+.018;m.owner_space='WORLD'
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'01_parts.blend'))
