# MIT | Run in the delivered scene.blend. Continuous envelope checks in mm, independent of playback fps.
import bpy,math,json
from mathutils import Vector
from pathlib import Path
from mathutils.bvhtree import BVHTree
out=Path(__file__).resolve().parents[1];s=bpy.context.scene;s.frame_set(1);obs=bpy.data.objects
p=lambda o:[1000*(o.matrix_world@v.co) for v in o.data.vertices]
X=lambda o:[v.x for v in p(obs[o])];Z=lambda o:[v.z for v in p(obs[o])]
vanes=sorted([o for o in s.objects if o.name.startswith('Vane_')],key=lambda o:o.name)
def dist(v):return math.hypot(v.y,v.z-129)
assert len(vanes)==18
index=[];self_hits={}
for o in s.objects:
    if o.type!='MESH' or o.name=='Stage':continue
    o.data.calc_loop_triangles();f=[tuple(t.vertices) for t in o.data.loop_triangles];tree=BVHTree.FromPolygons(p(o),f,all_triangles=True);hits=[(a,b) for a,b in tree.overlap(tree) if a<b and set(f[a]).isdisjoint(f[b])];
    if hits:self_hits[o.name]=len(hits)
for i,o in enumerate(vanes):
    pts=p(o);key=[v for v in pts if abs(math.hypot(v.y-7,v.z-129)-1.125)<.0001];assert len(key)==80
    index.append(dict(leaf=i+1,angle=o['phase_deg'],pin_center_error_mm=round(math.hypot(sum(v.y for v in key)/80-7,sum(v.z for v in key)/80-129),7)))
    assert o['phase_deg']==20*i
blade_gap=min(min(X(b.name))-max(v.x for v in p(a) if dist(v)>10.1) for a,b in zip(vanes,vanes[1:]))
rad=max(dist(v) for o in vanes for v in p(o));r=max(math.hypot(v.y,v.z-59) for v in p(obs['Flywheel']));clearances={'wing_above_deck':129-rad-max(Z('Deck')),'wing_left_upright':min(X(vanes[0].name))-max(X('Bridge_L')),'wing_right_upright_conservative':min(X('Bridge_R'))-max(X(vanes[-1].name)),'adjacent_excluding_hubs':blade_gap,'flywheel_above_deck':59-r-max(Z('Deck')),'crank_head_to_belt':min(X('Handle_head'))-max(X('Round_belt')),'trim_head_to_belt':min(X('Trim_head'))-max(X('Round_belt')),'wheel_to_bridge':min(X('Flywheel'))-max(X('Bridge_R'))}
assert min(clearances.values())>.6
report=dict(pin=index,gap_mm={k:round(v,4) for k,v in clearances.items()},self_intersections=self_hits);print(report);(out/'validation').mkdir(exist_ok=True);(out/'validation/sweep.json').write_text(json.dumps(report,indent=2))
