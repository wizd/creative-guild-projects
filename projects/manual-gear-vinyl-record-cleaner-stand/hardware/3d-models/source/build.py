# MIT · Creative Guild Contributors 2026 · Blender 5.3 factory startup
# Interface plan BEFORE geometry: see CONNECTIONS.md (A-H).
# A pads > feet > Z14 tub. B liner slides 98 mm into C-channel. C axles span 24 mm.
# D blade overlaps guides 32 mm. E 8 mm gears on 4/8 mm shafts. F 6 mm magnet wells.
# G binding posts engage 22 mm. H dock bonds along front link, 10 mm high.
import bpy, bmesh, os, sys, math, csv, json
from pathlib import Path
from math import pi, sin, cos, atan, acos, sqrt, radians, tan
from mathutils import Vector as V, Matrix, geometry
SRC=Path(__file__).resolve().parent
OUT=SRC.parent; W=OUT.parent/'work'; W.mkdir(exist_ok=True)
for d in ('renders','checks','print'): (OUT/d).mkdir(exist_ok=True)
if 'OVM_BLENDER' in os.environ:
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
    ah.query_design_rules('snap fit wall thickness');ah.query_design_rules('clearance')
else: ah=None
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0
C={};M={};pieces=[];tests=[]
def group(k):
    global G
    if k not in C:
        C[k]=bpy.data.collections.new(k);s.collection.children.link(C[k])
    G=C[k]
def mat(k,h,r=.32,m=0):
    a=bpy.data.materials.new(k);c=tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,);a.diffuse_color=c
    b=next(n for n in a.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=c;b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m
    M[k]=a;return b
mat('Lagoon','105759',.265);mat('Ink','11282D');mat('Jade','24847A');mat('Butter','F1DDB1');mat('Milk','FCEDCE',.38);mat('Cayenne','E65325',.24);mat('Ochre','EC982E');mat('Carbon','25262A',.57);mat('Velvet','D4C199',.81).inputs['Sheen Weight'].default_value=.48
mat('Brass','F4B967',.255,1);mat('Steel','DAD8C8',.24,1);mat('Nickel','A7B5AF',.3,1);mat('Vinyl','11121A',.21);mat('Seals','312E30',.48);mat('Cherry','AB4125',.24);mat('Walnut','845538',.39);mat('Shadow','182023',.48)
b=mat('Lens','BDDBDD',.08);b.inputs['Alpha'].default_value=.13;M['Lens'].diffuse_color=(.65,.8,.82,.13);M['Lens'].surface_render_method='BLENDED'
RX,RY,RA=324,92,radians(-38)
def rack(p):
    x,y,z=p;return (RX+x*cos(RA)-y*sin(RA),RY+x*sin(RA)+y*cos(RA),z)
T=lambda p:p
def circ(x,z,r,n=64,phase=0):return [(x+r*cos(i*2*pi/n+phase),z+r*sin(i*2*pi/n+phase)) for i in range(n)]
def rect(x,y,w,h,r=0,n=8):
    if not r:return [(x+i*w/2,y+j*h/2) for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]]
    return [(x+dx*(w/2-r)+r*cos((k+i/n)*pi/2),y+dy*(h/2-r)+r*sin((k+i/n)*pi/2)) for k,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for i in range(n+1)]
def caps(loops):
    v=[];f=[]
    for loop in loops:
        f.append(list(range(len(v),len(v)+len(loop))));v.extend(V(a) for a in loop)
    vs,_,fs,ids,_,src=geometry.delaunay_2d_cdt(v,[],f,1,1e-6,True)
    assert len(vs)==len(v),('invalid profile',len(v),len(vs))
    return [tuple(ids[i][0] for i in face) for face,origin in zip(fs,src) if origin==[0]]
def obj(name,v,f,m,plate='',orient='Z',bev=0):
    me=bpy.data.meshes.new(name);o=bpy.data.objects.new(name,me);G.objects.link(o)
    bm=bmesh.new();vs=[bm.verts.new(a) for a in v]
    for face in f:bm.faces.new([vs[i] for i in face])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
    if name.startswith(('B01','D02','D03','G02','Microfibre','Rail stud','Axial stop')):bev=0
    if bev:
        ed=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>.51]
        if ed:bmesh.ops.bevel(bm,geom=ed,offset=bev,segments=3,clamp_overlap=True,affect='EDGES');bm.normal_update()
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.normal_update()
    assert all(e.is_manifold for e in bm.edges),name
    for e in bm.edges:e.smooth=e.calc_face_angle()<.57
    for face in bm.faces:face.smooth=True
    bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.normal_update()
    for e in bm.edges:
        if e.calc_face_angle()>.57:e.smooth=False
    bm.verts.ensure_lookup_table();bm.verts.index_update();local=[tuple(a.co) for a in bm.verts]
    if plate:
        def pos(p):
            x,y,z=p;return {'Y':(x,z,-y),'X':(y,z,x),'Z':p,'-Y':(x,-z,y)}[orient]
        pieces.append((name,plate,[pos(p) for p in local],[tuple(v.index for v in a.verts) for a in bm.faces],m));o['Print']=plate;o['Bed normal']=orient
    pts=[V(T(p))*.001 for p in local];center=(V(tuple(map(min,zip(*pts))))+V(tuple(map(max,zip(*pts)))))*.5
    for a,p in zip(bm.verts,pts):a.co=p-center
    bm.to_mesh(me);bm.free();me.update();o.location=center;me.materials.append(M[m]);o['Role']='print' if plate else 'supply'
    return o
def xyz(a,b,d,axis):return {'Y':(a,d,b),'Z':(a,b,d),'X':(d,a,b)}[axis]
def prism(n,loop,d0,d1,m,plate='',axis='Y',holes=(),bev=0):
    L=[loop]+list(holes);p=sum(L,[]);N=len(p);f=caps(L);f+= [tuple(i+N for i in a) for a in f];j=0
    for line in L:
        for i in range(len(line)):
            a=j+i;b=j+(i+1)%len(line);f.append((a,b,b+N,a+N))
        j+=len(line)
    return obj(n,[xyz(x,z,d,axis) for d in (d0,d1) for x,z in p],f,m,plate,axis,bev)
def box(n,ctr,size,m,plate='',r=0,bev=0,axis='Z',holes=()):
    x,y,z=ctr;w,h,l=size;a,b,c,d,e,g={'Z':(x,y,w,h,z,l),'Y':(x,z,w,l,y,h),'X':(y,z,h,l,x,w)}[axis]
    return prism(n,rect(a,b,c,d,r),e-g/2,e+g/2,m,plate,axis,holes,bev)
def disk(n,x,z,r,a,b,m,plate='',ri=0,axis='Y',N=64,bev=0,holes=()):
    return prism(n,circ(x,z,r,N),a,b,m,plate,axis,([circ(x,z,ri,N)] if ri else [])+list(holes),bev)
def loft(n,profiles,m,plate='',axis='Z'):
    k=len(profiles[0][0]);v=[xyz(x,z,d,axis) for loop,d in profiles for x,z in loop];f=caps([profiles[0][0]])
    for i in range(len(profiles)-1):
        for j in range(k):
            a=i*k+j;b=i*k+(j+1)%k;f.append((a,b,b+k,a+k))
    f.extend(tuple(len(v)-k+i for i in h) for h in caps([profiles[-1][0]]));return obj(n,v,f,m,plate,axis)
def link(a,b,axis,mm):
    if ah:
        d=ah.check_overlap(a,b,axis,(mm-.002)*.001);tests.append(d);assert d['ok'],d
def shell(name,x,y,profiles,m,plate):return loft(name,[(rect(x,y,w,h,r,12),z) for w,h,r,z in profiles],m,plate)
group('01   /   Bath & outriggers')
tub=shell('A01_Bath',0,0,[(332,70,13,14),(336,74,15,14.65),(338,76,16,17),(338,76,16,126),(341,79,17.5,128),(341,79,17.5,132.5),(339,77,16.5,134),(328,66,11,134),(326,64,10,133),(326,64,10,20)],'Lagoon','01_bath')
for j,x in enumerate((-123,123)):
    foot=box('A02_Wing'+str(j),(x,0,8),(40,174,12),'Ink','02_base',r=13,bev=2); link(tub,foot,'x',40)
    for y in (-65,65):
        pad=box('AntiSlip',(x,y,1),(30,32,2),'Seals',r=8,bev=.4);link(pad,foot,'x',30)
        if x>0 and y<0:disk('Pilot rest',x,y,3.35,14,17,'Brass',axis='Z')
        else:disk('Wing insert',x,y,6,14,14.8,'Brass',axis='Z',bev=.28);disk('Wing pip',x,y,3.1,14.8,15,'Ink',axis='Z')
for z,h,w,m in [(124,1.4,338.3,'Brass'),(23,2,338.4,'Jade')]:
    prism('Waterline trim',rect(0,0,w,w-262,16.1,12),z,z+h,m,axis='Z',holes=[rect(0,0,338,76,16,12)])
group('02   /   Wet cassette')
R=[88.9,127,152.4];Z=176;A=radians(40);stations=[((r+10)*sin(A),Z-(r+10)*cos(A)) for r in R]
for j,sign in enumerate((-1,1)):
    x=sign*84;tag=str(j)
    # A narrow base fits below the 12-inch circular envelope, cheeks sit clear of both faces.
    base=box('C01_Sled'+tag,(x,0,23),(80,27,6),'Ink','03_wet',r=4,bev=.6)
    for side in (-1,1):
        box('C04_Cleat'+tag+('A' if side<0 else 'B'),(x,side*16,23),(78,4.5,6),'Jade','03_wet',r=1)
    box('C05_Index'+tag,(sign*126.4,0,23),(4,26,6),'Jade','03_wet',r=1)
    box('C06_Index'+tag,(sign*41.6,0,23),(4,26,6),'Jade','03_wet',r=1)
    for k,y in enumerate((-9,9)):
        web=[(sign*a,b) for a,b in [(44,26),(124,26),(124,52),(69,114),(58,114),(44,98)]]
        if sign<0:web.reverse()
        cheek=prism('C02_Web'+tag+str(k),web,y-3,y+3,'Butter','03_wet',holes=[circ(sign*u,v,2.25,32) for u,v in stations]+[circ(sign*65,55,11,48)])
        link(base,cheek,'x',79)
    u,v=stations[-1];u*=sign
    roller=disk('C03_Idler'+tag,u,v,10,-5.6,5.6,'Cayenne','03_wet',2.25,bev=.5)
    axle=disk('Roller pin',u,v,2,-12,12,'Steel');link(roller,axle,'y',11)
    for y in (-12,12):disk('Stop button',u,v,3.7,y,y+math.copysign(1.5,y),'Steel',bev=.35)
    # C-section, 22.6 mm cavity with 16 mm opening
    channel=[(-15,32),(-15,5),(-8,5),(-8,9),(-11.3,9),(-11.3,28),(11.3,28),(11.3,9),(8,9),(8,5),(15,5),(15,32)]
    q=[(a,b*sign) for a,b in channel];q=q if sign>0 else q[::-1]
    guide=prism('B01_Track'+tag,q,20,118,'Jade','03_wet','Z',bev=.4)
    core=box('B02_Spline'+tag,(0,18.5*sign,69),(22,18.4,98),'Ink','03_wet',r=1,bev=.38)
    pile=box('Microfibre '+tag,(0,5.1*sign,69),(15,8.4,98),'Velvet',r=.7,bev=.3);link(guide,core,'z',98);link(core,pile,'z',98)
# central support: rail profiles, back shims and a common lower seat
group('03   /   Pull-out drive')
seat=box('D01_Stop',(0,-45,86),(96,14,8),'Ink','04_drive',r=2,bev=.8)
for j,sign in enumerate((-1,1)):
    p=[(26,-38),(48,-38),(48,-53),(31,-53),(31,-48.4),(37.35,-48.4),(37.35,-40),(26,-40)]
    p=[(sign*x,y) for x,y in p];rail=prism('D02_Slide'+str(j),p if sign<0 else p[::-1],90,122,'Ink','04_drive','Z',bev=.45);link(rail,seat,'x',20)
    for z in (98,114):disk('Rail stud',sign*41,z,3.25,-54,-53,'Brass',bev=.26)
bolt=[(46.6*cos(t),Z+46.6*sin(t)) for t in [pi/4+i*pi/2 for i in range(4)]]
def holes(r):return [circ(x,z,r,32) for x,z in bolt]
a=acos(37/50.6);blade=[(-37,90),(37,90)]+[(50.6*cos(t),Z+50.6*sin(t)) for t in [-a+(pi+2*a)*i/128 for i in range(129)]]
back=prism('D03_Bearing',blade,-48,-40,'Butter','04_drive',holes=[circ(0,Z,8.28)]+holes(1.28),bev=.42)
link(back,rail,'z',32)
shaft=disk('D04_Clutch',0,Z,8,-49,-10,'Ink','04_drive');link(shaft,back,'y',8)
# Precision drive. involute angle measured at 20 deg pitch; internal flanks grow outwards.
def gear(n,x,y,phase,internal=False):
    r=.75*n;b=r*cos(radians(20));sg=-1 if internal else 1
    tip=r+sg*1.38;root=r-sg*1.92
    def inv(q):
        t=sqrt(max(0,(q/b)**2-1));return t-atan(t)
    def half(q):return pi/(2*n)-.105/r+sg*(inv(r)-inv(q))
    start=max(root,b) if not internal else root
    rr=([root] if start!=root else [])+[start+(tip-start)*i/6 for i in range(7)];loop=[]
    for i in range(n):
        t=phase+2*pi*i/n
        for q,d in [(q,-1) for q in rr]+[(q,1) for q in rr[::-1]]:
            h=t+d*half(q);loop.append((x+q*cos(h),y+q*sin(h)))
    return loop
ring=prism('E01_Annulus54',circ(0,Z,51,180),-63,-48,'Cayenne','04_drive',holes=[gear(54,0,Z,0,True)]+holes(1.78))
link(back,ring,'x',90)
planets=[(27*cos(i*2*pi/3),Z+27*sin(i*2*pi/3)) for i in range(3)]
carrier=disk('E02_Spider',0,Z,36,-53,-49,'Ink','04_drive',holes=[circ(x,z,2.03,32) for x,z in planets]);link(carrier,shaft,'x',16)
for i,(x,z) in enumerate(planets):
    p=prism('E03_Planet'+str(i),gear(18,x,z,pi/18),-62,-54,'Butter','04_drive',holes=[circ(x,z,2.24,40)]+[circ(x+7*cos(j*pi/1.5),z+7*sin(j*pi/1.5),2.45,32) for j in range(3)])
    pin=disk('Planet dowel',x,z,2,-62.5,-49,'Steel');link(pin,p,'y',8);link(pin,carrier,'y',4)
prism('E04_Sun18',gear(18,0,Z,0),-62,-54,'Ochre','04_drive',holes=[circ(0,Z,4.09,48)])
disk('E05_Clear_guard',0,Z,51,-67,-63,'Lens','05_clear',4.24,N=144,holes=holes(1.75))
disk('E06_Trim',0,Z,51,-69,-67,'Brass','04_drive',42.9,N=144,holes=holes(1.75),bev=.24)
for x,z in bolt:
    disk('M3 thread major ref',x,z,1.22,-69,-44,'Nickel',N=24);disk('M3 cap',x,z,2.95,-70.65,-69,'Steel',N=32,bev=.3);disk('Drive recess',x,z,1.32,-70.7,-70.65,'Shadow',N=6)
ax=disk('Input arbor',0,Z,4,-79,-54,'Steel');th=radians(49);hx,hz=68*cos(th),Z+68*sin(th)
arm=[(u*cos(th)-v*sin(th),Z+u*sin(th)+v*cos(th)) for u,v in rect(34,0,88,21,9.8,12)]
cr=prism('E07_Handle',arm,-79,-71,'Jade','04_drive',holes=[circ(0,Z,4.09),circ(hx,hz,2.55)],bev=.8);link(cr,ax,'y',8)
disk('Input cap',0,Z,7,-82,-79,'Brass',bev=.65);disk('Input medallion',0,Z,3,-82.4,-82,'Ink',N=6)
disk('Grip pin',hx,hz,2.5,-120,-71,'Steel');disk('Bearing washer',hx,hz,6,-81,-79,'Brass',ri=2.65)
knob=disk('E08_Palm',hx,hz,11.6,-117,-81,'Cherry','04_drive',2.78,bev=2.35)
disk('Axial stop',hx,hz,6,-120,-117,'Brass',ri=2.55,bev=.7)
for t in [-89,-93,-97,-101,-105,-109]:disk('Grip knurl',hx,hz,11.77,t-.35,t+.35,'Cayenne',ri=11.6)
group('04   /   Label lock')
for j,sign in enumerate((-1,1)):
    pos=[(39*cos(i*pi/4),Z+39*sin(i*pi/4)) for i in range(8)]
    rot=disk('F01_Pocket'+str(j),0,Z,56,sign*2,sign*8,'Ink','06_lock',3.68,N=144,holes=[circ(x,z,6.16,48) for x,z in pos])
    lid=disk('F02_Lid'+str(j),0,Z,56,sign*8,sign*10,'Jade','06_lock',N=144,bev=.55)
    seal=disk('Silicone ring '+str(j),0,Z,55.7,sign*.9,sign*2,'Seals',ri=51.7,N=144);link(rot,seal,'x',110);link(lid,rot,'x',110)
    for x,z in pos:disk('NdFeB',x,z,6,sign*2.5,sign*7.5,'Nickel',N=48)
disk('Pilot',0,Z,3.5,-8,8,'Steel');link(lid,rot,'x',110)
# separate large-hole centering insert supplied flat, kept off mounted small-hole record
insert=disk('F03_45_adapter',0,0,18.92,0,1.4,'Cayenne','06_lock',3.65,'Z',N=100);insert.location=V((.123,-.065,.0147))
# Two combs with matching inclined slots and bored pivot terminals.
group('05   /   Parallelogram rack');T=rack
slope=.105;slots=[(i-4.5)*21 for i in range(10)]
# drill parallel to Z by boolean through the end blocks after cutting the YZ silhouette
comb=[(-129,12),(129,12),(129,29),(110,29),(116,82),(113,85)]
for y in slots[::-1]:
    comb.extend([(y+10.8,85),(y+8.35,81),(y+2.3,29),(y-2.3,29),(y+2.4,81),(y+.2,85)])
comb.extend([(-106,85),(-109,82),(-115,29),(-129,29)])
# separate lower bars with vertical through holes; teeth in monolithic upper crown bonded to bars.
crown=[(-115,29),(110,29)]+comb[4:-2]
# common boundary through slot roots needs solid land below the slots
crown=[(-109,24),(108,24)]+comb[4:-2]+[(-109,29)]
assert max(y for y,z in crown)-min(y for y,z in crown)>=220
for i,x in enumerate((-56,56)):
    rail=box('G01_Runner'+str(i),(x,0,18),(16,258,12),'Ink','07_rack',r=6,holes=[circ(x,y,2.78,40) for y in (-117,117)],bev=.48)
    teeth=prism('G02_Comb'+str(i),crown,x-8,x+8,'Jade','07_rack','X',bev=.65);link(rail,teeth,'y',182)
for i,y in enumerate((-117,117)):
    cross=box('G03_Link'+str(i),(0,y,7),(134,22,10),'Butter','07_rack',r=8,holes=[circ(x,y,2.78,40) for x in (-56,56)],bev=.6)
    for x in (-56,56):
        pin=disk('Hinge pin',x,y,2.5,2,24,'Steel',axis='Z',N=36);link(cross,pin,'z',10)
        disk('Hinge socket',x,y,5.5,.35,2,'Nickel',axis='Z',bev=.35)
        disk('Hinge knob',x,y,6.2,24,29,'Brass',axis='Z',bev=.55);disk('Hinge allen',x,y,2.4,29,29.13,'Ink',axis='Z',N=6)
    for x in (-37,37):box('Pivot pad',(x,y,1),(19,17,2),'Seals',r=4,bev=.4)
dock=shell('H01_Brush_dock',0,-141,[(130,26,5,2),(130,26,5,25),(125,21,3,25),(125,21,3,6)],'Lagoon','07_rack')
box('Carbon fibre',(0,-141,12),(112,9,12),'Carbon',r=1.5,bev=.5)
box('Dust wand',(0,-141,27),(120,17,18),'Butter',r=4,bev=1.6);box('Wand grip',(0,-141,36.5),(108,12,1),'Cherry',r=4,bev=.3)
T=lambda p:p
if ah:
    for o in list(s.objects):ah.finalize_object(o)
    print('AABB',ah.world_bounds(tub));print('Transforms',ah.audit_transforms())
(OUT/'checks'/'interfaces.json').write_text(json.dumps(tests,indent=1))
bpy.ops.wm.save_as_mainfile(filepath=str(W/'01_mechanism.blend'))
for stage in ('plates.py','studio.py'):
    if (SRC/stage).exists():exec(compile((SRC/stage).read_text(),str(SRC/stage),'exec'),globals())
