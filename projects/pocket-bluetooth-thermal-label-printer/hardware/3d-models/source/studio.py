# MIT · Copyright (c) 2026 Creative Guild Contributors
# Invoke with mechanism.blend. 'preview' for tests, 'deliver' for GLB and .blend, 'final' + view to render
import bpy,math,sys,os,json
from pathlib import Path
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parent.parent;work=root.parent/'work';(root/'renders').mkdir(exist_ok=True)
s=bpy.context.scene;parts=list(s.objects);s.unit_settings.scale_length=1;s.unit_settings.length_unit='MILLIMETERS';s.unit_settings.system='METRIC';bpy.context.preferences.filepaths.save_version=0
rig=bpy.data.objects.new('Lid • X 0 to -90 deg',None);s.collection.objects.link(rig);rig.empty_display_type='ARROWS';rig.empty_display_size=.013;rig.location=(0,.039,.022)
for o in parts:
 o.data.transform(Matrix.Scale(.001,4));c=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices);o.data.transform(Matrix.Translation(-c));o.location=c
 if o['moving']:o.parent=rig;o.location-=rig.location
strip=bpy.data.objects['X01_Example'];s['Variant']='LabelSnap BT / 086  |  Remove X01 before rotating the lid.'
# Stable GLB preview of actual 106 x 84 x 44 housing, exclude the external label
if 'deliver' in sys.argv:
 bpy.ops.object.select_all(action='DESELECT');rig.select_set(True)
 for o in parts:o.select_set(o!=strip)
 bpy.context.view_layer.update();bpy.ops.export_scene.gltf(filepath=str(root/'model.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_extras=True,export_materials='EXPORT',export_image_format='AUTO')
# Very fine polymer grain using object coordinates at actual scale
for ma in bpy.data.materials:
 if ma.name[:2] not in ['01','02','05','15','10','17','04','16']:continue
 nt=ma.node_tree;shader=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');tex=nt.nodes.new('ShaderNodeTexCoord');grain=nt.nodes.new('ShaderNodeTexNoise');bump=nt.nodes.new('ShaderNodeBump');tex.location=(-890,-340);grain.location=(-650,-330);bump.location=(-280,-300);grain.inputs['Scale'].default_value=6100;grain.inputs['Detail'].default_value=1.6;bump.inputs['Strength'].default_value=.15;bump.inputs['Distance'].default_value=.000021;nt.links.new(tex.outputs['Object'],grain.inputs['Vector']);nt.links.new(grain.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
stage=bpy.data.collections.new('09 Studio • hide for CAD');s.collection.children.link(stage)
def put(n,d):
 o=bpy.data.objects.new(n,d);stage.objects.link(o);return o
world=bpy.data.worlds.new('Diffusion');s.world=world;world.use_nodes=True;bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.72,.82,.95,1);bg.inputs[1].default_value=.28
m=bpy.data.meshes.new('Sweep');m.from_pydata([(a,b,z) for z in [-.012,-.00001] for a,b in [(-2,-2),(2,-2),(2,2),(-2,2)]],[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);ground=put('Photo table',m);g=bpy.data.materials.new('Oyster blue');gb=next(i for i in g.node_tree.nodes if i.type=='BSDF_PRINCIPLED');gb.inputs['Base Color'].default_value=(.353,.487,.54,1);gb.inputs['Roughness'].default_value=.68;ground.data.materials.append(g)
def area(n,pos,power,w,h,c):
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=c;o=put(n,d);o.location=pos;o.rotation_euler=(Vector((0,0,.019))-o.location).to_track_quat('-Z','Y').to_euler()
area('North • key',(-.213,-.022,.263),2.48,.11,.13,(1,.95,.88))
area('East • silk',(.217,-.082,.125),.48,.132,.187,(.84,.93,1))
area('Edge • longbox',(.14,.178,.172),1.12,.168,.067,(.86,.96,1))
area('Front • card',(-.06,-.21,.055),.15,.17,.058,(1,.96,.9))
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=128;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.026;s.cycles.adaptive_min_samples=12;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=4;s.cycles.sample_clamp_indirect=5;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.16;s.render.resolution_percentage=100;s.render.resolution_x=1800;s.render.resolution_y=1350;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=25
# Fit to projected vertices, keeping a consistent product margin
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
def pose(n):
 rig.rotation_euler.x=-math.pi/2 if n=='open' else 0;strip.hide_render=n!='hero';strip.hide_set(n!='hero');bpy.context.view_layer.update()
def camera(name,d,target,fill):
 pose(name);cam=put('View • '+name,bpy.data.cameras.new(name));s.camera=cam;cam.data.lens=88;cam.data.clip_start=.002;cam.data.clip_end=5;cam.data.sensor_width=36;v=Vector(d).normalized();q=(-v).to_track_quat('-Z','Y');cam.rotation_euler=q.to_euler();center=Vector(target);dist=.48
 pts=[]
 for o in parts:
  if o.hide_render:continue
  vs=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',vs);M=np.asarray(o.matrix_world);pts.append(vs.reshape(-1,3)@M[:3,:3].T+M[:3,3]);
 pts=np.vstack(pts);basis=np.array(q.to_matrix());f=88/36
 for i in range(7):
  co=(pts-np.array(center))@basis;xy=co[:,:2]*f/(dist-co[:,2:]);hi=xy.max(0);lo=xy.min(0);delta=(hi+lo)/2;center+=Vector(basis[:,:2]@delta)*dist/f;ext=hi-lo;dist*=max(ext[0],ext[1]*4/3)/fill
 cam.location=center+v*dist;cam.data.display_size=.018;return cam
cams={'open':camera('open',(.77,-1,1.03),(0,.01,.045),.865),'hero':camera('hero',(.68,-1,.96),(0,-.009,.019),.852),'shell':camera('shell',(.87,-1,.54),(0,0,.021),.87)}
pose('hero');s.camera=cams['hero'];s.render.filepath='//renders/hero.png'
if 'deliver' in sys.argv:
 bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=rig
 for o in stage.objects:o.hide_set(True)
 for sc in bpy.data.screens:
  for a in sc.areas:
   if a.type=='VIEW_3D':
    st=a.spaces.active;st.clip_start=.00025;st.clip_end=6;st.overlay.show_overlays=False;st.region_3d.view_distance=.21;st.region_3d.view_location=(0,-.008,.021);st.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion();st.shading.color_type='MATERIAL';st.shading.show_cavity=True
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'scene.blend'))
if 'preview' in sys.argv:s.render.resolution_percentage=44;s.cycles.samples=8;s.cycles.adaptive_min_samples=4
for n in ['hero','open','shell']:
 if n in sys.argv:
  pose(n);s.camera=cams[n];s.render.filepath=str((work if 'preview' in sys.argv else root/'renders')/((n+'_preview' if 'preview' in sys.argv else n)+'.png'));bpy.ops.render.render(write_still=True)
