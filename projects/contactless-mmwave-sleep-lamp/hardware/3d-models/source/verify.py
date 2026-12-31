# SPDX-License-Identifier: MIT
# Blender 5.3, run on work/02_assembly.blend after export. Unit = mm unless noted.
import bpy,struct,zipfile,json,math,itertools
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path('output');report={'print':{},'aperture':{}};scene=bpy.context.scene
stats=json.loads((root/'geometry.json').read_text());archive=zipfile.ZipFile(root/'model.3mf');assert archive.testzip() is None
model=ET.fromstring(archive.read('3D/3dmodel.model'));assert model.get('unit')=='millimeter';transforms={o.get('objectid'):np.array(list(map(float,o.get('transform').split()))[-3:]) for o in model.findall('.//{*}item')};assert len(transforms)==6
solids=[]
for obj in model.findall('.//{*}object'):
    name=obj.get('name');stl=(root/'stl'/(name+'.stl')).read_bytes();n=struct.unpack_from('<I',stl,80)[0];assert len(stl)==84+50*n
    xyz=np.frombuffer(stl,dtype=[('normal','<f4',3),('v','<f4',(3,3)),('extra','<u2')],offset=84)['v'].astype(float)
    verts=np.array([[float(p.get(axis)) for axis in 'xyz'] for p in obj.iterfind('.//{*}vertex')]);faces=np.array([[int(f.get(i)) for i in ['v1','v2','v3']] for f in obj.iterfind('.//{*}triangle')]);assert len(faces)==n==stats[name]['triangles'];assert np.max(abs(verts[faces]-xyz))<.00001
    # Weld by binary STL coordinates. Confirm opposing edge pairs and positive volume independently.
    uniq,ind=np.unique(xyz.reshape(-1,3),axis=0,return_inverse=True);idx=ind.reshape(-1,3);assert len(uniq)==len(verts)
    for triangles in [idx,faces]:
        e=np.vstack((triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[2,0]])).astype(np.int64);keys=np.sort(e[:,0]*len(verts)+e[:,1]);assert np.all(np.diff(keys)>0) and np.array_equal(keys,np.sort(e[:,1]*len(verts)+e[:,0]))
    vol=(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])*xyz[:,0]).sum()/6;assert vol>0;assert abs(uniq[:,2].min())<1e-6
    layout=verts+transforms[obj.get('id')];assert np.all(layout.min(0)>=0) and np.all(layout.max(0)[:2]<=320);tree=BVHTree.FromPolygons(layout.tolist(),faces.tolist(),all_triangles=True)
    for old in solids:assert not tree.overlap(old)
    solids.append(tree);report['print'][name]=dict(triangles=n,volume_mm3=round(vol,2),open_or_unpaired_edges=0,stl_matches_3mf=True,bed_origin_mm=transforms[obj.get('id')].tolist())
assert len(solids)==6
# Parallel normal bundles from the two rear board lands. Exclude radar components themselves.
def bvh(obs):
    v=[];f=[]
    for o in obs:
        n=len(v);v.extend([tuple(p.co*1000) for p in o.data.vertices]);f.extend([tuple(n+i for i in p.vertices) for p in o.data.polygons])
    return BVHTree.FromPolygons(v,f)
shell=bvh([scene.objects['P02_Veil']]);other=bvh([o for o in scene.objects if not o.name.startswith(('P02','P04','D0','H08','H09','H10'))]);a=math.radians(15);N=Vector((0,-math.cos(a),math.sin(a)));U=Vector((0,math.sin(a),math.cos(a)));O=Vector((0,-50,29.8))
for name,w,h,offset,depth in [('HLK-LD2410B',35,7,0,5),('MR60BHA1',35,30,-2.3,7)]:
    hits=[];block=0
    for x,y in itertools.product(np.linspace(-w/2,w/2,w*2+1),np.linspace(-h/2,h/2,h*2+1)):
        p=O+U*(y+offset)+Vector((x,0,0));p1=shell.ray_cast(p,N,30);assert p1[0]!=None;p2=shell.ray_cast(p1[0]+.01*N,N,3);assert p2[0]!=None
        if other.ray_cast(p,N,60)[0]!=None:block+=1
        hits.append((p1[3]-depth,p2[3]+.01,p1[0].z,p2[0].z))
    hits=np.array(hits);report['aperture'][name]=dict(rays=len(hits),blocked=block,assumed_depth=depth,min_air_mm=round(min(hits[:,0]),4),ray_path_plastic_mm=[round(min(hits[:,1]),4),round(max(hits[:,1]),4)],window_z=[round(min(hits[:,2]),4),round(max(hits[:,3]),4)],back_center_mm=[round(q,4) for q in O+U*offset]);assert not block and min(hits[:,0])>0
print(report['aperture']);data=(root/'model.glb').read_bytes();assert data[:4]==b'glTF' and struct.unpack_from('<I',data,8)[0]==len(data);j=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]]);print('GLB color',[(m['name'],m['primitives'][0]['attributes']) for m in j['meshes'] if 'Silk' in m['name']]);assert not j.get('images')
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str((root/'model.glb').resolve()));obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];v=[o.matrix_world@Vector(p) for o in obs for p in o.bound_box];report['glb']=dict(objects=len(obs),triangles=sum(len(o.data.polygons) for o in obs),mm=[round((max(a)-min(a))*1000,4) for a in zip(*v)],materials=len(j['materials']));assert report['glb']['mm']==[148,148,162] and len(obs)==49 and report['glb']['triangles']==sum(t['triangles'] for t in stats.values());print('roundtrip',report['glb']);(root/'validation.json').write_text(json.dumps(report,indent=2))
