"""Headless Blender 5.3. Model and original product still. Run from project root."""
import bpy,sys,os,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draft import *
from mathutils import Vector,Matrix
from math import exp,sqrt,log
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='MILLIMETERS'
O=bpy.data.objects
mats={}
def colour(hex): return tuple(((int(hex[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def material(key,hex,cloth=False,rough=.58,met=0):
    m=bpy.data.materials.new(key);m.use_nodes=True;m.diffuse_color=colour(hex);mats[key]=m
    nt=m.node_tree;n=nt.nodes;l=nt.links;b=n.get('Principled BSDF');b.inputs['Base Color'].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=met
    if cloth:
        b.inputs['Sheen Weight'].default_value= .12;b.inputs['Sheen Roughness'].default_value=.63
        v=n.new('ShaderNodeTexCoord');a=n.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=1850;a.inputs['Detail'].default_value=2;l.new(v.outputs['Object'],a.inputs[0]);s=n.new('ShaderNodeBump');s.inputs['Strength'].default_value=.36;s.inputs['Distance'].default_value=.00026;l.new(a.outputs['Fac'],s.inputs['Height']);l.new(s.outputs[0],b.inputs['Normal'])
    return m
for k,h in [('Lagoon','188780'),('Piping','10465A'),('Dune','F2E2C1'),('Sun','F5773C'),('Sky','75CBBE'),('Thread','A6E1CA'),('Dark','225365'),('Ice','B7E1D5'),('Tape','164859')]:material(k,h,True)
for k,h in [('Plastic','F9F4E6'),('Pearl','E7E6D8'),('Graphite','172D39'),('Cord','FAF7EC'),('Tangerine','FC9C51'),('Floor','E6E3D9')]:material(k,h,False,.34 if k!='Floor' else .85)
material('Silver','9DB2B6',False,.27,.8)
def group(name,loc):
    o=O.new(name,None);scene.collection.objects.link(o);o.location=Vector(loc)*.001;return o
opened=group('01  OPEN   |   320 x 210',(-78,0,0));rolled=group('02  ROLL   |   95 x 210 nominal',(169,1,47.5));root=opened
def attach(o,key):
    o.data.materials.append(mats[key]);o.parent=root;return o
def mesh(name,vs,fs,key,smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata([Vector(v)*.001 for v in vs],[],fs);me.update();o=O.new(name,me);scene.collection.objects.link(o)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(fs))
    return attach(o,key)
def grid(name,u,v,fn,key,thick=0):
    vs=[fn(i/u,j/v) for j in range(v+1) for i in range(u+1)];fs=[]
    for j in range(v):
        for i in range(u):
            k=i+(u+1)*j;fs.append((k,k+1,k+u+2,k+u+1))
    o=mesh(name,vs,fs,key)
    if thick:
        m=o.modifiers.new('Thickness','SOLIDIFY');m.thickness=thick*.001;m.offset=0
    return o
def box3(name,loc,dim,r,key,rot=(0,0,0)):
    x,y,z=[q/2 for q in dim];vs=[(a*x,b*y,c*z) for c in [-1,1] for b in [-1,1] for a in [-1,1]]
    o=mesh(name,vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],key)
    o.location=Vector(loc)*.001;o.rotation_euler=rot
    if r:
        be=o.modifiers.new('Soft edge','BEVEL');be.width=r*.001;be.segments=5;be.harden_normals=True
        o.modifiers.new('Weighted','WEIGHTED_NORMAL')
    return o
def box(n,x,y,z,w,h,d,r,c):return box3(n,(x-160,105-y,z),(w,h,d),r,c)
def wires(name,lines,r,key):
    cv=bpy.data.curves.new(name,'CURVE');cv.dimensions='3D';cv.bevel_depth=r*.001;cv.bevel_resolution=2;cv.use_fill_caps=True
    for pts in lines:
        s=cv.splines.new('POLY');s.points.add(len(pts)-1);s.points.foreach_set('co',[v for p in pts for v in (p[0]*.001,p[1]*.001,p[2]*.001,1)])
    o=O.new(name,cv);scene.collection.objects.link(o);return attach(o,key)
def op(x,y,z):return (x-160,105-y,z)
def line(n,pts,r,c):return wires(n,[[op(*p) for p in pts]],r,c)
def edge(n,x,y,w,h,r,z,d,c):
    p=shift(outline(w,h,r),x,y);line(n,[(a,b,z) for a,b in p+[p[0]]],d,c)
def stitch(n,pp,c='Thread',r=.26):
    runs=[]
    for p,q in zip(pp,pp[1:]):
        a=Vector(op(*p));b=Vector(op(*q));num=max(1,round((b-a).length/3));runs.extend([(a.lerp(b,k/num)),a.lerp(b,(k+.62)/num)] for k in range(num))
    wires(n,runs,r,c)
def slab(n,x,y,w,h,r,z1,z2,c):
    shape=shift(outline(w,h,r),x,y);N=len(shape);vs=[op(a,b,z) for z in [z1,z2] for a,b in shape];faces=[list(range(N)),list(reversed(range(N,2*N)))]+[(i,i+N,(i+1)%N+N,(i+1)%N) for i in range(N)]
    o=mesh(n,vs,faces,c,False);be=o.modifiers.new('Edge','BEVEL');be.width=.00095;be.segments=4;be.limit_method='ANGLE';return o
slab('P01 + P03 | shell',0,0,320,210,14,0,5.6,'Lagoon');slab('P02 | lining',2,2,316,206,12,4,7,'Dune')
edge('Bias tape',3,3,314,204,11,5.3,3,'Piping');edge('Facing stitch',6.5,6.5,307,197,8,7.22,.37,'Lagoon')
# Physical examples have no logos. Rolled study omits these items.
box('Slim cell',78,111,16,62,139,17,7,'Graphite');box('Adapter',259,84,21,55,72,28,8,'Plastic')
for x in [249,262]:box('USB recess',x,53,34.9,9,3,1.5,.65,'Graphite')
for i,(x,y,w,h,d) in enumerate(bays):
    z=7+d-1;path=shift(U(w,h),x,y)
    def wall(u,v):
        a,b=path[round(u*(len(path)-1))];t=1.8*sin(2*pi*v);return op(a+t*max(-1,min(1,(x+w/2-a)/25)),b-abs(t)*max(0,(b-y-h+12)/12),7+(z-7)*v)
    grid('P07 / P09 | gusset',len(path)-1,20,wall,'Dark',1.6)
    slab('P06 / P08 | foam front',x,y,w,h,10,z-1.3,z+1.3,'Lagoon');line('Welt',[(a,b,z) for a,b in path],1.3,'Piping')
    box('Mouth trim',x+w/2,y+2,z+1.2,w+1,6,2.8,1.35,'Sky');stitch('Hem',[(x+1,y+3,z+2.7),(x+w-1,y+3,z+2.7)])
    stitch('Edge',[(x+3,y+7,z+1.5),(x+3,y+h-10,z+1.5)]);stitch('Edge',[(x+w-3,y+7,z+1.5),(x+w-3,y+h-10,z+1.5)])
    # Small woven tab folded over the binding
    box('Tab',x+w-15,y+6,z+3,11,15,1.6,.7,'Sun');stitch('Tab tack',[(x+w-20,y+11,z+3.9),(x+w-10,y+11,z+3.9)],'Dune')
    for j in range(2):line('Soft wave',[(x+5+t*(w-10)/64,y+h-19-j*6+2.4*cos(2*pi*t/64),z+1.39) for t in range(65)],.52,'Sky')
# Mesh pocket and zipper
box('P10 | placket',171,56,8.4,86,22,2.6,1.2,'Sky');box('Tape',171,73,9,86,13,2.5,1,'Tape')
for i in range(41):box('Zip coil',131+2*i,73,10.5,1.48,3,1.2,.5,'Pearl')
box('Slider',197,73,12,11,8,5,1.5,'Silver');line('Pull',[(197,73,13),(193,77,18),(184,84,22),(181,82,22),(193,73,15),(197,73,13)],1.2,'Sun')
box('Earbuds case',170,111,17.8,56,42,21,10,'Plastic');box('Inlay',170,107,28,50,1,.6,.25,'Graphite');box('Indicator',170,117,28.4,3,1,1,.4,'Lagoon')
def net(x,y):
    q=max(abs(x-170)-21,abs(y-111)-14,0);return op(x,y,8+22*max(0,min(1,1-q/16)))
for slope in [-1,1]:
    lines=[]
    for k in range(-70,160,4):
        pts=[net(x,79+k+slope*(x-128)) for x in range(128,215) if 0<=k+slope*(x-128)<=66]
        if len(pts)>1:lines.append(pts)
    wires('P11 | stretch mesh',lines,.46,'Dark')
for x in [129,213]:box('Net edge',x,111.5,8.6,3,67,2,1,'Lagoon')
box('Net hem',171,144,8.5,86,3,2,1,'Lagoon');box('Net crown',171,79,9,86,3,2,1,'Dark')
# Stylus and four independently held cable bundles
line('Pen',[(21,38,12),(21,188,12)],4.7,'Plastic');line('Pen ring',[(21,48,12),(21,51,12)],4.83,'Tangerine');line('Nib',[(21,188,12),(21,194,12)],2,'Graphite')
for j,(x,y,w,h,ll) in enumerate(loops):
    if j>=2:
        for k in [0,1]:
            a=w*.28-k*3;b=h*.5+10-k*2.6;co='Cord' if j in (2,4) else 'Dark';p=shift(outline(2*a,2*b,a-.2),x+w/2-a,y-b);line('Braided lead',[(xx,yy,10.1+2.1*k) for xx,yy in p+[p[0]]],1.68,co)
        box('Plug',x+w*.32,y+17,14,7.7,10,4.8,1.4,co);box('Tip',x+w*.32,y+24,14,6.7,5,2.5,.8,'Silver')
    lift=10.6 if j<2 else 8.8
    def el(u,v):return op(x+w*u,y+h*(v-.5),8+lift*(sin(pi*u)**.49))
    grid('E%d | elastic'%(j+1),40,5,el,'Sun',1.65)
    for a in (x,x+w):
        box('Anchor',a,y,8.3,3.1,h,1.9,.7,'Sun');stitch('Bartack',[(a,y-h/2+.5,9.35),(a,y+h/2-.5,9.35)],'Dune',.32)
    for v in (.1,.9):wires('Rib',[[Vector(el(t/40,v))+Vector((0,0,.9)) for t in range(41)]],.19,'Dune')
# Raised anti-spill flap, curved back to expose the compartments
ang=1.045
def hood(u,v):
    a=v*98;sh=18-sqrt(max(0,18**2-max(0,a-80)**2));x=14+sh+(292-2*sh)*u
    return op(x,3-a*cos(ang)+2*sin(u*4*pi)*v,7+a*sin(ang)+v*2.5*cos(u*4*pi))
grid('P04 P05 | flap lifted',100,58,hood,'Sky',2.8)
for s in [0,1]:wires('Facing',[[hood(s,i/70) for i in range(71)]],1.15,'Lagoon')
wires('Facing',[[hood(i/140,1) for i in range(141)]],1.15,'Lagoon');wires('Edge stitch',[[Vector(hood(i/120,.956))+Vector((0,-1.5,.8)),Vector(hood((i+.6)/120,.956))+Vector((0,-1.5,.8))] for i in range(2,118)],.26,'Dune')
# Running-stitch cloud emblem on the facing. Coordinates are shared with the transfer sheet.
from draft import cloud
for path in cloud():
    lines=[]
    for (a,b),(x,y) in zip(path,path[1:]):
        lines.append([Vector(hood(u/292,v/98))+Vector((0,-1.35,.87)) for u,v in [(a,b),(x,y)]])
    wires('Cloud | satin outline',lines,.76,'Dune')
# The closure is shown tucked underneath in this view.
root=rolled
# Arc-length parameterisation of spiral mid-surface, R(s)^2 = R0^2 + 2 k s.
k=(43**2-34**2)/(2*320)
def rad(x):return sqrt(34**2+2*k*x)
def theta(x):return (rad(x)-rad(200))/k+.16
def roll(x,y,z=0):
    t=theta(x);r=rad(x)+z
    # Leave room for side-release hardware in the illustrated unloaded closure.
    # The neck is an imposed shape, never a prediction of fastening loads.
    neck=exp(-((y-105)/21)**4)
    r-=neck*(4.8+2.4*exp(-((2*sin((t-.16)/2))/.46)**4))
    return (r*sin(t),105-y,r*cos(t))
def puff(x,y):
    dist=min(abs(y-wave(x,i)) for i in range(5));return 4.5-3.85*exp(-(dist/5)**2)-.6*exp(-(dist/11)**2)-1.8*exp(-(min(x,320-x,y,210-y)/4)**2)-.26*(1-cos(pi*x/20))
def outer(u,v):
    y=v*210;d=max(0,14-min(y,210-y));off=14-sqrt(196-d*d);x=off+(320-2*off)*u;return roll(x,y,puff(x,y))
grid('P01 | quilted arc',260,160,outer,'Lagoon',.55)
grid('P02 | interior',156,20,lambda u,v:roll(u*320,2+206*v,-2.9),'Dune',.7)
for i in range(5):
    wires('Quilt valley',[[roll(x,wave(x,i),puff(x,wave(x,i))+.23) for x in range(1,320)]],.36,'Piping')
    wires('Quilt stitch',[[roll(x+t,wave(x+t,i),puff(x+t,wave(x+t,i))+.56) for t in [0,1,2]] for x in range(2,317,3)],.21,'Thread')
for y in [3,207]:
    wires('Rolled binding',[[roll(x,y,0) for x in range(1,320)]],3,'Piping');wires('Binding stitch',[[roll(x,y,2.96),roll(x+2,y,2.96)] for x in range(2,316,3)],.22,'Ice')
    for q,c in [(-2.9,'Dune'),(-4.4,'Sky'),(-6.1,'Dark')]:wires('Inner folds',[[roll(x,6 if y==3 else 204,q) for x in range(6,238)]],1.24,c)
for x in [3,317]:wires('Rolled vertical trim',[[roll(x,y,0) for y in range(3,208)]],3.0,'Piping')
# 20 mm adjustable strap and contoured two-part side release hardware
T=.16
def belt(a,b,r=48):return (r*sin(a+T),b,r*cos(a+T))
grid('20 mm | cinch',200,8,lambda u,v:belt(.36+u*(2*pi-.72),v*20-10,41.9-.5*cos(v*pi*2)),'Sun',1.35)
for b in [-8,8]:wires('Selvedge',[[belt(.37+t*.04,b,42.5),belt(.39+t*.04,b,42.5)] for t in range(138)],.23,'Dune')
for b in [-6,-3,0,3,6]:wires('Web grain',[[belt(.36+t*(2*pi-.72)/130,b,43.0-.5*cos((b+10)*pi/10)) for t in range(131)]],.17,'Tangerine')
def hardware(n,x,y,z,w,h,d,r,c):
    z-=8.7
    box3(n,(x*cos(T)+z*sin(T),y,z*cos(T)-x*sin(T)),(w,h,d),r,c,(0,T,0))
hardware('Receiver',-4,0,49,22,26,8,3,'Graphite');hardware('Lock cover',-5,0,52,17,24,4.6,2,'Plastic');hardware('Tongue',9,0,49,10,22,6,1.8,'Graphite')
for sign in [1,-1]:
    hardware('Release',6,sign*11.3,50,11,4,4,1.6,'Plastic')
    hardware('Bar',sign*19,0,46,4,26,5,1.6,'Graphite')
    for s in [1,-1]:hardware('Loop',sign*15,s*11.6,47,10,3.2,5,1.4,'Graphite')
    hardware('Return',sign*18,0,48,5,19.8,2.6,1,'Sun')
for x in [-8,-5,-2]:hardware('Grip',x,0,54.2,1,11,.9,.42,'Pearl')
grid('Tail return',44,5,lambda u,v:belt(-.48-.97*u,v*20-10,44.05),'Sun',1.5)
grid('Keeper',9,4,lambda u,v:belt(-1.03-.18*u,v*23-11.5,45.9),'Piping',2)
# Studio and export
root=None
scene.world=bpy.data.worlds.new('Daylight');scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.79,.88,1,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value= .36
scene.render.engine='CYCLES';scene.cycles.samples=18;scene.cycles.use_denoising=True;scene.cycles.max_bounces=4;scene.render.resolution_x=2048;scene.render.resolution_y=1536;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Very High Contrast';scene.view_settings.exposure=-.76;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.filepath='//thumbnail.png'
box3('Seamless', (0,0,-7),(4000,4000,10),1,'Floor')
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for name,pos,pow,size,col in [('North',(-.22,-.26,.54),5,.38,(1,.93,.83)),('Fill',(.36,-.08,.35),1.1,.31,(.8,.91,1)),('Rim',(.1,.38,.42),4.2,.32,(1,.98,.87))]:
    data=bpy.data.lights.new(name,'AREA');data.energy=pow;data.shape='DISK';data.size=size;data.color=col;o=O.new(name,data);scene.collection.objects.link(o);o.location=pos;aim(o,(0,0,.03))
data=bpy.data.cameras.new('Studio');cam=O.new('Studio',data);scene.collection.objects.link(cam);scene.camera=cam;cam.location=(.26,-.71,.91);aim(cam,(-.016,.015,.038));data.type='ORTHO';data.ortho_scale=.585;data.clip_start=.001
rolled.rotation_euler.z=-.12;opened.rotation_euler.z=.04
bpy.context.view_layer.update()
if 'preview' not in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('scene.blend'))
    bpy.ops.object.select_all(action='DESELECT')
    for o in scene.objects:
        if o.parent in [opened,rolled] or o in [opened,rolled]:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath('model.glb'),use_selection=True,export_format='GLB',export_apply=True,export_yup=True,export_materials='EXPORT')
    scene.render.filepath=os.path.abspath('thumbnail.png')
else:
    scene.cycles.samples=4;scene.render.resolution_percentage=50;scene.render.filepath=os.path.abspath('preview.png')
bpy.ops.render.render(write_still=True)
