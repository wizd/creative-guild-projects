"""Export the selection to glTF in metres and four 3MF plates in mm; STL in mm."""
import bpy,struct,zipfile,json,math,pathlib,csv
import xml.etree.ElementTree as ET
from mathutils import Vector, Matrix
out=pathlib.Path('output').resolve();dest=out/'print';(dest/'single').mkdir(exist_ok=True,parents=True)
sc=bpy.context.scene;objs=[o for o in sc.objects if o.type=='MESH' and o.name!='Sweep'];parts=[o for o in objs if o.get('manufacture')=='print'];byname={o.name:o for o in parts}
with open(out/'qa'/'inventory.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['object','group','x_mm','y_mm','z_mm','polygons','triangles','materials'])
 for o in objs:w.writerow([o.name,o.users_collection[0].name[:2],*[round(a,5) for a in o.dimensions],len(o.data.polygons),len(o.data.loop_triangles),' / '.join(m.name for m in o.data.materials)])
plates={'P1_Front':[('01_Front',50,65,180)],'P2_Back':[('02_Back',50,65,0)],'P3_Bezel':[('03_Bezel',50,39,0)],'P4_Controls':[('04_DPad',22,22,0),('08_Volume',51,22,0),('09_Power',71,22,90)]+[('05_'+k,13+17*i,47,0) for i,k in enumerate('AXYB')]+[('06_'+k,16+23*i,62,0) for i,k in enumerate(['SELECT','MENU','START'])]+[('07_'+k,15+22*i,84,180) for i,k in enumerate(['L1','L2','R2','R1'])]}
# Exact quarter turns with no trig roundoff
trans={0:lambda x,y,z:(x,y,z),90:lambda x,y,z:(x,-z,y),180:lambda x,y,z:(x,-y,-z)}
def model(n,x,y,tilt):
 o=byname[n];pts=[trans[tilt](*v.co) for v in o.data.vertices];u,v,w=zip(*pts);dx=x-(max(u)+min(u))/2;dy=y-(max(v)+min(v))/2;dz=-min(w);vs=[tuple(Vector((i+dx,j+dy,k+dz))) for i,j,k in pts];fs=[tuple(p.vertices) for p in o.data.polygons];assert all(len(f)==3 for f in fs);return vs,fs,(dx,dy,dz)
def stl(path,models):
 with open(path,'wb') as fh:
  fh.write(struct.pack('<80sI',b'Creative Guild | PocketBit Retro | millimetres | MIT',sum(len(fs) for vs,fs,_ in models)))
  for vs,fs,_ in models:
   for i,j,k in fs:
    a,b,c=[Vector(vs[p]) for p in (i,j,k)];norm=(b-a).cross(c-a).normalized();fh.write(struct.pack('<12fH',*norm,*a,*b,*c,0))
manifest={}
for plate,layout in plates.items():
 models=[];root=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'});ET.SubElement(root,'metadata',name='Title').text='PocketBit Retro / '+plate;res=ET.SubElement(root,'resources');build=ET.SubElement(root,'build');manifest[plate]={}
 for i,(n,x,y,t) in enumerate(layout,1):
  vs,fs,offset=model(n,x,y,t);models.append((vs,fs,offset));stl(dest/'single'/(n+'.stl'),[model(n,0,0,t)])
  manifest[plate][n]=dict(rotate_X_deg=t,translate_mm=offset,triangles=len(fs));o=ET.SubElement(res,'object',id=str(i),type='model',name=n);me=ET.SubElement(o,'mesh');vv=ET.SubElement(me,'vertices');ff=ET.SubElement(me,'triangles');
  for a,b,c in vs:ET.SubElement(vv,'vertex',x='%.9f'%a,y='%.9f'%b,z='%.9f'%c)
  for a,b,c in fs:ET.SubElement(ff,'triangle',v1=str(a),v2=str(b),v3=str(c))
  ET.SubElement(build,'item',objectid=str(i))
 stl(dest/(plate+'.stl'),models)
 with zipfile.ZipFile(dest/(plate+'.3mf'),'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',ET.tostring(root,encoding='utf-8',xml_declaration=True))
json.dump(manifest,open(dest/'layout.json','w'),indent=2)
# Normalize units on the disposable export copy, keeping UVs, assembly basis and normals.
sc.unit_settings.scale_length=1.0
for o in sc.objects:o.select_set(False)
for o in objs:o.data.transform(Matrix.Scale(.001,4));o.select_set(True)
for m in bpy.data.materials:
 for node in list(m.node_tree.nodes):
  if node.type in ['BUMP','TEX_NOISE','TEX_COORD']:m.node_tree.nodes.remove(node)
bpy.context.view_layer.update();bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_cameras=False,export_lights=False,export_extras=True,export_animations=False)
buf=(out/'model.glb').read_bytes();d=json.loads(buf[20:20+int.from_bytes(buf[12:16],'little')]);info={'bytes':len(buf),'materials':len(d['materials']),'meshes':len(d['meshes']),'triangles':sum(d['accessors'][p['indices']]['count']//3 for m in d['meshes'] for p in m['primitives']),'packed_images':len(d.get('images',[])),'extensions':d.get('extensionsUsed',[])};print(info);assert len(objs)==info['meshes'] and info['packed_images']==1
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(out/'model.glb'));bpy.context.view_layer.update();V=[o.matrix_world@v.co for o in bpy.context.scene.objects if o.type=='MESH' and o.name in byname for v in o.data.vertices];dims=[round(1000*(max(ax)-min(ax)),5) for ax in zip(*V)];print('GLB mm',dims);info['print_shells_roundtrip_mm']=dims;assert all(abs(a-b)<.001 for a,b in zip(dims,[74,108,20]));json.dump(info,open(out/'qa'/'glb.json','w'),indent=2)
