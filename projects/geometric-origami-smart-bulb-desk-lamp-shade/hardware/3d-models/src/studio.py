"""Blender 5.3 • source mesh, emissive glTF and Cycles studio. MIT."""
import bpy, sys, os, math, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from mathutils import Vector
mode=sys.argv[sys.argv.index('--')+1]
out=Path.cwd(); work=out/'build'; work.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

def mesh(name,fs,mats,idx=None,thickness=0):
    v=[]; lut={}; f=[]
    for tri in fs:
        row=[]
        for p in tri:
            key=tuple(np.round(p,6))
            if key not in lut: lut[key]=len(v);v.append(tuple(np.array(p)*.001))
            row.append(lut[key])
        f.append(row)
    m=bpy.data.meshes.new(name); m.from_pydata(v,[],f);m.update()
    ob=bpy.data.objects.new(name,m); sc.collection.objects.link(ob)
    for mat in mats:m.materials.append(mat)
    if idx:
        for p,i in zip(m.polygons,idx):p.material_index=i
    if thickness:
        mod=ob.modifiers.new('Stock','SOLIDIFY'); mod.thickness=thickness*.001;mod.offset=-1
        bevel=ob.modifiers.new('Edge','BEVEL');bevel.width=.00007;bevel.segments=2
    return ob

def mat(name,color,glow=None,strength=0,rough=.68):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough
    if glow:
        p.inputs['Emission Color'].default_value=(*glow,1);p.inputs['Emission Strength'].default_value=strength
    return m

def save(name):
    bpy.ops.export_scene.gltf(filepath=str(name),export_format='GLB',export_apply=True,export_yup=mode!='raw',export_extras=True)
if mode=='raw':
    fs=[t for k in range(-1,5) for i in range(N) for t in cell(k,i)]
    mesh('OrigamiGlow • perimeter',fs,[mat('Vellum',(.95,.83,.65))]);save(work/'01_raw.glb');sys.exit(0)

# Appearance study. The GLB uses a per-facet approximation, Cycles uses a continuous height ramp.
render=mode!='glb'
profile=[(20,(.26,.14,.9)),(40,(.64,.21,.48)),(71,(1,.26,.105)),(117,(1,.44,.145)),(172,(1,.64,.325)),(235,(1,.37,.14))]
def color(z):return tuple(np.interp(z,[a for a,b in profile],[b[i] for a,b in profile]) for i in range(3))
def paper(k,j):
    power=(.40,2.55)[j] * [.81,1.05,1.24,1.05,.8][k]
    m=mat('Fold %d.%d'%(k+1,j+1),(.62,.45,.34),color((Z[k]+Z[k+1])*.5),power)
    if render:
        n=m.node_tree.nodes;l=m.node_tree.links.new
        def link(a,b):l(a,b)
        def node(s):return n.new('ShaderNode'+s)
        geo=node('NewGeometry');xyz=node('SeparateXYZ'); link(geo.outputs['Position'],xyz.inputs[0]);mul=node('Math');mul.operation='MULTIPLY';mul.inputs[1].default_value=1/.235;link(xyz.outputs['Z'],mul.inputs[0]);ramp=node('ValToRGB');link(mul.outputs[0],ramp.inputs[0]);ramp.color_ramp.interpolation='EASE'
        el=ramp.color_ramp.elements;el.remove(el[1]);el[0].color=(*profile[0][1],1)
        for z,c in profile:el.new(z/235).color=(*c,1)
        p=n.get('Principled BSDF'); tex=node('TexNoise');link(geo.outputs['Position'],tex.inputs[0]);tex.inputs['Scale'].default_value=3600;tex.inputs['Detail'].default_value=2.5
        grain=node('MixRGB');grain.blend_type='MULTIPLY';grain.inputs[0].default_value=.38;link(ramp.outputs[0],grain.inputs[1]);link(tex.outputs[0],grain.inputs[2]);link(grain.outputs[0],p.inputs['Emission Color'])
        bump=node('Bump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.00009;link(tex.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
    return m
for k in range(5):
    mats=[paper(k,j) for j in range(2)]
    for s in range(4):
        ob=mesh(f'P{4*k+s+1:02d} • pleat',[t for i in range(s*3,s*3+3) for t in cell(k,i)],mats,[0,1]*3,.23 if render else 0)
        ob['band']=k+1
brass=mat('Honey kraft',(.34,.145,.06)); edge=mat('Golden line',(.87,.49,.18));dark=mat('Inner shade',(.13,.054,.024))
D=68*cos(pi/12); H=68*sin(pi/12)
def wall(i,a,b,z,w,x=D):return [np.array([x*cos(i*pi/6)-y*sin(i*pi/6),x*sin(i*pi/6)+y*cos(i*pi/6),h]) for y,h in [(a,z),(b,z),(b,w),(a,w)]]
for s in range(3):
    fs=[];acc=[]
    for i in range(4*s,4*s+4):
        fs+=([wall(i,-H,-7,0,20),wall(i,7,H,0,20),wall(i,-7,7,8,20)] if i==0 else [wall(i,-H,H,0,20)])
        for z in [2.6,17.1]:
            for a,b in ([(-H,-7),(7,H)] if not i and z<8 else [(-H,H)]):acc.append(wall(i,a,b,z,z+.32,D+.02))
    mesh('P%d • plinth'%(21+s),fs,[brass],thickness=.25);mesh('Pinstripes %d'%s,acc,[edge])
# Annuli with true openings, rear relief and cable passage. Polygon intersections are triangulated in the Python pattern generator.
import json
for name,tri in json.loads((work/'decks.json').read_text()).items():
    mesh(name,tri,[brass if 'foot' in name or 'deck' in name else edge],thickness=.19)
if not render:
    save(out/'model.glb');sys.exit(0)
sc.render.engine='CYCLES';sc.cycles.samples=8 if mode=='test' else 12;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2;sc.cycles.sample_clamp_indirect=3
sc.world=bpy.data.worlds.new('Midnight');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.16,.22,.36,1);bg.inputs['Strength'].default_value=.23
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.22
floor=mat('Slate',(.021,.036,.050),rough=.51)
mesh('Surface',[[(-16000,-16000,-.28),(16000,-16000,-.28),(16000,16000,-.28),(-16000,16000,-.28)]],[floor])
sc.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.011,.021,.04,1)
def aim(o,xyz):o.rotation_euler=(Vector(xyz)-o.location).to_track_quat('-Z','Y').to_euler()
def light(pos,col,power,size,target=(0,0,.11)):
    bpy.ops.object.light_add(type='AREA',location=pos);l=bpy.context.object;l.data.shape='DISK';l.data.size=size;l.data.energy=power;l.data.color=col;aim(l,target)
light((-.21,-.28,.38),(1,.80,.61),.52,.24);light((.21,.14,.3),(.52,.74,1),1.25,.22);light((-.12,.23,.30),(.38,.65,1),1.12,.25,(-.17,.23,0))
light((0,0,.027),(1,.22,.053),.18,.16,(0,0,0))
bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.lens=63;cam.data.clip_start=.002;cam.data.clip_end=30
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
for name,az,elev,dist,w,h in [('hero',-112,18,.785,2400,1800),('side',-22,2,.65,1280,1280),('crown',-57,54,.644,1280,1280)]:
    if mode=='test' and name!='hero':continue
    a,b=radians(az),radians(elev);cam.location=(dist*cos(a)*cos(b),dist*sin(a)*cos(b),.114+dist*sin(b));aim(cam,(0,0,.114));sc.render.resolution_x=w if mode!='test' else 800;sc.render.resolution_y=h if mode!='test' else 600;sc.render.filepath=str(work/(('test' if mode=='test' else name)+'.png'));bpy.ops.render.render(write_still=True)
