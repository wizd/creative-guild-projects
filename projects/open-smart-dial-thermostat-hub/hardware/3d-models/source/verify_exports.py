# MIT. Run with Blender, passing the output directory after --. Read actual bytes, weld STL/glTF seams within each part only.
from pathlib import Path
import json,sys,struct,zipfile,collections,xml.etree.ElementTree as ET
from mathutils.bvhtree import BVHTree
from mathutils import Vector
p=Path(sys.argv[sys.argv.index('--')+1]);out={};ref=json.loads((p/'validation/geometry.json').read_text())['parts']
def test(n,v,t,count):
    edges=collections.Counter((a,b) for f in t for a,b in zip(f,f[1:]+f[:1]));bad=sum(k!=1 or edges[b,a]!=1 for (a,b),k in edges.items());assert not bad,(n,bad)
    tree=BVHTree.FromPolygons(v,t,all_triangles=True);sets=[set(f) for f in t];collide=[(a,b) for a,b in tree.overlap(tree) if a<b and not sets[a]&sets[b]];assert not collide,(n,collide[:3]);assert len(t)==count,(n,len(t),count)
    vv=[Vector(a) for a in v];vol=sum(vv[a].dot((vv[b]-vv[a]).cross(vv[c]-vv[a])) for a,b,c in t)/6;assert vol>0
    assert min((vv[b]-vv[a]).cross(vv[c]-vv[a]).length for a,b,c in t)>0
    size=[round(max(r)-min(r),5) for r in zip(*v)];out[n]=dict(size_mm=size,tris=len(t),nonmanifold=bad,self_intersections=len(collide),signed_volume_mm3=round(vol,5))
    if n.split('/')[-1] in ref:
        row=ref[n.split('/')[-1]];dim=[b-a for a,b in row['bounds_mm']];assert max(abs(x-y) for x,y in zip(size,[dim[0],dim[2],dim[1]]))<.00005,n
    return size
def welded(n,triangles,count):
    idx={};t=[tuple(idx.setdefault(tuple(pt),len(idx)) for pt in f) for f in triangles];return test(n,list(idx),t,count)
def stl(q,n,count):
    b=q.read_bytes();assert len(b)==84+50*struct.unpack_from('<I',b,80)[0];return welded(n,((row[3:6],row[6:9],row[9:12]) for row in struct.iter_unpack('<12fH',b[84:])),count)
for n,row in ref.items():stl(p/'parts'/(n+'.stl'),'STL/'+n,row['tris'])
def three(name):
    with zipfile.ZipFile(p/name) as z:
        assert not z.testzip();xml=ET.fromstring(z.read('3D/3dmodel.model'));assert xml.get('unit')=='millimeter'
    allv=[];total=0;obs=xml.findall('.//{*}object');assert [x.get('id') for x in obs]==[x.get('objectid') for x in xml.findall('.//{*}item')]
    for o in obs:
        n=o.get('name');v=[tuple(float(x.get(k)) for k in 'xyz') for x in o.findall('.//{*}vertex')];t=[tuple(int(x.get(k)) for k in ['v1','v2','v3']) for x in o.findall('.//{*}triangle')];test(name+'/'+n,v,t,ref[n]['tris']);allv+=v;total+=len(t)
    out[name]=dict(count=len(obs),tris=total,size_mm=[round(max(r)-min(r),5) for r in zip(*allv)]);return total
three('model.3mf');stl(p/'model.stl','model.stl',three('prototype.3mf'))
b=(p/'model.glb').read_bytes();magic,version,size,n,jtype=struct.unpack_from('<4sIII4s',b);assert (magic,version,size,jtype)==(b'glTF',2,len(b),b'JSON');data=json.loads(b[20:20+n]);start=28+n
assert all('uri' not in a for a in data['images']+data['buffers']);assert all(not set(('matrix','translation','rotation','scale')).intersection(a) for a in data['nodes'])
def access(i):
    a=data['accessors'][i];view=data['bufferViews'][a['bufferView']];offset=start+view.get('byteOffset',0)+a.get('byteOffset',0);fmt=struct.Struct('<'+{5126:'3f',5125:'I',5123:'H',5121:'B'}[a['componentType']]);return [fmt.unpack_from(b,offset+j*view.get('byteStride',fmt.size)) for j in range(a['count'])]
allv=[];total=0
for m in data['meshes']:
    n=m['name'];tt=[]
    for prim in m['primitives']:
        v=[tuple(1000*u for u in x) for x in access(prim['attributes']['POSITION'])];allv+=v;ids=access(prim['indices']);tt.extend(tuple(v[q[0]] for q in ids[j:j+3]) for j in range(0,len(ids),3))
    welded('GLB/'+n,tt,ref[n]['tris']);total+=len(tt)
out['model.glb']=dict(count=len(data['meshes']),materials=len(data['materials']),images=len(data['images']),size_mm=[round(max(r)-min(r),5) for r in zip(*allv)],tris=total)
for n in ('model.glb','model.3mf'):
    print(n,out[n]);assert out[n]['count']==48 and max(abs(a-b) for a,b in zip(out[n]['size_mm'],(86,86,28)))<.0001
print(out['prototype.3mf'],out['model.stl']);(p/'validation/exports.json').write_text(json.dumps(out,indent=1));print('PASS')
