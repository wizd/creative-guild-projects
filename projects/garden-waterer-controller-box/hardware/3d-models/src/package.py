"""Post-process a cad run build: A1 layout, individual 3MFs, translucent GLB and flat cutter file.
Usage: cadpython -I src/package.py build target
"""
from pathlib import Path
import sys, json, itertools
import numpy as np
import cadquery as cq
import trimesh as tr
import ezdxf
from ezdxf import bbox
b,o=map(Path,sys.argv[1:3])
for d in ['parts','checks']: (o/d).mkdir(parents=True,exist_ok=True)
result=json.loads((b/'result.json').read_text()); p=result['params']
(o/'checks'/'cad.json').write_text(json.dumps(result['check'],indent=2))
s=tr.Scene()
meshes={k:tr.load(b/'parts'/f'{k}.stl') for k in result['parts']}
w,d,_=meshes['base'].extents
cw,cd,_=meshes['din_clip'].extents
g=12.
left=(256-w-g-cw)/2; low=(256-2*d-g)/2
assert min(left,low)>4 and cd<=2*d+g
for name,(x,y) in [('base',(left,low)),('clear_lid',(left,low+d+g)),('din_clip',(left+w+g,(256-cd)/2))]:
    m=meshes[name]
    m.apply_translation(-m.bounds[0])
    single=tr.Scene();single.add_geometry(m.copy(),geom_name=name,node_name=name);single.export(o/'parts'/f'{name}.3mf')
    m.apply_translation((x,y,0));s.add_geometry(m,geom_name=name,node_name=name)
s.export(o/'parts.3mf')
for file in [o/'parts.3mf',*sorted((o/'parts').glob('*.3mf'))]:
    t=tr.load_scene(file); ms=t.dump(); assert len(ms)==(3 if file.parent==o else 1)
    assert all(m.is_volume and abs(m.bounds[0,2])<.001 for m in ms)
    for a,c in itertools.combinations(ms,2):
        assert np.max(np.maximum(a.bounds[0]-c.bounds[1],c.bounds[0]-a.bounds[1]))>=g-.001
    assert t.bounds.min()>=-.001 and t.bounds.max()<=256
    print(file.name,'solids',len(ms),'size',t.extents,'origin',t.bounds[0])
scene=tr.load_scene(b/'assembly.glb'); lid=scene.geometry['clear_lid'].visual.material
lid.baseColorFactor=[161,221,232,80];lid.alphaMode='BLEND';lid.roughnessFactor=.19;lid.doubleSided=True
scene.export(o/'assembly.glb'); after=tr.load_scene(o/'assembly.glb'); assert after.geometry['clear_lid'].visual.material.alphaMode=='BLEND'
assert np.allclose(scene.bounds,after.bounds); print('assembled Y-up',after.extents)
lidstep=cq.importers.importStep(str(b/'parts'/'clear_lid.step'))
flat=lidstep.faces('<Z').wires().toPending()
fn=o/'parts'/'clear_lid.dxf'
cq.exporters.exportDXF(flat,str(fn))
doc=ezdxf.readfile(fn); model=doc.modelspace(); print('DXF',doc.units,bbox.extents(model).size,len(model.query('CIRCLE')))
assert doc.units==4 and len(model.query('CIRCLE'))==7 and np.allclose(bbox.extents(model).size,(p['width'],p['depth'],0))
