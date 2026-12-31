# MIT / 2026 Creative Guild Contributors. Run after studio.py
import bpy,bmesh,math,struct,zipfile,json,csv,os,sys
from mathutils import Vector,Matrix
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
s=bpy.context.scene;s.frame_set(119);D=bpy.data;out=Path.cwd()/'output';work=Path.cwd()/'work';bpy.context.preferences.filepaths.save_version=0
cam=D.objects['Detail'];cam.location=Vector((-.094,-.241,.054));cam.rotation_euler=(Vector((-.057,-.018,.0305))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=92
prod=sorted([a for a in s.objects if a.type=='MESH' and a.name!='Plinth'],key=lambda a:a.name);printable=[o for o in prod if o.get('printable')]
assert len(printable)==12
with (out/'OBJECTS.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f);w.writerow(['collection','object','width_x_mm','depth_y_mm','height_z_mm','vertices','faces','triangles','materials','print']);
 for o in prod:
  me=o.data;me.calc_loop_triangles();w.writerow([o.users_collection[0].name,o.name,*[round(i*1000,4) for i in o.dimensions],len(me.vertices),len(me.polygons),len(me.loop_triangles),' / '.join(m.name for m in me.materials),int(o in printable)])
# Fabrication. Right handed plate normal +Z. X preserved on each part.
model=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'});ET.SubElement(model,'metadata',name='Title').text='MorseDot | 07';res=ET.SubElement(model,'resources');build=ET.SubElement(model,'build');metric={}
for j,o in enumerate(printable):
 bm=bmesh.new();bm.from_mesh(o.data);bm.transform(Matrix.Scale(1000,4)@o.matrix_world);bm.normal_update();bmesh.ops.triangulate(bm,faces=bm.faces[:],ngon_method='BEAUTY');bm.verts.index_update();bm.normal_update()
 if j==0:
  # Retessellate coplanar interiors at the pilot lands, preserving every boundary.
  for _ in range(64):
   bad=next((f for f in bm.faces if f.calc_area()<.000002),None)
   if bad is None:break
   v=next(v for v in sorted(bad.verts,key=lambda t:(t.co-bad.calc_center_median()).length) if all(abs(e.other_vert(v).co.y-v.co.y)<.00001 for e in v.link_edges))
   bmesh.ops.dissolve_verts(bm,verts=[v]);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3]);bm.normal_update()
  bm.verts.index_update();assert all(f.calc_area()>=.000002 for f in bm.faces)
 vol=bm.calc_volume(signed=True);print(o.name,vol,min(f.calc_area() for f in bm.faces));assert vol>0 and all(e.is_manifold and e.is_contiguous for e in bm.edges)
 # Sleeve on its rear rim (bosses touch bed), front and back with outside down, rotor upright.
 k=[-1,1,-1,1,0][j] if j<5 else 0
 for v in bm.verts:
  x,y,z=v.co;v.co=(x,-k*z,k*y) if k else (x,y,z)
 lo=Vector([min(v.co[i] for v in bm.verts) for i in range(3)]);vtx=[tuple(round(a,6) for a in (v.co-lo)) for v in bm.verts];tri=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free()
 dim=[max(v[i] for v in vtx) for i in range(3)];dx,dy=([(10,8),(10,67),(10,126),(20,185),(21,219)][j] if j<5 else (215,17+(j-5)*30));metric[o.name]={'plate_xyz':list(map(lambda i:round(i,4),dim)),'offset':[dx,dy],'volume_mm3':round(vol,3),'triangles':len(tri)}
 with (out/'stl'/(o.name+'.stl')).open('wb') as stream:
  stream.write(('MorseDot 2026 | mm | '+o.name).encode().ljust(80));stream.write(struct.pack('<I',len(tri)))
  for a,b,c in tri:
   A,B,C=[Vector(vtx[t]) for t in (a,b,c)];n=(B-A).cross(C-A).normalized();stream.write(struct.pack('<12fH',*n,*A,*B,*C,0))
 obj=ET.SubElement(res,'object',id=str(j+1),type='model',name=o.name);mesh=ET.SubElement(obj,'mesh');vs=ET.SubElement(mesh,'vertices');ts=ET.SubElement(mesh,'triangles')
 for x,y,z in vtx:ET.SubElement(vs,'vertex',x=str(x),y=str(y),z=str(z))
 for a,b,c in tri:ET.SubElement(ts,'triangle',v1=str(a),v2=str(b),v3=str(c))
 ET.SubElement(build,'item',objectid=str(j+1),transform=f'1 0 0 0 1 0 0 0 1 {dx} {dy} 0')
with zipfile.ZipFile(out/'model.3mf','w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='UTF-8',xml_declaration=True))
(work/'metrics.json').write_text(json.dumps(metric,indent=2))
# Printable face artwork from the same outlines, with no embedded fonts.
for side,sign in [('front',1),('rear',-1)]:
 svg=['<svg xmlns="http://www.w3.org/2000/svg" width="196mm" height="54.4mm" viewBox="0 0 196 54.4">']
 for o in prod:
  if not o.users_collection[0].name.startswith('06') or sign*o.data.vertices[0].co.y>=0:continue
  bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update();color={'07':'#ff5920','08':'#eee7d7','09':'#acb0b3'}[o.data.materials[0].name[:2]];paths=[]
  for f in bm.faces:
   if -sign*f.normal.y>.999:paths.append('M'+'L'.join(f'{98+sign*v.co.x*1000:.5f} {56-v.co.z*1000:.5f}' for v in f.verts)+'Z')
  svg.append(f'<path fill="{color}" d="'+''.join(paths)+'"/>');bm.free()
 svg.append('</svg>');(out/f'ink_{side}.svg').write_text('\n'.join(svg))
# Keep authored rotations together, export only the product. Blender's node-only bump is a studio finish.
bpy.ops.object.select_all(action='DESELECT')
for a in prod:a.select_set(True)
bpy.context.view_layer.objects.active=prod[0];s.frame_start=1;s.frame_end=121
bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_animations=True,export_frame_range=True,export_force_sampling=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,export_optimize_animation_size=True,export_cameras=False,export_lights=False,export_current_frame=True,export_materials='EXPORT')
bpy.ops.object.select_all(action='DESELECT');s.frame_end=120;s.timeline_markers.new('01 · U',frame=1).camera=cam;s.timeline_markers.new('02 · P',frame=39).camera=D.objects['Hero'];s.frame_set(119);s.camera=D.objects['Hero'];s.render.filepath='//frames/frame_';s.cycles.adaptive_threshold=.035;s.cycles.adaptive_min_samples=12
if (work/'clicks.wav').exists():
 snd=bpy.data.sounds.load(str(work/'clicks.wav'));snd.pack();snd.filepath='//source/clicks.wav';snd.use_fake_user=True
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True,relative_remap=False)
