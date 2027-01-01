"""PocketBit Retro | MIT | 2026 Creative Guild Contributors
Connection plan in connections.md. mm. Z stack: rear 0..9.6, board 9.6..10.8,
front 9.6..18.1, flange stop 16.3, adhesive frame 18.1..20.
Boss roots intersect skin by 0.5, bore leaves blind pilot cap. Only integral
features penetrate. Sliding controls keep 0.30 radial clearance.
Run Blender 5.3 in factory background, from a fresh destination directory.
"""
import os, sys, math, json, pathlib, bpy, bmesh
from mathutils import Vector,Matrix
from math import sin,cos,pi,sqrt,radians
src=pathlib.Path(__file__).resolve().parent
out=pathlib.Path('output').resolve(); work=pathlib.Path('work').resolve()
for p in [work,out/'qa',out/'renders',out/'print']:p.mkdir(exist_ok=True,parents=True)
if os.getenv('OVM_BLENDER'):sys.path.insert(0,os.environ['OVM_BLENDER'])
try:import assembly_helpers as ah
except ImportError:ah=None
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.001;sc.unit_settings.length_unit='MILLIMETERS';bpy.context.preferences.filepaths.save_version=0
cs=[]
for n in ['01  /  PRINT   ·   housings','02  /  PRINT   ·   controls','03  /  FIT   ·   electronics & hardware','04  /  INK   ·   pad printing','05  /  LIGHT   ·   studio']:
 c=bpy.data.collections.new(n);sc.collection.children.link(c);cs.append(c)
def rgb(s):return tuple(((int(s[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4])+(1,)
def mat(name,col,r=.35,m=0,trans=0,grain=False):
 a=bpy.data.materials.new(name);a.diffuse_color=rgb(col);t=a.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=rgb(col);b.inputs['Metallic'].default_value=m;b.inputs['Roughness'].default_value=r;b.inputs['Transmission Weight'].default_value=trans
 if grain:
  co=t.nodes.new('ShaderNodeTexCoord');noise=t.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=9;noise.inputs['Detail'].default_value=2;bu=t.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.21;bu.inputs['Distance'].default_value=.014;t.links.new(co.outputs['Object'],noise.inputs[0]);t.links.new(noise.outputs[0],bu.inputs['Height']);t.links.new(bu.outputs[0],b.inputs['Normal']);co.location=(-840,-220);noise.location=(-620,-220);bu.location=(-330,-220)
 return a
shell=mat('01  Oat / fine satin','e4decd',.39,grain=True);ind=mat('02  Indigo / smoked resin','8277db',.135,trans=.955);navy=mat('03  Ink / moulding','252442',.32,grain=True);ink=mat('04  Soft black','14142a',.26);vio=mat('05  Iris','6052ae',.28);lilac=mat('06  Heather','988ad6',.29);orange=mat('07  Persimmon','ff522a',.26);white=mat('08  Sand print','fff5d7',.38);gray=mat('09  Basalt','56556c',.34);metal=mat('10  Nickel','bbc1d0',.27,1);board=mat('11  Solder mask','23264d',.48);black=mat('12  Lumen','090917',.55);gold=mat('13  ENIG','edb965',.28,1);mint=mat('14  Status','73f8cc',.18);mist=mat('15  Microprint','b0accd');rubber=mat('16  Silicone','35324d',.66);film=mat('17  PSA','242339',.54)
parts=[]; contacts=[]
def mesh(n,v,f,a=None,group=2):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(n,me);cs[group].objects.link(o)
 if a:me.materials.append(a)
 if group<2:parts.append(o);o['manufacture']='print'
 return o
def rr(w,h,r,N=10):
 r=min(r,w/2-.0005,h/2-.0005);return [(sx*(w/2-r)+r*cos((k+i/N)*pi/2),sy*(h/2-r)+r*sin((k+i/N)*pi/2)) for k,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for i in range(N+1)]
def circ(r,N=64):return [(r*cos(i*2*pi/N),r*sin(i*2*pi/N)) for i in range(N)]
def loft(n,x,y,rings,a=None,g=2,ang=0,side=False):
 v=[];f=[];k=len(rings[0][1]);t=radians(ang)
 for j,(z,pts) in enumerate(rings):
  assert len(pts)==k
  for i,(u,w) in enumerate(pts):
   xx=x+cos(t)*u-sin(t)*w;yy=y+sin(t)*u+cos(t)*w;zz=z(u,w) if callable(z) else z
   v.append((xx,zz,yy) if side else (xx,yy,zz))
   if j:
    p=(j-1)*k+i;q=(j-1)*k+(i+1)%k;f.append((p,q,q+k,p+k))
 f.extend([tuple(reversed(range(k))),tuple(range(len(v)-k,len(v)))]);return mesh(n,v,[p[::-1] for p in f] if side else f,a,g)
def fil(z0,z1,lo=0,hi=0,m=6):
 b=[(z0+lo-lo*cos(i*pi/2/m),lo-lo*sin(i*pi/2/m)) for i in range(m+1)] if lo else [(z0,0)]
 b+= [(z1-hi+hi*sin(i*pi/2/m),hi-hi*cos(i*pi/2/m)) for i in range(m+1)] if hi else [(z1,0)];return b
def box(n,x,y,w,h,r,z,Z,a=None,g=2,lo=0,hi=0,ang=0,side=False):return loft(n,x,y,[(z0,rr(w-2*d,h-2*d,max(.02,r-d),14)) for z0,d in fil(z,Z,lo,hi,9)],a,g,ang,side)
def disk(n,x,y,r,z,Z,a=None,g=2,lo=0,hi=0,side=False):return loft(n,x,y,[(zz,circ(r-d)) for zz,d in fil(z,Z,lo,hi)],a,g,0,side)
def check(a,b,axis='z',amt=0):
 if ah:
  res=ah.check_overlap(a,b,axis,amt-.0001);contacts.append(res);assert res['ok'],res
def op(o,b,kind='DIFFERENCE'):
 if kind=='UNION':check(o,b,'z',.1)
 mod=o.modifiers.new('precision','BOOLEAN');mod.operation=kind;mod.solver='EXACT';mod.object=b
 with bpy.context.temp_override(active_object=o,object=o):assert bpy.ops.object.modifier_apply(modifier=mod.name)=={'FINISHED'}
 bpy.data.objects.remove(b,do_unlink=True);assert len(o.data.polygons)>0,o.name
 return o
def fuse(o,b):return op(o,b,'UNION')
def save(p):bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
front=op(box('01_Front',0,0,74,108,8,9.6,18.1,shell,0,.32,2.25),box('open',0,0,70,104,6,8,16.3))
rear=op(box('02_Back',0,0,74,108,8,0,9.6,ind,0,3.2,.32),box('open',0,0,70,104,6,1.8,11))
frame=box('03_Bezel',0,23,66,53,4.2,18.22,20,ink,0,.14,.75)
op(frame,loft('aperture',0,21.5,[(z,rr(58+2*s,44+2*s,1.4+s)) for z,s in [(17,0),(19.65,0),(20.2,.55)]]))
op(front,box('lightpath',0,21.5,60,46,1.8,15,21))
# upper raised interior and recessed exterior, common rounded shoulder pocket
fuse(rear,box('bridge',0,23,68,29,5,1.27,4.3,lo=0,hi=.65));op(rear,box('well',0,23,65,26,4,-1,2.5,hi=1.35))
tray=op(box('cradle',0,-13.5,55.8,39.8,2,1.3,7.75,hi=.35),box('void',0,-13.5,53,37,1,0,9));op(tray,box('egress',12,5.7,8,5,.55,0,10));fuse(rear,tray)
mounts=[[x,y] for x in [-30.75,30.75] for y in [47.25,-4.8,-34.5]]
pcb=box('PCB_66x98',0,0,66,98,3,9.6,10.8,board)
for i,(x,y) in enumerate(mounts):
 fuse(front,disk('socket',x,y,2.3,10.8,16.8));op(front,disk('pilot',x,y,.825,9.8,15.15))
 fuse(rear,disk('standoff',x,y,2.65,1.3,9.6));op(rear,disk('hole',x,y,1.2,-1,11));op(rear,disk('seat',x,y,2.25,-1,2.1));op(pcb,disk('via',x,y,1.15,8,11.5))
 s=disk('M2.%d'%i,x,y,1.9,.65,2.1,metal,lo=.26);op(s,box('slot',x,y,2.35,.52,.19,.1,1.22,ang=30));op(s,box('slot',x,y,2.35,.52,.19,.1,1.22,ang=-60));fuse(s,disk('stem',x,y,1,1.88,14.1))
check(pcb,front,'z',1.2);check(rear,pcb);check(front,rear);save(work/'01_blockout.blend')
def keyhole(o,x,y,shape,z=18.1):
 op(o,loft('travel',x,y,[(z-3,shape(.30)),(z-.24,shape(.30)),(z+.24,shape(.78))]))
def cross(d):
 L=11.55+d;t=3.68+d;q=[]
 for j in range(4):
  for cx,cy,a,b,r in [(L-1.18-d,t-1.18-d,0,90,1.18+d),(t+1.25-d,t+1.25-d,-90,-180,1.25-d),(t-1.18-d,L-1.18-d,0,90,1.18+d)]:
   for i in range(10):
    v=radians(a+(b-a)*i/9);u=cx+r*cos(v);w=cy+r*sin(v);q.append([(u,w),(-w,u),(-u,-w),(w,-u)][j])
 return q
# concave corners use fixed centres, clearance offset shrinks inner radius
cx,cy=-18.5,-19.45
op(front,loft('dish',cx,cy,[(17.72,circ(12.68,96)),(17.78,circ(12.96,96)),(18.11,circ(13.55,96)),(19,circ(13.55,96))]));keyhole(front,cx,cy,cross,17.72)
D=loft('04_DPad',cx,cy,[(z,cross(d)) for z,d in [(15.3,.89),(16.3,.89),(16.3,0),(19.14,0),(19.38,-.06),(19.62,-.23),(19.76,-.44),(19.8,-.68)]],navy,1)
op(D,loft('hollow',cx,cy,[(z,circ(r)) for z,r in [(19.31,.8),(19.37,1.72),(19.53,2.65),(19.81,3.36),(21,3.36)]]))
# central heel and four contact sites
fuse(D,disk('heel',cx,cy,1.65,13.8,15.7,lo=.6));check(front,D,'z',2)
for j in range(4):
 t=j*pi/2;x=cx+7.8*cos(t);y=cy+7.8*sin(t);disk('Dome_D%d'%j,x,y,2.75,10.8,15.30,rubber,hi=.65)
 pts=[(-.65,-1.38),(1.15,0),(-.65,1.38)];loft('Index%d'%j,x+.6*cos(t),y+.6*sin(t),[(19.805,pts),(19.825,pts)],gray,3,90*j)
disk('Fulcrum',cx,cy,1.9,10.8,13.8,rubber)
keys={};pills={}
for j,(k,a) in enumerate(zip('AXYB',[orange,lilac,lilac,vio])):
 t=radians(12+j*90);x,y=18.55+10.25*cos(t),-19.45+10.25*sin(t);keys[k]=[x,y];keyhole(front,x,y,lambda d:circ(4.53+d))
 cap=loft('05_'+k,x,y,[(z,circ(r)) for z,r in [(15.3,5.50),(16.3,5.50),(16.3,4.53),(18.97,4.53),(19.26,4.46),(19.54,4.28),(19.72,4.04),(19.82,3.72),(19.86,3.33)]],a,1);check(front,cap,'z',2);disk('Dome_'+k,x,y,2.8,10.8,15.3,rubber,hi=.65)
for j,k in enumerate(['SELECT','MENU','START']):
 x=-18+11.6*j;y=-38.85;pills[k]=[x,y];t=14
 def pill(d):return rr(8.36+2*d,3.06+2*d,1.39+d)
 op(front,loft('pill',x,y,[(15,pill(.30)),(17.89,pill(.30)),(18.4,pill(.81))],ang=t))
 cap=loft('06_'+k,x,y,[(z,pill(d)) for z,d in [(15.30,.95),(16.3,.95),(16.3,0),(18.74,0),(19.08,-.08),(19.38,-.33),(19.48,-.69)]],orange if j==1 else gray,1,t);check(front,cap,'z',2);disk('Dome_'+k,x,y,1.85,10.8,15.3,rubber,hi=.35)
slots=[]
for i,h in enumerate([6,9,12,14,12,9,6]):
 x=21.6+2.88*(i-3);y=-43.1;slots.append([x,y,h]);op(front,loft('vent',x,y,[(z,rr(w,h+w-1.35,w/2-.01,7)) for z,w in [(15,1.35),(17.91,1.35),(18.32,2.17)]],ang=-28))
box('Speaker seal',21.6,-43.1,19.6,14,5.3,12.3,16.30,black,hi=.32,lo=.8)
shoulders={}
for j,k in enumerate(['L1','L2','R2','R1']):
 x=(j-1.5)*14.95;y=24.2 if j in (0,3) else 21.8;shoulders[k]=[x,y]
 op(rear,box('well',x,y,13.4,17.0,3.5,2,5.5))
 def pad(d):return rr(12.8+2*d,16.4+2*d,3.2+d,14)
 # crown projected onto a shallow compound arc
 cap=loft('07_'+k,x,y,[(z,pad(d)) for z,d in [(.51,-.95),(.55,-.62),(.72,-.32),(.98,-.10),(1.3,0),(4.3,0),(4.3,.87),(5.25,.87)]],navy if j in (0,3) else vio,1)
 for v in cap.data.vertices:
  if v.co.z<1.4:v.co.z+=.0057*(v.co.y-y)**2+.005*(v.co.x-x)**2
 # triangulated crown with ergonomic radial grid
 bm=bmesh.new();bm.from_mesh(cap.data);bottom=max([f for f in bm.faces if f.normal.z<-.8],key=lambda f:f.calc_area());loop=[v for v in bottom.verts];bm.faces.remove(bottom)
 for s in [.84,.68,.52,.36,.2]:
  new=[bm.verts.new((x+(v.co.x-x)*s,y+(v.co.y-y)*s,.51+.0057*((v.co.y-y)*s)**2+.005*((v.co.x-x)*s)**2)) for v in loop];
  for i in range(len(new)):bm.faces.new([loop[i-1],loop[i],new[i],new[i-1]])
  loop=new
 bm.faces.new(loop);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(cap.data);bm.free()
 for l in [-1,0,1]:
  w=6.9-.55*abs(l);fuse(cap,box('ribs',x,y-2.6+1.65*l,w,.84,.41,.19+.04*(l-1)**2,1.14,lo=.31))
 fuse(cap,disk('post',x,y,2.35,4.9,6.1));check(rear,cap,'z',3);disk('Tact_'+k,x,y,2.7,6.1,9.60,rubber,lo=.5)
# Endwall cutouts and simplified connector envelopes
ports=[('USB_C',0,6.62,10.6,4.45,1.70),('microSD',16.8,7.65,13.2,2.5,.5),('Volume',-16,6.85,11.8,3.9,.65),('Power',16,6.86,9.0,3.85,1.55)]
for k,x,z,w,h,r in ports:
 lo,hi=(-56,-50) if k in ('USB_C','microSD') else (50,56)
 op(rear,box(k,x,z,w,h,r,lo,hi,side=True))
op(rear,disk('Audio',-18,6.27,2.55,-56,-50,side=True))
usb=box('USB-C jacket',0,6.62,9.35,3.5,1.62,-53.65,-43.8,metal,side=True);op(usb,box('bore',0,6.62,8.55,2.86,1.33,-54,-46,side=True));box('USB tongue',0,6.62,6.7,.64,.27,-52.65,-46,black,side=True)
box('Socket riser',0,0-46,9.2,5,.4,8.37,9.6,black)
jack=op(disk('Audio sleeve',-18,6.27,2.22,-53.65,-39,metal,side=True),disk('bore',-18,6.27,1.78,-55,-40,side=True));box('Audio seat',-18,-44,5,9,.6,8.49,9.6,black)
sd=op(box('MicroSD socket',16.8,7.65,12.6,2,.4,-52.7,-38,metal,side=True),box('slot',16.8,7.65,11.68,1.47,.22,-54,-40,side=True));box('SD riser',16.8,-44,12.6,10,.3,8.65,9.60,black)
# fine knurl with D profile stem
teeth=[((7 if i%4 in [1,2] else 6.62)*cos(i*pi/72),(7 if i%4 in [1,2] else 6.62)*sin(i*pi/72)) for i in range(144)]
wheel=loft('08_Volume',-16,47,[(5.32,teeth),(8.38,teeth)],lilac,1);Dcut=[(min(.91,u),v) for u,v in circ(1.31) if u<=.91 or .8<abs(v)<.93];op(wheel,loft('shaft',-16,47,[(4,Dcut),(9,Dcut)]));check(wheel,rear,'y',5)
hub=disk('Encoder hub',-16,47,3.8,8.38,9.6,metal);shaft=[(u*.89,v*.89) for u,v in Dcut];fuse(hub,loft('Encoder spindle',-16,47,[(5.32,shaft),(8.68,shaft)]));check(wheel,hub,'z',3)
power=loft('09_Power',16,6.86,[(z,rr(8.4+2*d,3.25+2*d,1.25+d)) for z,d in [(50.95,.83),(52,.83),(52,0),(53.5,0),(53.82,-.12),(54,-.43)]],orange,1,0,True);check(rear,power,'y',2.95);box('Power tact',16,48.9,6,4.1,.5,5.5,9.6,rubber)
# Panel module, protective optical stack, pack
box('LCD carrier',0,21.5,61.6,46.7,1.1,12.65,16.3,black);box('LCD support',0,21.5,56,43,2,10.80,12.65,gray);box('Lens bed',0,21.5,59.7,45.7,1.74,16.3,18.22,ink)
adh=op(box('Adhesive ring',0,23,65,52,3.9,18.1,18.22,film),box('clear',0,21.5,60.15,46.15,1.74,17,19));check(adh,front);check(adh,frame)
lcd=mat('18  Last Light / IPS','302044',.17);tree=lcd.node_tree;tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(src/'LastLight.png'));tex.image.pack();tex.interpolation='Closest';tex.location=(-350,140);b=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED');tree.links.new(tex.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=1.14;b.inputs['Base Color'].default_value=rgb('100d1c');b.inputs['Specular IOR Level'].default_value=.21
screen=box('Last Light 320x240',0,21.5,57.38,43.38,1.32,18.22,19.65,black,hi=.15);screen.data.materials.append(lcd);uv=screen.data.uv_layers.new()
for p in screen.data.polygons:
 if p.normal.z>.999:p.material_index=1
 for l in p.loop_indices:
  v=screen.data.vertices[screen.data.loops[l].vertex_index].co;uv.data[l].uv=(v.x/57.08+.5,(v.y-21.5)/43.08+.5)
box('Protected pouch / fit only',0,-13.5,51.8,35.8,2,2.1,8.1,metal,lo=.8,hi=.8);box('Cell tape',0,-13.5,46,31,1.5,1.8,2.1,film);box('Polyimide shield',0,-13.5,52.6,36.6,1,8.1,8.4,navy)
# Board perimeter details visible through tint
for i in range(14):box('Test pad',-24+i*3.5,42,1.55,2.8,.3,9.54,9.6,gold)
for x in (-32.9,32.9):
 for j in range(14):box('Edge contact',x,-28+j*1.52,.18,.72,.05,9.54,9.6,gold)
# validate and triangulate, preserve broad faces while smoothing radii
for o in list(cs[0].objects)+list(cs[1].objects)+list(cs[2].objects):
 if len(o.data.materials)>1 and o.data.materials[1]==None:o.data.materials.pop(index=1)
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00005);bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY');bm.normal_update()
 if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.normal_update()
 for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(0)<.55
 for f in bm.faces:f.smooth=True
 bm.to_mesh(o.data);bm.free();o.data.update()
 if ah:ah.finalize_object(o)
 if o in parts:print(o.name,len(o.data.polygons),[round(e,4) for e in o.dimensions])
if ah:
 a=ah.audit_transforms();assert a['ok'];json.dump([a,contacts],open(out/'qa'/'assembly.json','w'),indent=2)
save(work/'02_solids.blend')
exec((src/'graphics.py').read_text())
exec((src/'studio.py').read_text())
