"""Run with Blender 5.3 in background. Geometry in millimetres, exported in metres."""
import bpy as b, sys, json, math
from mathutils import Vector
from pathlib import Path
W=Path('work').resolve();O=Path('output').resolve();args=sys.argv[sys.argv.index('--')+1:];b.ops.wm.read_factory_settings(use_empty=True);scene=b.context.scene
pieces={};mt={};geo=json.loads((W/'geometry.json').read_text())
def material(name,hexcolor):
 mat=b.data.materials.new(name);mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.8;col=[(i/255)**2.2 for i in bytes.fromhex(hexcolor)]+[1.];mat.diffuse_color=col;bs.inputs['Base Color'].default_value=col;bs.inputs['Specular IOR Level'].default_value=.22;return mat
for name,pg,uv,tri in geo:
 if pg not in mt:
  mat=material('Printed stock %d'%pg,'ffffff');tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(W/'art'/f'{pg}.png'));mat.node_tree.links.new(tex.outputs[0],mat.node_tree.nodes['Principled BSDF'].inputs['Base Color']);mt[pg]=mat
 pts,faces,uvs,_=pieces.setdefault(name,({},[],[],pg));faces.append([pts.setdefault(tuple(round(a*.001,8) for a in p),len(pts)) for p in tri]);uvs.extend([(u/297,1-v/210) for u,v in uv])
objs={}
for name,(pts,faces,uvs,pg) in pieces.items():
 mesh=b.data.meshes.new(name);mesh.from_pydata(list(pts.keys()),[],faces);mesh.update();uv=mesh.uv_layers.new(name='Print');
 for i,pair in enumerate(uvs):uv.data[i].uv=pair
 ob=b.data.objects.new(name,mesh);scene.collection.objects.link(ob);mesh.materials.append(mt[pg]);objs[name]=ob
if 'raw' in args:
 b.ops.export_scene.gltf(filepath=str(W/'01_raw.glb'),export_format='GLB',export_yup=True,export_materials='EXPORT');print('Raw sheet assembly exported',len(objs));sys.exit(0)
# Give the studio copy a thin paper edge. No bevels or fake solid faces across ports.
for name,ob in objs.items():
 ob.scale=(10,)*3
 if name not in ('P1','P2','P3','P3s','P4','P4r'):
  mod=ob.modifiers.new('Paper edge','SOLIDIFY');mod.thickness=.00026;mod.offset=0
scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.max_bounces=4;scene.cycles.use_denoising=True;scene.cycles.seed=113;scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100;scene.render.film_transparent=False;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=-.05
world=b.data.worlds.new('Studio');scene.world=world;world.use_nodes=True;bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.84,.91,1,1);bg.inputs[1].default_value=.6
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.003));floor=b.context.object;floor.data.materials.append(material('Warm sweep','e9dfcc'))
def point(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
for name,loc,size,power,tint in [('West',(-1.4,-2.8,4.1),3.1,230,(1,.94,.85)),('Fill',(4.7,-.8,2.8),3.5,122,(.77,.87,1)),('Rim',(1.4,3,3.9),2.5,255,(1,.96,.87))]:
 li=b.data.lights.new(name,'AREA');li.shape='DISK';li.energy=power;li.size=size;li.color=tint;ob=b.data.objects.new(name,li);scene.collection.objects.link(ob);ob.location=loc;point(ob,(1,.25,.5))
b.ops.object.camera_add();cam=b.context.object;scene.camera=cam;cam.data.clip_start=.01;cam.data.lens=69

def view(path,az,el,width,height,frac=.87,ortho=False,samples=5):
 scene.cycles.samples=samples;scene.render.resolution_x=width;scene.render.resolution_y=height;cam.data.type='ORTHO' if ortho else 'PERSP';az,el=map(math.radians,(az,el));n=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)));center=Vector((1.05,.4,.7));cam.location=center+n*6;point(cam,center);b.context.view_layer.update();Q=cam.matrix_world.to_quaternion();pts=[Q.inverted()@(ob.matrix_world@v.co) for ob in objs.values() if not ob.hide_render for v in ob.data.vertices];ratio=width/height
 def bound(ps):return [(min(t[i] for t in ps),max(t[i] for t in ps)) for i in range(3)]
 (xa,xb),(ya,yb),(za,zb)=bound(pts);cx=(xa+xb)/2;cy=(ya+yb)/2;cz=(za+zb)/2;size=max(xb-xa,ratio*(yb-ya))/frac;dist=6 if ortho else size*cam.data.lens/36
 if not ortho:
  for j in range(6):
   pp=[((x-cx)*dist/(cz+dist-z),(y-cy)*dist/(cz+dist-z),z) for x,y,z in pts];(xa,xb),(ya,yb),_=bound(pp);cx+=(xa+xb)*.5;cy+=(ya+yb)*.5;dist=max(xb-xa,ratio*(yb-ya))/frac*cam.data.lens/36
 cam.data.ortho_scale=size;cam.location=Q@Vector((cx,cy,cz+dist));scene.render.filepath=str(path);b.ops.render.render(write_still=True)
if 'proof' in args:view(W/'study.png',22,15,960,540,.89,samples=3);sys.exit(0)
if 'gallery' in args:
 view(O/'thumbnail.png',22,15,2304,1296,.88,samples=15)
 view(W/'face.png',0,0,1120,800,.86,True);view(W/'rear.png',-149,20,1120,800,.86,True);view(W/'deck.png',-24,52,1120,800,.86,True)
 for k in ('P7','P8','P9L','P9R','P10','P11','P12a','P12b','P12c','P13'):objs[k].hide_render=True
 view(W/'inside.png',26,34,1120,800,.86,True)
if 'fit' in args:
 for v in objs['P13'].data.vertices:
  v.co.y=.046-(v.co.z-.115);v.co.z=.1155
 objs['P13'].data.materials[0]=material('Handle back','f7eed7')
 def prop(name,x,y,z,w,d,h,c,r):
  b.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));ob=b.context.object;ob.dimensions=(w,d,h);b.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.data.materials.append(material(name,c));objs[name]=ob;be=ob.modifiers.new('Corner','BEVEL');be.width=r;be.segments=6
 prop('Phone fit sample',1.05,.64,1.6825,.76,.105,1.56,'283946',.045);prop('Screen',1.05,.587,1.68,.71,.006,1.48,'172a37',.002);prop('Speaker slit',1.05,.582,2.396,.093,.005,.011,'080f13',.002)
 view(W/'fit.png',-22,16,1120,1020,.9,True,7)
if 'steps' in args or 'detail' in args:
 colors={'P1':'567081','P2':'2abab2','P3':'f5ac3c','P3s':'eb5b3b','P4r':'f87547','P4':'307db0','P5':'ed643a','P6':'059e9a','P7':'245573','P8':'90628d','P9L':'2ab8aa','P9R':'2ab8aa','P10':'f7b02e','P11':'ef6844','P12':'49bfb4','P13':'0c827f'}
 for k,ob in objs.items():
  if k.startswith(('P5','P6')):continue
  ob.data.materials[0]=material('Step '+k,colors.get(k,colors.get(k[:-1],'c7d3ce')))
 floor.hide_render=True;scene.render.film_transparent=True
 sets=[['P1','P2'],['P3','P3s','P4r','P4'],['P5','P6'],['P7','P5','P6','P3','P4'],['P1','P2','P3','P4','P5','P6','P7','P8','P9'],['P7','P5','P6','P8','P9','P10','P11','P12','P13']]
 for i,s in enumerate(sets):
  if 'detail' in args and i!=1:continue
  for k,ob in objs.items():
   ob.hide_render=not any(k==a or k[:-1]==a and a in ('P5','P6','P9','P12') for a in s);ob.location=(0,0,0)
   if i==0 and k=='P2':ob.location.z=.15
   if i==1:
    ob.location.z={'P4':.44,'P4r':.25,'P3s':.62}.get(k,0)
    if k=='P3s':ob.location.x=.75
    if k=='P4':ob.location.x=-.11
   if i==2:ob.location.y={'a':.28,'b':0,'c':-.28}.get(k[-1],0)
   if i==3 and k=='P7':ob.location.y=-.38
   if i==4:
    if k=='P9L':ob.location.x=-.4
    if k=='P9R':ob.location.x=.4
    if k=='P8':ob.location.y=.4
   if i==5:
    if k=='P10':ob.location.z=.17
    if k=='P13':ob.location.z=.32
    if k.startswith(('P11','P12')):ob.location.y=-.21
  view(W/f'step{i}.png',[28,21,56,-31,31,21][i],[31,28,21,23,26,15][i],960,606,.93,True,5)
