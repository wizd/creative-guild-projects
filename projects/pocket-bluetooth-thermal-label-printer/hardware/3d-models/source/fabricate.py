# MIT · Copyright (c) 2026 Creative Guild Contributors
# blender -b work/mechanism.blend -P output/source/fabricate.py
from pathlib import Path
import bpy,struct,zipfile,math,itertools,json,numpy as np,xml.etree.ElementTree as ET
from collections import Counter
from mathutils.bvhtree import BVHTree
from mathutils import Vector
root=Path(__file__).resolve().parent.parent;work=root.parent/'work';(root/'STL').mkdir(exist_ok=True);(root/'verification').mkdir(exist_ok=True)
items=[];records={};plate=[]
for o in bpy.context.scene.objects:
 if not o['fab']:continue
 n=o.name;v=np.array([tuple(a.co) for a in o.data.vertices]);t=np.array([tuple(p.vertices) for p in o.data.polygons]);I=np.eye(3,dtype=int)
 if n.startswith('A02'):I=np.diag((1,-1,-1))
 if n.startswith(('R03','R04','U01','D07','U06','D01','D10')):I=np.array([[0,0,-1],[0,1,0],[1,0,0]])
 if n.startswith(('U07','C06')):I=np.array([[1,0,0],[0,0,-1],[0,1,0]])
 v=v@I.T;v-=v.min(0);dims=v.max(0)
 if dims[0]<dims[1]:v=v[:,[1,0,2]];v[:,1]*=-1;v-=v.min(0);dims=v.max(0)
 items.append((n,v,t,dims))
items.sort(key=lambda a:(-a[3][1],-a[3][0],a[0]));x=y=5;rh=0
# Bounding-box shelf layout. Each object is individually selectable in the 3MF.
for n,v,t,d in items:
 if x+d[0]>242:x=5;y+=rh+4;rh=0
 plate.append((n,(v+[x,y,0]).astype('f'),t));x+=d[0]+4;rh=max(rh,d[1]);records[n]=dict(origin=[round(float(z),5) for z in plate[-1][1].min(0)],size=[round(float(z),5) for z in d],tris=len(t))
print('Plate extent Y',y+rh,flush=True);assert y+rh<=250
fmt=np.dtype([('normal','<f4',3),('vertices','<f4',(3,3)),('attr','<u2')]);assert fmt.itemsize==50
def triangles(v,t):
 a=np.zeros(len(t),fmt);p=v[t];n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);L=np.linalg.norm(n,axis=1);assert L.min()>0;a['vertices']=p;a['normal']=n/L[:,None];return a
def stl(path,a):
 path.write_bytes(b'LabelSnap BT | mm | MIT'.ljust(80,b' ')+struct.pack('<I',len(a))+a.tobytes());r=path.read_bytes();count=struct.unpack_from('<I',r,80)[0];assert count==len(a) and len(r)==84+50*count;st=np.frombuffer(r,dtype=fmt,offset=84);assert np.array_equal(st,a);return st['vertices']
def verify(v,t):
 v=np.asarray(v);p=v[t].astype('d');edges=Counter((int(a),int(b)) for f in t for a,b in zip(f,[f[1],f[2],f[0]]));assert all(k==1 and edges[(b,a)]==1 for (a,b),k in edges.items());vol=np.einsum('ij,ij->',p[:,0],np.cross(p[:,1],p[:,2]))/6;assert vol>0
 b=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);assert not any(i<j and not set(t[i])&set(t[j]) for i,j in b.overlap(b));return round(float(vol),5)
xml=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">LabelSnap BT - Phase 1</metadata><metadata name="Designer">Creative Guild Contributors</metadata><resources>'];allst=[]
for j,((n,v,t,d),(_,w,_)) in enumerate(zip(items,plate),1):
 xyz=stl(root/'STL'/(n+'.stl'),triangles(v.astype('f'),t));points,faces=np.unique(xyz.reshape(-1,3),axis=0,return_inverse=True);records[n]['stl_mm3']=verify(points,faces.reshape(-1,3));allst.append(triangles(w,t))
 xml.append(f'<object id="{j}" type="model" name="{n}"><mesh><vertices>');xml.extend('<vertex x="%.9g" y="%.9g" z="%.9g"/>'%tuple(pt) for pt in w);xml.append('</vertices><triangles>');xml.extend('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(tri) for tri in t);xml.append('</triangles></mesh></object>')
xml.append('</resources><build>');xml.extend(f'<item objectid="{j+1}"/>' for j in range(len(plate)));xml.append('</build></model>')
with zipfile.ZipFile(root/'model.3mf','w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',''.join(xml))
xyz=stl(root/'model.stl',np.concatenate(allst));vv,tt=np.unique(xyz.reshape(-1,3),axis=0,return_inverse=True);total=verify(vv,tt.reshape(-1,3))
with zipfile.ZipFile(root/'model.3mf') as z:
 assert z.testzip() is None;tree=ET.fromstring(z.read('3D/3dmodel.model'));assert tree.get('unit')=='millimeter';obs=tree.findall('.//{*}object');assert len(obs)==len(tree.findall('.//{*}item'))==len(plate)
 for ob,(n,w,t) in zip(obs,plate):
  assert ob.get('name')==n;v=np.array([[float(a.get(i)) for i in 'xyz'] for a in ob.findall('.//{*}vertex')],'f');f=np.array([[int(a.get(i)) for i in ('v1','v2','v3')] for a in ob.findall('.//{*}triangle')]);assert np.array_equal(v,w) and np.array_equal(f,t);records[n]['3mf_mm3']=verify(v,f);assert abs(records[n]['stl_mm3']-records[n]['3mf_mm3'])<.05
for (_,a,_),(_,b,_) in itertools.combinations(plate,2):assert max((a.min(0)-b.max(0)).max(),(b.min(0)-a.max(0)).max())>3.99
print('Printed parts verified',len(plate),len(xyz),total,flush=True)
# Re-open the actual GLB. Verify dimensions including the hinge hierarchy.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(root/'model.glb'));bpy.context.view_layer.update();objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];p=np.array([tuple(o.matrix_world@v.co) for o in objs for v in o.data.vertices])*1000;dims=p.max(0)-p.min(0);assert len(objs)==54 and np.max(abs(dims-[106,84,44]))<.001
rep=dict(plate_mm=(xyz.max((0,1))-xyz.min((0,1))).tolist(),volume_mm3=total,print_objects=records,plate_triangles=len(xyz),glb_size_mm=dims.tolist(),glb_meshes=len(objs),glb_tris=sum(len(o.data.polygons) for o in objs),glb_textures=len([i for i in bpy.data.images if i.packed_file]));print({k:v for k,v in rep.items() if k!='print_objects'});(root/'verification'/'roundtrip.json').write_text(json.dumps(rep,indent=1))
