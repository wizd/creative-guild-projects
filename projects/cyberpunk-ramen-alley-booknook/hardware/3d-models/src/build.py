# MIT · Creative Guild Contributors 2026. Connection plan in CONNECTIONS.md
# A/B/C/D: 4 mm tongues into 4.3 mm sockets at z6/219. E slides at y178.3.
# G H J sit at z7.4; K seats at 47. L M N butt to x5.5, P Q R to x109.5.
# One welded manifold per print part. Detail overlaps are consumed by unions.
import os,sys,math,random,json,collections,csv,struct,zipfile
from math import sin,cos,pi,tau
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent.parent
W=ROOT.parent/'work';W.mkdir(exist_ok=True)
for d in ['parts','plates','renders','qa']: (ROOT/d).mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'src'))
if os.getenv('OVM_BLENDER'):sys.path.insert(0,os.environ['OVM_BLENDER'])
try:import assembly_helpers as ah
except ImportError:import portable as ah
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001;s.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0
random.seed(36)
M={};P={};guide={};spec={}
def mat(n,c,rough=.37,metal=0,e=0):
 m=bpy.data.materials.new(n);m.use_nodes=True
 col=tuple((int(c[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,);m.diffuse_color=col
 b=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=col;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if e:b.inputs['Emission Color'].default_value=col;b.inputs['Emission Strength'].default_value=e
 M[n]=m
for a in [('navy','203045'),('ink','101727'),('jade','175667'),('slate','405264'),('brass','DF9753',.28,1),('steel','9BABBA',.28,1),('copper','B95735',.31,1),('red','B82724'),('lacquer','E33724',.24),('wood','A84822'),('cedar','E38439'),('tea','68251B'),('ivory','FFE6B1'),('noren','8E1827',.61),('blue','164584'),('gold','FFAC38'),('mint','58C4AE'),('cold','26EEFF',.23,0,4),('hot','FF411B',.25,0,6),('amber','FF972A',.28,0,4),('paper','FF6233',.25,0,2.8),('pink','FF1759',.28,0,4),('ice','6298FF',.25,0,2.4),('soup','C95912',.17),('chive','579036'),('pave1','26394D',.12),('pave2','344557',.16),('pave3','253245',.10),('chrome','C5CDD4',.18,1)]:mat(*a)
slots=list(M);c=bpy.data.collections.new('Relief');s.collection.children.link(c)
parts=bpy.data.collections.new('36 • NeoRamen / mm');s.collection.children.link(parts)
def raw(v,f):
 me=bpy.data.meshes.new('profile');me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new('profile',me);c.objects.link(o);return o
def setmat(o,m,b=0,k=2):
 for mt in M.values():o.data.materials.append(mt)
 i=slots.index(m)
 if b:
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.bevel(bm,geom=list(bm.edges),offset=b,segments=k,affect='EDGES',clamp_overlap=True);bm.to_mesh(o.data);bm.free()
 for p in o.data.polygons:p.material_index=i
 return o
def B(m,x,X,y,Y,z,Z,b=0):
 assert X>x and Y>y and Z>z,(x,X,y,Y,z,Z)
 return setmat(ah.make_box(m,((x+X)/2,(y+Y)/2,(z+Z)/2),((X-x)/2,(Y-y)/2,(Z-z)/2),collection=c),m,b)
def rod(m,a,b,r,n=24):return setmat(ah.make_rod(m,a,b,r,n,collection=c),m)
def cy(m,x,y,z,Z,r,n=36):return rod(m,(x,y,z),(x,y,Z),r,n)
def disc(m,x,y,Y,z,r,n=48):return rod(m,(x,y,z),(x,Y,z),r,n)
def axis(u,v,w,d):return [(w,u,v),(u,w,v),(u,v,w)][d]
def prism(m,pts,a,b,d=1):
 n=len(pts);v=[axis(u,z,w,d) for w in (a,b) for u,z in pts];f=[list(range(n))[::-1],list(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
 o=raw(v,f);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();return setmat(o,m)
def lathe(m,x,y,profile,n=40,colors=None):
 v=[(x+r*cos(tau*i/n),y+r*sin(tau*i/n),z) for r,z in profile for i in range(n)];h=len(v)-n;f=[tuple(range(n))[::-1],tuple(range(h,h+n))]
 for j in range(0,h,n):
  for i in range(n):f.append((j+i,j+(i+1)%n,j+n+(i+1)%n,j+n+i))
 o=setmat(raw(v,f),m)
 if colors:
  for j,a in enumerate(colors):
   for p in list(o.data.polygons)[2+j*n:2+(j+1)*n]:p.material_index=slots.index(a)
 return o
def arc(m,u,v,r,t,a,b,d=1,start=0,end=tau,n=56):
 loop=end-start>=tau-.0001;l=n if loop else n+1;V=[];F=[]
 for i in range(l):
  phi=start+(end-start)*i/n
  for R,w in [(r-t/2,a),(r+t/2,a),(r+t/2,b),(r-t/2,b)]:V.append(axis(u+R*cos(phi),v+R*sin(phi),w,d))
 for i in range(n):
  for j in range(4):F.append([4*i+j,4*i+(j+1)%4,4*((i+1)%l)+(j+1)%4,4*((i+1)%l)+j])
 if not loop:F+=[[0,3,2,1],[4*n+j for j in range(4)]]
 o=raw(V,F);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();return setmat(o,m)
def line(m,p,q,t,a,b,d=1):
 u,v=p;U,V=q;dx=U-u;dy=V-v;w=t/(2*math.hypot(dx,dy));x=dy*w;y=-dx*w
 return prism(m,[(u+x,v+y),(U+x,V+y),(U-x,V-y),(u-x,v-y)],a,b,d)
def use(o):
 for cc in list(o.users_collection):cc.objects.unlink(o)
 parts.objects.link(o);return o
def flush(o,op='UNION'):
 if len(c.objects):
  mod=o.modifiers.new('Weld','BOOLEAN');mod.operation=op;mod.operand_type='COLLECTION';mod.collection=c;mod.solver='MANIFOLD'
  dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(ev,depsgraph=dg);o.modifiers.clear();old=o.data;o.data=me;bpy.data.meshes.remove(old)
  for a in list(c.objects):
   geo=a.data;bpy.data.objects.remove(a,do_unlink=True);bpy.data.meshes.remove(geo)
 assert len(o.data.vertices)>0,o.name
 return o
def base():return use(c.objects[0])
def finish(n,orient='Z',o=None,parent='A',expl=(0,0,0)):
 if o is None:o=base()
 flush(o);o.name=o.data.name=n;P[n]=o;guide[n]=orient,parent,expl
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
 print('WELD',n,len(o.data.vertices),flush=True);return o
def cut(o):return flush(o,'DIFFERENCE')
def sockets(o,z,Z):
 for x in [2.75,112.25]:
  for y,Y in [(12,54),(110,162)]:B('navy',x-1.75,x+1.75,y-.25,Y+.25,z,Z)
 cut(o)
# wet cobble floor with recessed channels
A=use(B('ink',0,115,0,185,0,6));sockets(A,1.7,7)
for i in range(13):
 y=6.3+i*13.15;l=[6]+[x for x in (17 if i%2 else 29,43 if i%2 else 55,69 if i%2 else 81,95 if i%2 else 107) if x<105]+[109]
 for a,b in zip(l,l[1:]):B(random.choice(['pave1','pave2','pave3']),a+.26,b-.26,y,y+12.62,5.6,7.4,.38)
finish('A_Street',o=A,parent='',expl=(0,0,-22))
D=use(B('navy',0,115,0,185,219,225));sockets(D,218,223.3)
B('brass',54,61,10,186,221,226);B('ink',51,64,9,186,223.5,226)
for y in (17,74,143):B('brass',54.7,60.3,y,y+20,218,222)
cut(D);finish('D_Roof','-Z',D,'B',(0,0,65));B('slate',51.25,63.75,9.25,184.8,223.5,225);finish('F_Service','Z',parent='D',expl=(0,0,82))
# Hand drafted noodle crest. Used as both a blind engraving and enamel relief.
def crest(u,v,k,a,b,d,m):
 def seg(A,C,t):line(m,(u+k*A[0],v+k*A[1]),(u+k*C[0],v+k*C[1]),t*k,a,b,d)
 for i in [-1,0,1]:
  j=i*4;seg((j-1,3),(j+1,6),1.35);seg((j+.6,5.4),(j-1,9),1.35)
 seg((-10,.65),(10,.65),1.45);seg((-4,-8.4),(4,-8.4),1.3)
 arc(m,u,v+.8*k,9.1*k,1.5*k,a,b,d,pi+.22,tau-.22,32)
for right in (False,True):
 x=109.5 if right else 0;u=x+2.75;body=use(B('navy',x,x+5.5,0,185,6,219))
 for y,Y in [(12,54),(110,162)]:
  for z,Z in [(2,7),(218,223)]:B('navy',u-1.5,u+1.5,y,Y,z,Z)
 flush(body)
 for y,Y in [(3,5.1),(178,181.6)]:B('navy',109 if right else 3.5,111.5 if right else 6,y,Y,5.5,219.5)
 a,b=(114.1,116) if right else (-1,.9)
 crest(92.5,119,3.75,a,b,0,'brass');arc('copper',92.5,119,51,2.2,a,b,0);arc('brass',92.5,119,55,1,a,b,0,.06,pi-.06);arc('brass',92.5,119,55,1,a,b,0,pi+.06,tau-.06)
 for y in [10,174]:B('brass',a,b,y,y+1,14,211)
 for z in [14,210]:B('brass',a,b,13,172,z,z+1)
 for z in [24,193]:
  for i in range(13):line('copper',(61+i*5,z),(58+i*5,z+7),2,a,b,0)
 for y in (19,161):
  for z in [24,199,112]:rod('brass',(a,y,z),(b,y,z),2.4,8)
 cut(body);finish('C_East' if right else 'B_West','-X' if right else 'X',body,'A',(74 if right else -74,0,0))
bpy.ops.wm.save_as_mainfile(filepath=str(W/'01_shell.blend'))
def run(name):
 p=ROOT/'src'/(name+'.py');exec(compile(p.read_text(),str(p),'exec'),globals())
run('alley');run('signs');run('audit')
bpy.ops.wm.save_as_mainfile(filepath=str(W/'02_print.blend'))
if 'publish' in sys.argv:run('pack')
if 'publish' in sys.argv or 'preview' in sys.argv:run('look')
