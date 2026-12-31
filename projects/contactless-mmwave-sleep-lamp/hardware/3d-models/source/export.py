# SPDX-License-Identifier: MIT
# Run on 02_assembly.blend, with no studio objects. STL and Core 3MF use millimetres.
import bpy,bmesh,struct,json,zipfile,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np
root=Path('output');s=bpy.context.scene
parts=sorted(s.objects,key=lambda o:o.name);stats={};build=[];place=[(236,80),(80,236),(236,236),(158,285),(80,80),(158,158)]
mesh3=['<?xml version="1.0" encoding="UTF-8"?><model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" unit="millimeter" xml:lang="en-US"><metadata name="Title">SleepHalo | six shells</metadata><metadata name="Designer">Creative Guild Contributors</metadata><metadata name="LicenseTerms">MIT</metadata><resources>']
for o in parts:
    me=o.data;me.calc_loop_triangles();v=np.array([tuple(w.co) for w in me.vertices])*1000;t=np.array([list(f.vertices) for f in me.loop_triangles],dtype='i');p=v[t];norm=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);vol=np.sum(norm*p[:,0])/6;area=np.linalg.norm(norm,axis=1);assert vol>0 and area.min()>1e-9, (o.name,vol,area.min())
    bounds=[v.min(0),v.max(0)];stats[o.name]=dict(size_mm=(bounds[1]-bounds[0]).round(4).tolist(),min_mm=bounds[0].round(4).tolist(),max_mm=bounds[1].round(4).tolist(),volume_cm3=round(float(vol/1000),5),faces=len(me.polygons),triangles=len(t),materials=[m.name for m in me.materials]);
    if not o.name.startswith('P'):continue
    tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True);bad=[(a,b) for a,b in tree.overlap(tree) if a<b and not set(t[a]).intersection(t[b])];print(o.name,'self-intersections',len(bad));stats[o.name]['self_intersections']=len(bad);assert not bad
    if o.name=='P05_Silk':
        L=len(v)//2;distances=[]
        for i in range(640,L-640):
            pos=Vector(v[i]);direction=(Vector(v[(len(v)//640-1-i//640)*640+i%640])-pos).normalized();hit=tree.ray_cast(pos+direction*.01,direction,2)
            if hit[3]!=None:distances.append(hit[3]+.01)
        stats[o.name]['offset_ray_mm']=[len(distances),round(min(distances),5),round(max(distances),5)];print('wall rays',stats[o.name]['offset_ray_mm'])
    if o.name=='P02_Veil':
        hits=[];a=math.radians(15);N=Vector((0,-math.cos(a),math.sin(a)));V=Vector((0,math.sin(a),math.cos(a)))
        for x in range(-20,21):
            for h in range(-15,16):
                src=Vector((x,-50,29.8))+V*h;h1=tree.ray_cast(src,N,30);assert h1[0] is not None;h2=tree.ray_cast(h1[0]+N*.01,N,3);assert h2[0]!=None;hits.append([h1[3],h2[3]+.01,h1[0].z,h2[0].z])
        stats[o.name]['ray_bundle_minmax_mm']=[np.min(hits,0).round(4).tolist(),np.max(hits,0).round(4).tolist()];print('RF rays',stats[o.name]['ray_bundle_minmax_mm'])
    i=int(o.name[1:3]);x,y=place[i-1];v[:,:2]-=(bounds[1][:2]+bounds[0][:2])*.5
    if i==6:v[:,1:]*=-1;norm[:,1:]*=-1
    v[:,2]-=v[:,2].min();v=v.astype('f');v[v==0]=0
    array=np.zeros(len(t),dtype=[('normal','<f4',3),('points','<f4',(3,3)),('attr','<u2')]);array['normal']=norm/area[:,None];array['points']=v[t]
    (root/'stl'/(o.name+'.stl')).write_bytes(('SleepHalo mm | '+o.name).ljust(80).encode()+struct.pack('<I',len(t))+array.tobytes())
    mesh3.append(f'<object id="{i}" type="model" name="{o.name}"><mesh><vertices>');mesh3.extend('<vertex x="%.7f" y="%.7f" z="%.7f"/>'%tuple(a) for a in v);mesh3.append('</vertices><triangles>');mesh3.extend('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(a) for a in t);mesh3.append('</triangles></mesh></object>');build.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')
mesh3+=['</resources><build>']+build+['</build></model>']
with zipfile.ZipFile(root/'model.3mf','w',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',''.join(mesh3))
(root/'geometry.json').write_text(json.dumps(stats,indent=2))
# GLB preview, amber vertex falloff on the diffuser plus low emissive bias.
ob=s.objects['P05_Silk'];me=ob.data;col=me.color_attributes.new(name='Glaze',type='FLOAT_COLOR',domain='POINT');rib=me.attributes['Rib'];rgba=[]
for i,v in enumerate(me.vertices):
    z=(v.co.z-.0505)/.1095;b=.44+.52*math.sin(math.pi*z);g=rib.data[i].value;rgba.extend((.98*b*g,.54*b*g**1.4,.18*b*g**1.5,1))
col.data.foreach_set('color',rgba);me.color_attributes.active_color=col
bs=next(n for n in ob.active_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(1,1,1,1);bs.inputs['Emission Color'].default_value=(1,.33,.08,1);bs.inputs['Emission Strength'].default_value=.19
bpy.ops.export_scene.gltf(filepath=str((root/'model.glb').resolve()),export_format='GLB',export_animations=False,export_yup=True,export_vertex_color='ACTIVE',export_all_vertex_colors=True,export_cameras=False,export_lights=False)
