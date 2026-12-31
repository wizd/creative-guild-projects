"""Blender 5.3. Build the structural mesh, textured flight model and orthographic plates."""
import sys, json, math, bpy
from pathlib import Path
from mathutils import Vector
mode=sys.argv[sys.argv.index('--')+1]; raw=mode=='raw'; guide=mode=='guide'
base=Path.cwd(); work=base/'work'; output=base/'output'
data=json.loads((work/'geometry.json').read_text());bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
cols=['223b64','496889','61578d','8072ba','918dda','ada6de','cac6f5','166e7e','f4b034','20c2b3','da6554','da6554','da6554','175482']
def linear(code):
    v=[int(code.lstrip('#')[i:i+2],16)/255 for i in [0,2,4]]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v)+(1.,)
materials={}
def mat(name,color,tex=False):
    if name in materials:return materials[name]
    m=bpy.data.materials.new(name);m.use_nodes=True; m.diffuse_color=linear(color)
    tree=m.node_tree;shader=tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=.46;shader.inputs['Specular IOR Level'].default_value=.22
    if tex:
        t=tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(work/'art'/(name+'.png')));t.extension='EXTEND';tree.links.new(t.outputs['Color'],shader.inputs['Base Color'])
        if name.startswith('P9.'):
            shader.inputs['Metallic'].default_value=.24;shader.inputs['Roughness'].default_value=.32
        if name in ['P3','P4','P5','P6','P7']:shader.inputs['Metallic'].default_value=.12
    materials[name]=m;return m
objects=[]; wings={}
for idx,item in enumerate(data):
    if raw and item['detail']:continue
    name=item['id'];group=int(item['group'][1:]);points=item['xyz']
    if not raw and (name.startswith('S') or name=='P2'):
        mid=15.5 if name=='P2' else 24+(int(name[1:])-3)*4
        points=[[x,y,z+(.06 if z<mid else -.06)] for x,y,z in points]
    if guide:
        shift=[0,0,0]
        if group==2:shift[2]=15
        if 3<=group<=7:shift[2]=36+(group-3)*15+(7.5 if name.startswith('S') else 0)
        if group>=8:shift[2]=134
        if group==9:shift[1]=-3
        if group==10:shift[1]=-9
        if group in [11,12,13]:shift[1]=-18
        if group==14:shift[1]=-27
        points=[[a+b for a,b in zip(p,shift)] for p in points]
    # CLI reads Z as height. Exchange files for it use Z up. The public glTF uses standard Y up in metres.
    verts=[(x,-z,y) if raw else (x/1000,y/1000,z/1000) for x,y,z in points]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],[list(range(len(verts)))]);mesh.update()
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);objects.append(obj)
    if not (guide or raw):
        uv=mesh.uv_layers.new(name='UVMap')
        for loop in mesh.loops:uv.data[loop.index].uv=item['uv'][loop.vertex_index]
        mesh.materials.append(mat(name,item['color'],True))
    else:
        code=cols[group-1] if guide else item['color']
        if guide and name.startswith('S'):code='363960'
        mesh.materials.append(mat(code,code))
    if not raw and not guide and group in (8,9) and min(abs(p[0]) for p in points)>27.29:
        s=1 if points[0][0]>0 else -1
        if s not in wings:
            e=bpy.data.objects.new('Fold R • valley' if s==1 else 'Fold L • mountain',None);scene.collection.objects.link(e);e.location=(s*.0273,.01,.0865);wings[s]=e
        obj.parent=wings[s];obj.location=-wings[s].location
    if not guide and name=='P8':
        # Only the outward surface carries foil. White cardstock is visible behind the mirror.
        backmesh=mesh.copy();backmesh.materials.clear();backmesh.materials.append(mat('Stock','#e6e7ee'));backmesh.flip_normals()
        for v in backmesh.vertices:v.co.y+=.00018
        back=bpy.data.objects.new('Mirror • reverse',backmesh);scene.collection.objects.link(back)
        if obj.parent:back.parent=obj.parent;back.location=obj.location
        objects.append(back)
if raw:
    bpy.ops.export_scene.gltf(filepath=str(work/'01_raw.glb'),export_format='GLB',export_yup=True,export_normals=False);sys.exit(0)
if not guide:
    bpy.ops.export_scene.gltf(filepath=str(output/'model.glb'),export_format='GLB',export_yup=True,export_image_format='AUTO')
# Give single-sheet surfaces a cardstock edge for the close-up render only.
for obj in objects:
    mod=obj.modifiers.new('Paper','SOLIDIFY');mod.thickness=.00019;mod.offset=0
    b=obj.modifiers.new('Soft cut edge','BEVEL');b.width=.000045;b.segments=2
world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.77,.85,1,1);bg.inputs[1].default_value=.64
scene.render.engine='CYCLES';scene.cycles.samples=7;scene.cycles.max_bounces=3;scene.cycles.use_denoising=True;scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA';scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=-.56
bpy.context.view_layer.update()
def point(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for i,(pos,power,size,color) in enumerate([((-.23,-.27,.34),2.6,.24,(1,.93,.81)),((.25,-.16,.19),1.3,.21,(.76,.87,1)),((.04,.15,.29),3,.18,(.83,.89,1))]):
    light=bpy.data.lights.new('Softbox','AREA');light.energy=power;light.shape='DISK';light.size=size;light.color=color
    obj=bpy.data.objects.new('Softbox',light);scene.collection.objects.link(obj);obj.location=pos;point(obj,(0,0,.06))
camera=bpy.data.cameras.new('Lens');camera.type='ORTHO';cam=bpy.data.objects.new('Lens',camera);scene.collection.objects.link(cam);scene.camera=cam
bpy.context.view_layer.update()
def plate(name,az,el,w,h,pad):
    a=math.radians(az);e=math.radians(el);direction=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))
    cam.location=direction;point(cam,(0,0,0));basis=cam.rotation_euler.to_matrix();us=[];vs=[]
    for o in objects:
        for v in o.data.vertices:
            u,t,_=basis.inverted()@(o.matrix_world@v.co);us.append(u);vs.append(t)
    camera.ortho_scale=pad*max(1,h/w)*max(max(us)-min(us),(max(vs)-min(vs))*w/h);cam.location=direction+basis@Vector(((min(us)+max(us))/2,(min(vs)+max(vs))/2,0))
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=str(work/(name+'.png'))
    (work/(name+'.json')).write_text(json.dumps([list(r) for r in basis.inverted()]+[list(cam.location),[camera.ortho_scale,w,h]]))
    bpy.ops.render.render(write_still=True)
if guide:plate('exploded',24,10,1480,1800,1.08)
else:
    plate('hero',29,17,2048,1536,1.15);plate('front',0,4,1160,1020,1.11);plate('top',0,70,1000,1180,1.09);plate('rear',-143,19,1160,1000,1.12)
