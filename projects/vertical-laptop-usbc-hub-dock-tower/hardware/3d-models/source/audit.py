# SPDX-License-Identifier: MIT
# blender -b output/scene.blend -P audit.py (no save, fresh process)
import bpy,json,struct,math,csv,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from pathlib import Path
O=Path('output');out=O/'checks';s=bpy.context.scene;objects={};views={};report={}
def mesh(o):
 o.data.calc_loop_triangles();p=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices])*1000;f=np.array([t.vertices[:] for t in o.data.loop_triangles]);return p,f

def dims(geo):
 pts=np.vstack(list(geo));return np.round(np.ptp(pts,axis=0),5).tolist()
for coll in s.collection.children:coll.hide_viewport=False
bpy.context.view_layer.update()
for o in s.objects:
 if o.type!='MESH' or int(o.users_collection[0].name[:2])>5 or o.name.startswith('Transfer'):continue
 p,f=mesh(o);objects[o.name]=p;views[o.name]=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True),p[f].mean(1)
report['scene_meshes']=sum(o.type=='MESH' for o in s.objects);report['unpacked_links']=[str(f) for f in bpy.utils.blend_paths(absolute=True,packed=False) if f];report['materials']=len(bpy.data.materials);report['body_dimensions_mm']=dims(p for n,p in objects.items() if int(s.objects[n].users_collection[0].name[:2])<=4)
# Check actual bearing points of the four set screws by ray casting the deck.
tray=views['A2_Track_deck'][0];runs=[]
for n,m0,sg,pad,stationary in [('C1',17,-1,'T3_C1Lb','T3_C2La'),('C3',21,1,'T3_C3La','T3_C2Lb')]:
 gap=(objects[pad][:,1].min()-objects[stationary][:,1].max()) if sg==1 else (objects[stationary][:,1].min()-objects[pad][:,1].max())
 for want in range(10,27):
  dy=sg*(want-m0);g=gap+sg*dy;assert abs(g-want)<.001;ds=[]
  for hand in ['L','R']:
   tip=objects[n+'_M4_'+hand];center=(tip.min(0)+tip.max(0))/2;center[1]+=dy
   for direction in range(16):
    a=math.pi*direction/8;v=tray.ray_cast((center[0]+1.98*math.cos(a),center[1]+1.98*math.sin(a),36),(0,0,-1),10)[0];assert v is not None and abs(v.z-29)<.001;ds.append(round(v.z,5))
  dial=objects[n+'_Dial_R'][:,1]+dy;assert dial.min()>=-59 and dial.max()<=59
  runs.append([n,want,round(g,5),dy,min(ds),max(ds),round(dial.min(),4),round(dial.max(),4)])
with open(out/'travel.csv','w') as h:csv.writer(h).writerows([['blade','requested_mm','pad_gap_mm','delta_y_mm','tip_seat_z_min','tip_seat_z_max','knob_y_min','knob_y_max']]+runs)
# Interior sampling between different parts. A narrow tolerance excludes tangency.
# Check the standard setting with reference devices, then both travel extremes unloaded.
direction=Vector((.73,.313,.661)).normalized()
def interior(tree,point):
 n=tree.find_nearest(point)
 if not n[0] or n[3]<.015:return False
 if not odd(tree,point,direction):return False
 return odd(tree,point,Vector((.22,-.94,.17)).normalized()) or odd(tree,point,Vector((-.583,.42,-.76)).normalized())
def odd(tree,point,direction):
 hits=0;p=Vector(point)
 for j in range(128):
  v=tree.ray_cast(p,direction)[0]
  if v is None:break
  hits+=1;p=v+direction*.0005
 return hits%2==1
for mode in ['nominal',10,26]:
 probes=0;bad=[];points={};boxes={};shifts={}
 for n,p in objects.items():
  live=n.startswith(('C1','C3','T3_C1','T3_C3'));dy=0
  if mode!='nominal':
   if n.startswith('Laptop'):continue
   if live:dy=17-mode if 'C1' in n else mode-21
  vec=np.array([0,dy,0]);shifts[n]=vec;points[n]=np.vstack((p,views[n][1]))+vec;boxes[n]=p.min(0)+vec,p.max(0)+vec
 for n,p in points.items():
  lo,hi=boxes[n]
  for q,(a,b) in boxes.items():
   if n==q or (mode!='nominal' and np.array_equal(shifts[n],shifts[q])):continue
   if np.any(np.minimum(hi,b)-np.maximum(lo,a)<.015):continue
   region=p[((p>a+.012)&(p<b-.012)).all(axis=1)]-shifts[q];probes+=len(region)
   for pt in region:
    if interior(views[q][0],pt):bad.append([n,q,pt.round(4).tolist()]);break
 report[str(mode)]={'samples':probes,'interior_pairs':bad};print(mode,probes,len(bad),bad[:12])
# A 16 mm straight plug and a 32 mm first bend at the local hub exit.
report['plug_boxes_mm']={n:[p.min(0).round(4).tolist(),p.max(0).round(4).tolist()] for n,p in objects.items() if n.startswith('Cable_plug')}
with open(O/'model.glb','rb') as fp:
 magic,v,l,k,typ=struct.unpack('<4s4I',fp.read(20));assert magic==b'glTF' and v==2 and l==(O/'model.glb').stat().st_size;j=json.loads(fp.read(k));report['glb']={'meshes':len(j['meshes']),'materials':len(j['materials']),'triangles':sum(j['accessors'][m['indices']]['count']//3 for x in j['meshes'] for m in x['primitives'])}
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(O/'model.glb'));bpy.context.view_layer.update();report['glb']['roundtrip_mm']=dims(mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH');print(report['glb']);assert np.max(np.abs(np.array(report['glb']['roundtrip_mm'])-[186,118,88]))<.001
(out/'fit.json').write_text(json.dumps(report,indent=2));assert not any(report[str(m)]['interior_pairs'] for m in ('nominal',10,26))
