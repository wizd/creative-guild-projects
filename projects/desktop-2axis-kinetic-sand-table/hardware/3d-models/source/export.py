# MIT 2026 Creative Guild Contributors | Blender 5.3, use on scene.blend in background
import bpy,sys,os,numpy as np,bmesh,struct,zipfile,csv,math,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
from collections import Counter
src=Path(__file__).resolve().parent;out=src.parent;work=out.parent/'work';s=bpy.context.scene;s.frame_set(145);obs=sorted([o for o in s.objects if o.type=='MESH' and 'Backdrop' not in o.name],key=lambda o:o.name)
rows=[];items=[];models=[];report=[]
for o in obs:
    me=o.data;name=o.name;p=name[:3] if 'print_id' in o else '';d=[round(q*1000,4) for q in o.dimensions];rows.append([name,o.users_collection[0].name,me.materials[0].name,*d,len(me.vertices),len(me.polygons),len(me.loop_triangles),p])
    if not p:continue
    bm=bmesh.new();bm.from_mesh(me);bm.transform(Matrix.Scale(1000,4));bmesh.ops.triangulate(bm,faces=bm.faces[:],ngon_method='BEAUTY');bm.normal_update();bm.verts.index_update();bm.faces.index_update();bm.faces.ensure_lookup_table();vol=bm.calc_volume(signed=True);V=np.array([tuple(v.co) for v in bm.verts]);F=np.array([[v.index for v in f.verts] for f in bm.faces]);tree=BVHTree.FromBMesh(bm);intersections=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(F[i])&set(F[j])];bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);bm.free()
    V[:,:2]-=(V[:,:2].max(axis=0)+V[:,:2].min(axis=0))/2;V[:,2]-=V[:,2].min();V=np.round(V,5);tris=V[F];normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);lens=np.linalg.norm(normals,axis=1);print(name,vol,len(F),bad,'minA',min(lens)/2,'hits',len(intersections),flush=True);assert min(lens)>0 and bad==0 and vol>0
    filename=name.replace(' ','_')+'.stl';normals/=lens[:,None]
    with open(out/'stl'/filename,'wb') as f:
        f.write(('ZenSand Mini | MIT | mm | '+name).encode().ljust(80,b' ')+struct.pack('<I',len(F)))
        for tn,tri in zip(normals,tris):f.write(struct.pack('<12fH',*tn,*tri.ravel(),0))
    j=int(p[1:]);vtext=''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>'%tuple(row) for row in V);ftext=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(row) for row in F);models.append(f'<object id="{j}" type="model" name="{name}"><mesh><vertices>{vtext}</vertices><triangles>{ftext}</triangles></mesh></object>');u=130+260*((j-1)%5);v=130+260*((j-1)//5);items.append(f'<item objectid="{j}" transform="1 0 0 0 1 0 0 0 1 {u} {v} 0"/>');report.append(dict(id=p,file=filename,size_mm=np.round(np.ptp(V,axis=0),3).tolist(),triangles=len(F),volume_cm3=round(vol/1000,4),self_pairs=len(intersections),nonmanifold=bad,minimum_triangle_mm2=round(min(lens)/2,9)))
with open(out/'OBJECTS.csv','w',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['name','group','material','x_mm','y_mm','z_mm','vertices','polygons','triangles','part']);w.writerows(rows)
json.dump(report,open(out/'PRINT_CHECK.json','w'),indent=2)
with zipfile.ZipFile(out/'model.3mf','w',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model','<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">ZenSand Mini | separate parts | arrange per bed</metadata><resources>'+''.join(models)+'</resources><build>'+''.join(items)+'</build></model>')
if '--print-only' in sys.argv:sys.exit(0)
# Web edition uses standard glTF materials, locally sampled bamboo and sand vertex colors.
for m in bpy.data.materials:
    if not m.node_tree:continue
    t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not p:continue
    for l in list(t.links):t.links.remove(l)
    t.links.new(p.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]);p.inputs['Base Color'].default_value=m.diffuse_color
    if 'PMMA' in m.name:p.inputs['Alpha'].default_value=.038;p.inputs['Metallic'].default_value=0;m.surface_render_method='BLENDED'
for ob in obs:
    if not ob.name.startswith(('P03','Dunes')):continue
    me=ob.data
    if ob.name.startswith('Dunes'):
        a=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',a);xyz=a.reshape(267,1280,3)[::2,::2,:].copy();idx=np.arange(xyz.shape[0]*640).reshape(-1,640);q=np.stack([idx[:-1],idx[1:],np.roll(idx[1:],-1,1),np.roll(idx[:-1],-1,1)],axis=-1).reshape(-1,4);m=me.materials[0];me=bpy.data.meshes.new('Web dunes');me.from_pydata(xyz.reshape(-1,3).tolist(),[],q.tolist());me.materials.append(m);ob.data=me;me.polygons.foreach_set('use_smooth',np.ones(len(q),dtype='?'));me.update();v=np.array([tuple(v.normal) for v in me.vertices]);gain=np.clip(.87-.54*v[:,0]-.37*v[:,1],.42,1.2)
    else:
        v=np.array([tuple(v.co) for v in me.vertices]);gain=.91+.12*np.sin(v[:,2]*671+.4*np.sin(v[:,0]*58)+.28*np.cos(v[:,1]*160))
    col=me.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT');rgba=np.ones((len(v),4),dtype='f');rgba[:,:3]=gain[:,None];col.data.foreach_set('color',rgba.ravel())
s.frame_set(1);bpy.ops.object.select_all(action='DESELECT')
for ob in s.objects:
    if ob.type in ('MESH','EMPTY') and ob.users_collection[0].name[:2]!='07':ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_animations=True,export_frame_range=True,export_anim_slide_to_zero=True,export_force_sampling=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,export_optimize_animation_size=True,export_morph=True,export_morph_normal=True,export_try_sparse_sk=True,export_try_omit_sparse_sk=True,export_morph_animation=True,export_vertex_color='ACTIVE',export_yup=True,export_apply=False)
