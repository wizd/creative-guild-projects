# SPDX-License-Identifier: MIT
# Run after quadmic.py or against a saved assembly for camera proofing.
import bpy,sys,math
from mathutils import Vector as V,Matrix as Mat
from pathlib import Path
s=bpy.context.scene; root=Path.cwd();work=root/'work';out=root/'output';s.render.engine='CYCLES'
objs=[o for o in s.objects if o.type=='MESH']; bpy.context.view_layer.update()
if '--deliver' in sys.argv:
    for o in objs:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_extras=True,export_cameras=False,export_lights=False)
    bpy.ops.object.select_all(action='DESELECT')
rig=bpy.data.collections.new('07  /  Studio');s.collection.children.link(rig)
def link(n,data):
    o=bpy.data.objects.new(n,data);rig.objects.link(o);return o
s.world.color=(.26,.31,.4);s.world.use_nodes=True
bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.41,.51,.68,1);bg.inputs[1].default_value=.38
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
s.cycles.device='CPU';s.cycles.samples=128;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.028;s.cycles.adaptive_min_samples=8;s.cycles.max_bounces=6;s.cycles.glossy_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.sample_clamp_indirect=6;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
# Continuous table, out of the product export.
me=bpy.data.meshes.new('Sweep');me.from_pydata([(-10,-10,0),(10,-10,0),(10,10,0),(-10,10,0)],[],[(0,1,2,3)]);stage=link('STUDIO  /  Matte table',me);stage.hide_select=True
paint=bpy.data.materials.new('Table · glacier');bs=next(n for n in paint.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.32,.405,.50,1);bs.inputs['Roughness'].default_value=.63;me.materials.append(paint)
def aim(o,loc,target):o.location=V(loc)*.001;o.rotation_euler=(V(target)*.001-o.location).to_track_quat('-Z','Y').to_euler()
def soft(n,loc,target,w,h,power,tint):
    a=bpy.data.lights.new(n,'AREA');a.shape='RECTANGLE';a.size=w/1000;a.size_y=h/1000;a.energy=power;a.color=tint;o=link(n,a);aim(o,loc,target)
soft('01   Silk box',(-280,-265,430),(0,0,130),310,380,4.6,(1,.9,.8))
soft('02   Ice strip',(235,120,290),(0,0,158),65,360,4.5,(.68,.87,1))
soft('03   Card',(205,-260,160),(0,0,128),110,300,1.25,(.76,.88,1))
soft('04   Hair',(-195,180,330),(0,0,165),130,240,3.5,(1,.84,.66))
soft('05   Wash',(-430,320,320),(-350,440,0),390,180,5.0,(.58,.82,1))
def camera(n,target,az,el,width,lens):
    cam=bpy.data.cameras.new(n);o=link(n,cam);cam.lens=lens;cam.clip_start=.002;cam.clip_end=20
    t,e=map(math.radians,(az,el));d=V((math.sin(t)*math.cos(e),-math.cos(t)*math.cos(e),math.sin(e)))*width*lens/36;aim(o,V(target)+d,target);return o
hero=camera('A   Front',(0,4,113),32,22,410,88)
rear=camera('B   Direct monitor',(0,-3,107),167,10,179,93)
crowncam=camera('C   Touch',(0,18,219),-27,53,121,88)
inside=camera('D   Interior',(0,5,158),-19,12,225,90)
s.camera=hero;s.render.resolution_x=1920;s.render.resolution_y=1440;s.render.filepath='//renders/hero.png'
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.clip_start=.001;a.spaces.active.region_3d.view_distance=.4
if '--deliver' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True)
if '--proof' in sys.argv:
    s.cycles.samples=10;s.cycles.adaptive_threshold=.1;s.render.resolution_x=720;s.render.resolution_y=540
    for name,camera in [('front',hero),('rear',rear),('top',crowncam)]:
        s.camera=camera;s.render.filepath=str(work/(name+'.png'));bpy.ops.render.render(write_still=True)
