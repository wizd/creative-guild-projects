# SPDX-License-Identifier: MIT
# Copyright 2026 Creative Guild Contributors
# CONNECTION PLAN in connections.md. Dimensions mm until finish(). Contact lands:
# desk 0 / feet 2 / tub 20 / deck 29 / shoes 23.2 (5.8 engagement).
# Incline: Z4 bonded, origin Y-56.5 Z20.3. Male ways X +/-53.
# Jaw pitch = clear width + 6.4 + 2*1.4. X74 pen land, Z29 seat.
# Run with Blender 5.3 --background --factory-startup --python-exit-code 1 -P build.py
import bpy, bmesh, os, sys, math, json, csv, struct, zipfile
from pathlib import Path
from math import sin,cos,pi,radians,sqrt
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
ROOT=Path.cwd(); W=ROOT/'work'; O=ROOT/'output'
for p in (W,O,O/'renders',O/'plates',O/'checks'):p.mkdir(exist_ok=True,parents=True)
# Standalone distribution uses only built-in Blender primitives.
# User variables. Model an insert of the stated length. Retain 28 x 15 section.
GAP_A,GAP_B=17.,21.
LENGTH=130.
assert 10<=GAP_A<=26 and 10<=GAP_B<=26 and 126<=LENGTH<=136
CY=14.3; FRONT=CY-9.2-GAP_A; BACK=CY+9.2+GAP_B
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0

def group(n):
 c=bpy.data.collections.new(n);s.collection.children.link(c);return c
H=group('01   |   Printed · structure');T=group('02   |   Printed · TPU');F=group('03   |   Purchased · hardware');D=group('04   |   Example · hub');A=group('05   |   Example · devices');S=group('06   |   Studio');L=group('07   |   Cameras and lighting')
def rgb(h):
 return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def mat(n,h,r=.35,m=0,glow=0):
 a=bpy.data.materials.new(n);a.diffuse_color=rgb(h);nt=a.node_tree;b=next(t for t in nt.nodes if t.type=='BSDF_PRINCIPLED')
 for k,v in [('Base Color',rgb(h)),('Metallic',m),('Roughness',r),('Emission Color',rgb(h)),('Emission Strength',glow)]:b.inputs[k].default_value=v
 return a
iv=mat('Porcelain · PETG','E3E2D8',.32);ink=mat('Blue graphite · PETG','263543',.32);pad=mat('Petrol · TPU 95A','324953',.52);rub=mat('Carbon rubber','151C22',.56);amber=mat('Tangerine · anodized','F67427',.27,.32);alu=mat('Satin aluminium','B9C4CD',.27,.85);body=mat('Basalt alloy','354351',.28,.66);black=mat('Socket interior','090F16',.46);gold=mat('Brass','D7A453',.28,.78);white=mat('Silk screen','E9F0EF',.36);cyan=mat('Signal','52E4BE',.23,.1,1.8);blue=mat('Connector insert','2084AC',.37)

def obj(n,v,f,c=H):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(n,me);c.objects.link(o);return o
def clean(o,tri=False,merge=0):
 bm=bmesh.new();bm.from_mesh(o.data)
 if merge:bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=merge)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 if tri:bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY')
 bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update();return o
def apply(o,m):
 with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):
  assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=m.name)
 return o
def bevel(o,b,seg=3):
 if b:
  m=o.modifiers.new('Edge roll','BEVEL');m.width=b;m.segments=seg;m.limit_method='ANGLE';m.angle_limit=.55;m.use_clamp_overlap=True;apply(o,m)
 return o
def carve(o,c,union=False):
 m=o.modifiers.new('Fit','BOOLEAN');m.operation='UNION' if union else 'DIFFERENCE';m.solver='EXACT';m.object=c;apply(o,m);bpy.data.objects.remove(c,do_unlink=True);return o
def prism(n,p,lo,hi,axis=2,c=H):
 def P(u,v,w):return [(w,u,v),(u,w,v),(u,v,w)][axis]
 V=[P(x,y,z) for z in [lo,hi] for x,y in p];k=len(p);f=[tuple(range(k)),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 return clean(obj(n,V,f,c))
def rr(x,y,w,h,r=0,k=8):
 if r==0:return [(x+u*w/2,y+v*h/2) for u,v in [(1,1),(-1,1),(-1,-1),(1,-1)]]
 p=[]
 for j,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
  for i in range(k+1):
   a=(j+i/k)*pi/2;p.append((x+u*(w/2-r)+r*cos(a),y+v*(h/2-r)+r*sin(a)))
 return p
def box(n,xyz,d,b=0,c=H):
 x,y,z=xyz;w,h,t=d
 o=prism(n,rr(x,y,w,h),z-t/2,z+t/2,2,c)
 return bevel(o,b,4)
def rod(n,a,b,r,c=F,k=48):
 v=Vector(b)-Vector(a);o=prism(n,[(r*cos(i*2*pi/k),r*sin(i*2*pi/k)) for i in range(k)],0,v.length,2,c);o.data.transform(Matrix.Translation(a)@v.to_track_quat('Z','Y').to_matrix().to_4x4());return o
def cyl(n,x,y,z,t,r,c=F,k=48):return rod(n,(x,y,z),(x,y,t),r,c,k)
parts={};links=[];hardware=[]
def finish(o,m,b=0,plate='',orient='Z',smooth=True):
 bevel(o,b);o.data.materials.clear();o.data.materials.append(m)
 if plate:clean(o,True,.016);parts[o.name]=(plate,orient)
 if smooth:
  bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
  for f in bm.faces:f.smooth=True
  for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(0)<.61
  bm.to_mesh(o.data);bm.free();o.data.update();w=o.modifiers.new('Face weighted highlights','WEIGHTED_NORMAL');w.keep_sharp=True;w.weight=70;apply(o,w)
 if o.users_collection[0]==F:hardware.append(o)
 return o
def link(a,b,axis='x',span=5):links.append((a,b,axis,span))
def side(i):return 'L' if i<0 else 'R'
def bounds(o):
 p=np.array([o.matrix_world@v.co for v in o.data.vertices]);return {**{a:(p[:,i].min(),p[:,i].max()) for i,a in enumerate('xyz')},'size':np.ptp(p,axis=0)}
# A. Open tub. The cable trough is open until the track deck is installed.
tub=prism('A1_Ballast_tub',rr(0,0,186,118,11,14),2,20);bevel(tub,1.15,5)
carve(tub,box('bay',(0,-47,15),(149,46.8,22)))
carve(tub,box('passage',(0,21,15),(68,100,22)))
for i in (-1,1):
 x=i*55;carve(tub,prism('well',rr(x,16,32.8,70.8,1),5,24));link(tub,finish(box('Steel_'+side(i),(x,16,11),(32,70,12),.65,F),alu))
 for j in (-1,1):link(tub,finish(cyl('Foot_'+side(i)+str(j),i*81,j*46,0,2,6),rub,.34))
finish(tub,ink,.25,'01_Base')
# Deck has flat front corners inside the two outer cheeks.
deck=prism('A2_Track_deck',rr(0,15.25,186,87.5,9.0,12),20,29);bevel(deck,.95,4)
carve(deck,box('front clearance',(0,-33.6,24),(149,20,18)))
for x in (-53,53):carve(deck,prism('way',[(x-7.8,22.8),(x+7.8,22.8),(x+4.5,31),(x-4.5,31)],-26,62,1))
carve(deck,box('plug roof',(0,-22,20),(66,34,8)))
finish(deck,iv,.18,'01_Base');link(deck,tub)
# Local incline coordinates. Rear points down, port normal points up.
a=radians(20);co=cos(a);si=sin(a);M=Matrix.Translation((0,-56.5,20.3))@Matrix.Rotation(-a,4,'X')
def yz(v,t):return (-56.5+v*co+t*si,20.3-v*si+t*co)
def tilted(o):o.data.transform(M);return o
bed=prism('B1_Incline_20',[(-56.5,4),yz(0,0),yz(28.45,0),yz(28.45,2.1),yz(30.5,2.1),(-26.7,4)],-73.8,73.8,0)
bevel(bed,.28)
carve(bed,tilted(box('lead window',(0,30,3.07),(66,5,6.4))))
finish(bed,ink,0,'02_Details');link(tub,bed)
for i in (-1,1):
 # Cantilever lips cover the blank end bands. TPU deflects during insertion.
 p=[(0,0),(73.2-LENGTH/2,0),(73.2-LENGTH/2,14.5),(72-LENGTH/2,17.5),(-2.25,17.5),(-2.25,15.45),(-1.55,15.0),(-.65,15.0),(0,15.45)]
 cap=tilted(prism('T1_Hub_grip_'+side(i),[(i*(LENGTH/2+u),z) for u,z in p],.45,27.8,1,T));finish(cap,pad,0,'04_Elastomer','GRIP');link(cap,bed,'y')
for j in (-1,1):
 for i in (-1,1):
  rest=prism('T2_Floor_'+side(i)+('A' if j<0 else 'B'),rr(i*31,CY+17.8*j,14,28,2),29,31.4,2,T);finish(rest,pad,.42,'04_Elastomer');link(rest,deck)
bpy.ops.wm.save_as_mainfile(filepath=str(W/'01_blockout_mm.blend'))
# B. Slotted leaf. Rounded openings drift toward the centre, keeping solid end lands.
def slot(x,z,w,h,lean):
 return [(x+u*cos(lean)+v*sin(lean),z-u*sin(lean)+v*cos(lean)) for u,v in rr(0,0,w,h,w*.485,7)]
def jaw(id,y,top,j):
 n='C'+id;end=74
 p=[(-end,29),(end,29),(end,top-13)]
 for k in range(1,17):p.append((61+13*cos(pi*k/32),top-13+13*sin(pi*k/32)))
 for k in range(17):p.append((-61-13*sin(pi*k/32),top-13+13*cos(pi*k/32)))
 o=prism(n+'_Blade',p,y-3.2,y+3.2,1)
 for k in range(-7,8):
  h=top-44-6.4*(abs(k)/7)**2;z=top-7.6-h/2
  carve(o,prism('louvre',slot(6.32*k,z,3.65,h,.195),y-6,y+6,1))
 bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
 ed=[e for e in bm.edges if min(q.co.z for q in e.verts)>32 and e.calc_face_angle(0)>.55]
 bmesh.ops.bevel(bm,geom=ed,offset=.52,segments=3,affect='EDGES',clamp_overlap=False)
 bm.to_mesh(o.data);bm.free();o.data.update()
 for i in (-1,1):
  x=53*i;carve(o,prism('shoe',[(x-7.25,23.2),(x+7.25,23.2),(x+4.51,30),(x-4.51,30)],y-3.2,y+3.2,1),True)
  if j:
   carve(o,box('relief',(i*31,y,28.2),(15.4,12,7.6)))
   wing=prism('wing',rr(i*79.55,y+2.45*j,16.9,10.8,1.7),29,37,2);carve(o,wing,True)
   x=80.8*i;v=y+2.7*j;carve(o,cyl('insert',x,v,31,39,2.8));carve(o,cyl('clear',x,v,27,33,2.3))
   ring=cyl(n+'_Insert_'+side(i),x,v,31.25,36.95,2.77);carve(ring,cyl('bore',x,v,30,38,2.005));finish(ring,gold,.065);link(ring,o,'z')
   bolt=finish(cyl(n+'_M4_'+side(i),x,v,29,37.5,1.99),alu,.1);link(bolt,ring,'z')
   pts=[]
   for k in range(96):
    th=k*pi/48;r=6.25 if k%3 else 5.96;pts.append((x+r*cos(th),v+r*sin(th)))
   dial=finish(prism(n+'_Dial_'+side(i),pts,37.5,42.5,2,F),amber,.18);link(dial,o);link(bolt,dial,'x',3)
   disc=finish(cyl(n+'_Cap_'+side(i),x,v,42.5,42.88,3.78),body,.13);link(disc,dial)
   link(disc,finish(box(n+'_Index_'+side(i),(x,v,42.92),(4.2,.62,.08),0,F),white),'x',4)
 finish(o,iv,0,'03_Blades');link(o,deck)
 for d in ([-j] if j else [-1,1]):
  for i in (-1,1):
   p=rr(i*61,(top+32)/2,11,top-37,4.6);lo=y+3.2*d;hi=lo+1.4*d
   q=prism('T3_'+n+side(i)+('a' if d<0 else 'b'),p,min(lo,hi),max(lo,hi),1,T);finish(q,pad,.32,'04_Elastomer','FACE');link(q,o,'z')
 return o
ja=jaw('1',FRONT,68,-1);jc=jaw('2',CY,81,0);jb=jaw('3',BACK,88,1)
# Pen track. Axis-to-face magnet wells intersect the open groove only.
pen=prism('B2_Pen_saddle',rr(80,CY,12,8.8,1.1),29,81,2);carve(pen,cyl('groove',84.7,CY,33,86,4.8))
for z in (43,69):
 carve(pen,rod('seat',(77.65,CY,z),(88,CY,z),3.14));q=finish(rod('Magnet_'+str(z),(77.65,CY,z),(79.65,CY,z),3),alu,.1);link(q,pen,'z')
finish(pen,ink,0,'02_Details');link(pen,jc,'z');link(pen,deck)
# Passive styling model for the buyer-provided hub. True recessed port mouths.
def hubpiece(n,x,y,z,w,d,h,r,ma,b=0):
 o=prism(n,rr(x,z,w,h,r),y,y+d,1,D)
 if n.startswith('Socket_'):
  bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
  ed=[e for e in bm.edges if min(v.co.y for v in e.verts)>y+d-.01]
  bmesh.ops.bevel(bm,geom=ed,offset=.16,segments=2,affect='EDGES',clamp_overlap=False)
  bm.to_mesh(o.data);bm.free();o.data.update()
 return finish(tilted(o),ma,b)
hub=prism('Reference_hub',rr(0,7.5,LENGTH,15,2.8,12),0,28,1,D);bevel(hub,.72,5)
ports=[(-33,9.6,3.65,1.75,'C'),(-15.5,14.2,6.1,.65,'A'),(5,14.2,6.1,.65,'A'),(31,25.4,2.7,.68,'SD'),(54,12.5,2.2,.62,'TF')]
for k,(x,w,h,r,kind) in enumerate(ports):
 z=7.6;carve(hub,prism('cut',rr(x,z,w,h,r),-1,5,1));hubpiece('Socket_'+str(k),x,.42,z,w-.08,4.58,h-.08,r-.05,black)
 if kind in ('A','C'):
  zz=z+(1.12 if kind=='A' else 0);wid=w-2.3
  hubpiece('Bus_'+str(k),x,.15,zz,wid,.27,1.48 if kind=='A' else .82,.32,blue if kind=='A' else alu)
  if kind=='A':
   for j in range(4):hubpiece('Pin',x+(j-1.5)*2.6,.10,zz-.48,.7,.05,.32,.08,gold,0)
for k,(x,w,h) in enumerate([(-21,16,6),(0,16,11),(20,10,4)]):
 carve(hub,prism('rear',rr(x,7.5,w,h,.8),24,30,1));hubpiece('Rear_'+str(k),x,24,7.5,w-.1,3.6,h-.1,.75,black)
finish(tilted(hub),body,.09);link(hub,bed)
for x in [-54,-51.9,-49.8]:hubpiece('LED',x,-.07,7.6,1.08,.07,1.08,.52,cyan if x==-54 else alu,0)
# Small printed legends on the purchased module only, using Blender's internal font.
def legend(n,x,z,h):
 cv=bpy.data.curves.new('Print','FONT');cv.body=n;cv.align_x='CENTER';cv.align_y='CENTER';cv.size=h;cv.space_character=1.14;cv.extrude=.008;cv.resolution_u=6;ob=bpy.data.objects.new('Legend_'+n,cv);D.objects.link(ob);cv.materials.append(white)
 ob.matrix_world=M@Matrix.Translation((x,-.018,z))@Matrix.Rotation(pi/2,4,'X')
for x,z,h,label in [(-52,4.55,1.45,'LINK'),(-33,3.65,1.65,'PD'),(-15.5,2.45,1.55,'10G'),(5,2.45,1.55,'10G'),(31,4,1.65,'SD'),(54,4,1.55,'TF')]:legend(label,x,z,h)
# Compact plate pack and structural checks in millimetres, before metre conversion.
exec((Path(__file__).parent/'plates.py').read_text())
exec((Path(__file__).parent/'studio.py').read_text())

exec((Path(__file__).parent/'look.py').read_text())
