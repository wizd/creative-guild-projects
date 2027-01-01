# SPDX-License-Identifier: MIT
# Run via blender -b --factory-startup -P output/source/verify.py
from pathlib import Path
from collections import Counter
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
from xml.etree import ElementTree as ET
import struct,csv,zipfile,json,sys,bpy
root=Path('output');P=root/'print';summary={};ns='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}'
def inspect(vs,ts,label):
    assert len(set(vs))==len(vs),label
    edges=Counter((v[i-1],v[i]) for v in ts for i in range(3));bad=sum(n!=1 or edges[(j,i)]!=1 for (i,j),n in edges.items());assert not bad,(label,bad)
    B=BVHTree.FromPolygons(vs,ts,all_triangles=True,epsilon=0);hits=[(i,j) for i,j in B.overlap(B) if i<j and set(ts[i]).isdisjoint(ts[j])];assert not hits,(label,hits[:5]);vol=0
    for a,b,c in ts:
        x,y,z=map(V,(vs[a],vs[b],vs[c]));assert (y-x).cross(z-x).length>1e-9,label;vol+=x.dot(y.cross(z))/6
    assert vol>0,(label,vol);assert abs(min(z for x,y,z in vs))<.0001,label
    return len(ts)
def readstl(f):
    d=f.read_bytes();n=struct.unpack_from('<I',d,80)[0];assert len(d)==84+50*n;idx={};ts=[]
    for q in struct.iter_unpack('<12fH',d[84:]):ts.append(tuple(idx.setdefault(tuple(q[i:i+3]),len(idx)) for i in (3,6,9)))
    return list(idx),ts
index=list(csv.DictReader((P/'index.csv').open()));assert len(index)==len(list((P/'parts').glob('*.stl')))
for f in sorted((P/'plates').glob('*.3mf')):
    with zipfile.ZipFile(f) as z:
        assert z.testzip()==None;m=ET.fromstring(z.read('3D/3dmodel.model'))
    assert m.get('unit')=='millimeter';r=m.find(ns+'resources');items=m.find(ns+'build');assert len(r)==len(items);n=0;bounds=[];ordered=[]
    for obj,it in zip(r,items):
        assert obj.get('id')==it.get('objectid');rec=next(x for x in index if x['plate']==f.stem and x['id']==obj.get('id'));assert rec['part']==obj.get('name');mesh=obj.find(ns+'mesh');v=[tuple(float(u.get(k)) for k in 'xyz') for u in mesh.find(ns+'vertices')];t=[tuple(int(u.get(k)) for k in ['v1','v2','v3']) for u in mesh.find(ns+'triangles')];n+=inspect(v,t,rec['part']);a,b=readstl(P/'parts'/rec['single_stl']);assert inspect(a,b,rec['single_stl'])==len(t)==int(rec['triangles']);offset=list(map(float,it.get('transform').split()[-3:]));ordered.extend(tuple(x+y for x,y in zip(v[j],offset)) for tri in t for j in tri);x,y=offset[:2];w,h,H=map(max,zip(*v));assert 0<=x<x+w<220 and 0<=y<y+h<220
        for u,l,U,L in bounds:assert u>=x+w+4.99 or x>=U+4.99 or l>=y+h+4.99 or y>=L+4.99
        bounds.append((x,y,x+w,y+h))
    a,b=readstl(f.with_suffix('.stl'));assert inspect(a,b,f.name)==n;delta=max(abs(x-y) for p,q in zip(ordered,(a[j] for tri in b for j in tri)) for x,y in zip(p,q));assert delta<.00004
    summary[f.stem]={'objects':len(items),'triangles':n,'max_xyz_delta_mm':delta,'bad_edges':0,'nonadjacent_triangle_hits':0};print(f.name,len(items),n)
(root/'qa/plates.json').write_text(json.dumps(summary,indent=2));print('TOTAL',sum(x['objects'] for x in summary.values()))
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str((root/'model.glb').resolve()));bpy.context.view_layer.update();obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@v.co for o in obs for v in o.data.vertices];dims=[round(1000*(max(a)-min(a)),4) for a in zip(*points)];report={'meshes':len(obs),'materials':len(bpy.data.materials),'triangles':sum(len(o.data.polygons) for o in obs),'mm':dims};print('GLB',report);assert [round(x,2) for x in dims]==[145.88,136.,245.17] and len(obs)==104 and report['triangles']==sum(int(r['triangles']) for r in index if not r['plate'].startswith('L_'));(root/'qa/glb.json').write_text(json.dumps(report,indent=2))
