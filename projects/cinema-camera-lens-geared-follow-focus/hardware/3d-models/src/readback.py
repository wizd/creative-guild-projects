"""Check exported STL, STEP, accessory envelopes and print beds. Pass the release directory."""
from pathlib import Path
import sys,json,itertools,zipfile
import cadquery as cq, trimesh as tm, numpy as np, manifold3d as mf
from lxml import etree as ET
root=Path(sys.argv[1]);files=sorted((root/'parts').glob('*.step')); check={};acc=[]
for f in files:
    s=cq.importers.importStep(str(f)).val(); m=tm.load(f.with_suffix('.stl')); key=f.stem
    dv=abs(s.Volume()/m.volume-1)*100
    assert s.isValid() and len(s.Solids())==1 and m.is_volume and m.body_count==1 and dv<1,(key,dv)
    check[key]={'STEP_mm3':round(s.Volume(),4),'STL_mm3':round(m.volume,4),'difference_percent':round(dv,5)}
print('STEP & STL',len(check),'max volume delta %',max(x['difference_percent'] for x in check.values()))
scene=tm.load(root/'assembly.glb');mesh=scene.geometry;vol={}
for n,m in mesh.items():
    m.apply_scale(1000);vol[n]=mf.Manifold(mf.Mesh(np.float32(m.vertices),np.uint32(m.faces)));assert not vol[n].is_empty()
for a,b in itertools.combinations(vol,2):
    if (a in check)==(b in check) or np.any(np.minimum(mesh[a].bounds[1],mesh[b].bounds[1])<np.maximum(mesh[a].bounds[0],mesh[b].bounds[0])):continue
    v=(vol[a]^vol[b]).volume()
    if v>.01:
        assert {a,b} in [{'shoe_A','lock_A'},{'shoe_B','lock_B'}],(a,b,v)
        acc.append([a,b,round(v,6)])
print('Thread envelopes',acc)
plates={}
for f in sorted((root/'plates').glob('*.3mf')):
    s=tm.load(f,force='scene');assert s.bounds.min()>=-1e-5 and s.bounds.max()<=256
    plates[f.name]=len(s.graph.nodes_geometry)
with zipfile.ZipFile(root/'parts.3mf') as z:
    doc=ET.fromstring(z.read('Metadata/model_settings.config'));assert len(doc.findall('plate'))==len(plates)
assert sum(plates.values())==len(check)==len(tm.load(root/'parts.3mf',force='scene').graph.nodes_geometry)
print('Plates',plates);(root/'checks').mkdir(exist_ok=True)
(root/'checks'/'readback.json').write_text(json.dumps(dict(parts=check,thread_envelopes_mm3=acc,plates=plates,assembly_size_mm=scene.extents.round(3).tolist()),indent=2))
