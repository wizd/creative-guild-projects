"""Blender 5.3, headless. Units for scene creation are mm. GLB export is in metres."""
import bpy, json, sys, math, random
from mathutils import Vector
from pathlib import Path
from math import pi,cos,sin,atan2,hypot
W=Path('work').resolve();OUT=Path('output').resolve();mode=sys.argv[-1];bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;data=json.loads((W/'mesh.json').read_text());M={};obs={}
def rgb(c):return tuple(((int(c[j:j+2],16)/255+.055)/1.055)**2.4 for j in (1,3,5))+(1,)
def material(c,glow=0):
    if (c,glow) in M:return M[c,glow]
    m=bpy.data.materials.new(c);m.diffuse_color=rgb(c);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=rgb(c);b.inputs['Roughness'].default_value=.79
    if glow:b.inputs['Emission Color'].default_value=rgb(c);b.inputs['Emission Strength'].default_value=glow
    M[c,glow]=m;return m
def printed(pg,i):
    key=(pg,i==11)
    if key in M:return M[key]
    m=bpy.data.materials.new('Printed paper %d'%pg);m.use_nodes=True;nt=m.node_tree;b=nt.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=.83
    def image(name):
        t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(W/f'{name}{pg}.png'),check_existing=True);t.location=(-500,0 if name=='t' else -370);return t.outputs['Color']
    t=image('t');nt.links.new(t,b.inputs['Base Color'])
    if pg in (2,3,5):
        nt.links.new(t if i==11 else image('e'),b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=0.65 if i==11 else (1.38 if pg!=5 else .1)
    M[key]=m;return m

def obj(name,verts,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);me.materials.append(mat);return o
for i in range(1,25):
    verts=[];faces=[];uv=[];indices={}
    for ix,pg,t,coords,c in data:
        if ix!=i:continue
        f=[]
        for p in t:
            k=tuple(round(z,5) for z in p)
            if k not in indices:indices[k]=len(verts);verts.append(p)
            f.append(indices[k])
        # Enforce outward winding on printed surfaces.
        if (coords[1][0]-coords[0][0])*(coords[2][1]-coords[0][1])<(coords[2][0]-coords[0][0])*(coords[1][1]-coords[0][1]):f.reverse();coords=coords[::-1]
        faces.append(f);uv.extend(coords);pgn=pg;col=c
    if mode=='raw':verts=[(x,-z,y) for x,y,z in verts]
    o=obj('P%02d'%i,verts,faces,material(col) if mode=='raw' else printed(pgn,i));obs[i]=o
    if mode!='raw':
        layer=o.data.uv_layers.new(name='Print')
        for j,v in enumerate(uv):layer.data[j].uv=v

def export(path):
    for ob in sc.objects:ob.scale=ob.scale*.001;ob.location=ob.location*.001
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_image_format='AUTO',export_materials='EXPORT',export_normals=mode!='raw')
    for ob in sc.objects:ob.scale=ob.scale*1000;ob.location=ob.location*1000
if mode=='raw':export(W/'01_raw.glb');sys.exit(0)

def rod(a,b,r,c,n=8):
    a,b=Vector(a),Vector(b);u=(b-a).normalized();v=u.orthogonal().normalized()*r;w=u.cross(v);p=[o+v*cos(j*pi*2/n)+w*sin(j*pi*2/n) for o in (a,b) for j in range(n)];f=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)];f.extend([tuple(reversed(range(n))),tuple(range(n,2*n))]);return obj('Detail',p,f,material(c) if isinstance(c,str) else c)
def block(center,size,c,ang=0):
    x,y,z=[v/2 for v in size];p=[(a,b,d) for d in [-z,z] for a,b in [(-x,-y),(x,-y),(x,y),(-x,y)]];f=[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)];o=obj('Printed relief',p,f,material(c));o.location=center;o.rotation_euler.x=ang;return o
for y in (-39.2,-28.8):rod((-31,y,62.5),(-31,-34,75.9),.26,'#563125')
# The illustration suggests shallow relief in the printed timber and tile motifs.
for x in [-59,-19,19,59]:block((x,-20.3,70.5),(3.6,.66,124.8),'#653526');block((x-1,-20.66,70.5),(.42,.13,123),'#a5633c')
for z in [12,26,75,88,129]:block((0,-20.5,z),(122,1.12,2.2),'#522c23');block((0,-21.1,z+.8),(122,.17,.35),'#bc8051')
for x in [-54,-16,22]:
    for j in range(5):block((x+8*j,-20.42,106),(1.12,.86,26.7),'#49231d')
    block((x+16,-20.7,91),(36,1.6,2.2),'#522b24')
    if x!=-16:
        for j in range(5):block((x+8*j,-20.41,49),(1.25,.85,36),'#49231d')
        block((x+16,-20.68,29.8),(36,1.58,2.15),'#522b24')
for s in [-1,1]:
    for y in [-18,17,52]:block((61.3*s,y,70.5),(.65,3.6,125),'#583123')
    for z in [11,40,45,76,130]:block((61.45*s,17,z),(.95,74,2.1),'#5d3529')
    for k in range(22):rod((-74.6+149.2*k/21,17+s*9,163-9*30/37),(-74.6+149.2*k/21,17+s*47,163-47*30/37),.64,'#435060')
    for k in range(22):rod((-74.6+149.2*k/21,17+s*47.12,163-47*30/37),(-74.6+149.2*k/21,17+s*47.48,163-47*30/37),.75,'#667283')
for k in range(20):rod((-66.5+7*k,-20,82),(-66.5+7*k,-40,73),.52,'#495463')
obs[13].location.z=.045
if mode=='build':export(OUT/'model.glb')
sc.render.engine='CYCLES';sc.cycles.samples=5 if mode=='test' else 14;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.film_transparent=False
sc.world=bpy.data.worlds.new('Evening');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.14,.20,.35,1);bg.inputs[1].default_value=.48
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.12
floor=block((0,0,-2.05),(5000,5000,4),'#263245')
def light(name,loc,energy,col,size,target=(0,0,70),kind='AREA'):
    l=bpy.data.lights.new(name,kind);l.energy=energy;l.color=col;o=bpy.data.objects.new(name,l);sc.collection.objects.link(o);o.location=loc
    if kind=='AREA':o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();l.shape='DISK';l.size=size
    else:l.shadow_soft_size=size
    return o
key=light('Warm key',(-135,-175,245),475000,(1,.76,.54),155);fill=light('Sky',(125,-80,220),320000,(.57,.72,1),170);rim=light('Edge',(-30,150,270),795000,(.55,.76,1),125)
light('Pendant',(-31,-46,54),2350,(1,.17,.035),8,kind='POINT');light('Shop',(0,-37,46),4650,(1,.45,.105),13,kind='POINT');light('Stone',(-60,-60,42),900,(1,.54,.19),6,kind='POINT');light('Autumn',(92,-88,87),24500,(1,.44,.22),60,(49,-40,35))
cam=bpy.data.cameras.new('Hero');camera=bpy.data.objects.new('View',cam);sc.collection.objects.link(camera);sc.camera=camera;cam.clip_end=5000;cam.type='ORTHO'
def shoot(file,angle,elev,scale,z,w,h,aim=(0,0)):
    a,e=math.radians(angle),math.radians(elev);direction=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)));camera.location=Vector((*aim,z))+direction*550;camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();cam.ortho_scale=scale;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)
if mode=='test':shoot(W/'test.png',23,15,278,77,880,660);sys.exit(0)
shoot(W/'hero.png',23,15,278,77,1920,1440)
sc.cycles.samples=7
shoot(W/'front.png',0,5,214,80,1000,960)
shoot(W/'back.png',-133,25,274,80,1000,960)
shoot(W/'detail.png',-15,11,137,48,1040,740,(-11,-26))
# Exploded, colour-coded assembly drawing with the same physical paper faces.
for o in list(sc.objects):
    if o.type=='MESH' and o not in obs.values():o.hide_render=True
    if o.type=='LIGHT' and o.data.type=='POINT':o.hide_render=True
sc.render.film_transparent=True;bg.inputs[1].default_value=1.35;key.data.energy*=1.6;fill.data.energy*=1.5
sets=[([1,2,3,4],'#569e91',(0,0,-30)),([5,6,7,8],'#d5904b',(0,0,0)),([9,10,11],'#a53836',(0,-50,7)),([12,13,14,15],'#466590',(0,0,63)),([16,17,18,19],'#77609a',(-34,-23,-16)),([20,21],'#cd5733',(50,-19,-14))]
for i in [22,23,24]:obs[i].hide_render=True
for ids,c,loc in sets:
    for i in ids:
        o=obs[i];o.location=loc;o.data.materials[0]=material(c);m=o.modifiers.new('Sheet edge','SOLIDIFY');m.thickness=.45
shoot(W/'explode.png',24,20,382,93,1500,1470)

for i,o in obs.items():
    o.hide_render=i>4
    if i<=4:o.data.materials[0]=printed(1,i)
rod((0,17,-21.9),(0,17,-5.9),19,'#f8eddd',48)
rod((0,17,-5.9),(0,17,1),3.6,material('#ffbf55',1.2),16)
shoot(W/'collar.png',-28,43,211,1,1050,710,(0,0))
