import bpy as b, json,sys, math, os
from mathutils import Vector
from pathlib import Path
from collections import defaultdict
b.ops.wm.read_factory_settings(use_empty=True)
W=Path('work');files=json.loads((W/'faces.json').read_text());sc=b.context.scene
mat={};objects=[]
def rgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [1,3,5])+(1,)
def make(k):
 if k in mat:return mat[k]
 m=b.data.materials.new(str(k));m.use_nodes=True;ns=m.node_tree.nodes;bs=ns.get('Principled BSDF');bs.inputs['Roughness'].default_value=.8;bs.inputs['Specular IOR Level'].default_value=.15
 if type(k)==int:
  n=ns.new('ShaderNodeTexImage');n.image=b.data.images.load(str((W/f'page{k}.png').absolute()));m.node_tree.links.new(n.outputs['Color'],bs.inputs['Base Color'])
 else:bs.inputs['Base Color'].default_value=rgb(k);m.diffuse_color=rgb(k)
 mat[k]=m;return m
# Keep each template panel and use its printed surface for UVs.
for f in files:
 name=f['part'];me=b.data.meshes.new(name);me.from_pydata([tuple(t/1000 for t in p) for p in f['v']],[],[list(range(len(f['v'])))]);me.update();ob=b.data.objects.new(name,me);sc.collection.objects.link(ob);objects.append((ob,f));me.materials.append(make(f['col']));uv=me.uv_layers.new(name='Net')
 for i,v in enumerate(f['uv']):uv.data[i].uv=(v[0]/210,1-v[1]/279.4)
if 'build' in sys.argv:
 b.ops.export_scene.gltf(filepath=str((W/'01_raw.glb').resolve()),export_format='GLB',export_yup=False)
for o,f in objects:o.data.materials[0]=make(f['page'])
if 'build' in sys.argv:
 b.ops.export_scene.gltf(filepath=str((W/'dragon_boat.glb').resolve()),export_format='GLB')
if 'render' not in sys.argv:sys.exit(0)
for o,f in objects:
 o.scale=(100,100,100);mod=o.modifiers.new('Paper','SOLIDIFY');mod.thickness=.00016;mod.offset=0;mod.use_even_offset=True
sc.render.engine='CYCLES';sc.cycles.samples=3;sc.cycles.max_bounces=2;sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.resolution_percentage=100;sc.view_settings.view_transform='Standard';sc.view_settings.exposure=-.55
world=b.data.worlds.new('Studio');sc.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.87,.93,1,1);world.node_tree.nodes['Background'].inputs[1].default_value=.76
for i,(loc,power,size) in enumerate([((-14,-22,35),19000,21),((12,9,23),8000,15),((-24,4,10),6800,15)]):
 l=b.data.lights.new('Paper softbox','AREA');l.energy=power;l.shape='DISK';l.size=size;ob=b.data.objects.new(l.name,l);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector((9,0,3))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
cam=b.data.cameras.new('Orthographic');cam.type='ORTHO';cam.clip_end=500;camera=b.data.objects.new('Lens',cam);sc.collection.objects.link(camera);sc.camera=camera
pal=['#b32835','#f09c2e','#11948a','#dc4e29','#f3bb35','#117677','#704567','#475978'];
def view(name,loc,width,sel='12345678',offset={},coded=False):
 vs=[];meta=defaultdict(list)
 for o,f in objects:
  part=f['part'];key=part[1];o.hide_render=key not in sel;o.location=Vector(offset.get(part,offset.get(key,(0,0,0))))*.1
  if o.hide_render:continue
  o.data.materials[0]=make(pal[int(key)-1] if coded else f['page']);
  for v in f['v']:
   pt=Vector(v)*.1+o.location;vs.append(pt);meta[part[:2]].append(pt)
 q=Vector(loc).to_track_quat('Z','Y');camera.rotation_euler=q.to_euler();inv=q.inverted();xy=[inv@v for v in vs];low=[min(p[j] for p in xy) for j in [0,1]];hi=[max(p[j] for p in xy) for j in [0,1]];cx,cy=[(a+b)/2 for a,b in zip(low,hi)];cam.ortho_scale=(hi[0]-low[0])*1.06;camera.location=q@Vector((cx,cy,90));sc.render.resolution_x=width;h=sc.render.resolution_y=round(width*(hi[1]-low[1])*1.06/cam.ortho_scale)
 if h>width:cam.ortho_scale*=h/width
 def pt(v):
  p=inv@v;return (width/2+(p.x-cx)*max(width,h)/cam.ortho_scale,h/2-(p.y-cy)*max(width,h)/cam.ortho_scale)
 (W/(name+'.json')).write_text(json.dumps({n:[pt(v) for v in pts] for n,pts in meta.items()}));sc.render.filepath=str((W/(name+'.png')).resolve());b.ops.render.render(write_still=True)
if 'hero' in sys.argv:view('hero',(-.67,-1,.55),2100)
if 'extra' in sys.argv:
 view('open',(.54,-1,.85),1420,offset={'3':(0,0,41)});view('side',(0,-1,.08),1480);view('top',(-.001,-.03,1),1500);view('heads',(-.57,-1,.35),960,'45');view('boat',(-.56,-1,.78),1240,'123',{'3':(0,0,40),'2':(0,0,16)});view('folk',(-1,-.38,.31),840,'7');view('map',(-.46,-1,.52),1850,offset={'2':(0,0,17),'3':(0,0,65),'4':(-33,0,54),'5':(-33,0,54),'6':(32,0,42),'7':(4,0,55),'8':(0,-15,-19)},coded=True)
