# MIT • use on 03_review.blend. Optional argument preview|hero|clamp|detail|all
import bpy,sys,math,json
from mathutils import Vector as V,Matrix as M
from pathlib import Path
out=Path(__file__).resolve().parents[1];work=out.parent/'work';s=bpy.context.scene
mode=sys.argv[-1];preview=mode=='preview';bpy.context.preferences.filepaths.save_version=0
spare=bpy.data.collections['10   /   Q2 • slide'];q1=bpy.data.collections['09   /   Q1 • 75'];product=list(s.objects);base=bpy.data.collections['01   /   Sector • ballast']
for o in product:
 if o.name[:3] in ['P01','P02','P06','P07','P08','P13','P14']:
  norm=o.modifiers.new('Broad flats','WEIGHTED_NORMAL');norm.keep_sharp=True;norm.weight=65

def color(n,c,r):
 m=bpy.data.materials.new(n);bs=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=r;return m
# Decals are independent editable vector lettering on the upper deck.
def label(n,body,x,y,z,size,material,angle=0,spacing=1.1):
 f=bpy.data.curves.new(n,'FONT');f.body=body;f.size=size/1000;f.space_character=spacing;f.align_x='CENTER';f.align_y='CENTER';f.resolution_u=5;f.extrude=.000024;o=bpy.data.objects.new(n,f);base.objects.link(o);o.location=V((x,y,z))*.001;o.rotation_euler.z=math.radians(angle);f.materials.append(bpy.data.materials[material]);return o
label('Wordmark','VESATILT',44,-65,40.038,10,'02 • Carbon | ink',-16,1.27)
label('Series','A R M     /     1 0 8',46,-57.7,40.038,3.5,'04 • Signal | vermilion',-16)
label('Dual channel','01    02',-53,-43,40.038,3.8,'03 • Basalt | blue grey',90)
# Website version has a clean model hierarchy, no floor or studio rig.
if not preview and mode in ('hero','all'):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT');bpy.ops.object.select_all(action='DESELECT')
for m in list(bpy.data.materials):
 if not m.name[:1].isdigit():continue
 t=m.node_tree;bs=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');tex=t.nodes.new('ShaderNodeTexCoord');tex.location=(-920,-260);noise=t.nodes.new('ShaderNodeTexNoise');noise.location=(-700,-260);noise.inputs['Scale'].default_value=4800;noise.inputs['Detail'].default_value=2;t.links.new(tex.outputs['Object'],noise.inputs['Vector']);b=t.nodes.new('ShaderNodeBump');b.location=(-360,-230);b.inputs['Distance'].default_value=.000014;b.inputs['Strength'].default_value=.18 if bs.inputs['Metallic'].default_value==0 else .09;t.links.new(noise.outputs['Fac'],b.inputs['Height']);t.links.new(b.outputs[0],bs.inputs['Normal'])
rig=bpy.data.collections.new('90   /   Studio');s.collection.children.link(rig)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.000015));floor=bpy.context.object;floor.name='Infinity';floor.data.materials.append(color('Bone • stage',(.38,.433,.48),.79));rig.objects.link(floor);s.collection.objects.unlink(floor);floor.hide_set(True)
s.world=bpy.data.worlds.new('Overhead');s.world.use_nodes=True;bg=next(q for q in s.world.node_tree.nodes if q.type=='BACKGROUND');bg.inputs[0].default_value=(.69,.75,.84,1);bg.inputs[1].default_value=.31
def light(n,p,target,w,size,high,c):
 a=bpy.data.lights.new(n,'AREA');a.energy=w;a.shape='RECTANGLE';a.size=size;a.size_y=high;a.color=c;o=bpy.data.objects.new(n,a);rig.objects.link(o);o.location=p;o.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler();o.hide_set(True);return o
light('A   /   large silk',(-.36,-.46,.62),(0,0,.155),8,.43,.56,(1,.89,.79));light('B   /   strip',(.54,-.08,.46),(.085,0,.24),4,.23,.54,(.87,.935,1));light('C   /   rim',(-.24,.325,.6),(.055,0,.18),10,.45,.21,(.83,.91,1));light('D   /   card',(.04,-.43,.22),(0,0,.15),0.42,.29,.12,(1,1,1))
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=9 if preview else 128;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.06 if preview else .021;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.max_bounces=7;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=4;s.cycles.sample_clamp_indirect=5;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.15
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.film_transparent=False

def cam(n,aim,view,width,lens=88):
 d=bpy.data.cameras.new(n);d.lens=lens;d.clip_start=.004;d.clip_end=50;c=bpy.data.objects.new(n,d);rig.objects.link(c);c.location=V(aim)*.001+V(view).normalized()*(width*.001*lens/36);c.rotation_euler=(-V(view)).to_track_quat('-Z','Y').to_euler();c.hide_set(True);return c
hero=cam('01 • VESA',(36,1,133),(.77,-1,.43),527,81);second=cam('02 • Slide',(44,0,173),(1.19,-1,.44),590,84);detail=cam('03 • Clutch',(94,-3,251),(.87,-1,.37),248,93)
def render(c,n):
 s.camera=c;s.render.resolution_x,s.render.resolution_y=(800,600) if preview else (1920,1440);s.render.filepath=str((work if preview else out/'renders')/(n+'.png'));bpy.ops.render.render(write_still=True)
spare.hide_render=True;s.camera=hero;s.render.resolution_x=1920;s.render.resolution_y=1440;s.render.filepath='//renders/hero.png'
if mode in ('all','hero'):
 for a in bpy.context.screen.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.region_3d.view_distance=.65;a.spaces.active.region_3d.view_location=(.022,.083,.132);a.spaces.active.region_3d.view_rotation=hero.rotation_euler.to_quaternion();a.spaces.active.clip_start=.001
 bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
if mode in ('all','hero','preview'):render(hero,'hero')
if mode in ('all','detail','preview'):render(detail,'detail')
if mode in ('all','clamp','preview'):
 if not preview:s.cycles.samples=96;s.cycles.adaptive_threshold=.029
 spare.hide_render=False;q1.hide_render=True;lay=M(((0,1,0,.016),(0,0,1,.231),(1,0,0,0),(0,0,0,1)));change=M.Translation((.162,0,.264))@lay.inverted()
 for o in spare.objects:o.matrix_world=change@o.matrix_world
 render(second,'clamp')

if mode in ('all','gears','test-gears'):
 for o in product:o.hide_render=True
 for o in base.objects:o.hide_render=True
 for name,x,y,rot in [('P11_Saw_24_A',-.027,.001,-90),('P12_Return_knob_A',.026,-.001,90)]:
  o=bpy.data.objects[name];o.hide_render=False;rot=M.Rotation(math.radians(rot),4,'X');pt=rot@M.Translation((.069,0,-.113))@o.matrix_world;z=min((pt@v.co).z for v in o.data.vertices);o.matrix_world=M.Translation((x,y,-z))@pt
 next(p for p in floor.data.materials[0].node_tree.nodes if p.type=='BSDF_PRINCIPLED').inputs[0].default_value=(.24,.29,.345,1)
 macro=cam('04 • Drive faces',(0,0,5),(.29,-1,1.12),124,86);preview=mode=='test-gears';s.cycles.samples=8 if preview else 96;s.cycles.adaptive_threshold=.028
 render(macro,'ratchet')
