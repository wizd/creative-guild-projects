# SPDX-License-Identifier: MIT
# blender -b 01_parts.blend -P inspect_parts.py -- results.json
import bpy, bmesh, sys, json, math, itertools
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
parts={o.name[:3]:o for o in bpy.context.scene.objects if o.type=='MESH'}
def geom(o,dy=0):
    v=[Vector(tuple(round(q*1000,4) for q in o.matrix_world@p.co))+Vector((0,dy,0)) for p in o.data.vertices]; t=[tuple(f.vertices) for f in o.data.polygons];return v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
data={k:geom(o) for k,o in parts.items()};stats={};problem=False
for k,(v,t,b) in sorted(data.items()):
    hits=[(x,y) for x,y in b.overlap(b) if x<y and not set(t[x]).intersection(t[y])];o=parts[k]
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update();vol=bm.calc_volume(signed=True)*1e9
    nm=sum(not e.is_manifold for e in bm.edges);bad=sum(not e.is_contiguous for e in bm.edges)
    up=Vector((0,1,0) if k[0]=='C' else (0,-1,0) if k[0]=='D' else (0,0,1))
    bottom=min(p.dot(up) for p in v);sv=[]
    for p,f in zip(o.data.polygons,t):
        if p.normal.dot(up)<-0.708 and max(v[i].dot(up) for i in f)>bottom+.01:sv.append([p.area*1e6,list((o.matrix_world@p.center)*1000)])
    if nm or bad or hits or vol<=0:problem=True
    stats[k]=dict(name=o.name,dimensions=[round(d*1000,3) for d in o.dimensions],vertices=len(v),triangles=len(t),volume_mm3=round(vol,2),non_manifold=nm,inconsistent=bad,self_hits=len(hits),below_45_mm2=round(sum(h[0] for h in sv),2),materials=[m.name[:2] for m in o.data.materials]);bm.free()
    print(k,stats[k],sorted(sv,reverse=True)[:1],hits[:3])
# Contact surfaces are coplanar by construction. Classify triangle pairs with
# strict plane straddling in both directions, excluding tangent/coplanar contact.
def cuts(a,b):
    def across(points,plane):
        x,y,z=plane;n=(y-x).cross(z-x).normalized();d=[(p-x).dot(n) for p in points];return min(d)<-.00025 and max(d)>.00025
    count=0
    for i,j in a[2].overlap(b[2]):
        u=[a[0][n] for n in a[1][i]];w=[b[0][n] for n in b[1][j]]
        if across(u,w) and across(w,u):
            if not count:print('cross',u,w)
            count+=1
    return count
issues={}
for u,w in itertools.combinations(sorted(parts),2):
    h=cuts(data[u],data[w]);
    if h:issues[u+'-'+w]=h
for k in ('D01','D02'):
    for mm in range(1,19):
        a=geom(parts[k],mm)
        for other,b in data.items():
            if other==k:continue
            h=cuts(a,b)
            if h:issues[k+'-'+other+'@'+str(mm)]=h
print('crossings',issues)
result={'parts':stats,'strict_crossings':issues,'pass':not problem and not issues}
Path(sys.argv[-1]).write_text(json.dumps(result,indent=2,ensure_ascii=False))
assert result['pass']
