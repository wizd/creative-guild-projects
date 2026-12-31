import bpy,sys,json,os,math
from mathutils import Vector
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
bpy.ops.wm.read_factory_settings(use_empty=True)
mode=sys.argv[-1];raw=mode=='raw';color=mode=='key';data=json.loads(Path('work/geometry.json').read_text());objs=[]
def rgb(c):return [((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]+[1]
colors='3a87b7 f55539 49597a f5a32c f5a32c f5a32c f5a32c 248d8e 556581 556581 556581 556581 974f97 d95e92 8ac5db 6fa6cd b0d8e1'.split()
for part in data:
 i=part['i'];verts=[];look={};faces=[];uvs=[]
 for j,(tr,uv) in enumerate(part['tris']):
  if 4<=i<=7 and j>=len(part['tris'])//2 and mode in ('render','key','steps'):continue
  ids=[]
  for v in tr:
   key=(*[round(t,6) for t in v],j>=len(part['tris'])//2 if 4<=i<=7 else False)
   if key not in look:look[key]=len(verts);verts.append([a/1000 for a in v])
   ids.append(look[key])
  faces.append(ids);uvs.append(uv)
 me=bpy.data.meshes.new('Sheet_%02d'%i);me.from_pydata(verts,[],faces);me.update();obj=bpy.data.objects.new('P%02d'%i,me);bpy.context.collection.objects.link(obj);objs.append(obj)
 mat=bpy.data.materials.new('CG11-%02d'%i);mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.72
 if color or raw:
  c=colors[i-1] if color else ('f2f6fb' if i==1 else 'f34526' if i in [2,4,5,6,7] else 'e0edf7' if i>=15 else '52617a');bs.inputs['Base Color'].default_value=rgb(c);mat.diffuse_color=rgb(c)
 else:
  tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(os.path.abspath('work/art%d.png'%part['s']),check_existing=True);mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);uvl=me.uv_layers.new()
  for poly,points in zip(me.polygons,uvs):
   for l,(x,y) in zip(poly.loop_indices,points):uvl.data[l].uv=(x/210,1-y/297)
 obj.data.materials.append(mat)
 if color:
  if i<8:obj.location.z=.056
  if i==2:obj.location.z+=.024
  if i==1:obj.location.z+=.013
  if 4<=i<=7:
   t=(i-4)*math.pi/2-math.pi*.75;obj.location.x=.035*math.sin(t);obj.location.y=-.035*math.cos(t)
  if 9<=i<=12:obj.location.z=-.026
  if i==13:obj.location.z=.014
  if i==14:obj.location.z=.018;obj.location.x=.026
  if i>=15:obj.location.y=-.015*(i-14)
if mode in ('raw','glb'):
 bpy.ops.export_scene.gltf(filepath=os.path.abspath('work/01_raw.glb' if raw else 'output/CG11.glb'),export_format='GLB',export_yup=not raw,export_materials='EXPORT',export_normals=False,export_texcoords=not raw)
else:
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.max_bounces=4;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.view_settings.view_transform='Standard';sc.view_settings.exposure=0;sc.world=bpy.data.worlds.new('Daylight');sc.world.color=(.54,.61,.72)
 def light(loc,energy,size):
  bpy.ops.object.light_add(type='AREA',location=loc);a=bpy.context.object;a.data.energy=energy;a.data.shape='DISK';a.data.size=size;a.rotation_euler=(Vector((0,0,.13))-a.location).to_track_quat('-Z','Y').to_euler()
 light((-.32,-.36,.55),4.0,.33);light((.4,-.25,.28),1.6,.28);light((.1,.28,.45),3,.22)
 bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.01
 def shot(name,yaw,elev,scale,center,w,h):
  t=math.radians(yaw);b=math.radians(elev);cam.location=Vector(center)+Vector((math.sin(t)*math.cos(b),-math.cos(t)*math.cos(b),math.sin(b)));cam.rotation_euler=(Vector(center)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100;sc.render.filepath=os.path.abspath('work/'+name+'.png');bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
  def pt(v):
   a=world_to_camera_view(sc,cam,v);return [round(a.x*w),round(h*(1-a.y))]
  Path('work/'+name+'.json').write_text(json.dumps({o.name:pt(o.matrix_world@Vector([sum(v[k] for v in o.bound_box)/8 for k in range(3)])) for o in objs}))
 if mode=='steps':
  sc.cycles.samples=4
  def stage(n,ids,center,scale,t=18,a=18,offsets={}):
   for i,o in enumerate(objs,1):o.hide_render=i not in ids;o.location=Vector(offsets.get(i,(0,0,0)))/1000
   shot('step%d'%n,t,a,scale,tuple(v/1000 for v in center),1050,490)
  stage(2,[1],(0,0,143),.412,25,24)
  stage(3,[2],(0,0,252),.156,-24,15)
  stage(4,[3],(0,0,47),.101,18,33)
  stage(5,[6],(28,-28,73),.186,-15,16)
  stage(6,[1,2,3,4,5,6,7],(0,0,79),.226,15,8,{4:(-16,16,0),5:(-16,-16,0),6:(16,-16,0),7:(16,16,0)})
  stage(7,[8],(0,0,30),.271,21,30)
  board=objs[7].data;back=bpy.data.materials.new('Unprinted reverse');back.diffuse_color=(1,1,1,1);board.materials.append(back)
  for f in board.polygons:
   if abs(f.normal.z)>.9:f.material_index=1
  stage(8,[8,9,10,11,12],(0,0,22),.323,19,-19,{8:(0,0,20)})
  for f in board.polygons:f.material_index=0
  stage(9,[8,13],(0,0,39),.112,14,47)
  stage(10,[14],(57,60,110),.36,21,16)
  stage(11,[8,15,16,17],(0,-58,44),.202,11,24,{15:(0,0,14),16:(0,-4,8),17:(0,-9,2)})
  stage(12,range(1,18),(0,0,68),.249,15,15,{i:(0,0,31) for i in range(1,8)})
 elif color:shot('exploded',19,19,.47,(0,0,.16),1250,1720)
 else:
  shot('hero',16,13,.35,(0,0,.131),1400,1900);shot('reverse',145,21,.37,(0,0,.131),840,1090)
  for o in objs[:7]:o.hide_render=True
  shot('deck',19,40,.311,(0,0,.062),1160,1040)
