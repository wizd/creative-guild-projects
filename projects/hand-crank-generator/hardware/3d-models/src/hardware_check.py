"""Measure intersections of the reference parts with print meshes. M3 taps shown at major diameter."""
import sys,json,itertools,trimesh as tm,manifold3d as mf,numpy as np
from pathlib import Path
out=Path(sys.argv[1]); report={}
for name in ('assembly','RF300'):
    s=tm.load(out/(name+'.glb')); parts=s.geometry; mm={};hits=[]
    for n,q in parts.items():
        mm[n]=mf.Manifold(mf.Mesh(np.array(q.vertices*1000,dtype=np.float32),np.array(q.faces,dtype=np.uint32)))
        assert mm[n].status()==mf.Error.NoError,n
    for n,k in itertools.combinations(parts,2):
        if n.startswith('ref') or not k.startswith('ref'): continue
        a,b=parts[n].bounds,parts[k].bounds
        if np.any(a[0]>=b[1]) or np.any(b[0]>=a[1]): continue
        vol=(mm[n]^mm[k]).volume()
        if vol>.02:hits.append([n,k,round(vol,3)])
    report[name]=hits;print(name,hits)
(out/'checks'/'reference_contacts.json').write_text(json.dumps(report,indent=2))
