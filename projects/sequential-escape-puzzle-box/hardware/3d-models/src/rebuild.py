"""Portable ArcanaBox CAD build; no host-specific tools required. Use a new destination."""
import argparse, json, subprocess, sys
from pathlib import Path
import cadquery as cq
import trimesh as tr
import numpy as np
from model import build,PARAMS
from verify import verify

here=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('destination',type=Path)
cli.add_argument('--params',type=Path,help='JSON overrides for model.PARAMS')
args=cli.parse_args();root=args.destination.resolve()
root.mkdir(parents=True,exist_ok=False)
parts=root/'parts';parts.mkdir();checks=root/'checks';checks.mkdir()
p=PARAMS.copy()
if args.params:
    changes=json.loads(args.params.read_text())
    if set(changes)-set(p):cli.error('unknown parameter')
    p.update(changes)
(root/'params.json').write_text(json.dumps(p,indent=2))
scene=tr.Scene();results={}
for name,spec in build(p).items():
    shape=spec['shape'];assert shape.isValid() and len(shape.Solids())==1,name
    cq.exporters.export(shape,str(parts/(name+'.step')))
    vertices,faces=shape.tessellate(.01,.1)
    mesh=tr.Trimesh([point.toTuple() for point in vertices],faces)
    assert mesh.is_volume and mesh.body_count==1,name
    printable=mesh.copy();printable.apply_transform(tr.transformations.euler_matrix(*np.deg2rad(spec['print_rotate'])))
    printable.apply_translation([-printable.bounds[:,0].mean(),-printable.bounds[:,1].mean(),-printable.bounds[0,2]])
    printable.export(parts/(name+'.stl'))
    color=spec['color'];material=tr.visual.material.PBRMaterial(name=name,baseColorFactor=[int(color[i:i+2],16) for i in (1,3,5)]+[255],metallicFactor=0,roughnessFactor=.6)
    mesh.visual=tr.visual.TextureVisuals(material=material)
    mesh.apply_transform(tr.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    scene.add_geometry(mesh,node_name=name,geom_name=name)
    results[name]=dict(color=color,volume_mm3=mesh.volume,watertight=bool(mesh.is_watertight))
scene.export(root/'assembly.glb');(checks/'result.json').write_text(json.dumps(dict(parts=results),indent=2))
verify(root);(root/'motion.json').rename(checks/'motion.json')
for filename in ['fit.py','package.py']:
    subprocess.run([sys.executable,str(here/filename),str(root)],check=True)
