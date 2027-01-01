"""CG110 Blender 5.3. Fit sewn details to the simulated shell and photograph the 68 degree configuration."""
import bpy,sys,math,os,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from mathutils import Vector as V,Matrix,Euler,kdtree
from math import sqrt
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2;sc.cycles.samples=10
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Soft daylight');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.84,.91,1,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.65
sc.render.image_settings.file_format='PNG';sc.render.resolution_percentage=100
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
def rgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4])+(1.,)
def mat(name,h,soft=False,rough=.6,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=rgb(h);nodes=m.node_tree.nodes;links=m.node_tree.links;b=nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=rgb(h);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if soft:
  b.inputs['Sheen Weight'].default_value=.14;b.inputs['Sheen Roughness'].default_value=.66
  tc=nodes.new('ShaderNodeTexCoord');tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=1.43;tex.inputs['Detail'].default_value=2;links.new(tc.outputs['Object'],tex.inputs[0]);bn=nodes.new('ShaderNodeBump');bn.inputs['Strength'].default_value= .66;bn.inputs['Distance'].default_value=.00045;links.new(tex.outputs['Fac'],bn.inputs['Height']);links.new(bn.outputs[0],b.inputs['Normal']);ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.27;ramp.color_ramp.elements[1].position=.76
  for el,f in zip(ramp.color_ramp.elements,[.56,1.55]):el.color=tuple(v*f for v in rgb(h)[:3])+(1,)
  links.new(tex.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],b.inputs['Base Color'])
 return m
body=mat('V | deep fjord','18515b',True,.87);side=mat('V | brushed cap','24606a',True,.86);knit=mat('K | sea glass','55978e',True,.8);trim=mat('Twill | persimmon','e67932',True,.72);cord=mat('Welt | ink','103841',True);thread=mat('Thread | oatmeal','ffdfa3');black=mat('Tape | ink','142b36');foam=mat('Roll | dense foam','254a50');steel=mat('Satin alloy','93afb2',False,.26,.65);glass=mat('Ceramic black','101922',False,.21,.15);ivory=mat('Porcelain','f7efde',False,.27);floor=mat('Mist','e5e9e7',False,.85)
E=V((1,0,0));tilt=radians(alpha[2]-68);rot=Matrix.Rotation(-tilt,3,'X');shift=V((0,-82,D*sin(tilt)))
product=[];props=[];target=product

def link(o,m):
 if m:o.data.materials.append(m)
 if o.name not in sc.objects:sc.collection.objects.link(o)
 target.append(o);return o

def mesh(name,vs,fs,m,smooth=True):
 me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=link(bpy.data.objects.new(name,me),m)
 if smooth:
  for p in me.polygons:p.use_smooth=True
 return o

def bevel(o,d,seg=4):
 mod=o.modifiers.new('Round','BEVEL');mod.width=d;mod.segments=seg;mod.harden_normals=True
 o.modifiers.new('Weighted','WEIGHTED_NORMAL');return o

def box(name,loc,dims,m,rad=1,phi=0):
 x,y,z=[d*.5 for d in dims];vs=[(a*x,b*y,c*z) for c in [-1,1] for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]];fs=[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
 o=mesh(name,vs,fs,m,False);o.location=loc;o.rotation_euler[0]=phi;return bevel(o,rad,5)

def line(name,pts,rad,m,closed=False):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=2;cu.use_fill_caps=True
 for pp in (pts if isinstance(pts[0],list) else [pts]):
  sp=cu.splines.new('POLY');sp.points.add(len(pp)-1);sp.use_cyclic_u=closed
  for pt,p in zip(sp.points,pp):pt.co=(*p,1)
 return link(bpy.data.objects.new(name,cu),m)

def stitch(fun,n,rad=.22,m=thread):line('301 | lockstitch',[[fun(i/n),fun((i+.59)/n)] for i in range(n)],rad,m)
def xyz(p):return V((0,*p))
def frame(a,b):
 t=(xyz(b)-xyz(a)).normalized();n=E.cross(t);return lambda x,s,z:xyz(a)+t*s+E*x+n*z
front=frame(C,A);rear=frame(A,B);base=frame(B,C)
# Transfer evaluated particle locations back to the quad cage via matching ordering in the GLB and nearest nominal vertices.
bpy.ops.import_scene.gltf(filepath=str((W/'sim/model_inflated.glb' if (W/'sim/model_inflated.glb').exists() else Path('source/pressure_mm.glb')).resolve()));sim=bpy.context.selected_objects[0];tree=kdtree.KDTree(len(sim.data.vertices))
for i,v in enumerate(sim.data.vertices):tree.insert(sim.matrix_world@v.co,i)
tree.balance()
with bpy.data.libraries.load(str((W/'02_abf.blend' if (W/'02_abf.blend').exists() else Path('source/02_abf.blend')).resolve()),link=False) as (src,dst):dst.objects=['PlushBody']
o=dst.objects[0];link(o,body);o.name='P01-06 | pressure shell';o.data.materials.append(side)
for p in o.data.polygons:p.material_index=int(abs(p.normal.x)>.95);p.use_smooth=True
nearest=[tree.find(v.co) for v in o.data.vertices];assert max(v[2] for v in nearest)<7 and len({n[1] for n in nearest})==len(nearest)
for v,(pos,idx,d) in zip(o.data.vertices,nearest):v.co=pos+V((0,D/2,0))
bpy.data.objects.remove(sim,do_unlink=True);sub=o.modifiers.new('Soft edge','SUBSURF');sub.levels=2;sub.render_levels=2
# The raw pressure mesh uses millimetre numbers in metre slots. Save a corrected metre-scale preview too.
def transform(obs):
 bpy.context.view_layer.update()
 for ob in obs:ob.matrix_world=Matrix.Scale(.001,4)@Matrix.Translation(shift)@rot.to_4x4()@ob.matrix_world
 bpy.context.view_layer.update()
def glb(obs,path):
 bpy.ops.object.select_all(action='DESELECT')
 for ob in obs:ob.select_set(True)
 bpy.context.view_layer.objects.active=obs[0];bpy.ops.export_scene.gltf(filepath=str(Path(path).resolve()),use_selection=True,export_format='GLB',export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
# Continuous end seam and stitch line follow the rounded contour of each end cap.
def contour(x,margin):
 p=[xyz(v) for v in (C,A,B)];g=sum(p,V())/3;ans=[]
 for j,cur in enumerate(p):
  v=cur.lerp(g,margin);u=p[j-1].lerp(g,margin);w=p[(j+1)%3].lerp(g,margin);start=v+(u-v).normalized()*14;end=v+(w-v).normalized()*14
  for k in range(17):
   t=k/16;ans.append(E*x+(1-t)**2*start+2*t*(1-t)*v+t*t*end)
 return ans
for sign in [-1,1]:
 line('Cap | raised seam',contour(137.7*sign,.046),1.65,cord,True)
 path=contour(139.45*sign,.107);st=[]
 for i,v in enumerate(path):
  u=path[(i+1)%len(path)];n=max(1,round((u-v).length/4))
  for j in range(n):st.append([v.lerp(u,j/n),v.lerp(u,(j+.62)/n)])
 line('Cap | prick stitch',st,.21,knit)
# Knit guides. Four remain flat. Two are shown wrapped around foam rods.
for fn,l,slots in [(front,F,[(23,True),(F-23,False)]),(rear,H,[(23,False),(H-23,False)]),(base,D,[(23,False),(D-23,True)])]:
 for s,full in slots:
  def coord(x,t,h):return fn(x,s+t,h+(.85 if fn==front else 1.25)*(1-(x/140)**2))
  if full:
   line('P09 | loaded', [fn(x,s,10.5) for x in (-119.5,119.5)],10.5,knit)
   for sg in (-1,1):
    def ring(x,rad):return [fn(x,s+rad*cos(j*pi/32),10.5+rad*sin(j*pi/32)) for j in range(64)]
    line('Rolling hem',ring(sg*119,10.12),.87,trim,True);line('Insert', [fn(sg*x,s,10.5) for x in (119.35,119.9)],8.9,foam)
   for t in [-1,1]:line('Anchor',[coord(x,10*t,1) for x in range(-120,121,4)],1.1,knit)
  else:
   vs=[];fs=[]
   for i in range(41):
    x=i*6-120
    for j in range(9):
     t=(j-4)*3;vs.append(coord(x,t,1.35+1.5*sin(pi*j/8)**2+.2*sin(i*.73)))
     if i*j:k=i*9+j;fs.append((k-10,k-1,k,k-9))
   ob=mesh('P09 | empty',vs,fs,knit);sol=ob.modifiers.new('Hem','SOLIDIFY');sol.thickness=1.1
   for sg in (-1,1):line('Flat hem',[coord(119*sg,t,1.3+1.5*cos(pi*t/24)**2) for t in range(-12,13)],.72,trim)
  for sg in (-1,1):stitch(lambda t:coord(238*t-119,sg*10.5,1.92),62)
# Coil on underside, with a soft pull.
line('S8 | concealed zip',[base(x,D/2,5.4*(1-(x/140)**2)) for x in range(-130,131,5)],1.8,cord)
box('Zip slider',base(123,D/2,2),(12,7,3),steel,1);box('Pull tab',base(113,D/2,3),(15,4,2),trim,.8)
# Handle above rear, webbing width 25 and two 24 mm anchor patches.
def strap(t,dy):return rear(t*100-50,63+dy,5+36*sin(pi*t)**.9)
vs=[];fs=[]
for i in range(49):
 for j in (0,1):vs.append(strap(i/48,25*j-12.5))
 if i:fs.append((2*i-2,2*i,2*i+1,2*i-1))
ob=mesh('Lift | 25 mm',vs,fs,trim);ob.modifiers.new('Tape','SOLIDIFY').thickness=2.4;bevel(ob,.7)
for sg in (-1,1):
 line('Lift | edge',[strap(j/48,sg*11.7) for j in range(49)],.95,trim);stitch(lambda t:strap(t,sg*10)+V((0,.55,.58)),40)
 box('Box X',rear(62*sg,63,3.7),(24,25,3.2),trim,1.4,-math.atan2(Z,D-Y))
 for k in (-1,1):stitch(lambda t:rear(62*sg+20*t-10,63+k*(t-.5)*21,5.5),9,.32)
# Stretch patch pockets with open contrast binding and twin topstitch.
for y,z,l,h in [(26,9,76,70),(102,9,46,33)]:
 def pocket(u,t):return V((140.4+(5 if l==76 else 3)*sin(pi*u)**.7*t**.65+.4*sin(u*24)*t,y+l*u,z+h*t-1.2*sin(pi*u)*t))
 vs=[];fs=[]
 for i in range(33):
  for j in range(13):
   vs.append(pocket(i/32,j/12))
   if i*j:k=i*13+j;fs.append((k-14,k-1,k,k-13))
 ob=mesh('P07' if l==76 else 'P08',vs,fs,knit);ob.modifiers.new('Pouch','SOLIDIFY').thickness=2
 line('Pocket | binding',[pocket(i/40,1) for i in range(41)],1.8,trim)
 for u in (.032,.968):stitch(lambda t:pocket(u,t)+E*.25,int(h/3.1))
 for ht in (2,h-4):stitch(lambda t:pocket(t,ht/h)+E*.25,int(l/3.2))
for z in [40,102]:
 vs=[];fs=[]
 for i in range(25):
  for dz in (-6,6):vs.append((-139-11*sin(pi*i/24),41-8*cos(pi*i/24),z+dz))
  if i:fs.append((i*2-2,i*2,i*2+1,i*2-1))
 ob=mesh('Stylus | elastic',vs,fs,trim);ob.modifiers.new('Ribbon','SOLIDIFY').thickness=1.5
transform(product);glb(product,'model.glb')
# Presentation-only tablet and pen, excluded from the standalone glTF product.
target=props;phi=radians(alpha[2]);box('Tablet | shell',front(0,112,7.1),(230,154,7.8),steel,3.86,phi);box('Tablet | gasket',front(0,112,10.8),(228,152,1.2),glass,.56,phi)
screen=mat('Dawn | original illustration','ffffff',False,.38);nodes=screen.node_tree.nodes;bs=nodes.get('Principled BSDF');tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str((W/'vista.png').resolve()));tex.image.pack();screen.node_tree.links.new(tex.outputs[0],bs.inputs['Base Color']);screen.node_tree.links.new(tex.outputs[0],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.35;bs.inputs['Specular IOR Level'].default_value=.08
vs=[];uv=[]
for x,y,st in [(102,-66,270),(102,66,0),(-102,66,90),(-102,-66,180)]:
 for i in range(9):
  # Walk counterclockwise around the screen in tangent coordinates.
  t=radians(st+i*90/8);u=x+4*cos(t);v=y+4*sin(t);vs.append(front(u,112+v,11.46));uv.append((.5+u/212,.5+v/140))
ob=mesh('Display | artwork',vs,[tuple(range(len(vs)))],screen,False);layer=ob.data.uv_layers.new()
for i,xy in enumerate(uv):layer.data[i].uv=xy
line('Stylus',[V((-145,41,10)),V((-145,41,144))],4.3,ivory)
transform(props)
# Photographic set, dimensions in metres.
bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.0005));plane=bpy.context.object;plane.name='Studio | floor';plane.data.materials.append(floor)
def light(name,loc,power,size,col):
 d=bpy.data.lights.new(name,'AREA');d.shape='DISK';d.energy=power;d.size=size;d.color=col;ob=bpy.data.objects.new(name,d);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(V((0,0,.08))-V(loc)).to_track_quat('-Z','Y').to_euler()
light('North window',(-.44,-.46,.72),9,.46,(1,.93,.85));light('Bounce',(.55,-.08,.37),4.2,.42,(.87,.96,1));light('Contour',(.08,.46,.55),10,.38,(1,.90,.76))
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.lens=62;cam.data.clip_start=.01

def photo(path,loc,aim,width,samples):
 cam.location=loc;cam.rotation_euler=(V(aim)-V(loc)).to_track_quat('-Z','Y').to_euler();sc.cycles.samples=samples;sc.render.resolution_x=width;sc.render.resolution_y=width*3//4;sc.render.filepath=str(Path(path).resolve());bpy.ops.render.render(write_still=True)
quick='--quick' in sys.argv
if not quick:
 for ob in props:ob.hide_render=True
 photo('renders/stand.png',(.473,-.56,.367),(.015,.003,.072),1400,10)
 photo('renders/left.png',(-.666,.437,.380),(0,.018,.075),1200,8)
 for ob in props:ob.hide_render=False
photo(W/'test.png' if quick else 'thumbnail.png',(.472,-.616,.361),(.016,-.002,.089),840 if quick else 2000,4 if quick else 18)
if not quick:
 sc.render.filepath='//thumbnail.png';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(Path('scene.blend').resolve()))
