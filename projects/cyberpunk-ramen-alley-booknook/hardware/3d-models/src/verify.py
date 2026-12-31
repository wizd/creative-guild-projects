"""Blender 5.3, independent verification of the serialized kit. Run via blender -b -P src/verify.py"""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bmesh,numpy as np,struct,zipfile,json,xml.etree.ElementTree as ET
from collections import Counter
root=Path(__file__).resolve().parent.parent
results={}
def check(tag,verts,tris,expected,on_bed):
    v=np.array(verts,dtype=float);t=np.array(tris,dtype=int)
    bm=bmesh.new();vs=[bm.verts.new(q) for q in v]
    for a,b,c in t:bm.faces.new((vs[a],vs[b],vs[c]))
    bm.normal_update();nm=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)+sum(not x.is_manifold for x in vs)
    volume=bm.calc_volume(signed=True);deg=sum(f.calc_area()<1e-10 for f in bm.faces)
    pending=set(vs);count=0
    while pending:
        todo=[pending.pop()];count+=1
        while todo:
            a=todo.pop()
            for e in a.link_edges:
                b=e.other_vert(a)
                if b in pending:pending.remove(b);todo.append(b)
    bm.free()
    tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    hits=[(a,b) for a,b in tree.overlap(tree) if a<b and not set(t[a]).intersection(t[b])]
    results[tag]=dict(triangles=len(t),shells=count,nonmanifold=nm,self_hits=len(hits),degenerate=deg,volume_mm3=round(volume,4),bounds_mm=(v.max(0)-v.min(0)).round(4).tolist())
    assert not nm and not hits and not deg and count==expected and volume>0,(tag,results[tag],hits[:5])
    if on_bed:assert abs(v[:,2].min())<1e-5 and v.min()>-.001 and v.max()<=256
for folder in ('parts','plates'):
    for p in sorted((root/folder).glob('*.stl')):
        data=p.read_bytes();length=struct.unpack_from('<I',data,80)[0];assert len(data)==84+length*50
        a=np.frombuffer(data,dtype=[('normal','<3f4'),('points','<9f4'),('att','<u2')],offset=84)
        v,indices=np.unique(a['points'].reshape(-1,3),axis=0,return_inverse=True)
        n=1 if folder=='parts' else [2,1,1,3,8,13][int(p.name[:2])-1]
        check(str(p.relative_to(root)),v,indices.reshape(-1,3),n,True)
for p in [root/'assembly.3mf']+sorted((root/'plates').glob('*.3mf')):
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        doc=ET.fromstring(z.read('3D/3dmodel.model'));assert doc.attrib['unit']=='millimeter'
        obs=doc.findall('.//{*}object');assert len(obs)==len(doc.findall('.//{*}item'))
        for obj in obs:
            n=obj.attrib['name'];v=[tuple(float(x.attrib[j]) for j in 'xyz') for x in obj.iterfind('.//{*}vertex')];t=[tuple(int(x.attrib[j]) for j in ('v1','v2','v3')) for x in obj.iterfind('.//{*}triangle')];tag=p.name+'/'+n
            check(tag,v,t,1,p.name!='assembly.3mf');orig=results['parts/'+n+'.stl'];assert orig['triangles']==len(t) and abs(orig['volume_mm3']-results[tag]['volume_mm3'])<.3
buf=(root/'model.glb').read_bytes();magic,version,size,l,kind=struct.unpack_from('<4s4I',buf);assert magic==b'glTF' and version==2 and size==len(buf)
j=json.loads(buf[20:20+l]);prims=[p for m in j['meshes'] for p in m['primitives']];acc=j['accessors'];sc=[acc[p['attributes']['POSITION']] for p in prims];mins=np.min([a['min'] for a in sc],axis=0);maxs=np.max([a['max'] for a in sc],axis=0)
res=dict(meshes=len(j['meshes']),materials=len(j['materials']),triangles=sum(acc[p['indices']]['count']//3 for p in prims),xyz_mm=((maxs-mins)*1000).round(4).tolist(),emissive=[m['name'] for m in j['materials'] if m.get('emissiveFactor')]);assert np.allclose(res['xyz_mm'],[115,225,185]) and res['meshes']==28 and all('material' in p for p in prims)
assert len(results)==90 and res['triangles']==sum(r['triangles'] for k,r in results.items() if k.startswith('parts/'))
(root/'qa'/'roundtrip.json').write_text(json.dumps(dict(glb=res,meshes=results),indent=2));print('VERIFIED',len(results),res)
