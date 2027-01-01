# MIT • run in Blender 5.3 on 02_raw.blend. 3MF Core, mm. No vendor settings.
from pathlib import Path
import csv,sys,struct,json,zipfile,collections,xml.etree.ElementTree as ET,itertools
import bpy,bmesh,numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'source'));import inspect_mesh as qa
for d in ['checks','stl','plates']:(root/d).mkdir(exist_ok=True)
header=['id','mm_x','mm_y','mm_z','volume_cm3','vertices','triangles','open_edges','nonmanifold_edges','nonmanifold_vertices','self_cross','degenerate','shells','plate']
records=[];solid={};inventory=[]
def validate(v,f):
 t=v[f];cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);vol=np.sum(t[:,0]*cr)/6
 assert vol>0
 bm=bmesh.new();vs=[bm.verts.new(p) for p in v]
 for tri in f:bm.faces.new([vs[i] for i in tri])
 edge=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);bd=sum(e.is_boundary for e in bm.edges);bad=sum(not p.is_manifold for p in vs);dg=sum(np.linalg.norm(cr,axis=1)<1e-7);islands=0;unseen=set(vs)
 while unseen:
  stack=[unseen.pop()];islands+=1
  while stack:
   p=stack.pop()
   for e in p.link_edges:
    q=e.other_vert(p)
    if q in unseen:unseen.remove(q);stack.append(q)
 bm.free();si=len(qa.test(qa.mesh(v,f)));r=[int(k) for k in [bd,edge,bad,si,dg,islands]];assert r==[0,0,0,0,0,1],(name,r);return [*np.ptp(v,axis=0).round(4),round(float(vol)/1000,4),len(v),len(f),*r]
def stl(n,v,f):
 fp=root/'stl'/(n+'.stl');t=v[f];norm=qa.normal(t);buf=bytearray(b'Creative Guild / VT108 / millimeters'.ljust(80,b' ')+struct.pack('<I',len(f)))
 for e,q in zip(norm,t):buf+=struct.pack('<12fH',*e,*q.flatten(),0)
 fp.write_bytes(buf);b=fp.read_bytes();count=struct.unpack_from('<I',b,80)[0];assert len(b)==84+count*50
 raw=np.ndarray((count,9),dtype='<f4',buffer=b,offset=96,strides=(50,4)).reshape(-1,3);vv,idx=np.unique(raw,axis=0,return_inverse=True);return vv.astype(float),idx.reshape(-1,3)
def write3mf(file,layout):
 ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';model=ET.Element('model',{'xmlns':ns,'unit':'millimeter','xml:lang':'en-US'});ET.SubElement(model,'metadata',name='Title').text='VesaTilt Arm / '+file.stem;res=ET.SubElement(model,'resources');build=ET.SubElement(model,'build')
 for i,(n,x,y) in enumerate(layout,1):
  v,f=solid[n];ob=ET.SubElement(res,'object',id=str(i),type='model',name=n);m=ET.SubElement(ob,'mesh');vs=ET.SubElement(m,'vertices');ts=ET.SubElement(m,'triangles')
  for p in v:ET.SubElement(vs,'vertex',**dict(zip('xyz',map(lambda a:format(a,'.10g'),p))))
  for tri in f:ET.SubElement(ts,'triangle',**dict(zip(['v1','v2','v3'],map(str,tri))))
  ET.SubElement(build,'item',objectid=str(i),transform=f'1 0 0 0 1 0 0 0 1 {x:.5f} {y:.5f} 0')
 with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
 with zipfile.ZipFile(file) as z:
  assert z.testzip() is None;doc=ET.fromstring(z.read('3D/3dmodel.model'));bounds=[]
  for ob,item in zip(doc[1],doc[2]):
   n=ob.get('name');a,b=solid[n];x,y,z=map(float,item.get('transform').split()[-3:]);v=np.array([[float(p.get(k)) for k in 'xyz'] for p in ob[0][0]]);f=np.array([[int(t.get(k)) for k in ('v1','v2','v3')] for t in ob[0][1]]);assert np.array_equal(f,b) and np.max(abs(a-v))<1e-6;assert ob.get('id')==item.get('objectid');bounds.append((v.min(0)+[x,y,z],v.max(0)+[x,y,z]));
   if file.parent.name=='plates':
    validate(v,f);assert min(bounds[-1][0][:2])>3 and max(bounds[-1][1][:2])<217
  for (a,b),(c,d) in itertools.combinations(bounds,2):assert np.min(np.minimum(b,d)[:2]-np.maximum(a,c)[:2])< -2
  assert len(bounds)==len(layout)
for o in sorted(bpy.context.scene.objects,key=lambda o:o.name):
 if o.type!='MESH':continue
 name=o.name;m=o.data;m.calc_loop_triangles();f=np.array([t.vertices[:] for t in m.loop_triangles]);v=np.array([p.co[:] for p in m.vertices])*1000;inventory.append([name,o.users_collection[0].name,o.active_material.name,len(v),len(m.polygons),len(f),*np.ptp(v,axis=0).round(3),*np.round(np.array(o.location)*1000,3)])
 if not o.get('bed'):continue
 M=np.array(o['to_bed']).reshape(3,3);v=v@M.T;v=np.round(v-v.min(0),4);v,f=stl(name,v,f);rec=validate(v,f);solid[name]=v,f;print(name,rec[:4]);records.append([name]+rec)
# Conservative rectangle packing. Isolate flex stock.
plates=[]
for name in sorted(solid,key=lambda n:-np.prod(solid[n][0].max(0)[:2])):
 w,h=solid[name][0].max(0)[:2];flex=name.startswith('P04');placed=False
 for j in range(len(plates)+1):
  if j==len(plates):plates.append([])
  lay=plates[j]
  if lay and (flex or lay[0][0].startswith('P04')):continue
  obs=[(x,y,*solid[n][0].max(0)[:2]) for n,x,y in lay]
  for y in sorted([4.5]+[b+d+4 for a,b,c,d in obs]):
   for x in sorted([4.5]+[a+c+4 for a,b,c,d in obs]):
    if x+w>215.51 or y+h>215.51:continue
    if all(x>=a+c+3.99 or x+w+3.99<=a or y>=b+d+3.99 or y+h+3.99<=b for a,b,c,d in obs):lay.append((name,x,y));placed=True;break
   if placed:break
  if placed:break
 assert placed,(name,w,h)
kit=[]
for i,lay in enumerate(plates):
 dx=(220-max(x+solid[n][0][:,0].max() for n,x,y in lay)-4.5)/2;dy=(220-max(y+solid[n][0][:,1].max() for n,x,y in lay)-4.5)/2
 lay=[(n,x+dx,y+dy) for n,x,y in lay];print('plate',i+1,[n for n,x,y in lay]);write3mf(root/'plates'/f'bed_{i+1:02}.3mf',lay);kit.extend((n,x+i%3*230,y+i//3*230) for n,x,y in lay)
 for row in records:
  if row[0] in [n for n,x,y in lay]:row.append(i+1)
write3mf(root/'model.3mf',kit)
for stem,head,rows in [('parts',header,records),('inventory',['object','group','finish','verts','faces','triangles','mm_x','mm_y','mm_z','origin_x','origin_y','origin_z'],inventory)]:
 with (root/'checks'/(stem+'.csv')).open('w',encoding='utf-8-sig',newline='') as file:
  w=csv.writer(file);w.writerow(head);w.writerows(rows)
print('verified',len(records),sum(r[6] for r in records),sum(r[4] for r in records),len(inventory),sum(r[5] for r in inventory))
