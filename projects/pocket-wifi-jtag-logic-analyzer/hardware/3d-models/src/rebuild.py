"""Standalone regeneration without the optional cad CLI. Use a fresh destination.
python src/rebuild.py new-folder [parameters.json]
MIT 2026 Creative Guild Contributors. Only build artifacts are generated, no documents.
"""
from pathlib import Path
import json,sys,shutil
import numpy as np
import cadquery as cq
import trimesh as tm
from model import PARAMS,build
from package_air import main,mesh
from fit import fit

def variant(dest,p):
    (dest/'parts').mkdir(parents=True)
    scene=tm.Scene(); check=[]
    for n,record in build(p).items():
        obj=record['shape'];assert obj.val().isValid(),n
        cq.exporters.export(obj,str(dest/f'parts/{n}.step'))
        m=mesh(obj); assert m.is_volume and m.body_count==1,n
        m.apply_transform(tm.transformations.euler_matrix(*np.radians(record.get('print_rotate',[0]*3))))
        m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]])
        m.export(str(dest/f'parts/{n}.stl'));scene.add_geometry(m,node_name=n,geom_name=n)
        check.append(dict(name=n,volume_mm3=m.volume,watertight=bool(m.is_watertight)))
    scene.export(str(dest/'parts.3mf'))
    (dest/'params.json').write_text(json.dumps(p,indent=2));(dest/'result.json').write_text(json.dumps(dict(check=dict(ok=True,method='Standalone mesh checks only',parts=check))))

if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False)
    cfg=PARAMS.copy()
    if len(sys.argv)>2:cfg.update(json.loads(Path(sys.argv[2]).read_text()))
    a,b=root/'intermediate'/'marked',root/'intermediate'/'plain'
    variant(a,dict(cfg,mark=1));variant(b,dict(cfg,mark=0))
    main(a,b,root)
    shutil.copytree(a/'parts',root/'parts',dirs_exist_ok=True);shutil.copy(a/'params.json',root/'src/params.json')
    for ext in ('step','stl'):shutil.copy(b/f'parts/cover.{ext}',root/f'alternative/cover_plain.{ext}')
    (root/'checks/paths.json').write_text(json.dumps(fit(cfg),indent=2))
    shutil.rmtree(root/'intermediate')
