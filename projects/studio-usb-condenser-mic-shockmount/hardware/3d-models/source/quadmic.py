# SPDX-License-Identifier: MIT
# QuadMic R1. Connection plan in CONNECTIONS.md. Millimetres before conversion to metres.
# desk 0 -> pad 2 -> steel 10 -> cap 17 -> sleeve 37 -> U 46 -> pivot 131
# pivot -> washer 3.6 -> hoop -> 4 paired cords -> collar -> liner -> tube
# dial 0 -> shaft -> floor 18 -> sled 21 -> board 22..122 -> bridge -> capsule
# body -> grille 96..161 -> touch crown 168. M(0,0,56) = D(0,0,131).
import bpy, bmesh, sys, os, json, math, csv
from pathlib import Path
from math import sin,cos,pi,tau,radians,sqrt
from mathutils import Vector as V, Matrix as Mat
from mathutils.bvhtree import BVHTree
root=Path.cwd(); work=root/'work'; out=root/'output'
for d in (work,out/'qa',out/'print',out/'renders'): d.mkdir(exist_ok=True,parents=True)
ah=None
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']); import assembly_helpers as ah
    ah.query_design_rules('snap fit wall thickness')
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene; s.unit_settings.system='METRIC'; s.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0
objs=[]; mates=[]; collections={}; moving=False
def group(name):
    global col
    if name not in collections:
        collections[name]=bpy.data.collections.new(name);s.collection.children.link(collections[name])
    col=collections[name]
def mat(name,c,m=0,r=.36,emit=0):
    a=bpy.data.materials.new(name); rgb=tuple((int(c[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,);a.diffuse_color=rgb
    p=next(n for n in a.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',rgb),('Roughness',r),('Metallic',m),('Emission Color',rgb),('Emission Strength',emit)]:p.inputs[k].default_value=v
    return a
navy=mat('01 Ink blue satin','24313f',.45,.32); gun=mat('02 Gunmetal','405061',.72,.31); black=mat('03 Black elastomer','121921',0,.54);dark=mat('04 Obsidian anodised','17202b',.63,.32)
silk=mat('05 Porcelain ink','e5ebe2',0,.3); steel=mat('06 Titanium','b5c4c8',.94,.27); gold=mat('07 Warm palladium','cfb593',.9,.31);cu=mat('08 Copper','e89553',.82,.27);hot=mat('09 Signal orange','ff571b',.03,.35);foam=mat('10 Charcoal foam','0c1119',0,.83);lamp=mat('11 Mint live','51ffcf',.06,.24,2.6);pcb=mat('12 Soldermask','126563',0,.4); pin=mat('13 Contact','e2aa51',.87,.26)
def geom(n,vs,fs):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);col.objects.link(o);return o
def fix(o,tri=False):
    b=bmesh.new();b.from_mesh(o.data)
    if tri and o.name[:3] in ["Y01","S01","S02","M01"]:bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=.014)
    if tri:bmesh.ops.triangulate(b,faces=b.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(b,faces=b.faces[:]);b.normal_update()
    if tri:
        for f in b.faces:f.smooth=True
        for e in b.edges:e.smooth=e.is_manifold and e.calc_face_angle(0)<.56
    b.to_mesh(o.data);b.free();o.data.update();return o
def part(o,material,plate='',bevel=0):
    if bevel:
        m=o.modifiers.new('Edge break','BEVEL');m.width=bevel;m.segments=4;m.limit_method='ANGLE';m.angle_limit=.66;m.harden_normals=True;apply(o,m)
    o.data.materials.clear();o.data.materials.append(material);o['plate']=plate;o['moving']=moving;objs.append(o);return o
def apply(o,m):
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):bpy.ops.object.modifier_apply(modifier=m.name)
def cut(o,c,op='DIFFERENCE'):
    m=o.modifiers.new('Machining','BOOLEAN');m.operation=op;m.solver='EXACT';m.object=c;apply(o,m);bpy.data.objects.remove(c,do_unlink=True);assert len(o.data.polygons)>0,o.name;return o
def box(n,c,d):
    if ah:return ah.make_box(n,c,V(d)*.5,collection=col)
    x,y,z=V(d)*.5;return prism(n,[(c[0]+i*x,c[2]+j*z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],c[1]-y,c[1]+y)
def prism(n,p,a,b):
    N=len(p);return fix(geom(n,[(x,y,z) for y in (a,b) for x,z in p],[tuple(range(N)),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]))
def rod(n,a,b,r,N=48):
    if ah:return ah.make_rod(n,a,b,r,segments=N,collection=col)
    return lat(n,[(0,0),(r,0),(r,(V(b)-V(a)).length),(0,(V(b)-V(a)).length)],N,a,V(b)-V(a))
def lat(n,profile,N=144,C=(0,0,0),axis=(0,0,1),flute=None):
    vs=[];fs=[];rings=[];R=V(axis).to_track_quat('Z','Y').to_matrix() if tuple(axis)!=(0,0,1) else Mat.Identity(3)
    for j,(r,z) in enumerate(profile):
        ring=[]
        for i in range(N if r else 1):
            t=tau*i/N;rr=r+(flute(j,i) if flute and r else 0);ring.append(len(vs));vs.append(V(C)+R@V((rr*cos(t),rr*sin(t),z)))
        rings.append(ring)
    for u,v in zip(rings,rings[1:]+rings[:1]):
        if len(u)==len(v)==1:continue
        for i in range(N):
            f=list(dict.fromkeys([u[i%len(u)],u[(i+1)%len(u)],v[(i+1)%len(v)],v[i%len(v)]]));fs.append(f)
    return fix(geom(n,vs,fs))
def cyl(n,r,a,b,ri=0,N=144,C=(0,0,0),axis=(0,0,1),e=0):
    p=[(ri,a),(r-e,a),(r,a+e),(r,b-e),(r-e,b),(ri,b)] if e else [(ri,a),(r,a),(r,b),(ri,b)]
    return lat(n,p,N,C,axis)
def xy(r,a,z=0):return V((r*cos(radians(a)),r*sin(radians(a)),z))
def mate(a,b,k='x',amount=5):mates.append((a,b,k,amount))
def save(name):bpy.ops.wm.save_as_mainfile(filepath=str(name),compress=True)
group('01  /  Weighted foot')
pad=part(cyl('B01 Isolation pad',62,0,2,10,e=.5),black,'D_elastomer');base=part(lat('B02 Ballast',[(5.2,2),(64,2),(66.8,3.8),(67.5,4.6),(67.5,9.5),(67,10),(5.2,10)],192),dark,'E_metal');mate(pad,base)
cap=part(lat('B03 Saucer',[(5.2,10),(67,10),(68,10.6),(68,11.5),(67.65,12.1),(62,15.9),(60,16.7),(58,17),(5.2,17)],192),navy,'A_base');mate(base,cap)
part(cyl('B04 Copper seam',67.95,8.25,9.17,67.5,192,e=.12),cu,'F_trim')
part(cyl('B05 Recess bezel',20.5,17,18.2,16,128,e=.3),gun,'F_trim');post=part(lat('B06 Plinth',[(10.2,17),(16,17),(16,19),(15.8,19.7),(14.5,21.5),(14.5,34.5),(15.8,36),(15.8,37),(10.2,37)]),dark,'A_base');mate(cap,post)
part(cyl('B07 Plinth band',14.8,23,25,14.5,e=.13),cu,'F_trim')
part(lat('B08 3_8 stud',[(0,.35),(8,.35),(9,1),(9,2),(4.76,2),(4.76,32),(4.2,32.5),(0,32.5)],64),steel)
socket=part(lat('B09 5_8 socket',[(7.95,17),(10,17),(10,46),(11.7,46),(11.7,48),(11,48.6),(7.95,48.6)],96),gun)
part(cyl('B10 3_8 reducer',7.93,17,41,4.77,96),cu)
part(lat('B11 Dust seal',[(0,43),(7.86,43),(7.86,48.6),(10.4,48.6),(10.4,49.1),(9.75,49.7),(0,49.7)],96),dark,'D_elastomer')
group('02  /  Fork and tilt')
def arc(x,z,r,a,b,m):return [(x+r*cos(radians(a+(b-a)*i/m)),z+r*sin(radians(a+(b-a)*i/m))) for i in range(m+1)]
p=[(-65,146)]+arc(-39,63,26,180,270,24)+arc(39,63,26,270,360,24)+[(65,146),(56,146)]+arc(39,63,17,360,270,24)+arc(-39,63,17,270,180,24)+[(-56,146)]
fork=prism('Y01 Arc fork',p,-13.5,13.5)
# Round both ends using one semicircular profile across the fork.
mask=prism('round', [(-13.5,25),(13.5,25)]+arc(0,131,13.5,0,180,36),-75,75);mask.data.transform(Mat.Rotation(pi/2,4,'Z'));cut(fork,mask,'INTERSECT')
cut(fork,rod('bore',(0,0,30),(0,0,55),10.2,96));cut(fork,rod('axis',(-80,0,131),(80,0,131),2.75,64));part(fork,navy,'B_fork',1.15);mate(post,fork);mate(fork,socket,'z',8)
for sign,side in [(-1,'L'),(1,'R')]:
    X=(sign,0,0);P=(0,0,131)
    part(cyl('Y02 '+side+' Friction',8.3,52.4,56,2.7,80,P,X,.38),black,'D_elastomer');part(cyl('Y03 '+side+' Seat',11.7,65,66.6,2.7,96,P,X,.35),dark,'F_trim')
    part(lat('Y04 '+side+' Pivot screw',[(0,44),(2.5,44),(2.5,66.6),(10.3,66.6),(10.9,67.2),(10.9,71),(10.2,71.7),(0,71.7)],192,P,X,lambda j,i: -.32*(i%3==0) if j in (4,5) else 0),cu)
    part(cyl('Y05 '+side+' Button',8.8,71.7,72.65,0,96,P,X,.35),dark,'F_trim')
    part(cyl('Y06 '+side+' Index',5.3,72.65,72.75,4.96,80,P,X),gun)
    part(cyl('Y07 '+side+' Drive',3.15,72.65,72.88,0,6,P,X,.09),gun)
    part(cyl('Y08 '+side+' Hex',1.9,72.88,72.94,0,6,P,X),black)
save(work/'01_stand.blend')
moving=True;group('03  /  Dual V suspension')
hoop=cyl('S01 Orbit',53,50,62,43,240,e=1.05);collar=cyl('S02 Cradle',33.4,38,74,26.4,216,e=1.1)
hoop.data.transform(Mat.Rotation(radians(.31),4,'Z'))
for sign in (-1,1):part(cyl('S03 Thread seat '+str(sign),3.5,43.5,52.2,2.52,48,(0,0,56),(sign,0,0)),pin)
liner=part(cyl('S04 Grip liner',26.4,38.6,73.4,26,216),black,'D_elastomer')
# Smooth sweep in a vertical plane. Inner tips terminate in bonded ends in through bores.
def cord(n,A,B):
    d=(B-A).normalized();q=V((0,0,1));side=d.cross(q);length=(B-A).length
    def pt(u,z):return A+d*u+q*z
    def cubic(a,b,c,e,t):return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+e*t**3
    top=[pt(0,65),pt(0,74)]+[cubic(pt(0,74),pt(0,83),pt(7,78),pt(length-3,69),j/20) for j in range(1,21)]+[cubic(pt(length-3,69),pt(length-1,68),pt(length,67),pt(length,64),j/10) for j in range(1,11)]
    points=top+[pt(length,63),pt(length,62),pt(length,56),pt(length,50),pt(length,49)]+[V((p.x,p.y,112-p.z)) for p in top[::-1]]
    N=20; vv=[];ff=[]
    for j,p in enumerate(points):
        tan=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized();ort=tan.cross(side)
        for i in range(N):
            t=tau*i/N;vv.append(p+1.52*(cos(t)*side+sin(t)*ort));h=j*N+i;k=j*N+(i+1)%N
            if j:ff.append((h-N,k-N,k,h))
    ff.extend([tuple(range(N)),tuple(range(len(vv)-N,len(vv)))]);return fix(geom(n,vv,ff))
for k in range(4):
    for sign in (-1,1):
        a=45+k*90;A=xy(30,a+sign*7);B=xy(48,a+sign*32);idx=str(k+1)+('a' if sign<0 else 'b')
        for o,p0 in [(hoop,B),(collar,A)]:cut(o,rod('drill',p0+V((0,0,32)),p0+V((0,0,82)),1.76 if o==hoop else 1.6,32))
        c=part(cord('S05 Cord '+idx,A,B),hot);mate(c,hoop,'z');mate(c,collar,'z')
        for j,z in enumerate([48.65,62]):part(cyl('S06 Guide '+idx+str(j),2.84,z,z+1.35,1.64,40,B,e=.28),gun,'F_trim')
cut(hoop,rod('bush',(-60,0,56),(60,0,56),3.6,56))
for sign in (-1,1):cut(hoop,box('flat',(sign*57.4,0,56),(10,25,20)))
part(hoop,dark,'C_suspension');part(collar,navy,'C_suspension');mate(collar,liner,'z')
for z in (40.4,70.4):part(cyl('S07 Cuff '+str(z),33.65,z,z+1.2,33.4,216,e=.12),gun,'F_trim')
for z in ():part(cyl('S08 Pinstripe '+str(z),53.12,z,z+.65,53,240),gun)
group('04  /  Barrel and gain')
# Outer diameter max 52. The rear openings are true cuts.
body=lat('M01 Barrel',[(3.25,18),(25.25,18),(25.86,18.75),(25.86,23),(26,23.32),(26,76),(25.86,76.35),(25.86,94.5),(25.55,95.2),(25.55,96),(23.5,96),(23.5,21),(3.25,21)],216)
def pill(w,h,x,z,N=18):return arc(x+(w-h)/2,z,h/2,-90,90,N)+arc(x-(w-h)/2,z,h/2,90,270,N)
cut(body,prism('USB aperture',pill(11.4,5.8,7.5,29),18,32));cut(body,rod('TRS aperture',(-7.5,18,29),(-7.5,32,29),3.65,64));part(body,navy,'G_housing');mate(body,liner,'z')
knob=part(lat('M02 Gain drum',[(0,0),(22.5,0),(24,.55),(25,1.55),(25.75,2.5),(25.75,14.7),(25.25,15.45),(24,16),(3.1,16),(3.1,6),(0,6)],360,flute=lambda j,i: [0,-.08,-.74,-.08][i%4] if j in [4,5] else 0),dark,'G_housing')
part(cyl('M03 Drag gasket',23.8,16,18,3.25,e=.36),black,'D_elastomer');part(cyl('M04 Gain edge',24.1,16.5,17.35,23.8,e=.1),cu,'F_trim');part(cyl('M05 Shaft',3,6,21,0,64),steel)
part(box('M06 Encoder',(0,0,25.5),(12,9,9)),gun,'',.65)
part(cyl('M07 Neck trim',26,95.2,96,25.55,216),cu,'F_trim')
# Embossed enamel ticks and custom geometric wordmark, built from solids.
def strokes(n,polys,m,wrap=None):
    vv=[];ff=[]
    for poly in polys:
        H=len(vv);N=len(poly)
        for j in (0,1):
            for x,z in poly:vv.append(wrap(x,z,j))
        ff.extend([tuple(range(H,H+N)),tuple(range(H+N,H+2*N))]);ff.extend((H+i,H+(i+1)%N,H+(i+1)%N+N,H+i+N) for i in range(N))
    return part(fix(geom(n,vv,ff)),m)
def rect(x,z,w,h):return [(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)]
def face(x,z,j):return ((25.85+j*.15)*sin(x/26),-(25.85+j*.15)*cos(x/26),z)
strokes('M08 Gain divisions',[rect(i*2.3,20.6,.46 if i%5==0 else .3,2.4 if i%5==0 else 1.26) for i in range(-12,13)],silk,face)
strokes('M09 Pointer',[rect(0,8.8,1.35,10.8)],hot,lambda x,z,j:(x,-25.73-.17*j,z))
# Seven original letter outlines. Q and D are assembled from separated strokes.
letters={'Q':[[(0,0),(0,5),(3.7,5),(3.7,2.35),(2.9,2.35),(2.9,4.2),(.8,4.2),(.8,.8),(2,.8),(2,0)],[(1.46,1.87),(2.28,1.87),(4.12,0),(3.1,0)]], 'U':[[(0,5),(.8,5),(.8,.8),(2.9,.8),(2.9,5),(3.7,5),(3.7,.64),(3.06,0),(.64,0),(0,.64)]], 'A':[[(0,0),(1.48,5),(2.34,5),(3.82,0),(2.96,0),(1.91,3.62),(.86,0)],rect(1.91,1.22,.75,.6)],'D':[[(0,0),(0,5),(2.66,5),(3.74,3.97),(3.74,1.03),(2.66,0),(1.08,0),(1.08,.8),(2.35,.8),(2.92,1.37),(2.92,3.63),(2.35,4.2),(.8,4.2),(.8,0)]], 'M':[[(0,0),(0,5),(.82,5),(2.18,2.56),(3.54,5),(4.36,5),(4.36,0),(3.55,0),(3.55,3.35),(2.18,1.02),(.81,3.35),(.81,0)]], 'I':[rect(.4,2.5,.8,5)],'C':[[(0,.7),(0,4.3),(.7,5),(3.6,5),(3.6,4.2),(.83,4.2),(.83,.8),(3.6,.8),(3.6,0),(.7,0)]]}
polys=[];left=0
for ch in 'QUADMIC':
    polys.extend([[(left+x,z) for x,z in p] for p in letters[ch]]);left+=max(x for p in letters[ch] for x,z in p)+1.21
strokes('M10 Quadmic logotype',[[((x-(left-1.21)/2)*.77,83.8+z*.77) for x,z in p] for p in polys],silk,face)
strokes('M11 Level mark',[rect((i-1.5)*1.62,91,.92,h) for i,h in enumerate((2,4.4,3.2,1.65))],hot,face)
# Rear panel socket shells with a real through lumen.
def sleeve(n,p,q,a,b):
    N=len(p);vs=[(x,y,z) for y in (a,b) for path in (p,q) for x,z in path];fs=[]
    for i in range(N):
        j=(i+1)%N
        for k,l in [(0,1),(1,3),(3,2),(2,0)]:fs.append((k*N+i,k*N+j,l*N+j,l*N+i))
    return fix(geom(n,vs,fs))
group('05  /  I-O and electronics')
part(sleeve('I01 USB C bezel',pill(10.8,5.25,7.5,29),pill(9.25,3.58,7.5,29),18,25.98),steel)
part(prism('I02 USB C tongue',pill(6.8,.77,7.5,29),18,25.15),black)
part(box('I03 USB module',(7.5,12.4,29),(10,11.2,6.4)),dark,'',.4)
part(cyl('I04 TRS bushing',3.4,16.8,25.98,1.81,72,(-7.5,0,29),(0,1,0),.25),cu)
part(box('I05 Monitor module',(-7.5,11.8,29),(8.5,10,8.5)),black,'',.5)
board=box('I06 Main PCB 36x100',(0,6,72),(36,1.6,100))
for x in (-15,15):
    rail=box('I07 Spine '+str(x),(x,12.75,71.5),(4.4,1.9,101))
    for z in (26,118):
        tag=f'{x} {z}';cut(board,rod('via',(x,0,z),(x,10,z),1.15,40));cut(rail,rod('seat',(x,9,z),(x,16,z),1.1,40))
        st=part(cyl('I08 M2 spacer '+tag,2.1,6.8,11.8,1.01,48,(x,0,z),(0,1,0)),pin);mate(st,board,'x',3)
        part(lat('I09 M2 screw '+tag,[(0,3.8),(1.4,3.8),(1.88,4.2),(1.88,5.2),(1,5.2),(1,13.6),(0,13.6)],40,(x,0,z),(0,1,0)),steel)
    part(rail,gun,'H_carrier');mate(body,rail,'z')
    rib=box('I17 Rail foot '+str(x),(x,16.85,67),(4.4,6.3,30));cut(rib,cyl('conform',23.38,42,92,0,216),'INTERSECT');part(rib,navy,'H_carrier');mate(rail,rib,'z')
part(board,pcb);part(box('I10 Codec',(0,4.4,70),(10,1.6,10)),dark,'',.35)
for i in range(5):part(box('I11 Header '+str(i),(-10+5*i,3.7,106),(3,3,5)),pin,'',.32)
bridge=part(box('I12 Transducer shelf',(0,6,123.5),(34,15,3)),gun,'H_carrier',.42)
# Face-forward 25 mm capsule carrier. 16 mm sleeve also exported as an optional part.
seat=box('I13 Capsule saddle',(0,5,140),(31,9,30));cut(seat,rod('capsule',(0,-10,140),(0,20,140),12.7,96));part(seat,black,'H_carrier',.6)
part(cyl('I14 Capsule 25',12.5,-6,9.5,0,96,(0,0,140),(0,1,0),.5),pin);part(cyl('I15 Diaphragm',11,-6.25,-6,0,96,(0,0,140),(0,1,0)),gold)
part(cyl('I16 Capsule sleeve',12.7,.6,9.4,12.5,96,(0,0,140),(0,1,0)),black)
# Front of the receptacles follows the tangent relief in the barrel.
for o in objs:
    if o.name[:3] in ['I01','I02','I04']:
        for v in o.data.vertices:
            if v.co.y>24:v.co.y+=sqrt(25.95**2-v.co.x**2)-26.06

group('06  /  Honeycomb and touch')
def grille():
    # Construct a single continuous hex lattice from integer half-pitch indices.
    N=60; rows=27;R=25.84;ri=24.62; h=tau*R/N/sqrt(3)/2;shift=128.5-1.5*(rows-1)*h
    vv=[];ff=[];idx={};edges=set()
    def vert(u,z,r):
        k=(round(u%(2*N),6),round(z,6),r)
        if k not in idx:
            a=pi*u/N;idx[k]=len(vv);vv.append((r*sin(a),-r*cos(a),z))
        return idx[k]
    for j in range(rows):
        for i in range(N):
            if j in [0,rows-1] and i%5==0:factor=.53
            else:factor=.77
            mid=2*i+j%2;z=shift+j*3*h;corners=[(0,-2),(1,-1),(1,1),(0,2),(-1,1),(-1,-1)]
            rings=[[vert(mid+dx*f,z+dz*h*f,r) for dx,dz in corners] for f,r in [(1,R),(factor,R),(factor,ri),(1,ri)]]
            for u,v in zip(rings,rings[1:]):
                for k in range(6):ff.append((u[k-1],u[k],v[k],v[k-1]))
            for k in range(6):
                edge=tuple(sorted((rings[0][k-1],rings[0][k])))
                if edge in edges:edges.remove(edge)
                else:edges.add(edge)
    rev={i:key for key,i in idx.items()}
    for a,b in edges:
        u,z,_=rev[a];v,w,_=rev[b];end=161 if z>128 else 96
        seq=[(a,b),(vert(u,end,R),vert(v,end,R)),(vert(u,end,ri),vert(v,end,ri)),(vert(u,z,ri),vert(v,w,ri))]
        for (a1,b1),(a2,b2) in zip(seq,seq[1:]):ff.append((a1,b1,b2,a2))
    assert len(edges)==4*N
    return geom('M12 Perforated lattice',vv,ff)
mesh=part(grille(),gold,'J_grille');mate(mesh,body)
part(cyl('M13 Pop filter',24.52,96,161,22.25,144),foam,'D_elastomer')
crown=part(lat('M14 Crown',[(19.8,161),(25.55,161),(26,161.5),(26,164.6),(25.85,165.4),(25.2,166.35),(24.4,167),(23.5,167.45),(22.9,167.45),(22.9,164),(19.8,164)],192),navy,'G_housing');mate(mesh,crown)
part(lat('M15 Light pipe',[(20.65,164),(22.9,164),(22.9,167.45),(22.55,167.88),(22.2,168),(21.12,168),(20.65,167.75)],192),lamp,'K_optics')
part(lat('M16 Touch dish',[(0,164),(20.65,164),(20.65,167.75),(20.2,167.85),(19.6,167.74),(16,167.35),(12,167.02),(8,166.85),(0,166.85)],192),dark,'G_housing')
part(cyl('M17 Capacitive electrode',17.5,163.4,164,0,96),pin)
# Mute logo rendered as separated silk paths.
icon=[arc(0,2.98,1.85,0,180,16)+[(-1.85,2.58),(1.85,-.46)],arc(0,-.4,1.85,180,300,16)+[(-1.85,.65)],rect(0,-5.5,.8,1.38),rect(0,-6.8,4.75,.74)]
for a,b in [(180,301),(348,360)]:icon.append(arc(0,-.38,4.22,a,b,22)+arc(0,-.38,3.54,b,a,22))
icon.append([(-5.3,4.07),(-4.8,4.77),(5.36,-3.54),(4.85,-4.2)])
strokes('M18 Mute glyph',icon,silk,lambda x,z,j:(x,z,166.85+.075*j))
# Alternate capsule inserts share the same saddle. Stored separately from the fitted assembly.
options=[]
opt=cyl('V01 16mm sleeve',12.55,.6,9.4,8.15,96,(0,0,140),(0,1,0),.25);options.append(opt)
opt=cyl('V02 MEMS adapter',12.55,.65,9.35,0,96,(0,0,140),(0,1,0),.25)
cut(opt,box('window',(0,4.9,140),(17,12,9)));cut(opt,box('pocket',(0,1,140),(20.4,4,12.4)));options.append(opt)
option_data={}
for o in options:
    fix(o,True);option_data[o.name]=([tuple(v.co) for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons]);bpy.data.objects.remove(o,do_unlink=True)
# Normalize every part. Retain local coordinates separately for manufacture.
Tilt=Mat.Translation((0,0,131))@Mat.Rotation(radians(-12),4,'X')@Mat.Translation((0,0,-56))
scale=Mat.Scale(.001,4);raw={};stats=[]
for o in objs:
    fix(o,True);me=o.data;vs=[tuple(v.co) for v in me.vertices];ts=[tuple(p.vertices) for p in me.polygons];raw[o.name]=(vs,ts)
    if o['moving']:me.transform(Tilt)
    me.transform(scale);me.update()
    # Place the edit pivot at each part's bounds centre.
    centre=V(tuple((max(x)+min(x))*.5 for x in zip(*(tuple(v.co) for v in me.vertices))))
    me.transform(Mat.Translation(-centre));o.location=centre;me.update()
    if o.name[:3] in ['Y01','B03','S01','M01','S02','M12','B09','Y04','M02','B06']:
        m=o.modifiers.new('Face finish','WEIGHTED_NORMAL');m.keep_sharp=True;m.weight=35;m.mode='FACE_AREA_WITH_ANGLE'
        apply(o,m)
    if ah:ah.finalize_object(o)
    o.data.name=o.name
bpy.context.view_layer.update()
if ah:
    bb=ah.world_bounds(fork);assert abs(bb['size'][0]-.13)<1e-5
    checks=[ah.check_overlap(i,j,k,(d-.01)/1000) for i,j,k,d in mates];print('MATES',len(checks),[x for x in checks if not x['ok']]);print('TRANSFORMS',ah.audit_transforms())
    (work/'connections.json').write_text(json.dumps(checks,indent=2))
s.world=bpy.data.worlds.new('Ambient');s.world.color=(.34,.39,.45)
save(work/'02_assembly.blend')
# Audit each triangle shell, excluding shared vertices in the self-overlap query.
for o in objs:
    vs,ts=raw[o.name];tree=BVHTree.FromPolygons(vs,ts,all_triangles=True,epsilon=0)
    hits=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(ts[i]).intersection(ts[j])]
    bm=bmesh.new();bm.from_mesh(o.data);bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);vol=bm.calc_volume(signed=True)*1e9;bm.free()
    if bad or hits or vol<=0:print('DEFECT',o.name,bad,len(hits),hits[:4],vol)
    dims=[round(max(v)-min(v),4) for v in zip(*vs)];stats.append([o.name,o['plate'] or 'reference',o.data.materials[0].name,len(vs),len(ts),*dims,round(vol,4),bad,len(hits)])
with (out/'qa/parts.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['part','plate','material','vertices','triangles','x_mm','y_mm','z_mm','volume_mm3','bad_edges','self_pairs']);w.writerows(stats)
print('TOTAL',len(stats),sum(x[4] for x in stats))
if '--deliver' in sys.argv:
    assert all(row[-1]==row[-2]==0 and row[-3]>0 for row in stats)
    for script in ['plates.py','studio.py']:
        path=Path(__file__).with_name(script);exec(compile(path.read_text(),str(path),'exec'))
