"""Discrete kinematic shell checks in mm. No switch or force model."""
import bpy,math,json,pathlib,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=lambda degrees,axis:Matrix.Rotation(math.radians(degrees),4,axis)
T=Matrix.Translation
P={o.name:o for o in bpy.context.scene.objects if o.get('manufacture')=='print'}
def bvh(o,m):return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons],all_triangles=True)
static={k:bvh(o,Matrix.Identity(4)) for k,o in P.items()};log=[]
for k,o in P.items():
 transforms=[]
 if k.startswith(('05_','06_')):transforms=[T((0,0,-d)) for d in [.15,.3,.45]]
 if k.startswith('07_'):transforms=[T((0,0,d)) for d in [.15,.3,.45]]
 if k=='09_Power':transforms=[T((0,-d,0)) for d in [.15,.3,.45]]
 if k=='08_Volume':transforms=[T((-16,47,0))@R(i,'Z')@T((16,-47,0)) for i in range(10)]
 if k=='04_DPad':transforms=[T((-18.5,-19.45,13.8-.25))@R(i,ax)@T((18.5,19.45,-13.8)) for ax in 'XY' for i in (1,-1)]
 for index,m in enumerate(transforms):
  test=bvh(o,m);hits=[n for n,v in static.items() if n!=k and v.overlap(test)];log.append(dict(part=k,pose=index,collides=hits))
  if hits:print('Surface contact',k,index,hits)
a=static['03_Bezel'];dist=[]
for d in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)]:dist.append(a.ray_cast((0,21.5,19),d)[3])
report={'scope':'printed parts only, discrete BVH surface overlap. No switches, flex, force or wear model.','key_press_mm':[.15,.3,.45],'wheel_deg':list(range(10)),'dpad':'0.25 mm compliance translation with +1/-1 degree X or Y tilt','tests':log,'rays_ztop19':dist,'window_wh_mm':[sum(dist[:2]),sum(dist[2:])]};print(len(log),dist,report['window_wh_mm']);json.dump(report,open(pathlib.Path('output/qa/travel.json'),'w'),indent=2)
