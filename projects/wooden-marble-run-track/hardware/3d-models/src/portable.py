"""Open-source local build without the hosted CAD tools. Requires CadQuery, numpy,
trimesh, ezdxf, manifold3d, rtree, scipy, Pillow. Usage: python portable.py new_directory
Builds laser files, meshes, plate, preview, BOM and spatial tests. No VTK sheets or PDF.
"""
from pathlib import Path
import sys,json,os
import trimesh as tr, numpy as np, manifold3d as mf
from model import PARAMS,solids
import cadquery as cq

def shape_to_mesh(s):
    verts,faces=s.tessellate(.04,.1)
    m=tr.Trimesh(np.array([v.toTuple() for v in verts]),faces)
    assert m.is_volume
    return m,s

def _manifold(m):
    obj=mf.Manifold(mf.Mesh(np.ascontiguousarray(m.vertices,dtype=np.float32),np.ascontiguousarray(m.faces,dtype=np.uint32)))
    return obj if obj.status()==mf.Error.NoError else None

def export_glb(items,path):
    scene=tr.Scene()
    for obj in items:
        geom=obj['mesh'].copy();geom.apply_transform(tr.transformations.rotation_matrix(-np.pi/2,[1,0,0]));geom.visual.face_colors=list(bytes.fromhex(obj['color'][1:]))+[255];scene.add_geometry(geom,node_name=obj['name'],geom_name=obj['name'])
    scene.export(path)

def run(out):
    os.environ['TWIN_PORTABLE']='1'
    import subprocess
    from kit import main
    from pathcheck import test,assembly
    root=Path(__file__).resolve().parent;p=json.loads((root/'params.json').read_text());out.mkdir(parents=True,exist_ok=False)
    raw=out/'intermediate';folder=raw/'parts';folder.mkdir(parents=True)
    (raw/'params.json').write_text(json.dumps(p));(raw/'result.json').write_text(json.dumps({'params':p,'note':'Local build. No hosted CAD wall or overhang check.'}))
    for n,(wp,c) in solids(p).items():
        s=wp.val();assert s.isValid();cq.exporters.export(s,str(folder/(n+'.step')));m=shape_to_mesh(s)[0]
        if n=='Crown':m.apply_transform(tr.transformations.rotation_matrix(np.pi,[1,0,0]))
        m.apply_translation(-m.bounds[0]);m.export(folder/(n+'.stl'))
    main(raw,out,portable=True);data=test(p,assembly(p));(out/'assembly/ball-envelope.json').write_text(json.dumps(data,indent=2));subprocess.run([sys.executable,str(root/'extras.py'),str(out)],check=True)
if __name__=='__main__':run(Path(sys.argv[1]))
