import numpy as np, trimesh, json
from scipy.spatial import cKDTree
from pathlib import Path
A,B=[trimesh.load(f,process=False).to_geometry() for f in ('work/before.glb','work/dm085/model_inflated.glb')]
assert np.array_equal(A.faces,B.faces)
V=np.array(json.load(open('work/map.json'))['v'])
def xyz(g):return g.vertices[:,[0,2,1]]*[100,-100,100]
dist,idx=cKDTree(xyz(A)).query(V); assert dist.max()<.001
U=xyz(B)[idx]; B.merge_vertices(merge_tex=True,merge_norm=True);assert B.is_watertight
out=json.load(open('work/dm085/sim_report.json'));out.update(target_dims_mm=np.ptp(V,axis=0).round(3).tolist(),inflated_dims_mm=np.ptp(U,axis=0).round(3).tolist(),solver_unit_mm=100,glb='model_inflated.glb',volume_l=B.volume,gravity=0,watertight=True)
Path('output/engineering/sim_report.json').write_text(json.dumps(out,indent=2));Path('work/pressure.json').write_text(json.dumps(U.tolist()))
B.apply_scale(.1);B.export('output/model_inflated.glb'); print(out)
for a in [0,4,6,9,12,18]:print(a,[(v+np.array([0,6,0])).round(1).tolist() for v in U[a:48*12:48]])
