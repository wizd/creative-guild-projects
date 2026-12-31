# MIT, Copyright 2026 Creative Guild Contributors. Blender 5.3 / factory startup.
# CONNECTION PLAN (also see CONNECTIONS.md). Coordinates in mm until final conversion.
# pads Z0..1.6 -> case 1.6..56 -> roof baffle 53.6. Fascia / lid seat at Y +/-21.5.
# Lid pilots 6.7 engagement. PCB M2.5 bosses 6 mm, seat Y15.5. Body -> shim at Z4
# -> servo Z4.5 -> factory horn -> bonded foot at Z26.5. Coaxial rotor at Y-16.9.
# All physical seats touch flush. >=5 mm overlap is checked in projection along joint.
import os,sys,math,json,bpy,bmesh
from math import pi,sin,cos,radians
from mathutils import Vector,Matrix
from pathlib import Path
root=Path.cwd(); work=root/'work'; out=root/'output'
for d in (work,out,out/'stl',out/'renders'):d.mkdir(exist_ok=True,parents=True)
if os.getenv('OVM_BLENDER'):sys.path.insert(0,os.environ['OVM_BLENDER'])
try:import assembly_helpers as ah
except ImportError:ah=None
if ah:print('RULES',ah.query_design_rules('snap fit wall thickness',1))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene; S.unit_settings.system='METRIC';S.unit_settings.length_unit='MILLIMETERS';bpy.context.preferences.filepaths.save_version=0
S.frame_start=1;S.frame_end=121;S.render.fps=24
C={}
for name in ['01 Housing','02 Rotors','03 Actuators','04 Board envelope','05 Fittings','06 Pad printing','07 Studio']:
 c=bpy.data.collections.new(name);S.collection.children.link(c);C[int(name[:2])]=c
K=1

def mat(n,col,rough=.42,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*col,1);b=next(v for v in m.node_tree.nodes if v.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
shell=mat('01 Carbon | powder coat',(.026,.030,.036),.43);face=mat('02 Slate | fine satin',(.038,.043,.049),.42);void=mat('03 Black flock',(.003,.004,.005),.82);edge=mat('04 Black oxide',(.012,.014,.018),.35);back=mat('05 Graphite | reverse',(.013,.015,.017),.65);yellow=mat('06 Sunflower | dit',(.99,.66,.008),.34);orange=mat('07 Vermilion | dah',(1,.105,.009),.35);ink=mat('08 Warm porcelain',(.84,.80,.69));quiet=mat('09 Pewter ink',(.42,.45,.46));ss=mat('10 Stainless',(.46,.49,.52),.3,1);rubber=mat('11 Elastomer',(.009,.011,.014),.68);pcbmat=mat('12 PCB mask',(.014,.102,.092));brass=mat('13 Pins',(.74,.42,.118),.32,1);motor=mat('14 Servo | indigo',(.023,.044,.085),.39);paper=mat('15 Limestone',(.51,.485,.442),.69)
for m in (void,back):next(v for v in m.node_tree.nodes if v.type=='BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value=.19

def finish(o,m):
 if m:o.data.materials.append(m)
 return o
def mesh(n,v,f,m):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(n,me);C[K].objects.link(o);return finish(o,m)
def clean(o,tri=False):
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=.0001);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);
 if tri:bmesh.ops.triangulate(bm,faces=bm.faces[:])
 bm.to_mesh(o.data);bm.free();o.data.update();return o
def run(o,h):
 with bpy.context.temp_override(active_object=o,object=o,selected_editable_objects=[o],selected_objects=[o]):assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=h.name)
def bevel(o,w,ns=4):
 if w:
  h=o.modifiers.new('Tool radius','BEVEL');h.width=w;h.segments=ns;h.limit_method='ANGLE';h.angle_limit=.48;h.use_clamp_overlap=True;run(o,h)
 return o
def solid(n,rows,m):
 a=len(rows[0]);b=len(rows);v=sum(rows,[]);f=[tuple(range(a-1,-1,-1)),tuple(range((b-1)*a,a*b))];f.extend((i*a+j,i*a+(j+1)%a,(i+1)*a+(j+1)%a,(i+1)*a+j) for i in range(b-1) for j in range(a));return clean(mesh(n,v,f,m))
def box(n,c,size,m,w=0):
 if ah:o=finish(ah.make_box(n,c,[a/2 for a in size],C[K]),m)
 else:
  x,y,z=c;u,v,t=[a/2 for a in size];o=solid(n,[[(x+i*u,y+j*v,z+k*t) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in (-1,1)],m)
 return bevel(o,w)
def rod(n,a,b,r,m=None,N=48,w=0):
 if ah:o=finish(ah.make_rod(n,a,b,r,N,C[K]),m)
 else:
  d=(Vector(b)-Vector(a)).normalized();u=d.orthogonal().normalized();v=d.cross(u);o=solid(n,[[Vector(p)+r*(cos(2*pi*i/N)*u+sin(2*pi*i/N)*v) for i in range(N)] for p in [a,b]],m)
 return bevel(o,w)
def cy(x,z,y1,y2,r,m=None,n='cutter',N=64,w=0):return rod(n,(x,y1,z),(x,y2,z),r,m,N,w)
def rr(n,x,z,W,H,y1,y2,r,m=None,w=0,N=12):
 return bevel(solid(n,[[(x+sx*(W/2-r)+r*cos(t),y,z+sz*(H/2-r)+r*sin(t)) for k,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))) for j in range(N+1) for t in [(k+j/N)*pi/2]] for y in [y1,y2]],m),w)
def turn(n,x,z,profile,m=None,N=120):return solid(n,[[(x+r*cos(2*pi*j/N),y,z+r*sin(2*pi*j/N)) for j in range(N)] for y,r in profile],m)
def cut(o,other,op='DIFFERENCE'):
 other.data.materials.append(o.data.materials[0]);h=o.modifiers.new('Machine','BOOLEAN');h.operation=op;h.solver='EXACT';h.object=other;run(o,h);bpy.data.objects.remove(other,do_unlink=True);return o
def combine(obs):
 bm=bmesh.new()
 for ob in obs:bm.from_mesh(ob.data);bpy.data.objects.remove(ob,do_unlink=True)
 me=bpy.data.meshes.new('gang');bm.to_mesh(me);bm.free();o=bpy.data.objects.new('gang',me);C[K].objects.link(o);return o
def copy(o,name,dx):
 p=o.copy();p.data=o.data.copy();p.name=name;p.data.transform(Matrix.Translation((dx,0,0)));C[K].objects.link(p);return p
def smooth(o):
 bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
 for f in bm.faces:f.smooth=True
 for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(1)<.53
 bm.to_mesh(o.data);bm.free();o.data.update();h=o.modifiers.new('Area normals','WEIGHTED_NORMAL');h.keep_sharp=True;h.weight=60
X=list(range(-75,76,25)); corners=[(x,z) for x in [-93,93] for z in [7.2,50.4]];standoffs=[(x,z) for x in [-83,83] for z in [14,42]];sym='..-.--.';Y=-16.9;Z=36.5
body=rr('A01_Sleeve',0,28.8,196,54.4,-21.5,21.5,6,shell,.55,20);cut(body,rr('bore',0,28.8,191.2,49.6,-23,23,3.6,N=20))
for x,z in corners:
 cut(body,cy(x,z,10.5,21.5,3.65),'UNION');cut(body,cy(x,z,12.4,23,.825,N=36))
front=rr('A02_Fascia',0,28.8,196,54.4,-24,-21.5,6,face,.54,20)
for x in X:cut(front,turn('ream',x,Z,[(-25,11.79),(-24,11.79),(-23.92,11.60),(-23.55,11.30),(-20.5,11.30)]))
front.data.materials.append(edge)
for f in front.data.polygons:
 if abs(f.normal.y)<.95 and any(abs(math.hypot(f.center.x-x,f.center.z-Z)-11.45)<.45 for x in X):f.material_index=1
vents=[(49+2.25*i+(j%2)*1.125,10.4+j*2.0) for j in range(4) for i in range(17-j%2)]
cut(front,combine([turn('vent',x,z,[(-25,.67),(-24,.67),(-23.82,.53),(-21,.53)],N=24) for x,z in vents]));
rear=rr('A03_Service_lid',0,28.8,196,54.4,21.5,24,6,shell,.54,20)
for x,z in corners:
 cut(rear,cy(x,z,20,25,1.2));cut(rear,cy(x,z,22.8,25,2.35))
for x,z in standoffs:
 cut(rear,cy(x,z,15.5,22.5,3.2),'UNION');cut(rear,cy(x,z,15,21.95,1.05,N=40))
cut(rear,rr('window',-52,28,11.8,6.6,20,26,2.65))
for x in [40,58]:cut(rear,cy(x,28,20,25,3.3))
bevel(rear,.115,3)
baffle=box('A04_Light_trap',(0,-4.2,38.8),(176,1.6,29.6),void,.16)
bed=box('A05_Servo_comb',(5.5,-15.8,5.75),(174,10.8,3.5),shell)
for x in X:cut(bed,box('pocket',(x+5.5,-17.25,6),(20.5,9.8,6),None))
bevel(bed,.15,3)
K=2;rot=[];horns=[];mot=[];shims=[]
for i,x in enumerate(X):
 n='B%02d_Rotor_%s'%(i+1,('DIT' if sym[i]=='.' else 'DAH'));m=yellow if sym[i]=='.' else orange
 if not i:
  o=turn(n,x,Z,[(Y-1,8.73),(Y-.98,8.84),(Y-.91,8.93),(Y-.80,8.984),(Y-.73,9),(Y+.73,9),(Y+.90,8.94),(Y+1,8.77)],back,N=144)
  cut(o,solid('foot',[[(x+r*cos(2*pi*j/64),Y+r*sin(2*pi*j/64),z) for j in range(64)] for z,r in [(26.5,2.8),(27.25,2.8),(28.55,1.65),(29.0,1.6)]],None),'UNION');o.data.materials.append(m);o.data.materials.append(edge)
  for f in o.data.polygons:
   if f.center.z<29.01 and (abs(f.center.y-Y)>1.001 or abs(f.normal.y)<.99):f.material_index=2
   elif f.center.y<Y-.72:f.material_index=1
 else:o=copy(rot[0],n,x-X[0]);o.data.materials[1]=m
 rot.append(o)
K=3
for i,x in enumerate(X):
 suf='_%02d'%(i+1);shims.append(box('Shim'+suf,(x+5.5,Y,4.25),(19.6,8.3,.5),rubber,.1));mot.append(box('GH_S37D_gauge'+suf,(x+5.5,Y,13.5),(20,8.5,18),motor,.48));rod('Output_boss'+suf,(x,Y,22.5),(x,Y,24),3.7,edge,48,.11);rod('Spindle'+suf,(x,Y,24),(x,Y,25.3),1.8,ss,40,.08);horns.append(rod('Trimmed_horn'+suf,(x,Y,25.3),(x,Y,26.5),3,edge,64,.13))
K=4
pcb=rr('PCB_175x36_gauge',0,28,175,36,13.9,15.5,1,pcbmat)
for x,z in standoffs:cut(pcb,cy(x,z,12,17,1.45,N=40))
usb=rr('USB_C_shield',-52,28,9.1,3.5,15.5,23.6,1.68,ss,.08);cut(usb,rr('mouth',-52,28,8.52,2.92,17,25,1.40));rr('USB_C_tongue',-52,28,6.6,.72,17,23.0,.32,edge,.07)
for x in [40,58]:
 box('Tactile_body',(x,17.45,28),(6,3.9,6),edge,.18);cy(x,28,19.4,23.8,2.65,orange if x==58 else quiet,'Tactile_key',64,.28)
for x in X:
 box('Servo_header',(x,12.6,20),(7.62,2.6,2.54),edge,.14)
 for dx in [-2.54,0,2.54]:box('Contact',(x+dx,8.9,20),(.64,4.8,.64),brass,.05)
K=5;feet=[]
for x in [-77,77]:
 for y in [-14,14]:feet.append(rod('Pad',(x,y,0),(x,y,1.6),5,rubber,64,.38))
def screw(x,z,y,d,r,l,h):
 o=cy(x,z,y,y+d*h,r,edge if d>0 else ss,'M2_Lid' if d>0 else 'M2.5_PCB',40,.17);cut(o,cy(x,z,y+d*(h-.55),y+d*(h+.6),r*.48,N=6));cy(x,z,y,y-d*l,.82 if d>0 else 1.045,ss,'Fastener_core',32)
for x,z in corners:screw(x,z,22.8,1,2,8,1.09)
for x,z in standoffs:screw(x,z,13.9,-1,2.45,6,1.45)
K=6
# Typography is converted to geometry; only stock system typefaces used at build time.
def label(s,x,z,w,m,style='Sans-Bold',rear=False,spacing=1):
 cu=bpy.data.curves.new('Ink','FONT');cu.body=s;cu.align_x='CENTER';cu.align_y='CENTER';cu.space_character=spacing;cu.resolution_u=8
 path='/usr/share/fonts/truetype/liberation/Liberation'+style+'.ttf'
 if os.path.isfile(path):cu.font=bpy.data.fonts.get(Path(path).name) or bpy.data.fonts.load(path,check_existing=True)
 ob=bpy.data.objects.new(s,cu);C[K].objects.link(ob);bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()));bpy.data.objects.remove(ob,do_unlink=True);o=bpy.data.objects.new('Print_'+s,me);C[K].objects.link(o);v=me.vertices;X0=min(a.co.x for a in v);X1=max(a.co.x for a in v);Z0=min(a.co.y for a in v);Z1=max(a.co.y for a in v);q=w/(X1-X0);k=-1 if rear else 1
 for a in v:a.co=(x+k*q*(a.co.x-(X1+X0)/2),-k*24.023,z+q*(a.co.y-(Z1+Z0)/2))
 me.update();finish(o,m);return o
label('MorseDot',-59.6,13.6,34,ink,spacing=.98)
cy(-85,13.6,-24.023,-24,1.48,orange,'Emblem_dot');rr('Emblem_dash',-80.1,13.6,5.2,2.96,-24.023,-24,1.46,orange)
label('MD  /  07',30,13.5,17,quiet,'Mono-Regular',spacing=1.1)
for i,x in enumerate(X):
 if sym[i]=='.':cy(x,21.45,-24.023,-24,.59,quiet,'Index_dot',36)
 else:rr('Index_dash',x,21.45,3.45,1.13,-24.023,-24,.555,quiet)
for x,s,w in [(-52,'USB-C',11),(40,'MUTE',9),(58,'TEST',9)]:label(s,x,20,w,ink,'Mono-Bold',True,1.09)
label('MorseDot',0,30,26,ink,'Sans-Bold',True);label('KINETIC   /   07',0,24,22,quiet,'Mono-Regular',True,1.16)
product=list(S.objects)
for o in product:
 if ah:ah.finalize_object(o)
 if o.users_collection[0]!=C[6]:clean(o);smooth(o)
 if o in [body,rear,front,baffle,bed]+rot:o['printable']=True
 if o in rot+horns:
  i=(rot if o in rot else horns).index(o);p=Vector((X[i],Y,Z));o.data.transform(Matrix.Translation(-p));o.location=p
 o.data.transform(Matrix.Scale(.001,4));o.location*=.001
bpy.context.view_layer.update()
if ah:
 audit=ah.audit_transforms();pairs=[(front,body,'x'),(rear,body,'z'),(pcb,rear,'x'),(body,baffle,'x'),(body,bed,'x')]+[(p,body,'x') for p in feet]+[(a,b,'x') for group in zip(shims,mot,horns,rot) for a,b in zip(group,group[1:])];checks=[ah.check_overlap(a,b,k,.005) for a,b,k in pairs];assert all(q['ok'] for q in checks) and audit['ok'];(work/'joins.json').write_text(json.dumps([audit,checks],indent=2));print(ah.world_bounds(body))
bpy.ops.wm.save_as_mainfile(filepath=str(work/'01_mechanics.blend'))
# UP = ..- .--. / Dit unit 5 frames, at 24 fps. Rotate over 5 frames and latch.
starts=[1,11,21,51,61,81,101];bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
for i,(o,h) in enumerate(zip(rot,horns)):
 h.parent=o;h.matrix_parent_inverse=Matrix.Identity(4);h.location=(0,0,0)
 for f in range(1,122):
  t=max(0,min(1,(f-starts[i])/5));o.rotation_euler.z=pi*(1-t*t*(3-2*t));o.keyframe_insert(data_path='rotation_euler',index=2,frame=f)
 o.animation_data.action.name='UP_'+o.name;S.timeline_markers.new(('U' if i<3 else 'P')+'  '+sym[i]+'   %02d'%(i+1),frame=starts[i])
S.frame_set(119);S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.026;S.cycles.samples=128;S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';S.cycles.max_bounces=5;S.cycles.diffuse_bounces=3;S.cycles.glossy_bounces=3;S.cycles.sample_clamp_indirect=4;S.render.resolution_x=1920;S.render.resolution_y=1080;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.view_settings.view_transform='Khronos PBR Neutral';S.render.filepath='//renders/hero.png'
K=7
W=bpy.data.worlds.new('Soft grey');S.world=W;W.use_nodes=True;next(a for a in W.node_tree.nodes if a.type=='BACKGROUND').inputs[0].default_value=(.28,.29,.32,1)
g=box('Plinth',(0,0,-.003),(5,5,.006),paper)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,xyz,E,w,h,col):
 d=bpy.data.lights.new(n,'AREA');d.shape='RECTANGLE';d.size=w;d.size_y=h;d.energy=E;d.color=col;o=bpy.data.objects.new(n,d);C[K].objects.link(o);o.location=xyz;aim(o,(0,0,.024))
light('Key • high left',(-.22,-.28,.34),4.0,.24,.23,(1,.94,.85));light('Ribbon • rim',(.05,.14,.27),3.0,.38,.065,(.88,.93,1));light('Pearl • fill',(.25,-.25,.105),1.25,.18,.14,(.88,.94,1));light('Edge • left',(-.32,.035,.09),1.4,.21,.055,(1,.92,.79))
def camera(n,loc,target,lens):
 d=bpy.data.cameras.new(n);d.lens=lens;d.clip_start=.001;d.clip_end=12;o=bpy.data.objects.new(n,d);C[K].objects.link(o);o.location=Vector(loc)*.001;aim(o,Vector(target)*.001);return o
S.camera=camera('Hero',(182,-515,166),(4,0,27),86);camera('Service',(-195,500,186),(0,0,27),86);camera('Detail',(-97,-242,60),(-47,-18,31),91)
for a in bpy.context.screen.areas if bpy.context.screen else []:
 if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.clip_start=.0005
for font in list(bpy.data.fonts):
 if font.filepath and font.filepath!='<builtin>':bpy.data.fonts.remove(font,do_unlink=True)
bpy.data.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=str(work/'02_studio.blend'))
