# SPDX-License-Identifier: MIT
"""Standalone build without the optional cad CLI. Use a new output folder."""
from pathlib import Path
import sys,json,runpy
import numpy as np
import cadquery as cq
import trimesh as tm
import fit,plates,interface,model


def main(root,params):
    root.mkdir(parents=True,exist_ok=False)
    for folder in ['src','parts','reference','renders']:(root/folder).mkdir()
    (root/'src/params.json').write_text(json.dumps(params,indent=2))
    scene=tm.Scene()
    for key,item in model.build(params).items():
        solid=item['shape'].val(); assert solid.isValid()
        pts,tris=solid.tessellate(.01,.1)
        mesh=tm.Trimesh([p.toTuple() for p in pts],tris)
        assert mesh.is_volume and mesh.body_count==1
        cq.exporters.export(solid,str(root/'parts'/(key+'.step')))
        assembled=mesh.copy(); assembled.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        scene.add_geometry(assembled,geom_name=key,node_name=key)
        mesh.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(item['print_rotate'])))
        mesh.apply_translation([-mesh.bounds[:,0].mean(),-mesh.bounds[:,1].mean(),-mesh.bounds[0,2]])
        mesh.export(root/'parts'/(key+'.stl'))
    scene.export(root/'reference/cad_raw.glb')
    fit.main(root);plates.main(root);interface.main(root)
    sys.argv=['studio.py',str(root)]
    runpy.run_path(str(Path(__file__).with_name('studio.py')),run_name='__main__')


if __name__=='__main__':
    params=model.PARAMS.copy()
    if len(sys.argv)>2:params.update(json.loads(Path(sys.argv[2]).read_text()))
    main(Path(sys.argv[1]),params)
