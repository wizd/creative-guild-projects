# MIT | HelioOrrery / design interfaces and assembly plan in CONNECTIONS.md
# Base 0:10 → carrier 55:61 → fixed train 64:69 → transfer 74:79 → Moon 81:86.
# 608 seat 7, post journal 24/24.5, gears on 6/6.5, flexible spindle 3.5/4.
# Sun 97:169, Earth and Moon on E102 at 40 spacing. See interface plan before editing.
import bpy,bmesh,os,sys,math,json,csv,struct,zipfile
from math import *
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
from mathutils.geometry import delaunay_2d_cdt
import numpy as np
D=Path(__file__).resolve().parent; OUT=D.parent; W=OUT.parent/'work'; W.mkdir(exist_ok=True)
for folder in ('stl','plates','renders'):(OUT/folder).mkdir(exist_ok=True)
if os.getenv('OVM_BLENDER'):sys.path.insert(0,os.environ['OVM_BLENDER'])
try:import assembly_helpers as ah
except ImportError:ah=None
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS';sc.render.fps=24;sc.frame_start=1;sc.frame_end=145
bpy.context.preferences.edit.keyframe_new_interpolation_type='BEZIER';bpy.context.preferences.filepaths.save_version=0
mats={}; bs={}
def mat(n,c,metal=0,r=.35,coat=0):
 m=bpy.data.materials.new(n);s=next(k for k in m.node_tree.nodes if k.type=='BSDF_PRINCIPLED');m.diffuse_color=(*c,1);m.metallic=metal;m.roughness=r
 for k,v in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',r),('Coat Weight',coat)]:s.inputs[k].default_value=v
 mats[n]=m;bs[n]=s
mat('Auric',(.83,.465,.133),1,.245);mat('Pale',(.953,.69,.32),.88,.23);mat('Old',(.47,.205,.062),.89,.3);mat('Ink',(.008,.036,.072),.28,.27,.22);mat('Lapis',(.014,.095,.145),.43,.27,.3);mat('Steel',(.28,.33,.4),.94,.24);mat('Nut',(.21,.054,.016),0,.32,.28);mat('Sun',(.98,.39,.049),.27,.27,.25);mat('World',(.05,.22,.45),.29,.28,.25);mat('Pearl',(.72,.67,.51),.13,.52);mat('Vermilion',(.70,.056,.013),.22,.21,.4);mat('Slate',(.016,.03,.055),0,.54)
def texture(n,scale,c,d,bump,vec=(1,1,1)):
 t=mats[n].node_tree; node=t.nodes.new;link=t.links.new;tc=node('ShaderNodeTexCoord');tc.location=(-1000,0);mp=node('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=vec;mp.location=(-810,0);link(tc.outputs['Generated'],mp.inputs[0]);no=node('ShaderNodeTexNoise');no.location=(-600,0);link(mp.outputs[0],no.inputs['Vector']);no.inputs['Scale'].default_value=scale;no.inputs['Detail'].default_value=4;no.inputs['Distortion'].default_value=.36
 ramp=node('ShaderNodeValToRGB');ramp.location=(-350,100);link(no.outputs['Fac'],ramp.inputs[0]); a,b=ramp.color_ramp.elements;a.position=.25;a.color=(*c,1);b.position=.75;b.color=(*d,1);link(ramp.outputs[0],bs[n].inputs[0]);bn=node('ShaderNodeBump');bn.location=(-330,-230);bn.inputs['Distance'].default_value=bump;bn.inputs['Strength'].default_value=.24;link(no.outputs['Fac'],bn.inputs['Height']);link(bn.outputs[0],bs[n].inputs['Normal'])
texture('Nut',4,(.043,.009,.004),(.38,.114,.039),.00016,(1,10,5));texture('Sun',4.6,(.61,.126,.012),(1,.68,.136),.00022,(1,1,1.8));texture('Pearl',6,(.17,.15,.132),(.88,.809,.64),.00094);texture('Slate',80,(.008,.015,.03),(.029,.052,.073),.00008)
bs['Sun'].inputs['Emission Color'].default_value=(1,.285,.033,1);bs['Sun'].inputs['Emission Strength'].default_value=.38
t=mats['World'].node_tree;im=t.nodes.new('ShaderNodeTexImage');im.location=(-360,200);im.image=bpy.data.images.load(str(D/'atlas.png'));im.image.pack();t.links.new(im.outputs[0],bs['World'].inputs[0]);
cols={}
def col(n):
 global CC
 if n not in cols:cols[n]=bpy.data.collections.new(n); sc.collection.children.link(cols[n])
 CC=cols[n]
col('00 | Kinematics');M=.001

def axis(n,x=0,y=0,z=0,p=None,speed=0,angle=0,tilt=0):
 ob=bpy.data.objects.new(n,None);CC.objects.link(ob);ob.parent=p;ob.location=Vector((x,y,z))*M;ob.empty_display_size=.005;ob.rotation_euler.x=tilt;ob.rotation_euler.z=angle
 if speed:
  ob['turns_in_parent']=speed
  for f in (1,145):ob.rotation_euler.z=angle+tau*speed*(f-1)/144;ob.keyframe_insert('rotation_euler',index=2,frame=f)
  ob.rotation_euler.z=angle
 return ob
K=axis('Crank -4',-105,speed=-4);C=axis('Year +1',speed=1);A=axis('Compound +4',45,p=C,speed=4);B=axis('Reverser -12',81,p=C,speed=-12);S=axis('Solar -5',speed=-5);E=axis('Telluric +16',102,p=C,speed=16);L=axis('Synodic +12',102,p=C,speed=12,angle=0)
T=radians(23.5);ty=-13*(1-cos(T));tz=96+13*sin(T);yd=ty-((128-tz)*tan(T));tilt=axis('Obliquity',102,yd,128,C,tilt=T);G=axis('Globe +16',p=tilt,speed=16,angle=radians(-48));sc.frame_set(1)
objs=[];layer=0;plate=1

def polar(r,a,x=0,y=0):return (x+r*cos(a),y+r*sin(a))
def circ(r,x=0,y=0,n=72):return [polar(r,i*tau/n,x,y) for i in range(n)]
def rect(x,y,w,h):return [(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)]
def move(poly,a,x=0,y=0):return [(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)) for u,v in poly]
def hull(pts):
 def side(v):
  h=[]
  for x,y in v:
   while len(h)>1 and (h[-1][0]-h[-2][0])*(y-h[-2][1])<=(h[-1][1]-h[-2][1])*(x-h[-2][0]):h.pop()
   h.append((x,y))
  return h
 q=sorted(pts);return side(q)[:-1]+side(q[::-1])[:-1]
def strap(x1,x2,r1,r2=None):return hull(circ(r1,x1,n=60)+circ(r2 or r1,x2,n=60))
def sector(r,R,a,b,n=22):return [polar(t,u+(v-u)*i/n) for t,u,v in [(R,a,b),(r,b,a)] for i in range(n+1)]
def star(x,y,r):return [polar([r,r*.22,r*.59,r*.22][i%4],i*pi/8,x,y) for i in range(16)]
class Solid:
 def __init__(self):self.v=[];self.f=[];self.m=[];self.reg={}
 def vert(self,v):
  key=tuple(round(a,6) for a in v)
  if key not in self.reg:self.reg[key]=len(self.v);self.v.append(tuple(v))
  return self.reg[key]
 def face(self,v,m):
  u=list(dict.fromkeys(self.vert(k) for k in v))
  if len(u)>=3:self.f.append(u);self.m.append(m)
 def wall(self,poly,l,h,m):
  for a,b in zip(poly,poly[1:]+poly[:1]):self.face([(*a,l),(*b,l),(*b,h),(*a,h)],m)
 def cap(self,loops,z,m):
  xy=[];ind=[]
  for p in loops:ind.append(list(range(len(xy),len(xy)+len(p))));xy+=p
  vs,_,fs,orig,_,who=delaunay_2d_cdt(xy,[],ind,0,1e-6)
  assert all(len(v)==1 for v in orig),('crossed contour',len(xy),len(vs),[vs[i] for i,v in enumerate(orig) if len(v)!=1][:5])
  # Even-odd flood over constrained edges handles nested rings and counters.
  from collections import defaultdict
  lines={tuple(sorted((a,b))) for loop in ind for a,b in zip(loop,loop[1:]+loop[:1])};adj=defaultdict(list);edges=defaultdict(list)
  for j,f in enumerate(fs):
   for a,b in zip(f,f[1:]+f[:1]):edges[tuple(sorted((orig[a][0],orig[b][0])))].append(j)
  for edge,faces in edges.items():
   a=faces[0];b=faces[1] if len(faces)==2 else -1;w=edge in lines;adj[a].append((b,w));adj[b].append((a,w))
  state={-1:False};stack=[-1]
  while stack:
   a=stack.pop()
   for b,w in adj[a]:
    if b not in state:state[b]=state[a]^w;stack.append(b)
    else:assert state[b]==(state[a]^w),'check contours for collinear intersections'
  for j,f in enumerate(fs):
   if state[j]:self.face([(*xy[orig[i][0]],z) for i in f],m)
 def relief(self,loops,z,height,mt):
  for outer,*holes in loops:
   self.cap([outer]+holes,z+height,mt)
   for p in [outer]+holes:self.wall(p,z,z+height,mt)
 def lathe(self,path,m,n=112):
  for j,(a,b) in enumerate(zip(path,path[1:]+path[:1])):
   for i in range(n):
    self.face([(*polar(r,tau*k/n),z) for (r,z),k in ((a,i),(a,i+1),(b,i+1),(b,i))],m if type(m)==str else m[j])
  return self
 def put(self,name,p=None,loc=(0,0,0),bev=0,prt=True,rot=None):
  me=bpy.data.meshes.new(name);me.from_pydata([(rot@Vector(v) if rot else Vector(v))*M for v in self.v],[],self.f);me.update();o=bpy.data.objects.new(name,me);CC.objects.link(o);o.location=Vector(loc)*M
  ml=list(dict.fromkeys(self.m))
  for n in ml:me.materials.append(mats[n])
  me.polygons.foreach_set('material_index',np.asarray([ml.index(n) for n in self.m],np.int32));bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bad=[e for e in bm.edges if not e.is_manifold];assert not bad,(name,len(bad),bad[0].verts[0].co);assert bm.calc_volume(signed=True)>0,name
  for f in bm.faces:f.smooth=True
  for e in bm.edges:e.smooth=e.calc_face_angle()<.45
  bm.to_mesh(me);bm.free();me.update();o['plate']=plate if prt else 0;o['lift']=layer
  if ah:ah.finalize_object(o)
  o.parent=p
  if bev:
   b=o.modifiers.new('Finish • edge break','BEVEL');b.width=bev*M;b.segments=3;b.limit_method='ANGLE';b.angle_limit=.52;b.harden_normals=True;b.use_clamp_overlap=True
   w=o.modifiers.new('Machined normals','WEIGHTED_NORMAL');w.keep_sharp=True
  objs.append(o);return o

def slab(name,outer,holes,z,h,m,p=None,loc=(0,0,0),bev=.14,rel=(),top=None,rot=None,prt=True):
 q=Solid();loops=[outer]+holes;q.cap(loops,z,m)
 for a in loops:q.wall(a,z,z+h,m)
 q.cap(loops+[u for marks,_,_ in rel for mark in marks for u in mark],z+h,top or m)
 # Inner counters on the deck remain at the deck height.
 for marks,height,mt in rel:q.relief(marks,z+h,height,mt)
 return q.put(name,p,loc,bev,prt,rot)
def turn(name,path,m,p=None,x=0,y=0,n=112,bev=0,prt=True):return Solid().lathe(path,m,n).put(name,p,(x,y,0),bev,prt)
def pipe(name,r,i,z,h,m,p=None,x=0,y=0,bev=.12,n=80,prt=True):return turn(name,[(i,z),(r,z),(r,z+h),(i,z+h)],m,p,x,y,n,bev,prt)
def teeth(n,m,ph=0):
 R=n*m/2;rb=R*cos(radians(20));rf=R-1.25*m;rt=R+m;res=[]
 def inv(r):u=acos(min(1,rb/r));return tan(u)-u
 def half(r):return (pi*m/2-.125)/(2*R)+inv(R)-inv(r)
 for i in range(n):
  t=ph+i*tau/n;start=max(rf,rb);side=[(rf,half(start))] if start>rf+.0001 else []
  side+=[(r,half(r)) for r in (start+(rt-start)*k/8 for k in range(9))]
  res.extend(polar(r,t-h) for r,h in side);res.append(polar(rt,t));res.extend(polar(r,t+h) for r,h in side[::-1]);res.append(polar(rf,t+pi/n))
 return res
def gear(name,n,m,phase,bore,z,h,mt,p,spoke=None):
 holes=[circ(bore)];marks=[]
 if spoke:
  N,ri,ro=spoke
  for i in range(N):
   a=tau*i/N;holes.append(sector(ri,ro,a+tau/N*.115,a+tau/N*.885));marks.append([circ(.99,*polar(ro+1.85,a),n=20)])
 return slab(name,teeth(n,m,phase),holes,z,h,mt,p,bev=.076,rel=[(marks,.35,'Pale')] if marks else [])
# A single stepped foundation with side bearing ledge
col('01 | Walnut chassis');holes5=[polar(90.5,tau*i/5) for i in range(5)];op=hull(circ(95,n=240)+circ(17,-105,n=96));ho=[circ(12.125)]+[circ(1.29,*q,n=36) for q in holes5];lp=circ(9,-105);up=circ(11.125,-105);q=Solid();q.cap([op,lp]+ho,0,'Nut');q.cap([op,up]+ho,10,'Nut');q.cap([lp,up],3,'Nut');q.wall(lp,0,3,'Nut');q.wall(up,3,10,'Nut')
for shape in ho:q.wall(shape,0,10,'Nut')
for z,d,m in [(0,1.2,'Old'),(1.2,2,'Auric'),(2,7.8,'Nut'),(7.8,8.4,'Pale'),(8.4,10,'Nut')]:q.wall(op,z,d,m)
base=q.put('01_Foundation',bev=.29)
plate=2;layer=1
pipe('02_Kingpost',12,3,0,97,'Old');pipe('03_Annual_thrust',17,12.25,10,2,'Pale');pipe('H1_608ZZ',11,4,3,7,'Steel',x=-105,prt=False)
turn('04_Drive_spindle',[(0,1),(3.875,1),(3.875,10),(5.6,10),(5.6,12),(4,12),(4,38),(0,38)],'Old',K,bev=.15)
layer=2;plate=3
main=gear('05_Year_112',112,1.5,0,12.25,12,6,'Auric',C,(12,23,76));plate=2
crank=gear('06_Input_28',28,1.5,pi/28,4.125,12,6,'Old',K,(5,8,15.7))
turn('07_Input_neck',[(4.125,18),(7.2,18),(7.2,20),(5.5,22),(5.5,30),(7.1,31.5),(7.1,33),(4.125,33)],['Old','Auric','Pale','Ink','Pale','Auric','Old','Old'],K)
slab('08_Crank',strap(-25,0,5,7),[circ(4.125),circ(1.625,-25)],33,5,'Auric',K,bev=.44,rel=[([[rect(-14,0,12,1.4)]],.43,'Ink')]);turn('09_Turned_grip',[(0,33),(1.5,33),(1.5,38),(4.2,38),(4.5,39.4),(3.9,40),(5.15,46),(5.1,49),(4.2,50.5),(2.6,51),(0,51)],['Nut','Nut','Old','Auric','Old','Nut','Nut','Nut','Pale','Old','Nut'],K,-25,bev=.18)
turn('10_Annual_column',[(12.25,18),(22,18),(22,21),(19,23),(18,24),(18,26),(16,28),(16,49),(20,51),(20,55),(12.25,55)],['Old','Old','Auric','Old','Pale','Old','Lapis','Auric','Old','Old','Old'],C,bev=.24)
for i,(x,y) in enumerate(holes5):
 turn('11%d_Dial_stay'%i,[(1.75,10),(3.7,10),(3.7,12),(2.7,13.4),(2.7,20),(3.7,21),(3.7,23),(1.75,23)],['Old','Auric','Old','Pale','Old','Auric','Old','Old'],x=x,y=y,n=48,bev=.12)
 # visible socket screws, socket depression at the head
 s=Solid();s.wall(circ(1.25,x,y,n=36),3,28,'Steel');s.cap([circ(1.25,x,y,n=36)],3,'Steel');r=circ(2.78,x,y,n=36);h=circ(1.44,x,y,n=6);s.wall(r,28,30.4,'Pale');s.cap([r,circ(1.25,x,y,n=36)],28,'Steel');s.cap([r,h],30.4,'Pale');s.wall(h,29,30.4,'Old');s.cap([h],29,'Ink');s.put('H2%d_M3x25'%i,bev=.135,prt=False)
if ah:print('Drive face',ah.check_overlap(main,crank,'z',.005));print('BASE',ah.world_bounds(base))
bpy.ops.wm.save_as_mainfile(filepath=str(W/'01_drive.blend'))
for module in ('dial','orrery','finish'):
 if (D/(module+'.py')).exists():exec(compile((D/(module+'.py')).read_text(),module+'.py','exec'))
