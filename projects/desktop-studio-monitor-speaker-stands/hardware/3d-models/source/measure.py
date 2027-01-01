# SPDX-License-Identifier: MIT
# Blender -b product.blend -P measure.py -- target.json
import bpy,sys,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
from math import sin,cos,radians
S,C=sin(radians(15)),cos(radians(15));normal=Vector((0,S,C))
def local(o):return [v.co*1000 for v in o.data.vertices]
def tree(o):return BVHTree.FromPolygons(local(o),[p.vertices[:] for p in o.data.polygons],all_triangles=True)
def test(n):
    objs=[b for b in bpy.context.scene.objects if b.name.startswith(n+'.')];points=[v for b in objs for v in local(b)]
    bounds=[(min(v[i] for v in points),max(v[i] for v in points)) for i in range(3)];dims=[b-a for a,b in bounds]
    assert all(abs(q-r)<.0001 for q,r in zip(dims,[115,155,82]));assert abs(bounds[2][0])<.0001
    frame=tree(bpy.data.objects[n+'.Frame']);gaps=[];heights=[];angles=[]
    for side in ('L','R'):
        for name in ('Deck','Foot'):
            top=name=='Deck';o=bpy.data.objects[n+'.'+name+'.'+side];d=normal if top else Vector((0,0,-1));p=local(o);a=min(v.dot(d) for v in p);b=max(v.dot(d) for v in p)
            assert abs(b-a-4.6)<1e-4
            base=[v for v in p if abs(v.dot(d)-a)<.00004];assert len(base)>=12
            for v in base:
                hit,nn,idx,dis=frame.ray_cast(v+d*3,-d,6);assert hit is not None and nn.dot(d)>.99999;gaps.append(abs(dis-3))
            if top:
                t=[v for v in p if abs(v.dot(d)-b)<.00004];lo=min(t,key=lambda v:v.y);hi=max(t,key=lambda v:v.y)
                slope=(lo.z-hi.z)/(hi.y-lo.y);angles.append(math.degrees(math.atan(slope)));heights.append(hi.z+(hi.y-50)*slope)
    assert max(gaps)<.0001 and max(abs(a-15) for a in angles)<.0001
    assert max(abs(a-45) for a in heights)<.0001
    # Proposed clear storage envelope x +/- 50, y -70 to 20, z 11 to 36
    clearance=[]
    for x in range(-50,51):
        for y in range(-70,21):
            pt,_,_,dist=frame.ray_cast(Vector((x,y,11.05)),Vector((0,0,1)))
            if pt is not None:clearance.append(pt.z-11)
    assert min(clearance)>25
    return dict(size_mm=dims,zmin=bounds[2][0],angle_deg=angles,extrapolated_z_at_y50_mm=heights,max_seat_gap_mm=max(gaps),seat_samples=len(gaps),min_storage_height_mm=min(clearance),storage_grid_mm=1,storage_rays=101*91)
result={n:test(n) for n in 'AB'};print(result);Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(result,indent=2))
