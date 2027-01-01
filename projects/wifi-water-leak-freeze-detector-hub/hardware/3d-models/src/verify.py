"""MIT · Creative Guild Contributors 2026. Independent file readback for revision A."""
import json, sys, zipfile, math
from pathlib import Path
from itertools import combinations
import cadquery as cq
import numpy as np
import trimesh as tm
import ezdxf,ezdxf.bbox

root=Path(sys.argv[1]);ref=root/'reference';qa=root/'qa';qa.mkdir(exist_ok=True)
interface=json.loads((root/'MECHANICAL_INTERFACE.json').read_text())
assert interface['detector']['diameter_mm']==68 and interface['detector']['height_mm']==21
assert interface['detector']['lower_probes']['clearance_to_floor_mm']==.3
plate=tm.load_scene(root/'parts.3mf');glb=tm.load_scene(root/'assembly.glb')
assert b'unit="millimeter"' in zipfile.ZipFile(root/'parts.3mf').read('3D/3dmodel.model')[:700]
assert len(plate.geometry)==7 and len(glb.geometry)==40
assert min(plate.bounds[0])>=-1e-5 and max(plate.bounds[1])<=256
out={'plate_bounds_mm':plate.bounds.tolist(),'plate_objects':len(plate.geometry),'assembly_objects':len(glb.geometry),'printables':{},'templates':{}}
min_sep=min(np.max(np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1])) for a,b in combinations(plate.geometry.values(),2))
assert min_sep>3;out['min_axis_separation_mm']=float(min_sep)
for name,g in plate.geometry.items():
    stl=tm.load_mesh(root/'parts'/(name+'.stl'));brep=cq.importers.importStep(str(root/'parts'/(name+'.step'))).val()
    assert g.is_volume and stl.is_volume and stl.body_count==1 and brep.isValid() and len(brep.Solids())==1,name
    assert abs(stl.bounds[0,2])<1e-5 and abs(g.bounds[0,2])<1e-5
    assert max(abs(stl.extents-g.extents))<.01 and abs(g.volume/stl.volume-1)<.0001
    assert abs(glb.geometry[name].volume*1e9/stl.volume-1)<.0001 and abs(brep.Volume()/stl.volume-1)<.003
    out['printables'][name]=dict(stl_closed=bool(stl.is_watertight),solid_count=stl.body_count,step_valid=brep.isValid(),mesh_volume_mm3=round(float(stl.volume),4),step_volume_mm3=round(brep.Volume(),4))
assy=cq.importers.importStep(str(ref/'assembly.step')).val();assert len(assy.Solids())==40 and assy.isValid();out['step_solids']=len(assy.Solids())
for name,expect in [('sensor_pcb',(56,56)),('gw_pcb',(62,68)),('gw_mesh',(55,27)),('puck_eptfe',(17,12))]:
    d=ezdxf.readfile(ref/(name+'.dxf'));box=ezdxf.bbox.extents(d.modelspace());assert d.units==4 and np.allclose(box.size,[*expect,0]) and abs(box.extmin.z)<1e-5
    out['templates'][name]=dict(size_mm=list(box.size),entities=len(d.modelspace()))
    if 'pcb' in name:
        centers=sorted([list(e.dxf.center)[:2] for e in d.modelspace().query('CIRCLE') if abs(e.dxf.radius-1.5)<1e-5]);assert np.allclose(centers,sorted(interface['detector']['pcb']['positions_xy_mm'] if name=='sensor_pcb' else interface['gateway']['pcb']['mounts_uv_mm']))
        out['templates'][name]['hole_centers_mm']=centers
puck=tm.util.concatenate([g for n,g in glb.geometry.items() if not n.startswith(('light_','gw_','hub_'))]);out['puck_glb_x_y_z_mm']=np.round(puck.extents*1000,4).tolist()
assert np.allclose(puck.extents*1000,[68,21,68],atol=.035)
out['glb_floor_gaps_mm']=[round(float(glb.geometry[f'M3_probe_{i}'].bounds[0,1]*1000),4) for i in [1,2,3]]
assert out['glb_floor_gaps_mm']==[.3]*3
out['status']='pass';(qa/'readback.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
