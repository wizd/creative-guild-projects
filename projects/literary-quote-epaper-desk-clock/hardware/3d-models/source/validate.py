# MIT · Creative Guild Contributors 2026. Checks project output, no Blender module required.
from collections import Counter, defaultdict
from pathlib import Path
import struct,json,zipfile,xml.etree.ElementTree as ET
import numpy as np
out=Path('output');p=out/'print';checks={};ref={};stats=json.loads(Path('work/stats.json').read_text()) if Path('work/stats.json').exists() else None

def check(name,v,t,kind):
    v=np.asarray(v,dtype='float64');t=np.asarray(t,dtype=int);assert np.isfinite(v).all() and t.min()==0 and t.max()==len(v)-1
    edges=Counter();neigh=defaultdict(set)
    for a,b,c in t:
        for i,j in ((a,b),(b,c),(c,a)):edges[i,j]+=1;neigh[i].add(j)
    assert all(count==1 and edges[j,i]==1 for (i,j),count in edges.items())
    seen=set();q=[0]
    while q:
        i=q.pop()
        if i not in seen:seen.add(i);q.extend(neigh[i]-seen)
    assert len(seen)==len(v)
    a,b,c=v[t].transpose(1,0,2);no=np.cross(b-a,c-a);vol=(no*a).sum()/6;assert vol>0 and np.min(np.linalg.norm(no,axis=1))>1e-8
    assert abs(v[:,2].min())<.00001
    dims=np.ptp(v,axis=0)
    if stats:assert np.max(abs(dims-stats[name]['print_dimensions']))<.0001 and abs(vol-stats[name]['volume'])<.1 and len(t)==stats[name]['triangles']
    if name not in ref:ref[name]=v[t]-v.min(0)
    err=float(abs(ref[name]-(v[t]-v.min(0))).max());assert err<.00002
    checks[kind+'/'+name]={'vertices':len(v),'triangles':len(t),'bounds_mm':dims.round(5).tolist(),'volume_mm3':round(vol,5),'max_delta_vs_stl_mm':round(err,8),'shells':1,'boundary_or_bad_edges':0}
for fn in sorted(p.glob('*.stl')):
    b=fn.read_bytes();n=struct.unpack_from('<I',b,80)[0];assert len(b)==84+n*50
    a=np.frombuffer(b,dtype=np.dtype([('normal','<f4',3),('pts','<f4',(3,3)),('tag','<u2')]),offset=84);v,t=np.unique(a['pts'].reshape(-1,3),axis=0,return_inverse=True);check(fn.stem,v,t.reshape(-1,3),'STL')
for fn in [*sorted(p.glob('*.3mf')),out/'model.3mf']:
    with zipfile.ZipFile(fn) as z:
        assert not z.testzip();root=ET.fromstring(z.read('3D/3dmodel.model'));assert root.get('unit')=='millimeter'
        items=root.findall('{*}build/{*}item');objs=root.findall('{*}resources/{*}object');assert len(objs)==len(items)==(4 if fn.parent==out else 1)
        assert [i.get('objectid') for i in items]==[o.get('id') for o in objs]
        bounds=[]
        for o in objs:
            v=np.array([[float(a.get(k)) for k in 'xyz'] for a in o.findall('{*}mesh/{*}vertices/{*}vertex')]);t=[[int(a.get(k)) for k in ['v1','v2','v3']] for a in o.findall('{*}mesh/{*}triangles/{*}triangle')];check(o.get('name'),v,t,'PLATE' if len(items)>1 else '3MF');lo=v.min(0);hi=v.max(0);assert min(lo)>-.0001 and max(hi)<256
            for l,h in bounds:assert any(hi+4<l) or any(h+4<lo)
            bounds.append((lo,hi))
assert len(checks)==12
b=(out/'model.glb').read_bytes();assert struct.unpack_from('<4sII',b)==(b'glTF',2,len(b));n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);assert not any('uri' in i for i in g['images']+g['buffers']);assert all('bufferView' in i for i in g['images']);prims=[pr for m in g['meshes'] for pr in m['primitives']];a=[g['accessors'][pr['attributes']['POSITION']] for pr in prims];size=1000*(np.max([x['max'] for x in a],0)-np.min([x['min'] for x in a],0));assert np.allclose(size,[132,104,56],atol=.0001);checks['GLB']={'meshes':len(g['meshes']),'triangles':sum(g['accessors'][pr['indices']]['count']//3 for pr in prims),'images':len(g['images']),'materials':len(g['materials']),'xyz_mm':size.round(5).tolist()};assert checks['GLB']['triangles']==33688 and len(g['images'])==2
print(json.dumps(checks,indent=2));(out/'VALIDATION.json').write_text(json.dumps(checks,indent=2))
