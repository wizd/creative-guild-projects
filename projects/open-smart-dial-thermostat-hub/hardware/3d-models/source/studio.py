# Copyright 2026 Creative Guild Contributors. MIT. Open 01_assembly.blend before running.
import bpy,sys,math,random,os
from pathlib import Path
from mathutils import Vector,Matrix
from math import radians,cos,sin,pi
args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]).resolve();work=root.parent/'work';s=bpy.context.scene;col=next(c for c in bpy.data.collections if c.name.startswith('F  '));bpy.context.preferences.filepaths.save_version=0
(root/'renders').mkdir(exist_ok=True)
def link(n,data):
    o=bpy.data.objects.new(n,data);col.objects.link(o);return o
def mat(n,clr,r):
    m=bpy.data.materials.new(n);m.diffuse_color=(*clr,1);p=next(p for p in m.node_tree.nodes if p.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*clr,1);p.inputs['Roughness'].default_value=r;return m
def grain(m,scale,depth,dist,c1=None,c2=None,stretch=(1,1,1)):
    t=m.node_tree;a=t.nodes.new;w=t.links.new;p=next(p for p in t.nodes if p.type=='BSDF_PRINCIPLED');coord=a('ShaderNodeTexCoord');coord.location=(-1100,30);v=a('ShaderNodeVectorMath');v.operation='MULTIPLY';v.location=(-880,30);v.inputs[1].default_value=stretch;w(coord.outputs['Object'],v.inputs[0]);noise=a('ShaderNodeTexNoise');noise.location=(-670,30);w(v.outputs[0],noise.inputs[0]);noise.inputs['Scale'].default_value=scale;noise.inputs['Detail'].default_value=4;noise.inputs['Roughness'].default_value=.63
    bump=a('ShaderNodeBump');bump.location=(-300,-240);w(noise.outputs['Fac'],bump.inputs['Height']);bump.inputs['Strength'].default_value=depth;bump.inputs['Distance'].default_value=dist;w(bump.outputs[0],p.inputs['Normal'])
    if c1:
        ramp=a('ShaderNodeValToRGB');ramp.location=(-385,220);ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[1].position=.78;ramp.color_ramp.elements[0].color=(*c1,1);ramp.color_ramp.elements[1].color=(*c2,1);w(noise.outputs['Fac'],ramp.inputs[0]);w(ramp.outputs[0],p.inputs['Base Color'])
def box(n,center,half,m,bev=0,angle=0):
    me=bpy.data.meshes.new(n);pts=[Matrix.Rotation(angle,3,'Y')@Vector((i*half[0],j*half[1],k*half[2]))+Vector(center) for k in [-1,1] for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]];me.from_pydata(pts,[],[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]);o=link(n,me);o.data.materials.append(m)
    if bev:
        md=o.modifiers.new('Soft edges','BEVEL');md.width=bev;md.segments=5
    return o
plaster=mat('Limewash | bone',(.56,.5,.41),.88);grain(plaster,1800,.46,.00012,(.47,.415,.34),(.62,.56,.48));wood=mat('Quartered oak',(.22,.11,.05),.42);grain(wood,250,.28,.00012,(.06,.023,.007),(.29,.143,.066),(5,2,.12));shadow=mat('Joinery | shadow',(.026,.013,.008),.7)
wall=box('F01 | Plaster',(.04,.008,0),(.35,.008,.32),plaster)
box('F02 | Recess',(-.176,-.0006,0),(.10,.0006,.28),shadow)
for i in range(10):box('F03 | Oak reeding %02d'%i,(-.0815-.011*i,-.0046,0),(.0043,.0034,.28),wood,.0011)
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,loc,power,size,h,color,tar=(0,-.015,0),roll=0,sun=False):
    d=bpy.data.lights.new(n,'SUN' if sun else 'AREA');o=link(n,d);o.location=loc;aim(o,tar);o.rotation_euler.rotate_axis('Z',radians(roll));d.energy=power;d.color=color
    if sun:d.angle=size
    else:d.shape='RECTANGLE';d.size=size;d.size_y=h
    return o
light('Window | daylight',(-.185,-.17,.24),1.14,.13,.235,(1,.89,.77))
light('Sky | fill',(.22,-.15,.095),.45,.06,.265,(.74,.86,1))
light('Warm return',(.14,-.09,-.19),.36,.17,.055,(1,.75,.54))
light('Strip | top edge',(-.07,.01,.16),1.45,.18,.022,(1,.96,.9))
light('Sun | morning',(-.7,-1,.92),6.2,radians(3.6),0,(1,.81,.62),tar=(0,0,0),sun=True)
# off-camera shadow masks for the window jamb and leaves
random.seed(104)
def mask(x,z,w,h,angle):
    o=box('F04 | Light flag',(x-.14,-.2,z+.184),(w/2,.0003,h/2),shadow,angle=angle);o.visible_camera=False;o.visible_glossy=False;o.visible_diffuse=False;o.hide_set(True)
mask(-.01,.147,.49,.205,-.27);mask(-.025,-.061,.48,.016,-.27)
for i in range(22):
    x=random.uniform(.059,.124);z=random.uniform(-.065,.056);mask(x,z,random.uniform(.024,.057),random.uniform(.004,.016),random.uniform(-1.1,1.2))
# Negative fill seen only by specular rays, off-axis daylight strip for the cover glass
for loc,half in [((.114,-.001,.006),(.068,.0005,.19)),((.169,-.03,.12),(.005,.115,.075)),((-.122,-.035,-.138),(.07,.09,.056))]:
    flag=box('F05 | Black card',loc,half,shadow);flag.visible_camera=False;flag.visible_shadow=False;flag.visible_diffuse=False;flag.hide_set(True)
light('Ribbon | satin edge',(.15,-.066,.008),.19,.012,.15,(.95,.97,1),roll=10)
light('Transom | reflection',(-.174,-.213,.087),.145,.058,.21,(.76,.89,1),roll=30)
world=bpy.data.worlds.new('Ambient | soft blue');s.world=world;world.use_nodes=True;bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.43,.54,.73,1);bg.inputs[1].default_value=.28
# A shallow highlight on anodised grain
metal=bpy.data.materials['Champagne | satin'];grain(metal,13050,.08,.000004)
def camera(n,loc,tar,lens,stop):
    d=bpy.data.cameras.new(n);o=link(n,d);o.location=loc;aim(o,tar);d.lens=lens;d.clip_start=.002;d.clip_end=9;d.dof.use_dof=True;d.dof.focus_distance=(Vector((0,-.026,0))-o.location).length;d.dof.aperture_fstop=stop;d.dof.aperture_blades=9;return o
hero=camera('01 | Morning',(.205,-.379,.06),(-.002,-.015,.0015),101,38);detail=camera('02 | Tactile',(.284,-.245,-.058),(.021,-.02,-.007),143,42);detail.data.dof.focus_distance=(Vector((.041,-.021,0))-detail.location).length;s.camera=hero
s.render.engine='CYCLES';cy=s.cycles;cy.device='CPU';cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.samples=128;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.022;cy.adaptive_min_samples=12;cy.max_bounces=6;cy.diffuse_bounces=2;cy.glossy_bounces=4;cy.sample_clamp_indirect=4
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.25
s.render.resolution_x=1920;s.render.resolution_y=1440;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath='//renders/hero.png'
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active;v.clip_start=.001;v.clip_end=10;v.region_3d.view_distance=.18;v.region_3d.view_perspective='CAMERA';v.overlay.show_overlays=False;v.shading.color_type='MATERIAL'
for o in s.objects:o.select_set(False)
bpy.context.view_layer.objects.active=bpy.data.objects['D01_Fluted_bezel'];bpy.data.images['dial.png'].filepath='//source/dial.png';bpy.ops.wm.save_as_mainfile(filepath=str(root/'scene.blend'),relative_remap=False)
if 'preview' in args:
    cy.samples=12;cy.adaptive_min_samples=4;s.render.resolution_percentage=40
    for i,c in enumerate((hero,detail)):
        s.camera=c;s.render.filepath=str(work/('look%d.png'%i));bpy.ops.render.render(write_still=True)
