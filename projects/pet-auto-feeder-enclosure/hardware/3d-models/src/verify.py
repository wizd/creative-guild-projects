"""Run from the delivery root with cadpython -I src/verify.py."""
import runpy, json, itertools, math
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
import manifold3d as mf

root=Path.cwd()
api=runpy.run_path(str(root/'cad_source.py'))
p=api['PARAMS']
rr,disk,block=[api[k] for k in ('rr','disk','block')]
parts={f.stem:cq.importers.importStep(str(f)).val() for f in (root/'parts').glob('*.step')}
assert len(parts)==7 and all(v.isValid() and len(v.Solids())==1 for v in parts.values())
assert len(cq.importers.importStep(str(root/'assembly.step')).solids().vals())==7

def man(s):
    v,t=s.tessellate(.02,.08)
    mesh=tm.Trimesh([q.toTuple() for q in v],t)
    z=mf.Manifold(mf.Mesh(np.array(mesh.vertices,np.float32),np.array(mesh.faces,np.uint32)))
    assert z.status()==mf.Error.NoError
    return z

m={k:man(v) for k,v in parts.items()}
info={}
maxvol=max(abs((a^b).volume()) for a,b in itertools.combinations(m.values(),2))
assert maxvol<.01
info['21_pairs_max_overlap_mm3']=round(maxvol,6)
py=p['pivot'];gz=p['gate_base'];gh=p['gate_h']
stream=man(rr(p['throat'],p['throat'],p['throat_r'],p['outlet'],gz+gh-.5,.25).val())
fixed={k:v for k,v in m.items() if k!='servo_gate'}
areas={};mx=0;worst=50
for angle in range(int(p['open_deg'])+1):
    gate=m['servo_gate'].translate((0,-py,0)).rotate((0,0,angle)).translate((0,py,0))
    mx=max(mx,*[abs((gate^v).volume()) for v in fixed.values()])
    worst=min(worst,gate.min_gap(m['collar'],10))
    if not angle%10:
        areas[angle]=round(100*(1-(stream^gate).volume()/stream.volume()),2)
assert mx<.01 and abs(areas[0])<.01 and areas[80]==100
info.update(gate_sweep_degrees=[0,80,1],gate_max_overlap_mm3=round(mx,6),min_to_shroud_mm=round(worst,3),free_aperture_percent=areas)
# CAD section above the pocket. The bore is outside the outlet projection.
info['closed_overlap_margin_mm']=round(p['gate_r']-(p['throat_r']+math.sqrt(2)*(p['throat']/2-p['throat_r'])),3)
info['vertical_gate_gap_mm']=round(parts['hopper'].distance(parts['servo_gate']),3)
info['chute_gate_gap_mm']=round(parts['chute'].distance(parts['servo_gate']),3)
form,zt,area=api['reservoir'](p)
vol=form.val().Volume()
assert form.val().intersect(parts['hopper']).Volume()<.01
info['brim_ml']=round(vol/1000,3)
info['marks_below_lip_mm']={}
for tick in p['tick_ml']:
    dist=(vol-1000*tick)/area
    cap=form.val().intersect(block(150,-100,100,0,zt-dist).val()).Volume()/1000
    assert abs(cap-tick)<.01
    info['marks_below_lip_mm'][tick]=round(dist,3)
# Conservative component envelopes, without wires, screws or mating tabs.
boxes={'SG90_body':block(23,py-6.25,py+6.25,67,86,p['servo_x']),
       'ESP32_adhesive':block(p['pcb_w'],p['pcb_y']-p['pcb_d']/2,p['pcb_y']+p['pcb_d']/2,6,20),
       'USB_socket':block(12,32,46,36,42),
       'bowl_90x34_lift_7':disk(45,p['bowl_y'],10,34),
       'bowl_90x34':disk(45,p['bowl_y'],3,34)}
for dist in range(0,101,5):
    b=man(boxes['bowl_90x34_lift_7'].val()).translate((0,-dist,0))
    assert all(abs((b^x).volume())<.01 for x in m.values())
info['component_overlap_mm3']={k:round(sum(abs((man(v.val())^x).volume()) for x in m.values()),4) for k,v in boxes.items()}
assert not any(info['component_overlap_mm3'].values())
info['bowl_lifted_clearance_mm']=round(parts['chute'].distance(boxes['bowl_90x34_lift_7'].val()),3)
info['part_volumes_cm3']={k:round(v.Volume()/1000,3) for k,v in parts.items()}
info['sum_cm3']=round(sum(info['part_volumes_cm3'].values()),3)
info['mass_g_at_1.24']=round(info['sum_cm3']*1.24,2)
info['mass_g_at_1.27']=round(info['sum_cm3']*1.27,2)
for k in parts:
    one=tm.load(root/'parts'/(k+'.stl'))
    two=tm.load(root/'parts'/(k+'.3mf'),force='mesh')
    assert one.is_volume and two.is_volume and abs(one.volume-two.volume)<.05
    assert abs(one.volume-parts[k].Volume())/parts[k].Volume()<.002
    assert np.allclose(one.bounds,two.bounds,atol=.001)
for f in [root/'parts.3mf',root/'assembly.glb']:
    assert len(tm.load(f,force='scene').geometry)==7
info['plate_sizes_mm']={}
for f in sorted((root/'plates').glob('*.3mf')):
    scene=tm.load(f,force='scene')
    assert scene.bounds.min()>-.001 and scene.bounds.max()<256.001
    for i,j in itertools.combinations(scene.to_geometry().split(),2):
        assert np.any(np.maximum(i.bounds[0],j.bounds[0])-np.minimum(i.bounds[1],j.bounds[1])>=6)
    info['plate_sizes_mm'][f.name]=scene.extents.round(2).tolist()
print(json.dumps(info,indent=2))
(root/'checks'/'verification.json').write_text(json.dumps(info,indent=2))
