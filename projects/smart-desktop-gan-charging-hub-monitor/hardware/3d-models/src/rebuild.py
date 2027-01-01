"""MIT. Portable CAD build. Run python src/rebuild.py new_directory [override.json]."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json
import cadquery as cq
import numpy as np
import trimesh as tm
from model import PARAMS,build
from package import mesh,pack


def generate(p,folder):
    (folder/'parts').mkdir()
    (folder/'params.json').write_text(json.dumps(p))
    parts={}; audit={}; assembled=tm.Scene()
    for name,spec in build(p).items():
        s=spec['shape'].val()
        if not s.isValid() or len(s.Solids())!=1: raise ValueError(name)
        step='parts/'+name+'.step'; stl='parts/'+name+'.stl'
        cq.exporters.export(s,str(folder/step)); m=mesh(s)
        if not m.is_volume: raise ValueError('Invalid mesh '+name)
        color=spec['color']; m.visual.face_colors=list(bytes.fromhex(color[1:]))+[255]
        c=m.copy();c.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        assembled.add_geometry(c,node_name=name,geom_name=name)
        m.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate'])))
        m.apply_translation([-m.centroid[0],-m.centroid[1],-m.bounds[0,2]])
        m.export(folder/stl)
        parts[name]=dict(step=step,stl=stl,color=color)
        audit[name]=dict(watertight=m.is_watertight,volume_mm3=m.volume,size_mm=m.extents.tolist())
    assembled.export(str(folder/'assembly.glb'))
    (folder/'result.json').write_text(json.dumps(dict(parts=parts,check={'portable_mesh_checks':audit})))

if __name__=='__main__':
    out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=False)
    params=PARAMS.copy()
    if len(sys.argv)>2:
        custom=json.loads(Path(sys.argv[2]).read_text())
        if custom.keys()-params.keys(): raise ValueError('Unknown parameters')
        params.update(custom)
    with TemporaryDirectory(dir=out) as root:
        generate(params,Path(root)); pack(Path(root),out)
