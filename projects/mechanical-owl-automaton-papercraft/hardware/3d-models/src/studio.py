"""Blender 5.3 model builder and product photography. Run from project root."""
import bpy, json, sys, math
from mathutils import Vector
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]; raw='raw' in args
work=Path('work'); out=Path('output'); sc=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
scene=json.loads((work/'scene.json').read_text()); objects={}; materials={}
def srgb(h):
    return tuple((x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4) for x in (v/255 for v in bytes.fromhex(h.lstrip('#'))))+(1.,)
def material(c,texture=None):
    key=texture or c
    if key in materials:return materials[key]
    m=bpy.data.materials.new(str(key));m.use_nodes=True;m.diffuse_color=srgb(c);m.use_backface_culling=False
    tree=m.node_tree; bs=tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=srgb(c);bs.inputs['Roughness'].default_value=.69
    if texture:
        n=tree.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(work/f'art{texture}.png'));tree.links.new(n.outputs[0],bs.inputs['Base Color'])
    materials[key]=m;return m

def empty(name,z):
    o=bpy.data.objects.new(name,None);sc.collection.objects.link(o);o.location.z=z;return o
pivot=empty('Turn head  +/-90 deg',.137)
for i in range(1,25):
    panels=[f for f in scene if f['index']==i];f=panels[0];vs={};ts=[];uv=[];slots=[];mats=[];turn=i==10 or i>=15
    for panel in panels:
        m=material(panel['color'],None if raw else f['page'])
        if m not in mats:mats.append(m)
        for tri,tex in panel['mesh']:
            ids=[]
            for pt in tri:
                pos=tuple(round(x*.001,9) for x in pt);ids.append(vs.setdefault(pos,len(vs)))
            ts.append(ids);uv+=tex;slots.append(mats.index(m))
    name=f"P{i:02d}  {f['name']}";mesh=bpy.data.meshes.new(name);mesh.from_pydata(list(vs),[],ts);mesh.update()
    for m in mats:mesh.materials.append(m)
    for poly,k in zip(mesh.polygons,slots):poly.material_index=k
    if not raw:
        layer=mesh.uv_layers.new()
        for l,t in zip(layer.data,uv):l.uv=t
    o=bpy.data.objects.new(name,mesh);sc.collection.objects.link(o);objects[i]=o
    if turn:o.parent=pivot;o.location.z=-.137
if raw:
    bpy.ops.export_scene.gltf(filepath=str((work/'01_raw.glb').absolute()),export_format='GLB');sys.exit(0)
bpy.ops.export_scene.gltf(filepath=str((out/'model.glb').absolute()),export_format='GLB',export_image_format='AUTO')
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=5
sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
world=bpy.data.worlds.new('Softbox');sc.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.77,1,1);world.node_tree.nodes['Background'].inputs[1].default_value=.42
cam=bpy.data.cameras.new('Camera');cam.type='ORTHO';ob=bpy.data.objects.new('Camera',cam);sc.collection.objects.link(ob);sc.camera=ob

def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(pos,size,power,col):
    b=bpy.data.lights.new('Diffuse card','AREA');o=bpy.data.objects.new('Softbox',b);sc.collection.objects.link(o);o.location=pos;b.energy=power;b.shape='DISK';b.size=size;b.color=col;aim(o,(0,0,.12))
light((-.34,-.38,.52),.38,5.4,(1,.88,.70));light((.25,-.37,.245),.29,2.6,(.72,.9,1));light((.19,.24,.41),.26,6,(1,.81,.54))
# A very thin card edge shows the two separate wing layers in rear views.
for i in (4,11,12,13,14,23,24):
    m=objects[i].modifiers.new('Cardstock','SOLIDIFY');m.thickness=.00018;m.offset=0

def shot(name,angle,elevation,size,scale=.273,z=.106,turn=0):
    a=math.radians(angle);el=math.radians(elevation);pivot.rotation_euler.z=math.radians(turn)
    ob.location=(math.sin(a)*math.cos(el),-math.cos(a)*math.cos(el),z+math.sin(el));aim(ob,(0,0,z));cam.ortho_scale=scale
    sc.render.resolution_x=size;sc.render.resolution_y=size;sc.render.filepath=str((work/(name+'.png')).absolute());bpy.ops.render.render(write_still=True)
if 'test' in args:shot('test',17,10,760,turn=7);sys.exit(0)
shot('hero',19,10,1800,.264,turn=8);shot('front',0,2,1100);shot('rear',149,15,1000,turn=26);shot('side',66,9,1000,turn=90)
colors=['#26536f','#b07448','#227e80','#edb44c','#5372a2','#5372a2','#ce664e','#eed18a']
for i,o in objects.items():
    o.data.materials[0]=material(colors[next(f['group'] for f in scene if f['index']==i)-1]);d=Vector((0,0,0))
    if i in [3,4]:d.z=.014
    if i in [5,6,7,8]:d.z=.035
    if i==9:d.z=.052
    if i>=15 or i==10:d.z=.096
    if i in [11,12,13,14]:d.z=.035;d.x=(-1 if i<13 else 1)*(.029 if i%2 else .066);d.y=-.023 if i%2 else -.046
    if i>=20:d.y=-.024
    if i>=23:d.z+=.016
    o.location+=d
shot('exploded',16,11,1550,.366,.152)
