# MIT 2026 Creative Guild Contributors | Nominal, unloaded rigid geometry samples
import bpy,math,sys,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=bpy.context.scene;O=bpy.data.objects

def mesh(name):
    o=next(o for o in s.objects if o.name.startswith(name));me=o.data;me.calc_loop_triangles();return [v.co*1000 for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles]

def bvh(m,M=Matrix.Identity(4)):
    v,f=m;return BVHTree.FromPolygons([M@x for x in v],f,all_triangles=True)

def around(a,x=0,y=0):
    return Matrix.Translation((x,y,0))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((-x,-y,0))
wheel=bvh(mesh('P12'));tp=mesh('P11');rp=mesh('P14');rack=mesh('P16');rail=bvh(mesh('P15'));N=181;hits={k:[] for k in ['theta_mesh','rho_mesh','linear_guide']}
for i in range(N):
    d=i/(N-1);ang=d*math.tau/172;r=88*d
    if wheel.overlap(bvh(tp,around(-ang)@around(-ang*172/20,96.25))):hits['theta_mesh'].append(i)
    car=bvh(rack,Matrix.Translation((r,0,0)))
    if car.overlap(bvh(rp,around(r/12,0,22.2))):hits['rho_mesh'].append(i)
    if car.overlap(rail):hits['linear_guide'].append(i)
print('SWEEP',N,{k:len(v) for k,v in hits.items()},[v[:5] for v in hits.values()]);json.dump(dict(samples=N,hit_indices=hits),open(Path(__file__).resolve().parents[2]/'work/sweep.json','w'))
