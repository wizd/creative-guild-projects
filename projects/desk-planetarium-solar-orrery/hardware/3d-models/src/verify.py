# Read the actual STL and Core 3MF packages back from disk, independent of Blender.
from pathlib import Path
import zipfile,struct,collections,numpy as np,xml.etree.ElementTree as ET,json,csv,itertools
out=Path(__file__).resolve().parent.parent
meshes={};checks=[]
for p in sorted([*list((out/'stl').glob('*.stl')),out/'fit_test.stl']):
 b=p.read_bytes();n=struct.unpack_from('<I',b,80)[0];assert len(b)==84+50*n
 t=np.frombuffer(b,offset=84,dtype=[('no','<f4',3),('v','<f4',(3,3)),('tag','<u2')])['v'].astype(float);meshes[p.stem]=t
 assert np.isfinite(t).all() and t[:,:,2].min()==0
 v,f=np.unique(t.reshape(-1,3),axis=0,return_inverse=True);f=f.reshape(-1,3);cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);vol=np.einsum('ij,ij->',cross,t[:,0])/6
 assert vol>0 and np.min(np.linalg.norm(cross,axis=1))>0
 edges=collections.Counter();graph=collections.defaultdict(set)
 for a,b,c in f:
  edges.update(((a,b),(b,c),(c,a)));graph[a].add(b);graph[b].add(c);graph[c].add(a)
 assert all(count==1 and edges[b,a]==1 for (a,b),count in edges.items())
 used={0};stack=[0]
 while stack:
  more=graph[stack.pop()]-used;used.update(more);stack.extend(more)
 assert len(used)==len(v)
 checks.append((p.stem,n,round(vol,3)))
seen=[];total=0;maxdiff=0
for file in sorted((out/'plates').glob('*.3mf')):
 with zipfile.ZipFile(file) as z:
  assert z.testzip() is None;root=ET.fromstring(z.read('3D/3dmodel.model'));assert root.attrib['unit']=='millimeter';rect=[]
  offsets={o.attrib['objectid']:np.array([float(k) for k in o.attrib['transform'].split()[-3:]]) for o in root.findall('.//{*}item')}
  for obj in root.findall('.//{*}object'):
   name=obj.attrib['name'];v=np.array([[float(t.attrib[k]) for k in 'xyz'] for t in obj.findall('.//{*}vertex')]);f=np.array([[int(t.attrib[k]) for k in ('v1','v2','v3')] for t in obj.findall('.//{*}triangle')]);assert name in meshes
   delta=np.max(abs(v[f]-meshes[name]));assert delta<.00002;maxdiff=max(maxdiff,delta);total+=len(f);seen.append(name);w=v+offsets[obj.attrib['id']];assert min(w[:,:2].min(0))>0 and max(w[:,:2].max(0))<256 and w[:,2].min()==0
   rect.append((w.min(0),w.max(0)))
  for (a,b),(c,d) in itertools.combinations(rect,2):assert min((np.minimum(b,d)-np.maximum(a,c))[:2])<=-4.999
  print(file.name,len(rect),'PASS')
assert sorted(seen)==sorted(meshes);assert len(seen)==66
print('STL / 3MF PASS',len(checks),total,maxdiff)
print('Volume mm3 excluding fit coupon',sum(r[-1] for r in checks if r[0]!='fit_test'))
