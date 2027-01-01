# MIT • Discrete collision checks. Work on original part solids in mm, not cosmetic bevels.
import bpy,sys,math,json,itertools
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'source'));import inspect_mesh as qa
objects={};parts={};raw={};tests={}
for o in bpy.context.scene.objects:
 g=o.users_collection[0].name[:2];n=o.name;objects[n]=g;m=o.data;raw[n]=np.array([tuple((o.matrix_world@p.co)*1000) for p in m.vertices]);parts[n]=np.array([t.vertices[:] for t in m.loop_triangles])
def check(title,pts,group):
 meshes={k:qa.mesh(v,parts[k]) for k,v in pts.items()};pairs=[];count=0
 for a,b in itertools.combinations(meshes,2):
  if group[a]==group[b]:continue
  count+=1;hit=qa.test(meshes[a],meshes[b]);
  if hit:pairs.append([a,b,len(hit)])
 tests[title]={'pairs':count,'crossings':pairs};print(title,pairs)
def turn(p,xy,t,axes=(0,2)):
 t=math.radians(t);m=np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]]);q=p.copy();q[:,axes]=(q[:,axes]-xy)@m+xy;return q
for gap in (130,174,230):
 pts={};g={}
 for k,v in raw.items():
  if objects[k]=='09':continue
  g[k]='stand';pts[k]=v
  if objects[k]=='10':
   q=v[:,[2,0,1]]+[162,-16,33];pts[k]=q;g[k]='fixed'
   if k.startswith('Extension spring'):
    q[:,2]=264+(q[:,2]-264)+np.clip((q[:,2]-264)/85,-1,1)*(gap-174)/2;g[k]='springs'
   elif k.startswith(('P15','Ledge','Jaw backing','Fence','Anchor M3','Stop M3','Hook bearing','Spring anchor')):
    sign=np.sign(q[:,2].mean()-264);q[:,2]+=sign*(gap-174)/2;g[k]=str(sign)
 check('tablet_'+str(gap),pts,g)
for t in (-12,12):
 pts={};g={}
 for k,v in raw.items():
  if objects[k]=='10':continue
  move=objects[k]=='09' or (objects[k]=='03' and not k.startswith('Index • spring ball')) or k.startswith('Index • spring ball');g[k]=move;pts[k]=turn(v,[101,264],t) if move else v
 check('pitch_'+str(t),pts,g)
for t in (45,55,70):
 pts={};g={};L=math.hypot(96,134);d=np.array([L*math.cos(math.radians(t))-96,0,L*math.sin(math.radians(t))-134]);dangle=t-math.degrees(math.atan2(134,96))
 for k,v in raw.items():
  c=objects[k]
  if c=='10':continue
  pts[k]=v;g[k]='foot'
  if c in ('03','06','07','08','09') or k.startswith('P06'):pts[k]=v+d;g[k]='head'
  if k.startswith(('P07','P08','Silk')):
   a=k.startswith('P07') or (k.startswith('Silk') and v[:,0].mean()<-20);pts[k]=turn(v,[-69,113] if a else [-17,80],dangle);g[k]='arm'+str(a)
 check('lift_'+str(t),pts,g)
for t in range(0,360,30):
 pts={};g={}
 for k,v in raw.items():
  c=objects[k]
  if c=='10':continue
  move=c=='09' or (c=='03' and not k.startswith(('P09','Acetal','Roll','Index •','M6 detent')))
  if k.startswith(('Roll lock','Roll axle','Roll cap')):move=True
  g[k]=move;pts[k]=turn(v,[0,264],t,(1,2)) if move else v
  if k.startswith('Index •') and t%90:pts[k]=v-[1.65,0,0]
 check('roll_'+str(t),pts,g)
(root/'checks'/'poses.json').write_text(json.dumps(tests,indent=2))
