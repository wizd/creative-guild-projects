"""Portable release builder. From the release directory: python -I src/rebuild.py build [size=54]. MIT."""
from pathlib import Path
import sys, runpy, json, subprocess
import cadquery as cq
import numpy as np
import trimesh

here=Path(__file__).resolve().parent
root=Path(sys.argv[1] if len(sys.argv)>1 else 'build').resolve()
if root.exists() and any(root.iterdir()): raise SystemExit('Choose an empty output directory')
(root/'parts').mkdir(parents=True,exist_ok=True)
(root/'renders').mkdir(exist_ok=True)
model=runpy.run_path(str(here/'model.py'))
params=model['PARAMS'].copy()
for override in sys.argv[2:]:
    k,v=override.split('=',1)
    if k not in params: raise KeyError(k)
    params[k]=json.loads(v)
(root/'params.json').write_text(json.dumps(params,indent=2)+'\n')
scene=trimesh.Scene()
for name,spec in model['build'](params).items():
    shape=spec['shape'].val(); assert shape.isValid(),name
    stem=root/'parts'/name
    cq.exporters.export(shape,str(stem.with_suffix('.step')))
    points,faces=shape.tessellate(.02,.1)
    mesh=trimesh.Trimesh([pt.toTuple() for pt in points],faces)
    assert mesh.is_volume,name
    rgb=bytes.fromhex(spec['color'].lstrip('#'))
    view=mesh.copy();view.visual.face_colors=[*rgb,255]
    view.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    scene.add_geometry(view,geom_name=name,node_name=name)
    rot=spec.get('print_rotate',[0,0,0]);mesh.apply_transform(trimesh.transformations.euler_matrix(*np.deg2rad(rot)))
    mesh.apply_translation([-mesh.bounds[:,0].mean(),-mesh.bounds[:,1].mean(),-mesh.bounds[0,2]])
    mesh.export(stem.with_suffix('.stl'))
scene.export(root/'assembly.glb')
for script in ['pack.py','verify.py']:
    subprocess.run([sys.executable,'-I',str(here/script),str(root)],check=True)
