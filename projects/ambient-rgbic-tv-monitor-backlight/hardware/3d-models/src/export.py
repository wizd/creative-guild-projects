"""Standalone export for the BiasSync TV MIT mechanical kit, including an unpopulated PCB gauge.
Usage: python -I src/export.py ../build [key=value ...]. Use a fresh directory.
No dependency on the Opus CAD command-line tools. Dimensions are mm.
"""
import json,sys,runpy
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
src=Path(__file__).resolve().parent
model=runpy.run_path(str(src/'model.py'));p=dict(model['PARAMS'])
for arg in sys.argv[2:]:
    k,v=arg.split('=',1)
    if k not in p:raise KeyError(k)
    p[k]=type(p[k])(v)
out=Path(sys.argv[1]);files=out/'parts';files.mkdir(parents=True,exist_ok=False)
(out/'params.json').write_text(json.dumps(p,indent=2)+'\n')
assembly=tm.Scene()
for name,item in model['build'](p).items():
    obj=item['shape'].val();assert obj.isValid() and len(obj.Solids())==1
    cq.exporters.export(obj,str(files/f'{name}.step'))
    pts,tri=obj.tessellate(.01,.1);mesh=tm.Trimesh([v.toTuple() for v in pts],tri,process=True)
    assert mesh.is_volume and mesh.body_count==1
    web=mesh.copy().apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    col=[k/255 for k in bytes.fromhex(item['color'][1:])]+[1.]
    web.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=col,metallicFactor=0.,roughnessFactor=.6))
    assembly.add_geometry(web,geom_name=name,node_name=name)
    mesh.apply_transform(tm.transformations.euler_matrix(*np.radians(item.get('print_rotate',[0,0,0]))))
    mesh.apply_translation([-mesh.bounds.mean(axis=0)[0],-mesh.bounds.mean(axis=0)[1],-mesh.bounds[0,2]])
    mesh.export(files/f'{name}.stl')
assembly.export(out/'assembly.glb')
ref=out/'reference';ref.mkdir(exist_ok=True)
board=cq.Workplane('XY',origin=(0,0,p['pcb_z'])).rect(p['pcb_w'],p['pcb_d']).extrude(p['pcb_t'])
board=board.faces('>Z').workplane().rect(p['pitch_x'],p['pitch_y'],forConstruction=True).vertices().hole(3.0)
cq.exporters.export(board,str(ref/'pcb_gauge.step'))
cq.exporters.export(board.faces('>Z').wires().toPending(),str(ref/'pcb_outline.dxf'))
print('Exported',len(assembly.geometry),'components and a separate reference board to',out)
