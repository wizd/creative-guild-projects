# VesaTilt Arm • Creative Guild 2026 • MIT. See connections.md before changing datums.
# Interface table (mm): hatch 2:6 / frame 6:30 / deck 30:40 / tower 40+
# A B C D E axis spans 55, link insertion 11, friction faces at +/-15,16.5.
# Bridge 139:149 / thrust 149:150 / rotor 150:162 / plate 162:170.
# Clamp local datum 0, guide pads 8:14, rails 14:21. Butt faces are intentional.
import bpy,bmesh,sys,os,math,json,csv
from math import pi,sin,cos,radians,sqrt,atan2,hypot,acos
from mathutils import Vector as V, Matrix,geometry
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]; W=OUT.parent/'work';W.mkdir(exist_ok=True)
if os.getenv('OVM_BLENDER'):
 sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
 print(ah.query_design_rules('snap fit wall thickness',1)['matches'][0]['rule'])
else: ah=None
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; bpy.context.preferences.filepaths.save_version=0
s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
def group(n):
 global col
 col=bpy.data.collections.new(n);s.collection.children.link(col)
def mat(n,c,r,m=0):
 a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);p=next(q for q in a.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m;return a
iv=mat('01 • Ceramic | fog',(.679,.724,.736),.315);black=mat('02 • Carbon | ink',(.021,.033,.049),.325);slate=mat('03 • Basalt | blue grey',(.071,.107,.15),.31);orange=mat('04 • Signal | vermilion',(.92,.096,.017),.273);steel=mat('05 • Satin 304',(.59,.65,.71),.245,1);gold=mat('06 • Bronze',(.82,.38,.105),.26,1);rub=mat('07 • EPDM',(.013,.018,.024),.58);ice=mat('08 • Nickel',(.37,.45,.55),.355,1);pale=mat('09 • Print | frost',(.87,.89,.87),.38)
objs=[];links=[];Z='Z';X='X';Y='Y';tau=2*pi
# Profile extrusion axes: Z = XY, Y = XZ, X = YZ
xyz=lambda a,u,v,d:(u,v,d) if a==Z else ((u,d,v) if a==Y else (d,u,v))
def circ(x,y,r,n=64,phase=0):return [(x+r*cos(i*tau/n+phase),y+r*sin(i*tau/n+phase)) for i in range(n)]
def rect(x,y,w,h,r=0,k=8):
 if not r:return [(x+i*w/2,y+j*h/2) for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]]
 return [(x+i*(w/2-r)+r*cos(a),y+j*(h/2-r)+r*sin(a)) for t,(i,j) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for a in [(t+q/k)*pi/2 for q in range(k+1)]]
def cap(u,v,r,n=32):
 a=atan2(v[1]-u[1],v[0]-u[0]);return [(p[0]+r*cos(t),p[1]+r*sin(t)) for k,p in enumerate([v,u]) for t in [a-pi/2+k*pi+i*pi/n for i in range(n+1)]]
def hull(*cs):
 pts=[V(p) for c in cs for p in c];return [tuple(pts[i]) for i in geometry.convex_hull_2d(pts)]
def raw(n,vs,fs):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);col.objects.link(o);fix(o);return o
def fix(o):
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.012);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.dissolve_limit(bm,angle_limit=.0001,verts=list(bm.verts),edges=list(bm.edges));bm.to_mesh(o.data);bm.free();o.data.update()
def extr(n,a,u,v,outline,holes=()):
 pts=[];loops=[]
 for l in [outline,*holes]:
  ids=list(range(len(pts),len(pts)+len(l)));pts.extend(V(p) for p in l);loops.append(ids)
 p,e,f,ov,oe,of=geometry.delaunay_2d_cdt(pts,[],loops,1,0.000015)
 assert len(p)==len(pts),(n,len(p),len(pts));idx={j:i for i,L in enumerate(ov) for j in L};m=len(p)
 tt=[q for q,k in zip(f,of) if len(k)==1];fs=tt+[[i+m for i in t] for t in tt]
 for l in loops:
  for i,j in zip(l,l[1:]+l[:1]):
   b,c=idx[i],idx[j];fs.append((b,c,c+m,b+m))
 return raw(n,[xyz(a,*q,d) for d in (u,v) for q in p],fs)
def boolop(o,b,mode='DIFFERENCE'):
 mod=o.modifiers.new('Machine','BOOLEAN');mod.operation=mode;mod.solver='EXACT';mod.object=b
 with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier=mod.name)
 bpy.data.objects.remove(b,do_unlink=True);fix(o);return o
def cut(o,a,u,v,profile):return boolop(o,extr('Tool',a,u,v,profile))
def done(o,ma,be=.35,bed='',angle=0):
 o.data.materials.clear();o.data.materials.append(ma);o['edge_mm']=be;o['bed']=bed;o['align']=float(angle);objs.append(o);return o
def rolled(n,a,u,v,prof,holes,r):
 # Offset each section analytically. Keep hole walls at nominal diameter through the core.
 rings=[];rows=[];deltas=[];indices=[]
 for j,poly in enumerate([prof,*holes]):
  p=[V(q) for q in poly];m=len(p);indices.append(list(range(len(rows),len(rows)+m)));rows+=p
  side=(1 if sum(p[i].cross(p[(i+1)%m]) for i in range(m))>0 else -1)*(-1 if j else 1)
  for i in range(m):
   b=(p[i]-p[i-1]).normalized();c=(p[(i+1)%m]-p[i]).normalized();q=(b+c)*side/(1+b.dot(c));deltas.append(V((-q.y,q.x)))
 nv=len(rows);vs=[];fs=[];u,v=sorted([u,v]);k=4
 for h in range(2):
  for l in range(k+1):
   t=(k-l if h==0 else l)*pi/(2*k);z=(v-r+r*sin(t)) if h else u+r-r*sin(t);ring=[p+r*(1-cos(t))*d for p,d in zip(rows,deltas)];start=len(vs);vs.extend(xyz(a,*pt,z) for pt in ring)
   if start:
    for ids in indices:
     for i,j in zip(ids,ids[1:]+ids[:1]):fs.append((start+i-nv,start+j-nv,start+j,start+i))
 p,e,f,ov,oe,of=geometry.delaunay_2d_cdt(ring,[],indices,1,.00001);assert len(p)==nv,n
 for tri,inner in zip(f,of):
  if len(inner)==1:
   for shift in [0,start]:fs.append(tuple(ov[t][0]+shift for t in tri))
 return raw(n,vs,fs)
def part(n,a,u,v,prof,holes,ma,be=.35,bed='',angle=0):
 if n[:3] in ['P01','P02','P06','P07','P08','P13','P14']:
  return done(rolled(n,a,u,v,prof,holes,be if n[:3] not in ['P13','P14'] else .53),ma,0,bed,angle)
 return done(extr(n,a,u,v,prof,holes),ma,be,bed,angle)
def disc(n,a,c,u,v,r,ma,h=0,be=.2,N=56,bed=''):
 return part(n,a,u,v,circ(*c,r,N),[circ(*c,h,40)] if h else [],ma,be,bed)
def socket(n,a,c,u,v,r,key,ma=steel):
 o=extr(n,a,u,v,circ(*c,r,40));cut(o,a,v+(u-v)*.54,v+(.8 if v>u else -.8),circ(*c,key/sqrt(3),6,.22));return done(o,ma,.21)
def rod(n,a,c,u,v,r,ma=steel):
 if ah:o=ah.make_rod(n,xyz(a,*c,u),xyz(a,*c,v),r,32,collection=col)
 else:o=extr(n,a,u,v,circ(*c,r,32))
 return done(o,ma,.08)
def nut(n,a,c,u,v,af,ri,ma=steel):return part(n,a,u,v,circ(*c,af/sqrt(3),6,pi/6),[circ(*c,ri,36)],ma,.28)
def check(o,b,ax,mm=5):links.append((o,b,ax,mm))
def save(path):bpy.ops.wm.save_as_mainfile(filepath=str(path))
group('01   /   Sector • ballast')
fan=lambda shrink:hull(*(circ(x,y,r-shrink,128) for x,y,r in [(-74,-43,22),(-74,43,22),(62,-82,21),(62,82,21),(91,-46,22),(91,46,22),(81,0,33)]))
posts=[(-82,j*31) for j in [-1,1]]+[(x,j*y) for x,y in [(-3,65),(70,69)] for j in [-1,1]]
ties=[(x,y) for x in [-73,-12] for y in [-8,8]];ph=[circ(*p,2.3,32) for p in posts]
hatch=part('P01_Hatch',Z,2,6,fan(2),ph,black,1.2,'Z');frame=part('P02_Ballast_frame',Z,6,30,fan(0),ph+[rect(-7,0,122,106,2)],slate,2.4,'Z')
deck=extr('P03_Fan_deck',Z,30,40,fan(.6),[circ(*p,2.8,32) for p in ties]);
for p in posts:cut(deck,Z,29,38,circ(*p,2.8,32))
for p in ties:cut(deck,Z,29,35,circ(*p,5.25,36))
done(deck,iv,1.5,'-Z');check(frame,hatch,'x');check(deck,frame,'y')
for p in posts:
 b=rod('Case tie M4',Z,p,2,37,1.98);socket('Low button',Z,p,2,.25,4,2.5);disc('Case insert',Z,p,30,37,2.75,gold,2.04,.08);check(b,deck,'z')
for i in [-1,1]:
 for x,y in [(-72,48),(101,46)]:disc('Grip foot',Z,(x,y*i),0,2,8.5,rub,0,.55)
weight=part('S235 • 2.155 kg',Z,6,28,rect(-7,0,120,104,2),[],ice,.8);part('Compression liner',Z,28,30,rect(-7,0,119,103,3),[],rub,.3);check(hatch,weight,'x')
# Two-entry compliant cable comb, open at top, arc lips define snap throats.
comb=[(-60,41),(-26,41),(-26,57)];
for y,r,g in [(-36,4,2),(-50,3.4,1.65)]:
 a=acos(g/r);comb.extend([(y+g+.95,57),(y+g,56)]);comb.extend([(y+r*cos(t),50+r*sin(t)) for t in [a-(2*a+pi)*j/48 for j in range(49)]]);comb.extend([(y-g,56),(y-g-.95,57)])
comb.append((-60,57));clip=part('P04_Dual_saddle',X,-74,-55,comb,[],black,0,'X');tape=part('Acrylic bond',Z,40,41,rect(-64.5,-43,19,34,1),[],orange,.17);check(tape,clip,'y')
group('02   /   Parallelogram')
A=(-69,113);B=(-17,80);C=(27,247);D=(79,214);E=(101,264);axes=[A,B,C,D,E];P={};body=hull(circ(*A,21,96),circ(*B,19,96),rect(-43,46,92,12,2))
mount=extr('P05_Pedestal',Y,-15,15,body,[circ(*p,3.3) for p in [A,B]]+[cap((-65,85),(-41,69),6)])
for p in ties:cut(mount,Z,39,53,circ(*p,3.45,36))
done(mount,slate,1.6,'Y');check(mount,deck,'x')
for p in ties:
 b=rod('Deck bolt M5',Z,p,35,50,2.47);check(b,mount,'z');socket('Anchor cap',Z,p,35,30.4,4.65,4);disc('Pedestal insert',Z,p,40,51,3.4,gold,2.51,.1)
knuckle=part('P06_Delta',Y,-15,15,hull(*(circ(*p,r,96) for p,r in [(C,19),(D,19),(E,21)])),[circ(*p,3.3) for p in (C,D,E)]+[cap((62,244),(76,247),6.5)],slate,1.6,'Y')
ang=atan2(134,96);al=math.degrees(ang);arms=[]
for sign,side in [(-1,'L'),(1,'R')]:
 for i,(p,q,ma) in enumerate([(A,C,iv),(B,D,black)]):
  interp=lambda d:(p[0]+d*cos(ang),p[1]+d*sin(ang))
  profile=hull(circ(*p,20,96),circ(*q,17.5,96));h=[circ(*f,3.3) for f in (p,q)]+[hull(circ(*interp(38),8,80),circ(*interp(128),5.6,80))]
  arm=part('P0'+str(7+i)+'_Link_'+side,Y,16.5*sign,27.5*sign,profile,h,ma,1.45,'Y',-al);arms.append(arm);P[p,sign]=P[q,sign]=arm
  for j in range(3):
   t=interp(29+j*5);dx,dz=-sin(ang),cos(ang);pts=[(t[0]+l*cos(ang)+(10+w)*dx,t[1]+l*sin(ang)+(10+w)*dz) for l,w in [(-1,-3),(1,-3),(0,3),(-2,3)]]
   part('Silk • hash',Y,sign*27.5,sign*27.62,pts,[],orange if i==0 else ice,.025)
# E tilt fork, one connected printable body. Rear clearance around the rotating triangle.
group('03   /   Pitch & index')
fork=extr('P09_Pitch_fork',X,139,149,rect(0,264,55,64,8),[circ(0,264,3.35),circ(0,286,2.65,48)])
for sign in [-1,1]:
 ear=extr('Ear',Y,sign*16.5,sign*27.5,hull(circ(*E,21,96),rect(138,264,10,42,2)),[circ(*E,3.3)])
 boolop(fork,ear,'UNION');P[E,sign]=fork
done(fork,iv,0,'-X');
# Rear socket M6 length 20, front hex trap and four locating pockets
washer=disc('Acetal thrust',X,(0,264),149,150,14,rub,3.3,.16);check(washer,fork,'y')
studs=[(-16,272),(16,272)];keeper=(0,251);rotor=extr('P10_Index_90',X,150,162,circ(0,264,33,128),[circ(0,264,3.3)])
cut(rotor,X,156.4,163,circ(0,264,10.45/sqrt(3),6,pi/6))
for y,z in [(0,286),(0,242),(-22,264),(22,264)]:cut(rotor,X,149,151.8,circ(y,z,2.05,40,.031))
for c in studs:cut(rotor,X,153,163,circ(*c,3.45,40))
cut(rotor,X,154,163,circ(*keeper,2.8,40));done(rotor,orange,.65,'X');check(rotor,washer,'z')
roll=rod('Roll axle',X,(0,264),139,161,2.965);check(roll,rotor,'x');check(roll,fork,'x');socket('Roll cap',X,(0,264),139,133,5,5);nut('Roll lock',X,(0,264),156.4,161.5,10,3.03)
disc('M6 detent cartridge',X,(0,286),139,149,2.62,steel,2.03,.06)
bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=16,radius=2);bmesh.ops.translate(bm,verts=list(bm.verts),vec=(149.6,0,286));me=bpy.data.meshes.new('Ball');bm.to_mesh(me);bm.free();ball=bpy.data.objects.new('Index • spring ball',me);col.objects.link(ball);done(ball,steel,0)
for c in studs:
 disc('Stud insert',X,c,154,162,3.4,gold,2.55,.1);rod('M5 mushroom',X,c,154.3,170.3,2.47);socket('Shoulder head',X,c,170.3,174.2,4.55,3)
disc('Safety insert',X,keeper,155,162,2.75,gold,2.03,.1);rod('M4 keeper',X,keeper,156,170,1.98);socket('Safety cap',X,keeper,170,173.3,3.95,2.5,gold)
save(W/'01_structure_mm.blend')

# Radius/axial closed section, optionally varying with azimuth.
def lathe(n,a,c,profile,count,ma,be=.12,bed=''):
 vs=[];fs=[]
 for i in range(count):
  t=i*tau/count;ring=profile(t,i);m=len(ring)
  vs.extend(xyz(a,c[0]+r*cos(t),c[1]+r*sin(t),d) for r,d in ring)
  for j in range(m):
   k=(i+1)%count;l=(j+1)%m
   if n.startswith(('P11','P12')) and j in ([6] if n.startswith('P11') else [2]):
    a1,b,c1,d=(i*m+j,k*m+j,k*m+l,i*m+l);fs.extend([(a1,b,c1),(a1,c1,d)] if j==2 else [(a1,b,d),(b,c1,d)])
   else:fs.append((i*m+j,k*m+j,k*m+l,i*m+l))
 return done(raw(n,vs,fs),ma,be,bed)
def dial(c,name):
 # Collar transfers torque into a long nut, not through the spring that resets the grip.
 def lower(t,i):
  r=5.22/cos((t+pi/6)%(pi/3)-pi/6);h=41.8+1.65*(i%8)/7
  return [(r,-34),(21.6,-34),(22,-34.4),(22,-40.2),(21.6,-40.6),(20,-40.6),(20,-h),(12,-h),(12,-40.6),(r,-40.6)]
 def upper(t,i):
  r=23.9+1.2*cos(t*12);h=41.83+1.65*(i%8)/7
  return [(6.32,-44.4),(12,-44.4),(12,-h),(20,-h),(20,-44.4),(r-.8,-44.4),(r,-45.2),(r,-51.1),(r-.8,-51.9),(19,-51.9),(18.3,-51.2),(18.3,-49),(6.32,-49)]
 gear=lathe('P11_Saw_24_'+name,Y,c,lower,192,orange,.105,'-Y');grip=lathe('P12_Return_knob_'+name,Y,c,upper,192,black,.095,'Y');check(gear,grip,'x')
 lathe('Wave spring',Y,c,lambda t,i:[(r,-(50.5+1.18*cos(3*t)+d)) for r,d in [(6.6,-.32),(9.65,-.32),(9.65,.32),(6.6,.32)]],96,steel,.06)
 disc('Retainer',Y,c,-52,-53.5,10.5,ice,3.25,.19);rod('M6 keeper shank',Y,c,-45.5,-53.5,2.95);socket('M6 keeper cap',Y,c,-53.5,-57.5,5.7,4,steel)
 for j in range(12):
  t=j*tau/12;xy=lambda r:(c[0]+r*cos(t),c[1]+r*sin(t));part('Index mark',Y,-51.9,-52.03,cap(xy(19.8),xy(23),.54,8),[],orange if j%3==0 else ice,.025)
for i,c in enumerate(axes):
 name='ABCDE'[i];hot=i in (0,4);group('0'+str(4+i)+'   /   '+name+(' • ratchet' if hot else ' • pivot'))
 mid=mount if i<2 else knuckle
 for sign in [-1,1]:
  w=disc(name+' friction',Y,c,15*sign,16.5*sign,18 if hot else 15,rub,3.3,.2);check(w,mid,'x');check(w,P[c,sign],'x')
  disc(name+' load spreader',Y,c,27.5*sign,(30.5 if hot else 29.5)*sign,17 if hot else 13.5,ice,3.3,.45)
 bolt=rod(name+' • axle M6',Y,c,30.5 if hot else 38.5,-44.5 if hot else -31.5,2.966);check(bolt,mid,'y')
 for sign in [-1,1]:check(bolt,P[c,sign],'y')
 if hot:
  socket(name+' • drive',Y,c,30.5,36.5,5,5);lathe(name+' • Belleville',Y,c,lambda t,i:[(3.3,-32.5),(9,-32),(9,-30.5),(3.3,-31)],64,steel);disc('Pressure washer',Y,c,-32.5,-34,10.1,ice,3.2,.14)
  nut(name+' • coupling',Y,c,-34,-52,10,3.03,gold);dial(c,name)
 else:
  nut(name+' • Nyloc',Y,c,29.5,35.5,10,3.04);disc(name+' • spring',Y,c,-29.5,-31.5,7.8,black,3.25,.32);socket(name+' • pivot cap',Y,c,-31.5,-37.5,5,5,steel);disc(name+' • trim',Y,c,-29.5,-29.82,12.15,orange if i in (1,2) else black,10.7,.12)
# Keyholes: entry is below the seated screw, so lowering the plate secures it.
def slots(z):
 holes=[circ(0,z-13,2.25,40)]
 for y in [-16,16]:
  a=acos(2.85/5.05);hole=[(y+5.05*cos(t),z-2+5.05*sin(t)) for t in [pi-a+j*(pi+2*a)/48 for j in range(49)]]+[(y+2.85*cos(t),z+8+2.85*sin(t)) for t in [j*pi/26 for j in range(27)]];holes.append(hole)
 return holes
group('09   /   Q1 • 75');vesaholes=[(i*37.5,264+j*37.5) for i in (-1,1) for j in (-1,1)]
# Waisted X plate, tangent corner pads and rounded reliefs.
edge=[]
for j in range(4):
 a=j*pi/2;pts=[(28,0),(28.6,5),(30.8,9),(45.8,31.6)]+[(37.5+10.2*cos(t),37.5+10.2*sin(t)) for t in [radians(-29+k*148/36) for k in range(37)]]+[(31.6,45.8),(9,30.8),(5,28.6)]
 edge.extend((x*cos(a)-y*sin(a),264+x*sin(a)+y*cos(a)) for x,y in pts)
plate=part('P13_VESA75',X,162,170,edge,slots(264)+[circ(*p,2.35,48) for p in vesaholes]+[circ(0,264,6.4)]+[cap((i*25,264+j*25),(i*29,264+j*29),3.1,20) for i in (-1,1) for j in (-1,1)],iv,.8,'X');check(plate,rotor,'y')
for p in vesaholes:
 b=disc('Isolation • 75',X,p,170,176,7.3,black,2.45,.6);check(b,plate,'z');disc('Bush • 75',X,p,176,176.65,5.6,ice,2.38,.22)
# Removable tablet head. Local X outward, Y lateral, Z vertical. Lay it on its back.
group('10   /   Q2 • slide');first=len(objs);gap=174;g=gap/2+1
seats=[(sign*16,sign*z) for sign in (-1,1) for z in (17,42)]
carrier=part('P14_Carrier',X,0,8,rect(0,0,68,118,11),slots(0)+[circ(*p,2.78,40) for p in seats]+[cap((-15.5,32),(-15.5,46),5),cap((15.5,-32),(15.5,-46),5)],slate,1,'X')
for p in seats:
 disc('Guide insert',X,p,0,8,2.72,gold,2.04,.11);disc('Standoff',X,p,8,14,4,ice,2.16,.25);disc('Sleeve',X,p,14,21.4,2.95,steel,2.15,.1);disc('Keeper washer',X,p,21.4,22.4,6,ice,2.15,.21);rod('Guide M4',X,p,2.4,22.4,1.97);socket('Guide cap',X,p,22.4,25.6,3.85,2.5)
for sign,side in [(-1,'S'),(1,'N')]:
 y=sign*16;z=g*sign;profile=rect(y,z-sign*48,24,118,5);slot=cap((y,z-sign*102),(y,z-sign*23),3.35)
 slide=extr('P15_'+side+'_jaw',X,14,21,profile,[slot]);cross=extr('Cross',X,14,47,rect(0,z+sign*6,96,12,3),[circ(t*40,z+sign*6,1.7,36) for t in [-1,1]])
 boolop(slide,cross,'UNION');lip=extr('Fence',X,43,48,rect(0,z-sign*1,63,19,2.5));boolop(slide,lip,'UNION');done(slide,iv,.85,'X');check(slide,carrier,'y')
 part('Ledge rubber',Z,z,z-sign*1,rect(32,0,21.8,64,1.4),[],rub,.28);part('Jaw backing',X,21,29,rect(y,z-sign*8.5,19,15,2),[],rub,.64);part('Fence cushion',X,42,43,rect(0,z-sign*6,56,8,1),[],orange,.18)
 for t in [-1,1]:
  p=(t*40,z+sign*6);rod('Anchor M3',X,p,7,47,1.47);socket('Spring anchor',X,p,47,49.6,2.82,2);nut('Stop M3',X,p,7,10,5.5,1.51);disc('Hook bearing',X,p,10,14,2.69,ice,1.52,.12)
# Closed tube along helix with bent eyelets. Hairpin wire represented as smooth triangular strip rings.
def tube(n,pts,r,ma,seg=10):
 vs=[];fs=[];prev=V((1,0,0))
 for i,p in enumerate(pts):
  f=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized();right=f.cross(prev).normalized();prev=right.cross(f).normalized()
  for j in range(seg):
   t=j*tau/seg;vs.append(p+r*(prev*cos(t)+right*sin(t)));k=i*seg+j;l=i*seg+(j+1)%seg
   if i:fs.append((k,l,l-seg,k-seg))
 fs.extend([list(range(seg)),list(range(len(vs)-seg,len(vs)))]);return done(raw(n,vs,fs),ma,0)
for t in [-1,1]:
 y=t*40;h=g+6;L=h-9;N=108*18
 pts=[V((12,y+3.2*cos(a),-h+3.2*sin(a))) for a in [radians(140+j*220/32) for j in range(33)]]
 pts+=[V((12,y+3.2,-h+5))]+[V((12+3.2*sin(i*tau/18),y+3.2*cos(i*tau/18),-L+2*L*i/N)) for i in range(N+1)]+[V((12,y+3.2,h-5))]
 pts+=[V((12,y+3.2*cos(a),h+3.2*sin(a))) for a in [radians(j*220/32) for j in range(33)]];tube('Extension spring',pts,.49,steel,8)
spare=objs[first:];lay=Matrix(((0,1,0,16),(0,0,1,231),(1,0,0,0),(0,0,0,1)))
for o in spare:o.data.transform(lay)
# Manufacturing coordinates (print stock stays unbevelled; presentation bevels are live).
from mathutils import Matrix as M
for o in objs:
 if ah:ah.finalize_object(o)
 fix(o);m=o.data
 if o['bed']:
  axis=o['bed'][-1];axis=V({X:(1,0,0),Y:(0,1,0),Z:(0,0,1)}[axis])*(-1 if '-' in o['bed'] else 1)
  if o in spare:axis=lay.to_3x3()@axis
  T=axis.rotation_difference(V((0,0,1))).to_matrix()
  if o in arms:
   f=T@V((96,0,134));T=M.Rotation(-atan2(f.y,f.x),3,'Z')@T
  o['to_bed']=[v for row in T for v in row]
 centre=sum((V(c) for c in o.bound_box),V())/8 if False else sum((v.co for v in m.vertices),V())/len(m.vertices)
 m.transform(M.Scale(.001,4)@M.Translation(-centre));o.location=centre*.001;m.update()
 for f in m.polygons:f.use_smooth=True
 bm=bmesh.new();bm.from_mesh(m)
 for e in bm.edges:e.smooth=e.calc_face_angle(0)<radians(32)
 bm.to_mesh(m);bm.free();m.update()
bpy.context.view_layer.update()
if ah:
 report=ah.audit_transforms();report['links']=[ah.check_overlap(a,b,ax,(mm-.002)*.001) for a,b,ax,mm in links];report['limits']=[ah.world_bounds(o) for o in [deck,frame,plate,rotor,carrier]];print('CHECK',report['ok'],[i for i in report['links'] if not i['ok']]);(W/'fit.json').write_text(json.dumps(report,indent=2))
save(W/'02_raw.blend')
for o in objs:
 if o['edge_mm']:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],ngon_method='BEAUTY');bm.to_mesh(o.data);bm.free();o.data.update()
  mod=o.modifiers.new('Edge finish','BEVEL');mod.width=o['edge_mm']*.001;mod.segments=3;mod.limit_method='ANGLE';mod.angle_limit=radians(32);mod.harden_normals=True;mod.use_clamp_overlap=True
  norm=o.modifiers.new('Surface','WEIGHTED_NORMAL');norm.keep_sharp=True
save(W/'03_review.blend')
