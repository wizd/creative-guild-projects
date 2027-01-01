"""Standalone alternative to cad run for this model. MIT, Creative Guild Contributors."""
from pathlib import Path
import json, subprocess, sys
import numpy as np
import trimesh as tr
import cadquery as cq
from model import PARAMS, build

root=Path(sys.argv[1] if len(sys.argv)>1 else 'rebuilt')
if root.exists() and any(root.iterdir()): raise SystemExit('Choose a new or empty build directory.')
(root/'parts').mkdir(exist_ok=True,parents=True)
params=dict(PARAMS)
if len(sys.argv)>2:
    changes=json.loads(Path(sys.argv[2]).read_text())
    if changes.keys()-params.keys():raise ValueError('Unknown parameter')
    params.update(changes)
scene=tr.Scene(); metadata={}
for name,spec in build(params).items():
    body=spec['shape'].val(); assert body.isValid() and len(body.Solids())==1
    cq.exporters.export(body,str(root/'parts'/(name+'.step')))
    points,indices=body.tessellate(.01,.1)
    m=tr.Trimesh([v.toTuple() for v in points],indices)
    assert m.is_volume and m.body_count==1, name
    on_bed=m.copy().apply_transform(tr.transformations.euler_matrix(*np.deg2rad(spec['print_rotate'])))
    origin=on_bed.bounds.mean(axis=0); origin[2]=on_bed.bounds[0,2]
    on_bed.apply_translation(-origin).export(root/'parts'/(name+'.stl'))
    m.apply_transform(tr.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    rgba=list(bytes.fromhex(spec['color'][1:]))+[255]
    m.visual=tr.visual.TextureVisuals(material=tr.visual.material.PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=0.,roughnessFactor=.6))
    scene.add_geometry(m,geom_name=name,node_name=name)
    metadata[name]=dict(color=spec['color'])
scene.export(root/'assembly.glb')
(root/'params.json').write_text(json.dumps(params,indent=2))
(root/'result.json').write_text(json.dumps({'parts':metadata},indent=2))
if params==PARAMS:
    subprocess.run([sys.executable,str(Path(__file__).with_name('validate.py')),str(root),str(root)],check=True)
else:print('Custom parameters: generated STEP/STL/GLB only. Revalidate fit and print orientation before manufacturing.')
