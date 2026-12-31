"""Portable CadQuery exporter. Usage: python -I src/export.py NEW_DIR [overrides.json]."""
import json, runpy, sys
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm

here=Path(__file__).resolve().parent
model=runpy.run_path(str(here/'model.py'))
p=model['PARAMS'].copy()
if len(sys.argv)>2:
    edits=json.loads(Path(sys.argv[2]).read_text())
    if set(edits)-set(p): raise ValueError('Unknown dimension in overrides')
    p.update(edits)
root=Path(sys.argv[1]).resolve()
root.mkdir(parents=True,exist_ok=False)
for d in ('src','parts','plates','checks','renders'): (root/d).mkdir()
(root/'src/params.json').write_text(json.dumps(p,indent=2)+'\n')
assembled=tm.Scene(); plate=tm.Scene(); cursor=0
for name,item in model['build'](p).items():
    shape=item['shape'].val()
    assert shape.isValid() and len(shape.Solids())==1
    cq.exporters.export(shape,str(root/'parts'/f'{name}.step'))
    v,f=shape.tessellate(.02,.09)
    mesh=tm.Trimesh([pt.toTuple() for pt in v],f)
    assert mesh.is_volume
    view=mesh.copy().apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    view.visual.face_colors=[*bytes.fromhex(item['color'][1:]),255]
    assembled.add_geometry(view,node_name=name,geom_name=name)
    mesh.apply_transform(tm.transformations.euler_matrix(*np.radians(item['print_rotate'])))
    center=mesh.bounds.mean(axis=0); mesh.apply_translation((-center[0],-center[1],-mesh.bounds[0,2]))
    mesh.export(root/'parts'/f'{name}.stl')
    mesh.apply_translation([cursor-mesh.bounds[0,0],-mesh.bounds[0,1],0]);cursor=mesh.bounds[1,0]+10
    plate.add_geometry(mesh,node_name=name,geom_name=name)
assembled.export(root/'assembly.glb'); plate.export(root/'parts.3mf')
sys.argv=[str(here/'verify.py'),str(root)]
runpy.run_path(sys.argv[0],run_name='__main__')
