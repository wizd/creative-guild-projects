"""CamRing studio • MIT • Copyright 2026 Creative Guild Contributors.
Load the engineering checkpoint before running. Optional -- preview or -- hero etc.
"""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parents[1];work=root.parent/'work';args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s=bpy.context.scene;preview='preview' in args
bpy.context.preferences.filepaths.save_version=0
s.render.engine='CYCLES';c=s.cycles;c.device='CPU';c.use_adaptive_sampling=True;c.adaptive_threshold=.025;c.samples=128;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.max_bounces=6;c.glossy_bounces=3;c.diffuse_bounces=2;c.sample_clamp_indirect=4
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.resolution_percentage=100;s.render.resolution_x=2400;s.render.resolution_y=1350;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - High Contrast';s.view_settings.exposure=-.96
rig=bpy.data.collections.new('09    /    Studio');s.collection.children.link(rig)
w=bpy.data.worlds.new('Wrap');s.world=w;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.49,.58,.7,1);bg.inputs[1].default_value=.44
# Infinite seamless ground with diffuse falloff
me=bpy.data.meshes.new('Sweep');me.from_pydata([(-20,-20,-.00001),(20,-20,-.00001),(20,20,-.00001),(-20,20,-.00001)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('Sweep',me);rig.objects.link(floor)
mat=bpy.data.materials.new('Cloud | cyclorama');shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');shader.inputs['Base Color'].default_value=(.035,.048,.069,1);shader.inputs['Roughness'].default_value=.39;floor.data.materials.append(mat)
def place(o,xyz,tgt):
    rig.objects.link(o);o.location=xyz;o.rotation_euler=(Vector(tgt)-Vector(xyz)).to_track_quat('-Z','Y').to_euler();return o
def panel(name,pos,target,wh,power,color):
    l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size,l.size_y=wh;l.energy=power;l.color=color;return place(bpy.data.objects.new(name,l),pos,target)
panel('01 / Large silk',(-.26,-.28,.445),(-.05,0,.07),(.32,.21),4.2,(1,.91,.8))
panel('02 / Blue strip',(.32,-.1,.235),(.1,0,.08),(.10,.32),2.35,(.77,.89,1))
panel('03 / Overhead',(.025,.195,.34),(0,0,.065),(.48,.075),7.5,(.83,.91,1))
panel('04 / Contour',(-.36,.15,.18),(-.11,0,.09),(.045,.29),3.15,(1,.92,.83))
panel('05 / Camera card',(-.045,-.42,.10),(0,0,.08),(.35,.165),1.22,(.91,.95,1))
panel('06 / Low strip',(.089,-.32,.025),(0,0,.05),(.285,.048),.68,(1,.91,.83))
def cam(n,xyz,tgt,lens):
    d=bpy.data.cameras.new(n);d.lens=lens;d.clip_start=.005;d.clip_end=20;return place(bpy.data.objects.new(n,d),xyz,tgt)
for material,color in [('Optics | cyan',(.009,.067,.102,1)),('Iris | violet',(.038,.016,.105,1)),('Nickel',(.39,.43,.5,1))]:
    m=bpy.data.materials[material];m.diffuse_color=color;next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=color
views={'hero':cam('01  /  Hero',(-.397,-.88,.36),(-.013,0,.075),87),'rear':cam('02  /  Operator',(.37,.841,.383),(.007,.01,.08),84),'bare':cam('03  /  Mounts',(.344,-.806,.45),(.01,.003,.073),81)}
s.camera=views['hero'];s.render.filepath='//renders/hero.png';s.render.use_file_extension=True
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            region=a.spaces.active.region_3d;region.view_perspective='CAMERA';region.view_camera_zoom=19;a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.clip_start=.001
for o in rig.objects:o.hide_set(True)
for o in s.objects:o.select_set(False)
bpy.context.view_layer.objects.active=bpy.data.objects['A01_Chassis']
if not preview:
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'scene.blend'),compress=True);bpy.ops.wm.save_as_mainfile(filepath=str(work/'02_studio.blend'),copy=True,compress=True)
else:s.render.resolution_percentage=40;c.samples=8;c.adaptive_threshold=.1
for k,cam in views.items():
    if k not in args:continue
    s.camera=cam
    if k!="hero":
        if not preview:s.render.resolution_percentage=80;c.samples=56;c.adaptive_threshold=.035
        shader.inputs["Base Color"].default_value=(.51,.56,.63,1);shader.inputs["Roughness"].default_value=.59;s.view_settings.exposure=-.89
    if k=='bare':
        for x in bpy.data.collections:
            if x.name.startswith(('08','06')):x.hide_render=True
        for o in s.objects:
            if o.name.startswith(('Ink | MEDIA','M4 stem.1','M4 stem.2','Cam dial.1','Cam dial.2','Washer.1','Washer.2')):o.hide_render=True
    s.render.filepath=str((work if preview else root/'renders')/(k+'.png'));bpy.ops.render.render(write_still=True)
