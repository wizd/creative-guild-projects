"""Portable CadQuery / trimesh build, independent of the hosted cad CLI.
Use a fresh destination. Optional KEY=VALUE entries override the model defaults.
"""
from pathlib import Path
import sys, json
import cadquery as cq
import trimesh as tm
import numpy as np
import model, coupon
from pack import pack

def mesh_of(s):
    assert s.isValid() and len(s.Solids())==1
    v,f=s.tessellate(.03,.1)
    mesh=tm.Trimesh([pt.toTuple() for pt in v],f)
    assert mesh.is_volume and mesh.body_count==1
    return mesh

def build(out,overrides):
    p=dict(model.PARAMS)
    for value in overrides:
        key,raw=value.split('=',1);p[key]=type(p[key])(raw)
    root=Path(out);root.mkdir(parents=True,exist_ok=False)
    for d in ['src','parts','renders','calibration']:(root/d).mkdir()
    (root/'src/params.json').write_text(json.dumps(p,indent=2)+'\n')
    report={'source':'portable CadQuery build, no hosted printability audit','parts':{}}
    scene=tm.Scene()
    for n,obj in model.build(p).items():
        s=obj['shape'].val();a=mesh_of(s);b=a.copy()
        for angle,axis in zip(obj.get('print_rotate') or [0,0,0],np.eye(3)):
            if angle:b.apply_transform(tm.transformations.rotation_matrix(np.radians(angle),axis))
        b.apply_translation([0,0,-b.bounds[0,2]]);b.export(str(root/f'parts/{n}.stl'))
        cq.exporters.export(s,str(root/f'parts/{n}.step'))
        report['parts'][n]=dict(stl=f'parts/{n}.stl',step=f'parts/{n}.step',color=obj['color'])
        a.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        rgba=list(bytes.fromhex(obj['color'][1:]))+[255]
        a.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=rgba,metallicFactor=0.,roughnessFactor=.6))
        scene.add_geometry(a,node_name=n,geom_name=n)
    scene.export(str(root/'assembly.glb'))
    (root/'cad-check.json').write_text(json.dumps(report,indent=2)+'\n')
    cs=coupon.build(dict(coupon.PARAMS,nominal=p['mx'],allowance=p['allowance'],plate=p['plate']))['fit_ladder']['shape'].val()
    cq.exporters.export(cs,str(root/'calibration/fit_ladder.step')); sample=mesh_of(cs)
    sample.export(str(root/'calibration/fit_ladder.stl'))
    sample.apply_translation([128,128,0]); tm.Scene(sample).export(str(root/'calibration/fit_ladder.3mf'))
    pack(root)
if __name__=='__main__':build(sys.argv[1],sys.argv[2:])
