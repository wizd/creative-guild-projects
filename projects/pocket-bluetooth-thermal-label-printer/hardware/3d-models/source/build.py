# MIT · Copyright (c) 2026 Creative Guild Contributors
# Connection table in CONNECTIONS.md. mm, X bearing axis, Y39 Z22 hinge.
# Load paths: case > turrets > PCB > cell cradle + head. Lid > shoes > platen.
# Project overlaps >=5 mm on bearing faces except small fittings. Never fuse mating parts.
import bpy,bmesh,os,sys,json,math
from math import sin,cos,pi,sqrt,radians
from mathutils import Vector,Matrix
from pathlib import Path
src=Path(__file__).resolve().parent
out=src.parent;work=out.parent/'work';work.mkdir(exist_ok=True)
if os.getenv('OVM_BLENDER'):
 sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
 print('design notes',ah.query_design_rules('snap fit wall thickness')['count'])
else:ah=None
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001;s.unit_settings.length_unit='MILLIMETERS';bpy.context.preferences.filepaths.save_version=0
collections={}
for n in ['01 Hull','02 Bonnet','03 Feed','04 Carrier','05 Reel','06 Circuit','07 Controls','08 Print example']:
 c=bpy.data.collections.new(n);s.collection.children.link(c);collections[int(n[:2])]=c
parts=[];links=[]
def mat(n,h,r=.4,m=0,glow=0,im=None):
 a=bpy.data.materials.new(n);b=next(i for i in a.node_tree.nodes if i.type=='BSDF_PRINCIPLED');col=tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,);a.diffuse_color=col;b.inputs['Base Color'].default_value=col;b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=m
 if glow:b.inputs['Emission Color'].default_value=col;b.inputs['Emission Strength'].default_value=glow
 if im:
  t=a.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(src/(im+'.png')));t.image.pack();t.location=(-470,230);a.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
 return a
cream=mat('01 Porcelain • matte PC','e7e5da',.34);night=mat('02 Fjord • glass-filled nylon','174451',.38);obs=mat('03 Carbon','102329',.33);rub=mat('04 Elastomer','26363a',.58);orange=mat('05 Persimmon','fa5928',.32);metal=mat('06 Inox','c1c9cc',.26,1);copper=mat('07 Nickel bronze','dfab61',.31,1);led=mat('08 Seafoam • lightpipe','16ffcd',.24,glow=2.45);cell=mat('09 PVC jacket','3c8c83');paper=mat('10 Stock','faf8ee',.6);card=mat('11 Kraft','b68e64',.6);pcb=mat('12 Mask','184240',.52);mint=mat('13 Ice','98d5c6');glass=mat('14 Smoked lens','1c343a',.16);printmat=mat('15 Silkscreen','e7e5da',.34,im='Crown');pwr=mat('16 Power','16323a',.31,im='Switch');label=mat('17 Thermal','faf8ee',.65,im='Stock');dial=mat('18 Scale','1c343a',.16,im='Scale')

def raw(v,f):
 m=bpy.data.meshes.new('stock');m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new('blank',m);s.collection.objects.link(o);fix(o);return o
def fix(o,tri=False):
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if tri:
  bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY');bm.normal_update()
  for f in bm.faces:f.smooth=True
  for e in bm.edges:e.smooth=e.calc_face_angle(3)<.55
 bm.to_mesh(o.data);bm.free();o.data.update()
def stack(rings,loop=False):
 n=len(rings[0]);f=[];v=sum(rings,[]);k=len(rings)
 for i in range(k if loop else k-1):
  for j in range(n):
   a=i*n;b=(i+1)%k*n;t=(j+1)%n;f.append([a+j,a+t,b+t,b+j])
 if not loop:f.extend([list(range(n))[::-1],list(range((k-1)*n,k*n))])
 return raw(v,f)
def box(x,y,z,w,d,h,r=0):
 if ah:o=ah.make_box('raw_box',(x,y,z),(w/2,d/2,h/2))
 else:
  pts=[(x+w*(i%2-.5),y+d*((i>>1)%2-.5),z+h*((i>>2)-.5)) for i in range(8)]
  o=raw(pts,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]])
 return bevel(o,r) if r else o
def apply(o,m):
 with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier=m.name)
 return o
def bevel(o,r,n=4):
 m=o.modifiers.new('Tool radius','BEVEL');m.width=r;m.segments=n;m.limit_method='ANGLE';m.angle_limit=.6;m.use_clamp_overlap=True;return apply(o,m)
def op(o,c,how='DIFFERENCE'):
 m=o.modifiers.new('Mill','BOOLEAN');m.object=c;m.solver='EXACT';m.operation=how;apply(o,m);bpy.data.objects.remove(c,do_unlink=True);assert len(o.data.vertices),o.name;return o
def add(o,c):return op(o,c,'UNION')
def pt(u,v,w,axis):return [(w,u,v),(u,w,v),(u,v,w)][axis]
def extr(p,a,b,ax=2):return stack([[pt(u,v,t,ax) for u,v in p] for t in [a,b]])
def circ(x,y,r,n=64):return [(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n)) for i in range(n)]
def rod(x,y,r,a,b,ax=2,N=64):
 if ah:return ah.make_rod('raw_pin',pt(x,y,a,ax),pt(x,y,b,ax),r,N)
 pts=[(x+(u-x)*(1 if ax==1 else -1),2*y-v) for u,v in circ(x,y,r,N)]
 return extr(pts,a,b,ax)
def ring(x,y,r,ri,a,b,ax=2,N=96):return stack([[pt(u,v,t,ax) for u,v in circ(x,y,R,N)] for R,t in [(r,a),(r,b),(ri,b),(ri,a)]],True)
def rr(x,y,w,d,r,n=20):
 p=[]
 for j,(i,k) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
  for l in range(n+1):
   a=(j+l/n)*pi/2;p.append((x+i*(w/2-r)+r*cos(a),y+k*(d/2-r)+r*sin(a)))
 return p
def pill(x,y,w,d,r,a,b,ax=2):return extr(rr(x,y,w,d,r),a,b,ax)
def keep(o,n,co,g,make=False):
 o.name=n;o.data.name=n;o.data.materials.clear();o.data.materials.append(co);o['fab']=make;o['moving']=g in [2,4];o['group']=g
 for c in list(o.users_collection):c.objects.unlink(o)
 collections[g].objects.link(o);parts.append(o);return o
def skin(o,ma,xf,condition):
 m=o.data;m.materials.append(ma);uv=m.uv_layers.new(name='Print')
 for p in m.polygons:
  if condition(p):p.material_index=1
  for li in p.loop_indices:uv.data[li].uv=xf(m.vertices[m.loops[li].vertex_index].co)
def link(a,b,ax='x',val=5):
 if ah:
  r=ah.check_overlap(a,b,ax,val);links.append(r);assert r['ok'],r

def shell(top):
 def profile(t):
  ret=[]
  for i in range(17):
   a=i*pi/32;u=t+(8.4-t)*(1-sin(a));z=8.4-(8.4-t)*cos(a);ret.append((u,z))
  if not t:
   for j in range(9):
    a=j*pi/16;ret.append((.45*(1-cos(a)),21.25+.45*sin(a)))
  else:ret.append((t,21.7))
  return ret
 loops=[]
 for u,z in profile(0)+profile(1.5)[::-1]:loops.append([(x,y,44-z if top else z) for x,y in rr(0,0,106-2*u,84-2*u,17-u,32)])
 o=stack(loops)
 # Rear V-relief and alternating hinge barrels
 cut=[(38.33,21.98),(43.2,15.9),(46,15.9),(46,23),(38.33,23)]
 op(o,extr([(y,44-z if top else z) for y,z in cut],-55,55,0));op(o,box(0,40,22,68.8,8.5,6.6))
 for a,b in ([(-23.6,-8.4),(8.4,23.6)] if top else [(-34,-24),(-8,8),(24,34)]):
  lug=box((a+b)/2,39.72,24.9 if top else 19.1,b-a,3.48,3.32)
  add(lug,rod(39,22,2.86,a+.015,b-.015,0,96));op(lug,rod(39,22,1.35,a-1,b+1,0));add(o,lug)
 for h in [-1,1]:op(o,rod(39,22,1.45,min(34.3*h,49*h),max(34.3*h,49*h),0))
 return o
base=shell(False);lid=shell(True)
# Pilots are blind; actual thread tapping is a post-process
for x in [-42,42]:
 for y in [-30,30]:
  add(base,rod(x,y,3.05,1.15,4.37));op(base,rod(x,y,1.025,1.05,5))
# Right control openings; inset slider
op(base,pill(-.65,11.8,11.8,5.8,2.75,49,55,0));op(base,pill(-16,15.2,14.6,6.9,3.35,49,55,0))
op(lid,pill(0,29.1,68,6.4,3.1,-44,-38,1));op(lid,rod(32,-20,9.18,40,46,2,128));op(lid,pill(0,12,48.34,8.34,4.1,40,46))
# Catch bridge under right inner wall. Tongue engages under a lip.
add(lid,box(50.46,-16,24.1,2.48,8,1.4,.16))
keep(base,'A01_Keel',night,1,True);keep(lid,'A02_Crown',cream,2,True)
pin=keep(bevel(rod(39,22,1.15,-34.26,34.26,0),.12),'H01_HingePin',metal,1);link(pin,base);link(pin,lid)
# Thin perimeter sealing bead stops before the two rear corner reliefs
bead=stack([[(x,y,z) for x,y in rr(0,0,106-2*t,84-2*t,17-t)] for t,z in [(.53,21.74),(.53,22.23),(1.47,22.23),(1.47,21.74)]],True)
op(bead,box(0,40,22,110,11,4));keep(bead,'A03_Seal',obs,1,True)
# Flex catches
board=pill(0,0,92,68,4.3,4.4,5.6);op(board,pill(0,12,65,29,3,3,7))
for x in [-42,42]:
 for y in [-30,30]:
  op(board,rod(x,y,1.45,4,6));suffix=('_L' if x<0 else '_R')+('F' if y<0 else 'B');sc=rod(x,y,.98,1.45,5.66);add(sc,bevel(rod(x,y,2.22,5.63,6.94),.21));op(sc,rod(x,y,1,6.36,7.3,2,6));keep(sc,'E02_Screw'+suffix,metal,6)
# Separate fasteners use pilot-registered shank proxies.
keep(board,'E01_PCB_window',pcb,6);link(base,board)
# Stand-by mode control board and type C socket
usb=keep(bevel(op(pill(-.65,11.8,11.48,5.48,2.6,49.8,52.86,0),pill(-.65,11.8,9.23,3.7,1.78,49,54,0)),.11),'U01_PortBoot',obs,7,True)
keep(op(pill(-.65,11.8,8.98,3.5,1.66,45.9,52.66,0),pill(-.65,11.8,8.37,2.88,1.4,45,54,0)),'U02_USB_C',metal,7)
keep(box(48.8,-.65,11.8,5.8,6.54,.65,.23),'U03_Tongue',rub,7)
keep(box(47.01,-.65,8.04,5.4,10.7,3.76,.32),'U04_SocketSeat',obs,7,True)
keep(box(45.32,-.65,12.01,1.09,9.2,4.08,.22),'U05_PortBack',obs,7)
slide=pill(-16,15.2,14.06,6.36,3.1,49.35,52.54,0);bevel(slide,.37)
for i in range(-3,4):add(slide,box(52.61,-16+1.28*i,15.2,.78,.65,3.4,.29))
keep(slide,'U06_Push',orange,7,True)
# Stepped spring with a horizontal locking nose, undercut of cover ledge
catch=extr([(47.9,5.85),(49.3,5.85),(49.3,11.84),(49.3,25.05),(50.83,25.05),(50.83,25.72),(49.2,27.47),(47.9,27.47),(47.9,11.84)],-18.7,-13.3,1)
op(catch,box(50,-16,24,2.3,7,2.02));keep(catch,'U07_Catch',rub,7,True)
keep(box(48.32,-16,5.45,4.24,7,.7,.21),'U08_FlexSeat',obs,7,True)
# Optical readout
lens=keep(bevel(pill(0,12,48,8,3.94,42.62,43.94),.29),'C01_Gauge',glass,2,True)
key=keep(bevel(rod(32,-20,6.88,41.8,43.98,2,128),.5,7),'C02_Key',obs,2,True)
ferrule=stack([[(u,v,z) for u,v in circ(32,-20,r,128)] for r,z in [(9.03,42.35),(9.03,43.68),(8.99,43.81),(8.87,43.9),(8.79,43.92),(8.36,43.92),(8.36,43.11),(7.48,43.11),(7.48,43.92),(7.25,43.92),(7.12,43.79),(7.12,42.35)]],True)
keep(ferrule,'C03_Ferrule',obs,2,True)
keep(bevel(ring(32,-20,8.29,7.55,43.14,43.93,2,128),.11),'C04_Halo',led,2,True)
sw=box(32,-20,41.12,19,19,1.16,.35)
for x in [24.17,39.83]:
 for y in [-12.17,-27.83]:add(sw,rod(x,y,1.04,41.54,42.4))
keep(sw,'C05_FlexSwitch',pcb,2)
# Output mouth and steel cassette
mouth=bevel(pill(0,29.1,67.65,6.05,2.95,-41.96,-38.35,1),.29)
op(mouth,pill(0,29.1,61.6,2.64,1.27,-43,-37,1));op(mouth,box(0,-40.26,30.95,60.7,.75,2.86));keep(mouth,'C06_Throat',obs,2,True)
pts=[(-30,31.76),(30,31.76),(30,30.23)]
for j in range(40):pts.extend([(29.25-1.5*j,29.57),(28.5-1.5*j,30.23)])
keep(extr(pts,-40.51,-40.01,1),'C07_Inox40T',metal,2)
# Board-mounted cell compartment: contoured tray
tray=box(0,-23,11.15,68.7,21.48,10.96,1.1);op(tray,rod(-23,16,9.39,-32.93,32.93,0,96));op(tray,box(0,-23,21,65.86,18.78,10));keep(tray,'E03_Isolator',rub,6,True)
keep(bevel(rod(-23,16,9.12,-32.57,32.57,0,128),.6),'E04_18650_2000',cell,6)
for x,i in [(-32.74,'L'),(32.74,'R')]:keep(rod(-23,16,4.55,x-.13,x+.13,0),'E05_Tab_'+i,copper,6)
# Drive bridge and head proxy
for i,x in [('L',-36.25),('R',36.25)]:
 keep(box(x,-24,15.65,3.3,15.8,19.98,.57),'D01_Tower_'+i,night,3,True)
keep(box(0,-24,27.01,76,15.8,2.58,.55),'D02_HeadAdapter',obs,3,True)
keep(box(0,-24.94,28.66,61.28,6.14,.68,.19),'D03_ThermalLine',metal,3)
keep(box(0,-19.33,28.49,59.91,3.34,.31,.1),'D04_FPC',copper,3)
# Compliant roller on cover: journal fits, captured springs
platen=keep(bevel(ring(-25,33.25,4,1.56,-30.5,30.5,0,128),.19),'D05_Platten',rub,4)
axle=keep(rod(-25,33.25,1.46,-35.92,35.92,0),'D06_Axle',metal,4);link(axle,platen)
def spring(x,y,z0,z1):
 loops=[]
 for j in range(129):
  a=j*(8 if x<0 else 6)*pi/128;z=z0+(z1-z0)*j/128;loops.append([(x+(1.6+.21*cos(t*pi/6))*cos(a),y+(1.6+.21*cos(t*pi/6))*sin(a),z+.21*sin(t*pi/6)) for t in range(12)])
 return stack(loops)
for i,x in [('L',-33.46),('R',33.46)]:
 shoe=box(x,-25,33.52,5.37,7.86,7.74,1);op(shoe,rod(-25,33.25,1.62,x-3,x+3,0));keep(shoe,'D07_Shoe_'+i,orange,4,True)
 keep(spring(x,-25,37.7,40.91 if x<0 else 39.20),'D08_Return_'+i,metal,4)
 keep(box(x,-25,41.82 if x<0 else 39.97,6.7,8, 1.04,.22),'D09_SpringCap_'+i,night,4,True)
 for j,dy in enumerate([4.76,-4.76]):
  stop=box(x,-25+dy,35.23 if x<0 else 34.37,5.86,1.35,13.72 if x<0 else 12.05,.24)
  add(stop,box(x,-25+dy*.83,28.95,5.61,2.46,.93,.18))
  keep(stop,'D10_Stop_'+i+str(j),night,4,True)
# Paper mandrel and slotted guides
for i,x in [('L',-42),('R',42)]:
 b=box(x,12,14.98,6.6,11.6,18.62,1);op(b,rod(12,22,3.02,x-4,x+4,0));op(b,box(x,12,24.6,9,6.04,5.2));keep(b,'R01_Cradle_'+i,night,5,True)
mand=keep(bevel(rod(12,22,2.8,-45.32,45.32,0,96),.32),'R02_Mandrel',metal,5)
for i,h in [('L',-1),('R',1)]:
 x=h*26.12;guide=ring(12,22,17.18,2.98,x-.82,x+.82,0,120)
 for j in range(5):
  u=2*pi*j/5+.31;op(guide,rod(12+10.7*cos(u),22+10.7*sin(u),3.9,x-1,x+1,0,48))
 keep(bevel(guide,.21),'R03_Flange_'+i,orange,5,True)
 keep(bevel(ring(12,22,5.79,2.88,min(h*27,h*31),max(h*27,h*31),0),.26),'R04_Friction_'+i,obs,5,True)
core=keep(ring(12,22,6.06,3.05,-25,25,0,128),'R05_Core',card,5)
roll=keep(bevel(ring(12,22,20,6.1,-25,25,0,192),.2),'R06_Roll50',paper,5);link(mand,roll)
# Printed example, constant thickness along circular bend, no mechanical role
P=[[(x,-24.99,29.12+t) for x,t in [(-25,-.06),(25,-.06),(25,.06),(-25,.06)]]]
for j in range(97):
 l=52*j/96
 if l<6:y=-36.5-l;z=29.12;a=0
 else:
  a=(l-6)/33;y=-42.5-33*sin(a);z=29.12-33*(1-cos(a))
 P.append([(x,y-t*sin(a),z+t*cos(a)) for x,t in [(-25,-.06),(25,-.06),(25,.06),(-25,.06)]])
strip=keep(stack(P),'X01_Example',paper,8)
for o in parts:
 if ah:ah.finalize_object(o)
 fix(o,True)
skin(strip,label,lambda v:(v.x/50+.5,1-((max(.01,-v.y-36.5) if v.y>=-42.5 else 6+33*math.atan2(-v.y-42.5,v.z+3.88))/52)),lambda p:p.normal.z>0 and abs(p.normal.x)<.1)
skin(lid,printmat,lambda v:(v.x/106+.5,v.y/84+.5),lambda p:p.normal.z>.9999 and p.center.z>43.99)
skin(key,pwr,lambda v:((v.x-32)/14+.5,(v.y+20)/14+.5),lambda p:p.normal.z>.999 and p.center.z>43.95)
skin(lens,dial,lambda v:(v.x/48+.5,(v.y-12)/8+.5),lambda p:p.normal.z>.999 and p.center.z>43.9)
if ah:
 print(ah.audit_transforms());print(ah.world_bounds(base),ah.world_bounds(lid));(work/'links.json').write_text(json.dumps(links,indent=1))
for m in list(bpy.data.meshes):
 if not m.users:bpy.data.meshes.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=str(work/'mechanism.blend'))
