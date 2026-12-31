# SPDX-License-Identifier: MIT
# Separate geometric check of the closest inner triangle to each outer face centre.
import bpy, json, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from pathlib import Path
mesh=bpy.data.objects['P05_Silk'].data
W=640
D=len(mesh.vertices)//(2*W)
assert D==91 and len(mesh.polygons)==2*W*D
v=[p.co*1000 for p in mesh.vertices]
inner=[tuple(t.vertices) for t in mesh.loop_triangles if D*W <= t.polygon_index < (2*D-1)*W]
tree=BVHTree.FromPolygons(v,inner,all_triangles=True)
values=[]
for f in mesh.polygons:
    if f.index>=(D-1)*W:break
    q=f.center*1000;h=tree.find_nearest(q);values.append(h[3])
values.sort();summary={'unit':'mm','method':'P05 exterior quad centres to closest interior triangle, excluding annular ends','samples':len(values),'min':values[0],'p05':values[int(.05*len(values))],'median':values[len(values)//2],'p95':values[int(.95*len(values))],'max':values[-1]}
values=[]
for tri in mesh.loop_triangles:
    if tri.polygon_index >= (D-1)*W:continue
    a,b,c=[v[k] for k in tri.vertices];values.append(tree.find_nearest((a+b+c)/3)[3])
values.sort();summary['triangle_centres']={'samples':len(values),'min':values[0],'median':values[len(values)//2],'max':values[-1]}
print(summary);Path('output/thickness.json').write_text(json.dumps(summary,indent=2))
