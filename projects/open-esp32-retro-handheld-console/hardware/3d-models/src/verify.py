"""Round trip print files. BVH candidates, including neighbours, with exact integer triangle predicates on 1e-9 mm grid."""
import bpy,bmesh,struct,zipfile,json,pathlib,collections,xml.etree.ElementTree as ET
from mathutils.bvhtree import BVHTree
from mathutils import Vector
out=pathlib.Path('output');root=out/'print';report={}
def sub(p,q):return (p[0]-q[0],p[1]-q[1],p[2]-q[2])
def dot(p,q):return p[0]*q[0]+p[1]*q[1]+p[2]*q[2]
def cross(p,q):return (p[1]*q[2]-p[2]*q[1],p[2]*q[0]-p[0]*q[2],p[0]*q[1]-p[1]*q[0])
def edges(t):return ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))
def normal(t):return cross(sub(t[1],t[0]),sub(t[2],t[0]))
def inside(p,t,n):return all(dot(cross(sub(b,a),sub(p,a)),n)>=0 for a,b in edges(t))
def pierce(s,t,n):
 for a,b in edges(s):
  u=dot(n,sub(a,t[0]));v=dot(n,sub(b,t[0]))
  if u*v>0 or a in t or b in t:continue
  if u==0 and inside(a,t,n) or v==0 and inside(b,t,n):return True
  if u*v<0:
   h=sub(b,a);sign=[dot(h,cross(sub(c,a),sub(d,a))) for c,d in edges(t)]
   if min(sign)>=0 or max(sign)<=0:return True
  if u==0 and v==0:
   for c,d in edges(t):
    if dot(cross(sub(b,a),sub(c,a)),n)*dot(cross(sub(b,a),sub(d,a)),n)<0 and dot(cross(sub(d,c),sub(a,c)),n)*dot(cross(sub(d,c),sub(b,c)),n)<0:return True
 return False
def collision(s,t,na,nb):
 common=set(s).intersection(t)
 if len(common)==2:
  p,q=common;v=next(i for i in t if i not in common)
  if dot(sub(v,p),na)!=0:return False
  w=next(i for i in s if i not in common);return dot(cross(sub(q,p),sub(v,p)),cross(sub(q,p),sub(w,p)))>=0
 return pierce(s,t,nb) or pierce(t,s,na)
def check(vs,fs):
 bm=bmesh.new();verts=[bm.verts.new(v) for v in vs]
 for f in fs:bm.faces.new([verts[i] for i in f])
 bm.normal_update();bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);vb=sum(not v.is_manifold for v in bm.verts);vol=bm.calc_volume(signed=True);bm.free()
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=True,epsilon=.000001);v=[tuple(round(x*1e9) for x in p) for p in vs];tris=[tuple(v[i] for i in f) for f in fs];norms=[normal(t) for t in tris];deg=sum(n==(0,0,0) for n in norms);hits=[]
 for i,j in tree.overlap(tree):
  if i>=j:continue
  if collision(tris[i],tris[j],norms[i],norms[j]):hits.append([i,j])
 if hits:print('HITS',[(fs[i],fs[j],tris[i],tris[j]) for i,j in hits[:2]],flush=True)
 return dict(vertices=len(vs),triangles=len(fs),size_xyz=[round(max(k)-min(k),6) for k in zip(*vs)],volume_mm3=round(vol,5),bad_edges=bad,nonmanifold_verts=vb,degenerates=deg,self_intersections=len(hits),examples=hits[:6])
def stl(file):
 buf=file.read_bytes();n=struct.unpack_from('<I',buf,80)[0];assert len(buf)==84+50*n;d={};f=[]
 for row in struct.iter_unpack('<12fH',buf[84:]):f.append(tuple(d.setdefault(row[j:j+3],len(d)) for j in [3,6,9]))
 return list(d),f
layout=json.load(open(root/'layout.json'))
for plate,items in layout.items():
 v0,f0=stl(root/(plate+'.stl'));vi=[];fi=[];boxes=[]
 with zipfile.ZipFile(root/(plate+'.3mf')) as az:
  assert az.testzip()==None;doc=ET.fromstring(az.read('3D/3dmodel.model'));assert doc.get('unit')=='millimeter';assert len(doc.findall('.//{*}item'))==len(items)
  for obj in doc.findall('.//{*}object'):
   name=obj.get('name');verts=[tuple(float(p.get(a)) for a in 'xyz') for p in obj.findall('.//{*}vertex')];faces=[tuple(int(p.get(a)) for a in ('v1','v2','v3')) for p in obj.findall('.//{*}triangle')];box=[(min(k),max(k)) for k in zip(*verts)];assert abs(box[2][0])<1e-5;assert all(any(box[i][0]>o[i][1] or o[i][0]>box[i][1] for i in range(2)) for o in boxes);boxes.append(box)
   fi.extend(tuple(len(vi)+q for q in f) for f in faces);vi+=verts
   v2,f2=stl(root/'single'/(name+'.stl'));a=check(v2,f2);b=check(verts,faces);org=bpy.data.objects[name];c=check([tuple(v.co) for v in org.data.vertices],[tuple(p.vertices) for p in org.data.polygons]);report[name]={'single_stl':a,'plate_3mf':b,'scene':c};print(name,[d['self_intersections'] for d in (a,b,c)],flush=True)
   assert max(abs(p-q) for p,q in zip(sorted(a['size_xyz']),sorted(c['size_xyz'])))<.0001
 assert len(fi)==len(f0);err=max(abs(u-v) for f,g in zip(fi,f0) for i,j in zip(f,g) for u,v in zip(vi[i],v0[j]));assert err<1e-8;report[plate]={'stl':check(v0,f0),'stl_3mf_peak_error_mm':err,'aabb':boxes}
json.dump(report,open(out/'qa'/'roundtrip.json','w'),indent=2)
for name,rec in report.items():
 for d in rec.values():
  if type(d)==dict and not (d['bad_edges']==d['nonmanifold_verts']==d['degenerates']==d['self_intersections']==0 and d['volume_mm3']>0):raise ValueError((name,d))
