# SPDX-License-Identifier: MIT
# blender -b build/01_product.blend -P studio.py -- scene.blend
# Set contacts: desktop z0, speaker D(-115..2,0) flush on deck; converter
# z11 seated inside shelf. MIDI keys have a common backplate, dial bezels
# anchored at the face, speaker drivers overlap baffle behind their flanges.
import bpy,bmesh,sys,os,math,random
from pathlib import Path
from mathutils import Matrix,Vector
from math import pi,radians,sin,cos
random.seed(101)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=160;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.023;sc.cycles.adaptive_min_samples=12
sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';sc.cycles.max_bounces=7;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3;sc.cycles.sample_clamp_indirect=5
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.resolution_percentage=100;sc.render.resolution_x=2048;sc.render.resolution_y=1152
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-1.03
sc.world=bpy.data.worlds.new('Studio skylight');sc.world.use_nodes=True
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.54,.67,.83,1);bg.inputs[1].default_value=.18
bpy.context.preferences.filepaths.save_version=0
U=lambda v:Vector(v)*.001
R=lambda a: Matrix.Rotation(radians(a),4,'Z')
T=lambda v:Matrix.Translation(U(v))
I=Matrix.Identity(4)
def collection(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
studio=collection('03   /   Walnut room');keys=collection('04   /   Synth');lead=collection('05   /   Patch lead');play=collection('06   /   Monitor + DAC');rig=collection('07   /   Photography')

def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def material(name,c,r=.4,metal=0,emit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);b=bs(m);b.inputs['Base Color'].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=emit
    return m
def texture(m,scale,amp,dist,wood=False):
    nt=m.node_tree;new=nt.nodes.new;connect=nt.links.new
    tc=new('ShaderNodeTexCoord');tc.location=(-1150,40);mul=new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=scale;mul.location=(-950,40);connect(tc.outputs['Object'],mul.inputs[0]);
    n=new('ShaderNodeTexNoise');n.location=(-740,40);n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=4.5 if wood else 2;n.inputs['Roughness'].default_value=.61;n.inputs['Distortion'].default_value=.47 if wood else .05;connect(mul.outputs[0],n.inputs['Vector'])
    b=new('ShaderNodeBump');b.location=(-260,-180);b.inputs['Strength'].default_value=amp;b.inputs['Distance'].default_value=dist;connect(n.outputs[0],b.inputs['Height']);connect(b.outputs[0],bs(m).inputs['Normal'])
    ramp=new('ShaderNodeValToRGB');ramp.location=(-460,110);connect(n.outputs[0],ramp.inputs[0]);rr=ramp.color_ramp
    r=bs(m).inputs['Roughness'].default_value;rr.elements[0].position=.27;rr.elements[0].color=(r-.065,)*3+(1,);rr.elements[1].position=.72;rr.elements[1].color=(r+.065,)*3+(1,);connect(ramp.outputs[0],bs(m).inputs['Roughness'])
    if wood:
        col=new('ShaderNodeValToRGB');col.location=(-420,400);connect(n.outputs[0],col.inputs[0]);cr=col.color_ramp
        cr.elements[0].position=.22;cr.elements[0].color=(.040,.016,.009,1);cr.elements[1].position=.78;cr.elements[1].color=(.39,.202,.092,1)
        for u,c in [(.39,(.124,.045,.019)),(.49,(.217,.096,.043)),(.535,(.183,.077,.030)),(.62,(.265,.126,.056))]:cr.elements.new(u).color=(*c,1)
        for e in cr.elements:e.color=tuple(.62*x+.38*y for x,y in zip(e.color,(.087,.049,.032,1)))
        connect(col.outputs[0],bs(m).inputs['Base Color'])
chalk,orange=[bpy.data.materials.get(n) for n in ['01 | Chalk • PETG','02 | Persimmon • TPU']]
texture(chalk,(3700,3700,3700),.34,.000066);texture(orange,(3200,3200,3200),.32,.00007)
wood=material('Open pore walnut',(.21,.114,.06),.39);texture(wood,(5.6,305,130),.22,.00012,True)
wall=material('Acoustic felt',(.026,.052,.055),.85);texture(wall,(850,850,850),.25,.00013)
ink=material('Powder • Carbon',(.018,.023,.029),.36);texture(ink,(1850,)*3,.18,.00006)
black=material('Graphite rubber',(.007,.01,.013),.48);gun=material('Gunmetal',(.085,.095,.11),.26,1);steel=material('Machined',(.6,.64,.65),.255,1);gold=material('Brass',(.78,.394,.098),.23,1)
keym=material('Ivory',(.73,.712,.664),.28);body=material('Petrol • satin',(.045,.10,.115),.32);texture(body,(3300,)*3,.18,.00004)
bronze=material('Aluminium • copper',(.69,.231,.063),.32,1);paper=material('Coated paper',(.034,.035,.039),.55);texture(paper,(4800,)*3,.18,.00006)
amber=material('Power',(.99,.19,.02),.26,0,3.5);mint=material('Signal',(.035,.82,.55),.29,0,2.4)

def apply(o,md):
    with bpy.context.temp_override(active_object=o,object=o,selected_objects=[o],selected_editable_objects=[o]):bpy.ops.object.modifier_apply(modifier=md.name)
def mesh(name,v,f,m,bevel=0,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata([U(t) for t in v],[],f);me.update();o=bpy.data.objects.new(name,me);coll.objects.link(o);me.materials.append(m)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    if bevel:
        md=o.modifiers.new('Soft edge','BEVEL');md.width=.001*bevel;md.segments=6 if bevel>.38 else 2;md.limit_method='ANGLE';md.harden_normals=True;apply(o,md)
    if bevel or smooth:
        for p in me.polygons:p.use_smooth=True
        if bevel:
            md=o.modifiers.new('Normals','WEIGHTED_NORMAL');md.keep_sharp=True;apply(o,md)
    me.transform(M);me.update();return o
def box(name,center,size,m,r=0):
    v=[tuple(a+b*c*.5 for a,b,c in zip(center,size,k)) for k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    return mesh(name,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,r)
# Radial profiles measured outwards along -Y, with a hidden back wall.
def lathe(name,x,y,z,profile,m,N=96,axis='y',smooth=True):
    cap=profile[0][0]<.15 and profile[-1][0]<.15
    if cap:
        lo,hi=profile[0][1],profile[-1][1];profile=profile[1:-1]
    v=[];f=[];n=len(profile)
    for i in range(N):
        a=2*pi*i/N
        for k,(r,h) in enumerate(profile):
            a1,a2=r*cos(a),r*sin(a)
            v.append((x+a1,y-h,z+a2) if axis=='y' else (x+a1,y+a2,z+h))
            if cap and k==n-1:continue
            j=i*n+k;u=i*n+(k+1)%n;f.append((j,u,(u+n)%(N*n),(j+n)%(N*n)))
    if cap:
        for k,h in [(0,lo),(n-1,hi)]:
            a=len(v);v.append((x,y-h,z) if axis=='y' else (x,y,z+h))
            for i in range(N):f.append((a,i*n+k,((i+1)%N)*n+k))
    return mesh(name,v,f,m,0,smooth)
def dial(x,y,z,r,d,m,name='Dial',axis='y',N=64):
    b=min(.36,r*.13,d*.21)
    return lathe(name,x,y,z,[(.035,-.25),(r-b,-.25),(r,0),(r,d-b),(r-.28*b,d-.28*b),(r-b,d),(r-1.5*b,d),(.035,d)],m,N,axis)
def ring(x,y,z,r,t,m,b=.45):
    return lathe('Trim',x,y,z,[(r+b*cos(a*2*pi/16),t+b*sin(a*2*pi/16)) for a in range(16)],m)
def cord(name,pts,r,m):
    cv=bpy.data.curves.new(name,'CURVE');cv.dimensions='3D';cv.resolution_u=32;cv.bevel_depth=r*.001;cv.bevel_resolution=5;cv.use_fill_caps=True
    sp=cv.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for pt,co in zip(sp.bezier_points,pts):pt.co=M@U(co);pt.handle_left_type='AUTO';pt.handle_right_type='AUTO'
    ob=bpy.data.objects.new(name,cv);coll.objects.link(ob);cv.materials.append(m)

A=T((-96,-39,0))@R(-10);B=T((96,39,0))@R(0)
for o in list(sc.objects):
    o.location=(0,0,0);o.data.transform(A if o.name.startswith('A.') else B);o.data.update()
coll=studio;M=I
box('Desk',(0,-70,-22),(2100,1100,44),wood,5)
box('Felt',(0,495,360),(2100,30,900),wall,3)
slat=wood.copy();slat.name='Vertical oak'
next(n for n in slat.node_tree.nodes if n.type=='VECT_MATH').inputs[1].default_value=(130,305,6)
for i in range(-31,33):box('Diffuser',(i*31,464,393),(17,32,790),slat,2)
# Synthesis keyboard at the edge of the scene.
coll=keys;M=T((-365,196,0))@R(-6)
box('Synth',(0,0,12),(361,148,24),ink,5);box('Control panel',(0,45,22),(355,54,12),body,2)
for x in (156,131,106,81,56,31):
    for i in range(13):
        a=radians(-55+24*i);box('Scale',(x+10.8*cos(a),44+10.8*sin(a),28),(.59,.59,.16),keym,0)
    box('Status',(x,26,28),(5.2,1,.4),amber if x==156 else ink,.18)
for i in range(21):
    x=(i-10)*16
    box('Key',(x,-26,24),(15.5,86,10),keym,1.35)
    if i%7 in (0,1,3,4,5):box('Sharp',(x+8,-10,31),(9.6,54,12),black,1.5)
for i in range(6):
    x=156-i*25;dial(x,44,28,8.8,13,steel if not i else ink,'Encoder','z');box('Index',(x,49,40.95),(1.15,6,.42),orange,.15)
for i in range(8):box('Pad',(-147+i*18,42,28),(15,15,4),orange if i==3 else paper,1.6)
# Lead and contact, on desk clear of both bases.
coll=lead;M=T((197,39,0))@R(-26)
cord('Patch cable',[(0,0,4.8),(0,22,3),(25,63,2.45),(100,60,2.45),(130,10,2.45),(106,-48,2.45),(64,-130,2.45),(160,-264,2.45)],2.45,black)
for y,r,d,m in [(5,3.3,13,black),(-6,4.8,23,gun),(-27,4.72,3.7,bronze),(-30,3.95,3,black),(-32,3.17,24,gold),(-40,3.22,1.25,black),(-48,3.22,1.25,black)]:dial(0,y,4.8,r,d,m,'TRS')
for i in range(6):ring(0,-8,4.8,4.69,i*.94,steel,.16)
# Loaded alternative, one compact cabinet on the left deck.
coll=play;M=A@T((0,50,45))@Matrix.Rotation(-pi/12,4,'X')
box('Nearfield',(0,-56,87),(112,116,174),body,9)
box('Baffle',(0,-112,87),(108,10,170),ink,4.8)
# Low-frequency driver, graphite roll surround and concave diaphragm.
x,y,z=0,-117,59
dial(x,y,z,48,1.55,black,'Rebate');dial(x,y-.9,z,46.5,1.5,gun,'Basket');ring(x,y,z,46.2,2.0,steel,.27)
ring(x,y,z,39.25,2.7,black,4.32)
lathe('Cone',x,y,z,[(.12,1.8),(36.2,1.8),(36.15,4.8),(35,4.75),(32,4.05),(26,3.17),(20,2.93),(15,2.84),(.12,2.84)],paper)
ring(x,y,z,16.1,3.05,black,.6)
for i in range(8):ring(x,y,z,30+i*.7,3.76+i*.145,black,.095)
lathe('Dust cap',x,y,z,[(.025,2.8),(16,2.8)]+[(16*cos(i*pi/40),3.1+7.4*sin(i*pi/40)) for i in range(20)]+[(.025,10.5)],bronze)
for a in range(0,360,60):
    xx=44.9*cos(radians(a));zz=59+44.9*sin(radians(a));dial(xx,-119.3,zz,1.29,.48,black,'Socket',N=24);dial(xx,-119.77,zz,.62,.2,gun,'Hex',N=6)
z=136
dial(0,y,z,25,1.4,gun,'Waveguide');ring(0,y,z,24,1.35,black,.7)
lathe('Horn',0,y,z,[(.1,1),(23.6,1),(23,2),(22,2.45),(20,2.6),(17,2.38),(13,1.86),(10,1.7),(.1,1.7)],paper)
ring(0,y,z,10.6,2.1,bronze,.57)
lathe('Silk dome',0,y,z,[(.03,1.4),(10.4,1.4)]+[(10*cos(i*pi/40),1.8+6*sin(i*pi/40)) for i in range(20)]+[(.03,7.8)],black)
dial(39,-117,150,1.1,.5,mint,'Power',N=24)
# Headphone controller
M=A;box('DAC',(0,-23,22),(96,87,22),gun,3.7);box('Panel',(0,-66,22),(93,3,19),ink,1.48)
for x in (-37,-24):
    dial(x,-67.5,22,4.7,1.45,steel);dial(x,-68.96,22,3.25,.42,black);ring(x,-69.3,22,3.21,.03,gold,.27)
for j in range(9):
    for i in range(2):box('Level',(-9+j*2.7,-67.51,20.5+i*3),(1.55,.44,1.9),mint if j<5+i else (amber if j==6 and i else paper),.15)
dial(30,-67.5,22,9,1.3,black);dial(30,-68.8,22,8.3,8.9,steel);ring(30,-77.63,22,7.56,.01,gun,.1);box('Volume',(30,-77.68,27.6),(.65,.2,4),black,.07)
play.hide_render=True;play.hide_viewport=True
# Studio flags are outside the frame. Sun-warm strip across the back wall.
coll=rig;M=I
def light(name,p,look,w,sx,sy,c):
    l=bpy.data.lights.new(name,'AREA');l.energy=w;l.shape='RECTANGLE';l.size=sx*.001;l.size_y=sy*.001;l.color=c;o=bpy.data.objects.new(name,l);rig.objects.link(o);o.location=U(p);o.rotation_euler=(U(look)-o.location).to_track_quat('-Z','Y').to_euler();return o
light('Window',(-355,-245,535),(0,0,20),11.8,275,215,(1,.887,.748))
light('Strip',(150,350,360),(0,10,48),5.4,395,90,(1,.727,.484))
light('Fill',(400,-165,270),(0,0,35),2.2,240,340,(.59,.79,1))
light('Front card',(-105,-450,75),(0,0,32),.42,310,155,(1,.91,.85))

def cam(name,at,eye,lens,fstop):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);rig.objects.link(o);o.location=U(eye);o.rotation_euler=(U(at)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.005;d.clip_end=10;d.dof.use_dof=True;d.dof.focus_distance=(U(at)-o.location).length;d.dof.aperture_fstop=fstop;d.dof.aperture_blades=9;return o
sc.camera=cam('Cover',(-4,0,31),(428,-633,584),77,10)
cam('Listening',(-3,5,109),(375,-747,429),68,13)
cam('Return',(98,45,39),(440,380,374),81,15)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.clip_start=.001
sc.render.filepath='//renders/hero.png';bpy.context.view_layer.update()
print('Studio objects',len(sc.objects))
bpy.ops.wm.save_as_mainfile(filepath=str(Path(sys.argv[sys.argv.index('--')+1]).resolve()))
