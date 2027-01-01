# Copyright 2026 Creative Guild Contributors. MIT. Run on 01_assembly.blend
import bpy,bmesh,sys,json,itertools
from pathlib import Path
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
root=Path(sys.argv[sys.argv.index('--')+1]).resolve();out=root/'validation';out.mkdir(exist_ok=True)
objs=sorted([o for o in bpy.context.scene.objects if o.type=='MESH' and o.name[0] in 'ABCDET'],key=lambda o:o.name)
report={};bounds={};pairs=[];fail=[]
for o in objs:
    o.hide_set(False);me=o.data;me.transform(Matrix.Scale(1000,4));me.update();bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    vs=[v.co for v in me.vertices];ft=[tuple(p.vertices) for p in me.polygons];fs=[set(f) for f in ft];tree=BVHTree.FromPolygons(vs,ft,all_triangles=True,epsilon=0)
    overlaps=[(i,j) for i,j in tree.overlap(tree) if i<j and not fs[i]&fs[j]]
    bb=[(min(v[k] for v in vs),max(v[k] for v in vs)) for k in range(3)];bounds[o.name]=bb
    row=dict(tris=len(ft),vertices=len(vs),bounds_mm=bb,volume_mm3=bm.calc_volume(signed=True),smallest_area_mm2=min(f.calc_area() for f in bm.faces),nonmanifold_edges=sum(not e.is_manifold for e in bm.edges),winding_errors=sum(not e.is_contiguous for e in bm.edges),nonmanifold_vertices=sum(not v.is_manifold for v in bm.verts),self_intersections=len(overlaps),materials=[m.name if m else 'null' for m in o.data.materials]);bm.free();report[o.name]=row
    if row['volume_mm3']<=0 or min(row['smallest_area_mm2'],1)<=0 or any(row[k] for k in ['nonmanifold_edges','winding_errors','nonmanifold_vertices','self_intersections']):print('INVALID',o.name,row,overlaps[:3]);fail.append(o.name)
bpy.context.view_layer.update()
for a,b in itertools.combinations(objs,2):
    if a.name[0]==b.name[0]=='T':continue
    ba,bb=[bounds[o.name] for o in (a,b)]
    if min(min(x[1],y[1])-max(x[0],y[0]) for x,y in zip(ba,bb))<.001:continue
    sm=min((a,b),key=lambda o:len(o.data.polygons));other=a if sm==b else b
    mod=sm.modifiers.new('Common volume','BOOLEAN');mod.operation='INTERSECT';mod.solver='MANIFOLD';mod.object=other
    ev=sm.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();bm=bmesh.new();bm.from_mesh(me);volume=bm.calc_volume();bm.free();ev.to_mesh_clear();sm.modifiers.remove(mod)
    pairs.append([a.name,b.name,round(volume,7)])
    if volume>.001:print('CLASH',pairs[-1]);fail.append([a.name,b.name])
(out/'geometry.json').write_text(json.dumps(dict(parts=report,intersections_mm3=pairs,failures=fail),indent=2));print('SOLIDS',len(objs),'in-depth tests',len(pairs),'FAIL',len(fail));assert not fail
