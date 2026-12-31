# Pairwise surface-crossing check on nominal parts, in mm. Excludes shared axial end planes.
import bpy,numpy as np,math,json,os,sys,itertools
from mathutils.bvhtree import BVHTree
from pathlib import Path
out=Path(__file__).resolve().parent.parent;sc=bpy.context.scene;sc.frame_set(1)
obs=[o for o in sc.objects if o.type=='MESH' and o.name!='Backdrop'];names={o.name.split('_')[0]:o for o in obs}
parts={}
for k,o in names.items():
 v=np.array([tuple(p.co) for p in o.data.vertices])*1000;f=[tuple(t.vertices) for t in o.data.loop_triangles];parts[k]=v,f
pins=[('05','06',112),('22','23',72),('28','29',216),('29','30',216),('24','25',288),('35','36',252)]
def geom(k):
 o=names[k];v,f=parts[k];mw=np.array(o.matrix_world);w=v@mw[:3,:3].T+mw[:3,3]*1000
 return w,w.min(0),w.max(0),f
def bv(t):return BVHTree.FromPolygons(t[0].tolist(),t[3],all_triangles=True)
def set_turn(r):
 # Inverse of the shared smooth start/stop (3t² - 2t³).
 t=1+144*(.5-math.sin(math.asin(1-2*r)/3));sc.frame_set(int(t),subframe=t%1)
 assert abs(bpy.data.objects['Year +1'].rotation_euler.z-math.tau*r)<.00001
for a,b,ratio in pins:
 for i in range(41):
  set_turn(i/(40*ratio));ix=bv(geom(a)).overlap(bv(geom(b)));assert not ix,(a,b,i,len(ix))
 print('PASS mesh',a,b,flush=True)
coll={};ext=[]
for i in range(48):
 set_turn(i/48);g={k:geom(k) for k in parts};trees={};ext.append((np.min([p[1] for p in g.values()],axis=0),np.max([p[2] for p in g.values()],axis=0)))
 for a,b in itertools.combinations(parts,2):
  u,v=g[a],g[b];d=np.minimum(u[2],v[2])-np.maximum(u[1],v[1]);
  if np.min(d)<.0005 or (a,b) in coll:continue
  for k in (a,b):
   if k not in trees:trees[k]=bv(g[k])
  ix=trees[a].overlap(trees[b])
  if ix:
   # Classify possible contacts at actual horizontal load-bearing steps
   h=[]
   for j,l in ix:
    z=u[0][list(u[3][j]),2];zz=v[0][list(v[3][l]),2]
    if min(max(z),max(zz))-max(min(z),min(zz))>.0005:h.append((j,l))
   coll[(a,b)]=[i,len(ix),len(h)]
lo,hi=ext[0];print('frame 1',lo,hi,hi-lo);print('sweep',np.min(ext,axis=(0,1)),np.max(ext,axis=(0,1)));print('Contacts [sample,pairs,non-planar candidates]',coll)
(out.parent/'work'/'sweep.json').write_text(json.dumps({'steps':48,'start_mm':[lo.tolist(),hi.tolist()],'sweep_limits_mm':[np.min(ext,axis=(0,1)).tolist(),np.max(ext,axis=(0,1)).tolist()],'pairs':{f'{a}+{b}':c for (a,b),c in coll.items()}},indent=2))
