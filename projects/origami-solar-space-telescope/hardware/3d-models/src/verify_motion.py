"""Round-trip the actual delivery file through Blender, measuring transformed vertices."""
from pathlib import Path
import bpy, math, json
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path('output/model.glb').resolve()))
scene=bpy.context.scene;fps=scene.render.fps/scene.render.fps_base;objs=[o for o in scene.objects if o.type=='MESH']
wings=sorted((o for o in scene.objects if o.name.startswith('Fold ')),key=lambda o:o.name);assert len(wings)==2
assert sum(o.name.startswith('P9.') for o in objs)==18
assert len(bpy.data.actions)>=1
def measure(t):
    scene.frame_set(round(fps*t));bpy.context.view_layer.update()
    return {o.name:[o.matrix_world@v.co for v in o.data.vertices] for o in objs}
a=measure(0);b=measure(3);angle=[round(math.degrees(o.matrix_world.to_quaternion().angle),3) for o in wings];c=measure(6)
def diff(x,y,n):return max((a-b).length*1000 for a,b in zip(x[n],y[n]))
fold=[o.name for o in objs if o.parent in wings];assert len(fold)==10
moving=[n for n in a if diff(a,b,n)>.01];assert sorted(fold)==sorted(moving)
err=max(diff(a,c,n) for n in a);assert err<.001 and all(abs(t-12)<.02 for t in angle)
pts=[v for vv in a.values() for v in vv];sz=[round((max(v[i] for v in pts)-min(v[i] for v in pts))*1000,3) for i in [1,0,2]]
assert all(abs(u-v)<.01 for u,v in zip(sz,[209.589,144.844,135]))
r=dict(mesh_nodes=len(objs),mirror_tiles=18,segments_moving=6,moving_nodes=len(moving),time_s=[0,3,6],peak_degrees=angle,return_error_mm=err,size_LWH_mm=sz)
Path('work/motion_check.json').write_text(json.dumps(r,indent=2));print('Motion test:',r)
