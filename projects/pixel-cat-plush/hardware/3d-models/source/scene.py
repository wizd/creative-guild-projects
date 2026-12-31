import bpy,os,sys,math,bmesh
from mathutils import Vector
sys.path.insert(0,os.path.dirname(__file__))
from art import *
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('work/abf.blend'))
s=bpy.context.scene;core=bpy.data.objects['PlushBody'];core.location.z=24
core.name='BLOCK | ABF | P01-P06 | 144 x 88 x 148 mm';core.hide_render=True;core.hide_set(True)
s.unit_settings.length_unit='MILLIMETERS'
pack=bpy.data.collections.new('CG 07 | Tangerine Cat | design');s.collection.children.link(pack)
colors={'orange':'f99135','ink':'292235','cream':'fff4dc','white':'fffefa','rose':'ef6c76','rust':'c35221','sew':'e7be86','floor':'b7dcd7'}
mats={}
for name,h in colors.items():
 c=tuple((int(h[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,);m=bpy.data.materials.new(name);m.diffuse_color=c;m.use_nodes=True;n=m.node_tree.nodes;bs=n.get('Principled BSDF');bs.inputs['Base Color'].default_value=c;bs.inputs['Roughness'].default_value=.86
 if name!='floor':
  bs.inputs['Sheen Weight'].default_value=.16
  nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3.8;nz.inputs['Detail'].default_value=2;tc=n.new('ShaderNodeTexCoord');b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.52;b.inputs['Distance'].default_value=.34
  for u,v in [(tc.outputs['Object'],nz.inputs[0]),(nz.outputs[0],b.inputs['Height']),(b.outputs['Normal'],bs.inputs['Normal'])]:m.node_tree.links.new(u,v)
 mats[name]=m
def mesh(name,v,f,col,bv=0,smooth=False):
 m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();o=bpy.data.objects.new(name,m);pack.objects.link(o);o.data.materials.append(mats[col]);
 if bv:
  mod=o.modifiers.new('soft seam','BEVEL');mod.width=bv;mod.segments=7;mod.harden_normals=True;mod.use_clamp_overlap=True
  o.modifiers.new('fabric normals','WEIGHTED_NORMAL')
 if smooth:
  for p in m.polygons:p.use_smooth=True
 return o
def slab(name,p,y,depth,col,bv=.55,z=0):
 n=len(p);v=[(a,d,b+z) for d in [y,y+depth] for a,b in p];return mesh(name,v,[list(range(n)),list(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],col,bv,True)
def box(name,x,y,z,w,d,h,r,c='orange'):return slab(name,rect(x-w/2,z-h/2,w,h),y-d/2,d,c,r)
box('P01-06 | Body',0,0,98,144,88,148,11)
for i,(tag,col,p) in enumerate(art):
 dep={'B':1.9,'E':2.4,'T':1,'M':3.1,'H':3.4,'N':3.05,'C':2.9,'W':2.96}[tag];slab('Face | '+tag,move(p,-72,24),-44-dep,dep+.1,col,.48)
for d in [-1,1]:
 q=[(d*(63-x),y+172) for x,y in [(0,-4),(40,-4),(22,28),(0,28)]];slab('P07 | ear',q,-42,17,'orange',4)
 slab('P07 | inner',[(d*(63-x),y+172) for x,y in inner],-42.9,2,'rose',.4)
 box('P08 | arm',d*80,-8,63,20,32,50,8)
 box('P09 | paw',d*34,-11,13,44,22,26,8)
# curved tube in posterior view, rounded tip
v=[];f=[]; rings=[(0,k,0,10) for k in [0,6,13,20]]+[(a,b,theta*i/36,10) for i in range(37) for a,b in [arc(theta*i/36,R)]]+[(xc+sin(theta)*10*sin(t),yc+cos(theta)*10*sin(t),theta,10*cos(t)) for t in [pi*i/16 for i in range(1,8)]]
for i,(x,z,t,r) in enumerate(rings):
 for j in range(24):
  a=j*pi/12;v.append((-24-x-r*cos(a)*cos(t),52+sin(a)*r,48+z-r*cos(a)*sin(t)))
  if i:
   u=24*(i-1)+j;w=24*(i-1)+(j+1)%24;f.append([u,w,w+24,u+24])
f.extend([list(range(24)),list(range(len(v)-24,len(v)))]);mesh('P10-11 | curved tail',v,f,'orange',0,True)
# stylised short stitches on the white bib
for i,(x,y) in enumerate(bib):
 a,b=bib[(i+1)%len(bib)];L=math.hypot(a-x,b-y);count=round(L/4)
 for k in range(count):
  u=(k+.5)/count;box('P12 | stitch',x+u*(a-x)-72,-45.96,24+y+u*(b-y),.52 if x==a else 1.9,.38,1.9 if x==a else .52,.17,'sew')
bpy.ops.object.select_all(action='DESELECT')
for o in pack.objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath('output/design.glb'),use_selection=True,export_format='GLB',export_apply=True,export_materials='EXPORT')
# The glTF exporter leaves raw mm in node positions. Convert their root transforms to metres.
import struct,json
from pathlib import Path
path=Path('output/design.glb');buf=path.read_bytes();n=struct.unpack_from('<I',buf,12)[0];info=json.loads(buf[20:20+n])
for t in info['scenes'][0]['nodes']:
 node=info['nodes'][t];assert 'matrix' not in node and 'scale' not in node;node['scale']=[.001]*3
 if 'translation'in node:node['translation']=[x*.001 for x in node['translation']]
h=json.dumps(info,separators=(',',':')).encode();h+=b' '*(-len(h)%4);path.write_bytes(buf[:8]+struct.pack('<II',len(buf)-n+len(h),len(h))+buf[16:20]+h+buf[20+n:])
box('Studio',0,0,-7,3000,3000,14,0,'floor')
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.84,.90,1,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.47
for ix,(loc,power,size) in enumerate([((-185,-230,345),1700000,240),((205,-105,220),590000,185),((35,190,320),1450000,205)]):
 data=bpy.data.lights.new('Softbox','AREA');data.energy=power;data.shape='DISK';data.size=size;o=bpy.data.objects.new('Softbox',data);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,94))-o.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('Hero');co=bpy.data.objects.new('Hero',cam);s.collection.objects.link(co);cam.type='ORTHO';cam.ortho_scale=262;s.camera=co
s.render.engine='CYCLES';s.cycles.samples=7;s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.render.resolution_percentage=100;s.render.resolution_x=1000;s.render.resolution_y=1000;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.region_3d.view_distance=355;area.spaces.active.region_3d.view_location=(0,0,100);area.spaces.active.clip_end=10000;area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.overlay.show_overlays=False
for n,loc in [('front',(165,-500,215)),('back',(-215,500,200))]:
 co.location=loc;co.rotation_euler=(Vector((0,0,97))-co.location).to_track_quat('-Z','Y').to_euler();s.render.filepath='//renders/'+n+'.png'
 if n=='front':bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('output/scene.blend'))
 bpy.ops.render.render(write_still=True)
