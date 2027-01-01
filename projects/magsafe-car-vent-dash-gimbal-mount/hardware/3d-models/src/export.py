"""Independent MIT rebuild of MagVent Pro. python src/export.py build [--set drop=79]
All geometry uses the single model.build function. The target should be a fresh directory.
"""
import argparse,json,subprocess,sys
from pathlib import Path
import cadquery as cq
import trimesh as tm
import numpy as np
from model import PARAMS,build

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('directory',type=Path)
parser.add_argument('--set',action='append',default=[])
a=parser.parse_args();p=PARAMS.copy();out=a.directory.resolve()
for kv in a.set:
    key,value=kv.split('=',1)
    if key not in p:parser.error('Unknown parameter '+key)
    p[key]=type(p[key])(value)
if out.exists() and any(out.iterdir()):parser.error('Please use an empty rebuild directory')
(out/'parts').mkdir(parents=True,exist_ok=True);(out/'renders').mkdir(exist_ok=True)
(out/'params.json').write_text(json.dumps(p,indent=2))
assembly=cq.Assembly(name='MagVent_Pro');glb=tm.Scene()
for name,data in build(p).items():
    solid=data['shape'].val();clr=data['color'].lstrip('#')
    rgb=[int(clr[i:i+2],16)/255 for i in (0,2,4)]
    assembly.add(solid,name=name,color=cq.Color(*rgb))
    cq.exporters.export(solid,str(out/'parts'/(name+'.step')))
    vertices,faces=solid.tessellate(.01,.1)
    mesh=tm.Trimesh([v.toTuple() for v in vertices],faces)
    assert mesh.is_volume
    print_mesh=mesh.copy().apply_transform(tm.transformations.euler_matrix(*np.radians(data['print_rotate'])))
    print_mesh.apply_translation([-print_mesh.bounds[:,0].mean(),-print_mesh.bounds[:,1].mean(),-print_mesh.bounds[0,2]])
    print_mesh.export(out/'parts'/(name+'.stl'))
    mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    mesh.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgb+[1.],metallicFactor=0.,roughnessFactor=.6))
    glb.add_geometry(mesh,node_name=name,geom_name=name)
assembly.export(str(out/'assembly.step'));glb.export(out/'assembly.glb')
compound=cq.importers.importStep(str(out/'assembly.step'))
assert len(compound.solids().vals())==8 and compound.val().isValid()
subprocess.run([sys.executable,str(Path(__file__).with_name('verify.py')),str(out)],check=True)
