# MIT · Blender 5.3 · load work/02_product.blend first. Metric studio, tabletop z=0.
import bpy,os,sys,bmesh,json,random,math
from mathutils import Vector,Matrix
from math import sin,cos,pi,radians
from pathlib import Path
P=Path('output').resolve();W=Path('work').resolve();sc=bpy.context.scene;random.seed(42);bpy.context.preferences.filepaths.save_version=0
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
else:ah=None
products=list(sc.objects)
def col(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
room=col('03  •  Hearth  /  set dressing');rig=col('04  •  Morning  /  cameras + lights')
def rgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def mat(n,h,r=.65):
    m=bpy.data.materials.new(n);m.diffuse_color=rgb(h);p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=rgb(h);p.inputs['Roughness'].default_value=r;return m
def texture(m,c0,c1,scale,dist):
    nt=m.node_tree;p=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');noise=nt.nodes.new('ShaderNodeTexNoise');noise.location=(-600,50);noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=3.5;noise.inputs['Roughness'].default_value=.71;co=nt.nodes.new('ShaderNodeTexCoord');co.location=(-830,50);nt.links.new(co.outputs['Object'],noise.inputs['Vector']);ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-320,130);ramp.color_ramp.elements[0].color=rgb(c0);ramp.color_ramp.elements[1].color=rgb(c1);nt.links.new(noise.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],p.inputs['Base Color']);b=nt.nodes.new('ShaderNodeBump');b.location=(-250,-210);b.inputs['Distance'].default_value=dist;b.inputs['Strength'].default_value=.24;nt.links.new(noise.outputs[0],b.inputs['Height']);nt.links.new(b.outputs[0],p.inputs['Normal'])
wall=mat('Lime plaster','e5d5ba');texture(wall,'c7ae92','fff3df',49,.0003);table=mat('Limed ash','dec9ad',.52);nt=table.node_tree;p=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');tex=nt.nodes.new('ShaderNodeTexImage');tex.image=next(im for im in bpy.data.images if 'ash.jpg' in im.name);tex.location=(-620,120);ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-330,140);ramp.color_ramp.elements[0].color=rgb('a78262');ramp.color_ramp.elements[1].color=rgb('fff0cf');nt.links.new(tex.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],p.inputs[0]);b=nt.nodes.new('ShaderNodeBump');b.location=(-200,-220);b.inputs['Distance'].default_value=.00018;b.inputs['Strength'].default_value=.25;nt.links.new(tex.outputs[0],b.inputs['Height']);nt.links.new(b.outputs[0],p.inputs['Normal'])
ceramic=mat('Biscuit ceramic','efe4ce',.44);texture(ceramic,'c0a981','fff7eb',1900,.000055);base=mat('Raw clay','a56643');green=mat('Green cloth','536552');terr=mat('Russet linen','a25235');pages=mat('Uncoated stock','f6e6c9');shade=mat('Linen blind','fff4df');twig=mat('Twigs','72522d');leaf=[mat('Olive '+str(i),c) for i,c in enumerate(('687438','354d29','52643a','819153','434f24'))]
def obj(name,v,f,ma,coll=room):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new(name,m);coll.objects.link(o);m.materials.append(ma);return o
def box(n,c,sz,ma,bevel=0,ang=0):
    x,y,z=[q/2 for q in sz];M=Matrix.Rotation(ang,3,'Z');v=[Vector(c)+M@Vector((i*x,j*y,k*z)) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]];o=obj(n,v,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],ma)
    if bevel:
        b=o.modifiers.new('Eased','BEVEL');b.width=bevel;b.segments=4;b.harden_normals=True;o.modifiers.new('Finish','WEIGHTED_NORMAL')
    return o
top=box('Sideboard',(0,0,-.018),(2,2.2,.036),table,.003);uv=top.data.uv_layers.new(name='Sawn');
for l in top.data.loops:
    x,y,z=top.data.vertices[l.vertex_index].co;uv.data[l.index].uv=(x/.51+.44,y/.365+.46)
box('Plaster',(0,.388,.34),(2,.014,1.0),wall);box('Lower trim',(0,.354,.018),(2,.04,.036),shade,.004)
for i in range(14):box('Folded linen',(-.46+i*.025,.253+sin(i*1.3)*.008,.36),(.036,.036,.7),shade,.014)
# fluted stoneware bottle
vx=-.208;vy=.127;N=256;v=[];f=[]
rings=[(.034,0),(.035,.003),(.035,.007),(.044,.009),(.048,.014),(.049,.023),(.048,.049),(.046,.068),(.042,.081),(.037,.090),(.029,.098),(.021,.105),(.019,.112),(.019,.128),(.018,.13),(.015,.13),(.014,.127),(.014,.098),(.029,.082),(.035,.022)]
for j,(r,z) in enumerate(rings):
    for i in range(N):
        a=2*pi*i/N;ra=r+(.0012 if 3<=j<=11 else .00015)*cos(a*48);v.append((vx+ra*cos(a),vy+ra*sin(a),z))
        if j:
            k=(j-1)*N+i;l=(j-1)*N+(i+1)%N;f.append((k,l,l+N,k+N))
f.extend([list(range(N))[::-1],list(range(len(v)-N,len(v)))]);jar=obj('Stoneware  /  48 ribs',v,f,ceramic);jar.data.materials.append(base)
for q in jar.data.polygons:q.use_smooth=True;q.material_index=int(q.index<N*2)
def stem(a,b,r):
    if ah:o=ah.make_rod('Stem',a,b,radius=r,segments=9,collection=room);o.data.materials.append(twig)
    else:
        d=Vector(b)-Vector(a);bpy.ops.mesh.primitive_cylinder_add(vertices=9,radius=r,depth=d.length,location=(Vector(a)+Vector(b))/2);o=bpy.context.object;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(twig)
for x,y,z in [(.111,.04,.285),(.044,-.021,.331),(-.065,.012,.269),(.137,-.021,.223),(-.087,.01,.225),(-.012,.05,.30),(.041,.065,.203)]:
    a=Vector((vx,vy,.115));b=Vector((vx+x,vy+y,z));stem((vx,vy,.035),a,.0013);stem(a,b,.00089)
    for i in range(2,11):
        c=a.lerp(b,i/10);d=Vector(((-1)**i*random.uniform(.018,.042),random.uniform(-.025,.025),random.uniform(-.006,.03)));e=c+d*.23;stem(c,e,.00041);u=d.normalized().cross(Vector((0,1,random.uniform(-1,1)))).normalized()*random.uniform(.007,.012);v=[];f=[]
        for j in range(9):
            t=j/8;mid=e+d*t+Vector((0,0,sin(t*pi)*.006));wid=(.012+sin(t*pi)**.85);v.extend([mid-u*wid,mid+Vector((0,-.0028*wid,0)),mid+u*wid]);k=j*3
            if j:f.extend([(k-3,k-2,k+1,k),(k-2,k-1,k+2,k+1)])
        o=obj('Olive leaf',v,f,random.choice(leaf));o.modifiers.new('Leaf tissue','SOLIDIFY').thickness=.00014
        for face in o.data.polygons:face.use_smooth=True
# two linen volumes and a small wood dish
for i,(x,y,z,w,h,t,ang,ma) in enumerate([(.191,.143,0,.196,.14,.027,.09,green),(.202,.157,.027,.199,.145,.021,-.13,terr)]):
    for a in (z+.00125,z+t-.00125):box('Bound cover',(x,y,a),(w,h,.0025),ma,.00085,ang)
    box('Pages',(x,y,z+t/2),(w-.004,h-.005,t-.005),pages,.00065,ang);box('Book spine',(x-w/2*cos(ang)+.001,y-w/2*sin(ang),z+t/2),(.003,h,t),ma,.0014,ang)
# lights
sc.world.use_nodes=True;bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.78,.86,1,1);bg.inputs[1].default_value=.38
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,c,power,size,tint,typ='AREA',target=(0,0,.064)):
    da=bpy.data.lights.new(n,typ);o=bpy.data.objects.new(n,da);rig.objects.link(o);o.location=c;aim(o,target);da.energy=power;da.color=tint
    if typ=='AREA':da.shape='DISK';da.size=size
    else:da.angle=size
    return o
light('Sun patches',(-.44,-.19,.38),3.9,.095,(1,.795,.544),'SUN');light('Window',(-.31,-.26,.39),4.5,.42,(1,.9,.78));light('Bounce',(.4,-.27,.18),1.8,.4,(.88,.92,1));light('Top silk',(.12,.26,.35),3.2,.3,(1,.82,.63))
for i in range(6):
    q=box('Offstage shutter',(-.38,-.28+i*.146,.343),(.42,.045,.008),wall,0,-.36);q.visible_camera=False
# 4:3 product hero + reverse
for n,c,target,lens,ap in [('01  /  Sunday',(.222,-.59,.206),(.0,.011,.067),84,10),('02  /  Bayonet',(-.307,.533,.244),(.0,.021,.065),76,14)]:
    da=bpy.data.cameras.new(n);cam=bpy.data.objects.new(n,da);rig.objects.link(cam);cam.location=c;aim(cam,target);da.lens=lens;da.clip_start=.005;da.clip_end=10;da.dof.use_dof=True;da.dof.focus_distance=(Vector(c)-Vector(target)).length;da.dof.aperture_fstop=ap;da.dof.aperture_blades=9
    if n.startswith('01'):sc.camera=cam
surfaces=col('05  •  Table + light flags')
for ob in list(room.objects):
    if ob.name.startswith(('Sideboard','Offstage')):room.objects.unlink(ob);surfaces.objects.link(ob)
sc.name='01   Sunday  /  front'
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.samples=128;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.028;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.max_bounces=7;cy.diffuse_bounces=4;cy.glossy_bounces=3;cy.sample_clamp_indirect=4
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.resolution_percentage=100;sc.render.resolution_x=1920;sc.render.resolution_y=1440;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.filepath='//renders/hero.png'
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.clip_start=.001;a.spaces.active.shading.color_type='MATERIAL'
sc.view_settings.exposure=-.24
rear=sc.copy();rear.use_fake_user=True;rear.name='02   Bayonet  /  rear';rear.camera=bpy.data.objects['02  /  Bayonet'];rear.view_layers[0].layer_collection.children[room.name].exclude=True;rear.render.filepath='//renders/rear.png';rear.render.resolution_x=1600;rear.render.resolution_y=1200;rear.cycles.samples=96
if '--save' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(P/'scene.blend'))
    bpy.ops.object.select_all(action='DESELECT')
    for o in products:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(P/'model.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False)
if '--back' in sys.argv:
    sc.camera=bpy.data.objects['02  /  Bayonet']
    for o in room.objects:
        if not o.name.startswith(('Sideboard','Offstage')):o.hide_render=True
if '--test' in sys.argv:
    sc.render.resolution_percentage=40;cy.samples=10;cy.adaptive_threshold=.1;sc.render.filepath=str(W/('back.png' if '--back' in sys.argv else 'test.png'));bpy.ops.render.render(write_still=True)
