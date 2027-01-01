"""Standalone CadQuery build. MIT. Does not require the CAD host or its CLI."""
from pathlib import Path
import sys, subprocess, json, runpy, shutil, argparse
import numpy as np
import trimesh as tm
import cadquery as cq

src=Path(__file__).resolve().parent
model=runpy.run_path(str(src/'model.py'))
arg=argparse.ArgumentParser(description='Build AirGauge Tire in a new directory')
arg.add_argument('destination',type=Path)
arg.add_argument('--params',type=Path,help='JSON parameter overrides')
o=arg.parse_args();out=o.destination.resolve();out.mkdir(parents=True,exist_ok=False)
p=model['PARAMS'].copy()
if o.params:
    delta=json.loads(o.params.read_text())
    unknown=delta.keys()-p.keys()
    if unknown:raise KeyError(unknown)
    p.update(delta)
(out/'src').mkdir();(out/'parts').mkdir();(out/'renders').mkdir()
for f in src.glob('*.py'):shutil.copy2(f,out/'src')
(out/'src/params.json').write_text(json.dumps(p,indent=1))
if (src.parent/'LICENSE').is_file():shutil.copy2(src.parent/'LICENSE',out)
scene=tm.Scene()
for name,desc in model['build'](p).items():
    cad=desc['shape'].val();assert cad.isValid() and len(cad.Solids())==1,name
    dest=out/'parts'/name
    vertices,faces=cad.tessellate(.01,.1)
    mesh=tm.Trimesh(vertices=[v.toTuple() for v in vertices],faces=faces)
    assert mesh.is_volume,name
    cq.exporters.export(cad,str(dest.with_suffix('.step')))
    laid=mesh.copy();laid.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(desc['print_rotate'])))
    dx,dy=laid.bounds.mean(axis=0)[:2];laid.apply_translation([-dx,-dy,-laid.bounds[0,2]])
    laid.export(dest.with_suffix('.stl'))
    mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    rgba=np.array([*bytes.fromhex(desc['color'][1:]),255],dtype=np.uint8)
    mat=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=0.,roughnessFactor=.6)
    mesh.visual=tm.visual.TextureVisuals(material=mat)
    scene.add_geometry(mesh,geom_name=name,node_name=name)
scene.export(out/'assembly.glb')
for cmd in ['verify.py','interface.py']:
    subprocess.run([sys.executable,'-I',str(src/cmd),str(out)],check=True)
