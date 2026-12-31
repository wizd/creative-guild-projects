# MIT · Creative Guild Contributors 2026. Run inside Blender on the assembled scene.
import json,struct,bpy,math,zipfile
from pathlib import Path
import numpy as np
out=Path('output').absolute();p=out/'print';p.mkdir(exist_ok=True,parents=True); (out/'renders').mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.context.scene.render.filepath='//renders/hero.png'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),relative_remap=False)
files={};stats={};sc=bpy.context.scene;selected=[]
ct='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
def mf(path,objects):
    x=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Designer">Creative Guild Contributors</metadata><resources>'];build=[]
    for i,(name,(vs,fs)) in enumerate(objects.items(),1):
        x.append(f'<object id="{i}" type="model" name="{name}"><mesh><vertices>');x.extend('<vertex x="%.7f" y="%.7f" z="%.7f"/>'%tuple(v) for v in vs);x.append('</vertices><triangles>');x.extend('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(f) for f in fs);x.append('</triangles></mesh></object>');build.append(f'<item objectid="{i}"/>')
    x.extend(['</resources><build>',*build,'</build></model>'])
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',''.join(x))
centers={'01_Mat':[66,189,0],'02_Case':[66,72,0],'03_Door':[192,72,0],'04_Crown':[192,189,0]};c=math.cos(math.radians(12));s=math.sin(math.radians(12))
bpy.ops.object.select_all(action='DESELECT')
for o in sorted(sc.objects,key=lambda x:x.name):
    if not o.users_collection[0].name.startswith(('01 ','02 ','02b ')):continue
    selected.append(o);o.select_set(True);m=o.data;m.calc_loop_triangles();vs=np.array([tuple(o.matrix_world@v.co) for v in m.vertices])*1000;fs=np.array([tuple(t.vertices) for t in m.loop_triangles]);a,b,d=vs[fs].transpose(1,0,2);vol=(np.cross(b-a,d-a)*a).sum()/6
    n=o.name;stats[n]=dict(triangles=len(fs),dims=np.ptp(vs,axis=0).round(5).tolist(),material=[t.name for t in m.materials],volume=round(vol,4),min=vs.min(0).round(6).tolist(),max=vs.max(0).round(6).tolist())
    if n not in centers:continue
    if n=='01_Mat':rot=[[1,0,0],[0,s,c],[0,-c,s]]
    elif n=='04_Crown':rot=[[0,1,0],[0,0,1],[1,0,0]]
    else:rot=[[1,0,0],[0,0,1],[0,-1,0]]
    assert abs(np.linalg.det(rot)-1)<1e-8
    v=vs@np.array(rot).T;v-=v.min(axis=0);v[np.abs(v)<.00001]=0;v=np.round(v,6);stats[n]['print_dimensions']=np.ptp(v,axis=0).round(4).tolist()
    with (p/(n+'.stl')).open('wb') as stl:
        stl.write(('QuoteClock 56 / mm / '+n).encode().ljust(80,b' '));stl.write(struct.pack('<I',len(fs)))
        a,b,d=v[fs].transpose(1,0,2);no=np.cross(b-a,d-a);no/=np.linalg.norm(no,axis=1)[:,None]
        for nr,t in zip(no,v[fs]):stl.write(struct.pack('<12fH',*nr,*t.ravel(),0))
    mf(p/(n+'.3mf'),{n:(v,fs)});v[:,:2]+=np.array(centers[n][:2])-.5*v.max(0)[:2];files[n]=(v,fs)
mf(out/'model.3mf',files)
# glTF uses embedded base colors. Procedural micro-surface variation is replaced by material scalars.
for m in bpy.data.materials:
    if not m.node_tree:continue
    for t in m.node_tree.nodes:
        if t.type=='BSDF_PRINCIPLED':
            for k in ['Normal','Roughness']:
                for l in list(t.inputs[k].links):m.node_tree.links.remove(l)
bpy.context.view_layer.objects.active=bpy.data.objects['02_Case']
assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_apply=True)
Path('work/stats.json').write_text(json.dumps(stats,indent=2));print(len(stats),'product objects',sum(i['triangles'] for i in stats.values()),'triangles')
