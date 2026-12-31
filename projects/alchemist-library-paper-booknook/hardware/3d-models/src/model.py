"""Run in Blender. First build the Z-up unfolded-engine input, then the textured display model."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
W=Path('work').resolve();O=Path('output').resolve(); scene=bpy.context.scene
mode=sys.argv[-1];raw=mode=='raw'
rig=json.loads((W/'rig.json').read_text())
def material(name,color,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.78;p.inputs['Metallic'].default_value=metal
    return m,p
objects=[]
for info in rig:
    n=info['id'];name='P%02d '%n+info['name'];me=bpy.data.meshes.new(name);verts=[];faces=[];tex=[];table={}
    for fi,uv,tri in info['triangles']:
        face=[]
        for pt,(u,v) in zip(tri,uv):
            if not raw and fi and 4<=n<=7:pt=(pt[0],pt[1],195.23 if fi>2 else -.23)
            if not raw and fi and n in (2,3):pt=(pt[0],pt[1],.24 if fi==1 else 194.76)
            key=tuple(pt)
            if key not in table:
                table[key]=len(verts);verts.append(((pt[0]-55)/1000,(pt[1]-80)/1000,pt[2]/1000));tex.append(((u+24)/(info['w']+48),1-(v+24)/(info['h']+48)))
            face.append(table[key])
        if not raw:
            normal={1:(0,0,1),2:(1,0,0),3:(-1,0,0),4:(0,-1,0),5:(0,-1,0),6:(0,-1,0),7:(0,-1,0),8:(0,0,-1),9:(0,1,0),10:(-1,0,0),11:(1,0,0),12:(0,-1,0)}[n]
            if fi and n in (2,3):normal=(0,0,1 if fi==1 else -1)
            if fi and 4<=n<=7:normal=(0,0,-1 if fi<3 else 1)
            if fi and n==9:normal=[(1,0,0),(-1,0,0),(0,0,1),(0,0,-1),(0,0,-1)][fi-1]
            a,b,c=map(Vector,tri)
            if (b-a).cross(c-a).dot(Vector(normal))<0:face.reverse()
        faces.append(face)
    me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);objects.append(ob)
    if raw:continue
    mat,bs=material(name,(1,1,1));me.materials.append(mat)
    uv=me.uv_layers.new(name='Net');
    for loop in me.loops:uv.data[loop.index].uv=tex[loop.vertex_index]
    nt=mat.node_tree;node=nt.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(W/('print%02d.png'%n)));node.interpolation='Linear';nt.links.new(node.outputs[0],bs.inputs['Base Color'])
    if n in (2,3,5,6,7,12,8,1):
        nt.links.new(node.outputs[0],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value={12:2.45,7:.48,6:.49,5:.37}.get(n,.15)
    stock,_=material(name+' • verso',(.79,.70,.54));me.materials.append(stock)
    sol=ob.modifiers.new('Card stock','SOLIDIFY');sol.thickness=.00025 if n!=12 else .00009;sol.offset=0
    if n!=12:sol.material_offset=1;sol.material_offset_rim=1
    bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=sol.name)
if raw:
    bpy.ops.export_scene.gltf(filepath=str(W/'01_raw.glb'),export_format='GLB',export_yup=False)
else:
    bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',export_image_format='AUTO')
