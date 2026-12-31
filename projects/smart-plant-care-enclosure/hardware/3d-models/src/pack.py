"""Package 3MF plates and cut patterns for the released revision, using its STEP and STL files."""
from pathlib import Path
import itertools,json,runpy
import cadquery as cq
import trimesh, numpy as np
root=Path(__file__).resolve().parent.parent
p=json.loads((root/'src/params.json').read_text())
model=runpy.run_path(str(root/'cad_source.py'))
scene=trimesh.Scene()
checks={}
for key,xy in [('lower_base',(72,92)),('upper_cover',(184,92)),('tank_lid',(128,185))]:
    f=root/'parts'/key
    m=trimesh.load(f.with_suffix('.stl'))
    single=trimesh.Scene()
    single.add_geometry(m.copy(),geom_name=key,node_name=key)
    single.export(str(f.with_suffix('.3mf')))
    m.apply_translation([*xy,0.])
    scene.add_geometry(m,node_name=key,geom_name=key)
scene.export(str(root/'parts.3mf'))
for file in [root/'parts.3mf',*sorted((root/'parts').glob('*.3mf'))]:
    shapes=trimesh.load_scene(file).to_geometry().split(only_watertight=False)
    assert len(shapes)==(3 if file.parent==root else 1)
    assert all(m.is_volume and abs(m.bounds[0,2])<1e-5 for m in shapes)
    if len(shapes)>1:
        for m in shapes: assert np.min(m.bounds[0,:2])>=0 and np.max(m.bounds[1])<256
        for a,b in itertools.combinations(shapes,2):
            assert max(np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1]))>10
    checks[file.name]=[m.bounds.round(3).tolist() for m in shapes]
(root/'qa/plates.json').write_text(json.dumps(checks,indent=2)+'\n')
print('3MF reloaded:',checks)
# The gasket is the mating face of the base with clearance holes instead of tap drills.
base=cq.importers.importStep(str(root/'parts/lower_base.step'))
face=base.faces('>Z').val()
outline=[w.translate((0,0,-p['base_h'])) for w in face.Wires() if w.Length()>20]
assert len(outline)==3
for x,y in model['fasteners'](p):
    outline.append(cq.Wire.makeCircle(p['bolt_clear']/2,(x,y,0),(0,0,1)))
windows=[]
for x,w,h,r in [(-12,p['lens_w'],p['lens_h'],p['lens_r']),(21,p['glass_w'],p['glass_h'],p['glass_r'])]:
    windows.append(model['slab'](w-0.6,h-0.6,0,0.8,r-0.3,x).faces('<Z').wires().val())
for key,wires in [('gasket',outline),('windows',windows)]:
    obj=cq.Workplane('XY').newObject(wires)
    cq.exporters.export(obj,str(root/'templates'/(key+'.dxf')))
    text=['<svg xmlns="http://www.w3.org/2000/svg" width="110mm" height="110mm" viewBox="-55 -55 110 110">','<g fill="none" stroke="#171717" stroke-width="0.12" transform="scale(1,-1)">']
    for w in wires:
        pts=w.sample(0.008)[0]
        text.append('<path d="M '+' L '.join(f'{v.x:.4f},{v.y:.4f}' for v in pts)+' Z"/>')
    text.append('</g></svg>')
    (root/'templates'/(key+'.svg')).write_text('\n'.join(text))
    print(key,'cut outlines',len(wires))
