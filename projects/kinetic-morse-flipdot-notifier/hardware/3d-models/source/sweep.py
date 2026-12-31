import bpy,json,numpy as np,math,os
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;s.frame_set(119);s.view_layers[0].update();O=bpy.data.objects
p=lambda o:np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])*1000
obs=[o for o in s.objects if o.type=='MESH' and o.users_collection[0].name[:2] in ['01','03','04','05'] and not o.name.startswith('Trimmed')]
vv=[];tt=[]
for o in obs:
 o.data.calc_loop_triangles();n=len(vv);tt.extend(tuple(i+n for i in t.vertices) for t in o.data.loop_triangles);vv.extend(p(o).tolist())
B=BVHTree.FromPolygons(vv,tt,all_triangles=True);tot=0;lim=[]
for o in sorted([o for o in s.objects if o.name.startswith('B0')],key=lambda o:o.name):
 o.data.calc_loop_triangles();tri=[tuple(f.vertices) for f in o.data.loop_triangles];a=p(o);org=np.array(o.location)*1000;v=a-org;rad=np.max(np.linalg.norm(v[:,:2],axis=1));lim.append([o.name,round(rad,5),round(11.3-np.max(np.linalg.norm(v,axis=1)),5),round(11.9-rad,5),round(rad-7.1,5),round(25-2*rad,5)])
 for deg in range(181):
  t=math.radians(deg);u=np.cos(t);w=np.sin(t);xyz=v@np.array([[u,w,0],[-w,u,0],[0,0,1]])+org;A=BVHTree.FromPolygons(xyz.tolist(),tri,all_triangles=True);assert not A.overlap(B),(o.name,deg);tot+=1
print('SWEEP',tot,lim);Path('work/sweep.json').write_text(json.dumps({'positions':tot,'hits':0,'limits':lim},indent=2))
