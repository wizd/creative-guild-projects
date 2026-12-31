"""Standalone CadQuery build, without the CAD service. Supply an empty destination."""
from pathlib import Path
import json,sys,runpy,subprocess
import cadquery as cq
import trimesh as tm
import numpy as np
src=Path(__file__).resolve().parent
if len(sys.argv)<2:raise SystemExit('python -I src/rebuild.py NEW_DIRECTORY [key=value ...]')
base=Path(sys.argv[1]).resolve();stage=base/'raw';out=base/'export'
if base.exists() and any(base.iterdir()):raise SystemExit('Choose an empty directory to protect existing exports.')
(stage/'parts').mkdir(parents=True)
module=runpy.run_path(str(src/'model.py'));p=module['PARAMS'].copy()
for arg in sys.argv[2:]:
    k,v=arg.split('=',1)
    if k not in p:raise ValueError(k)
    p[k]=type(p[k])(v)
parts=module['build'](p);scene=tm.Scene();record={'params':p,'parts':{},'scope':'standalone STEP solid and STL volume checks only'}
for key,spec in parts.items():
    shape=spec['shape'].val();assert shape.isValid() and len(shape.Solids())==1,key
    destination=stage/'parts'/key;cq.exporters.export(shape,str(destination.with_suffix('.step')))
    vertices,faces=shape.tessellate(0.01,0.1)
    geom=tm.Trimesh([pt.toTuple() for pt in vertices],faces)
    assert geom.is_volume and geom.body_count==1,key
    plate=geom.copy();plate.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(spec['print_rotate'])))
    mid=plate.bounds.mean(axis=0);mid[2]=plate.bounds[0,2];plate.apply_translation(-mid)
    plate.export(destination.with_suffix('.stl'))
    geom.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]));scene.add_geometry(geom,node_name=key,geom_name=key)
    record['parts'][key]={'color':spec['color'],'volume_mm3':float(geom.volume),'print_rotate':spec['print_rotate']}
scene.export(stage/'assembly.glb')
for name,data in [('params',p),('result',record)]: (stage/(name+'.json')).write_text(json.dumps(data,indent=2))
for script,args in [('test_motion.py',[stage]),('publish.py',[stage,out])]:
    subprocess.run([sys.executable,'-I',str(src/script),*map(str,args)],check=True)
print('Geometry, print plates and motion samples:',out)
