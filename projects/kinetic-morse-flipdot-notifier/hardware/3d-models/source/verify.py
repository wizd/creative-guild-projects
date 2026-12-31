# MIT. Check serialized geometry and normalize glTF time origin (Blender uses frame 1).
import numpy as np,struct,json,zipfile,math,xml.etree.ElementTree as ET,itertools
from collections import Counter
from pathlib import Path
out=Path('output');q={};gp=out/'model.glb';b=gp.read_bytes();magic,v,L,jlen,kind=struct.unpack_from('<4s4I',b);assert magic==b'glTF' and L==len(b) and v==2
g=json.loads(b[20:20+jlen]);blob=bytearray(b[28+jlen:]);a,=g['animations'];a['name']='UP | ..- .--.';assert len(a['channels'])==7
def ary(i,w):
 t=g['accessors'][i];vi=g['bufferViews'][t['bufferView']];assert t['componentType']==5126;return np.frombuffer(blob,dtype='<f4',count=t['count']*w,offset=vi.get('byteOffset',0)+t.get('byteOffset',0)).reshape(-1,w)
for idx in set(s['input'] for s in a['samplers']):
 t=ary(idx,1);assert len(t)==121 and abs(t[-1]-t[0]-5)<1e-5;t[:]=np.arange(121).reshape(-1,1)/24;g['accessors'][idx].update(min=[0],max=[5])
text=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode();text+=b' '*(-len(text)%4);gp.write_bytes(struct.pack('<4s4I',magic,v,len(text)+len(blob)+28,len(text),kind)+text+struct.pack('<I4s',len(blob),b'BIN\x00')+blob)
b=gp.read_bytes();jlen=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+jlen]);blob=b[28+jlen:];a=g['animations'][0];q['glb']={'nodes':len(g['nodes']),'meshes':len(g['meshes']),'materials':len(g['materials']),'tris':sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']),'rotations':{}}
for c in a['channels']:
 assert c['target']['path']=='rotation';n=g['nodes'][c['target']['node']];name=n['name'];i=int(name[1:3])-1;sam=a['samplers'][c['sampler']];t=ary(sam['input'],1);r=ary(sam['output'],4);assert np.isclose(t[0],0) and np.isclose(t[-1],5) and np.allclose(np.linalg.norm(r,axis=1),1,atol=.00001);angle=np.degrees(2*np.arctan2(np.abs(r[:,1]),np.abs(r[:,3])));start=[0,10,20,50,60,80,100][i];u=np.clip((np.arange(121)-start)/5,0,1);assert np.max(np.abs(180*(1-u*u*(3-2*u))-angle))<.001;assert np.allclose(n['translation'],[(i-3)*.025,.0365,.0169]);q['glb']['rotations'][name]=[round(start/24,6),round((start+5)/24,6)]
assert len(q['glb']['rotations'])==7
# Recalculate edge pairing, signed volumes and bounds directly on exported triangles.
def test(A):
 a,b,c=A.transpose(1,0,2);n=np.cross(b-a,c-a);area=np.linalg.norm(n,axis=1)*.5;vol=np.einsum('ij,ij->',a,n)/6;verts,k=np.unique(A.reshape(-1,3),axis=0,return_inverse=True);k=k.reshape(-1,3);e=Counter((x,y) for u,v,w in k for x,y in [(u,v),(v,w),(w,u)]);assert vol>0 and area.min()>1e-10 and all(cnt==1 and e[v,u]==1 for (u,v),cnt in e.items());return float(vol),len(verts),float(area.min())
with zipfile.ZipFile(out/'model.3mf') as z:
 assert not z.testzip();root=ET.fromstring(z.read('3D/3dmodel.model'));assert root.get('unit')=='millimeter';ns='{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}';bounds=[];assert len(root.find(ns+'build'))==12;q['parts']={}
 for o,it in zip(root.find(ns+'resources'),root.find(ns+'build')):
  assert o.get('id')==it.get('objectid');name=o.get('name');vs,fs=o[0];pts=np.array([[float(v.get(k)) for k in 'xyz'] for v in vs]);faces=np.array([[int(t.get(k)) for k in ['v1','v2','v3']] for t in fs]);V,N,small=test(pts[faces]);stl=(out/'stl'/(name+'.stl')).read_bytes();cnt=struct.unpack_from('<I',stl,80)[0];assert cnt==len(faces) and len(stl)==84+50*cnt
  st=np.frombuffer(stl,dtype=[('n','<3f4'),('v','<9f4'),('attr','<u2')],offset=84)['v'].reshape(-1,3,3).astype(float);V2,N2,tiny=test(st);assert abs(V2-V)<.2 and N2==N and np.max(abs(st-pts[faces]))<.00002
  off=np.array(list(map(float,it.get('transform').split()[-3:])));lo=pts.min(axis=0)+off;hi=pts.max(axis=0)+off;assert lo[2]==0 and min(lo[:2])>0 and max(hi[:2])<256;bounds.append((lo,hi));q['parts'][name]=[len(faces),round(V,3),round(tiny,9)]
 for (l1,h1),(l2,h2) in itertools.combinations(bounds,2):assert np.any(np.maximum(l1,l2)[:2]>np.minimum(h1,h2)[:2])
q['3mf_total_mm3']=round(sum(row[1] for row in q['parts'].values()),3);print(q);Path('work/verified.json').write_text(json.dumps(q,indent=2))
