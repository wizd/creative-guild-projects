# Copyright 2026 Creative Guild Contributors. MIT. Run on 01_assembly.blend.
from pathlib import Path
import bpy,sys,struct,json,zipfile,math
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]).resolve();(root/'parts').mkdir(exist_ok=True)
s=bpy.context.scene;objects=sorted((o for o in s.objects if o.type=='MESH' and o.name[0] in 'ABCDET'),key=lambda o:o.name);assembly=[o for o in objects if o.name[0]!='T']
for o in objects:o.select_set(o in assembly)
assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(root/'model.glb'),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_materials='EXPORT',export_extras=False,export_cameras=False,export_lights=False,export_texcoords=True)
solids={}
for o in objects:
    verts=[tuple(round(v*1000,6) for v in (p.co.x,p.co.z,-p.co.y)) for p in o.data.vertices];tris=[tuple(f.vertices) for f in o.data.polygons];solids[o.name]=(verts,tris)
def stl(name,group):
    with open(name,'wb') as f:
        f.write(b'HaloThermostat | Creative Guild 2026 | mm'.ljust(80,b' '));f.write(struct.pack('<I',sum(len(t) for v,t in group.values())))
        for v,t in group.values():
            for tri in t:
                x,y,z=(Vector(v[i]) for i in tri);n=(y-x).cross(z-x).normalized();f.write(struct.pack('<12fH',*n,*x,*y,*z,0))
def three(name,group):
    xml=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">HaloThermostat</metadata><resources>'];build=['</resources><build>']
    for i,(n,(v,t)) in enumerate(group.items(),1):
        xml.append(f'<object id="{i}" type="model" name="{n}"><mesh><vertices>');xml.extend('<vertex x="%.6f" y="%.6f" z="%.6f"/>'%q for q in v);xml.append('</vertices><triangles>');xml.extend('<triangle v1="%d" v2="%d" v3="%d"/>'%q for q in t);xml.append('</triangles></mesh></object>');build.append(f'<item objectid="{i}"/>')
    with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',''.join(xml+build+['</build></model>']))
for n,vt in solids.items():stl(root/'parts'/(n+'.stl'),{n:vt})
three(root/'model.3mf',{o.name:solids[o.name] for o in assembly})
plate={}
for i,k in enumerate(['A01','B01','B02','B04','D01','E01','C03','B06','C05','B20','B21','B22','B23']):
    n=next(k0 for k0 in solids if k0.startswith(k));v,t=solids[n];x,y=(50+i%3*94,50+i//3*94) if i<9 else (122+(i-9)*15,264);cx,cy,z=[(min(j)+max(j))/2 if a<2 else min(j) for a,j in enumerate(zip(*v))];plate[n]=([(u+x-cx,w+y-cy,r-z) for u,w,r in v],t)
three(root/'prototype.3mf',plate);stl(root/'model.stl',plate)
print('Exported',len(solids),'STLs and',len(plate),'shell/fixture layout solids')
