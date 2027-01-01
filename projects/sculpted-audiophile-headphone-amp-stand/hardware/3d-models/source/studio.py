# SPDX-License-Identifier: MIT
# Blender 5.3. Usage: blender -b 01_parts.blend -P studio.py -- destination
# Product at z=0 on photographic sweep. No studio elements are exported.
import bpy, numpy as np, math, sys, os
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[-1]).resolve();root.mkdir(exist_ok=True,parents=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene;obs=list(s.objects);mats={m.name[:2]:m for m in bpy.data.materials}
# Original, repeatable colour texture for glTF and Cycles. Growth bands with
# irregular springwood, short dark pores and a low-frequency flowing figure.
w,h=2048,1024
rng=np.random.default_rng(102)
y,x=np.mgrid[0:h,0:w].astype('f');x/=w;y/=h
def noise(nx,ny,u=x,v=y):
    a=rng.standard_normal((ny,nx),dtype=np.float32);u=u*nx;v=v*ny
    i=np.floor(u).astype('i');j=np.floor(v).astype('i');u-=i;v-=j
    u=u*u*(3-2*u);v=v*v*(3-2*v);ii=(i+1)%nx;jj=(j+1)%ny;i%=nx;j%=ny
    return (a[j,i]*(1-u)+a[j,ii]*u)*(1-v)+(a[jj,i]*(1-u)+a[jj,ii]*u)*v
v=y+.014*noise(3,4)+.004*noise(6,10)+.0009*noise(14,28)+.0004*noise(47,56)+.024*np.sin(x*5+y*3)
f=.076*noise(4,16,x,v)+.038*noise(4,39,x,v)+.030*noise(7,112,x,v)+.031*noise(9,276,x,v)+.019*noise(24,550,x,v)
bands=v*32+noise(3,9,x,v)*.68+.033*noise(11,140,x,v)
f-=.055*(.5+.5*np.cos(bands*6.283))**6
f-=.08*np.maximum(0,noise(92,668,x,v)-.72)**1.6
f+=.008*noise(680,880,x,v)+.009*noise(1700,1010,x,v)
buf=np.ones((h,w,4),'f');
for i,(base,amp) in enumerate(((.593,.84),(.367,.7),(.218,.52))):buf[:,:,i]=np.clip(base+f*amp,.085,.96)
im=bpy.data.images.new('T_102 • Figured walnut',width=w,height=h,alpha=False);im.colorspace_settings.name='sRGB';im.pixels.foreach_set(buf.ravel());im.update();im.pack()
del x,y,f,v,bands,buf
for o in obs:
    if o.name[:3] not in ('C01','A02'):continue
    me=o.data;uv=me.uv_layers.new(name='Grain');arched=o.name.startswith('C')
    coords=[]
    for face in me.polygons:
        axis=max(range(3), key=lambda j:abs(face.normal[j]))
        for i in face.vertices:
            x,y,z=1000*(o.matrix_world@me.vertices[i].co)
            if arched:z=z-220+.0055*x*x
            u=(y if axis==0 else x)/150+.5
            v=(y/135+.52 if axis==2 else z/94+(.51 if arched else .065))
            coords.extend([u,v])
    uv.data.foreach_set('uv',np.array(coords,dtype='f'));me.update()
# Original PBR finishes. First export the portable base-colour texture and PBR factors.
def node(mt,t,x,y):
    a=mt.node_tree.nodes.new('ShaderNode'+t);a.location=(x,y);return a
def bs(mt):return next(n for n in mt.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def link(mt,outp,inp):mt.node_tree.links.new(outp,inp)
wood=mats['02'];img=node(wood,'TexImage',-870,340);img.image=im;link(wood,img.outputs[0],bs(wood).inputs['Base Color'])
bpy.ops.object.select_all(action='DESELECT')
for o in obs:o.select_set(True)
bpy.context.view_layer.objects.active=obs[0]
bpy.ops.export_scene.gltf(filepath=str(root/'model.glb'),export_format='GLB',use_selection=True,export_animations=False,export_yup=True,export_materials='EXPORT',export_image_format='AUTO',export_cameras=False,export_lights=False)
for code,scale,st,dist in [('01',5400,.23,.000023),('02',820,.19,.000055),('03',5500,.095,.000009),('04',4500,.42,.000045),('05',3260,.72,.00014)]:
    m=mats[code];p=bs(m);n=node(m,'TexNoise',-820,-260);tc=node(m,'TexCoord',-1100,-290);link(m,tc.outputs['Object'],n.inputs[0]);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=2
    b=node(m,'Bump',-310,-290);b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=dist;link(m,(img.outputs[0] if code=='02' else n.outputs[0]),b.inputs['Height']);link(m,b.outputs[0],p.inputs['Normal'])
    ran=node(m,'MapRange',-540,-22);ran.inputs[3].default_value=m.roughness-.09;ran.inputs[4].default_value=m.roughness+.09;link(m,n.outputs[0],ran.inputs[0]);link(m,ran.outputs[0],p.inputs['Roughness'])
    if code in ('02','01'):
        edge=node(m,'Bevel',-550,-535);edge.inputs[0].default_value=.00046 if code=='02' else .00022;edge.samples=3;link(m,edge.outputs[0],b.inputs['Normal'])
    if code=='02':p.inputs['Coat Weight'].default_value=.16;p.inputs['Coat Roughness'].default_value=.28
    if code=='05':
        p.inputs['Sheen Weight'].default_value=.105
        cr=node(m,'ValToRGB',-510,285);cr.color_ramp.elements[0].position=.27;cr.color_ramp.elements[0].color=(.014,.012,.011,1);cr.color_ramp.elements[1].position=.75;cr.color_ramp.elements[1].color=(.118,.104,.089,1);link(m,n.outputs[0],cr.inputs[0]);link(m,cr.outputs[0],p.inputs['Base Color'])
# Lighting: soft sweep, cool overhead bounce, warm window, two strip reflections.
rig=bpy.data.collections.new('03    /    STUDIO   •   excluded from print');s.collection.children.link(rig)
def add(name,data):
    o=bpy.data.objects.new(name,data);rig.objects.link(o);return o
def aim(o,at):o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,at,power,width,height,color):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=width;d.size_y=height;d.energy=power;d.color=color
    o=add(name,d);o.location=pos;aim(o,at);return o
s.world=bpy.data.worlds.new('Soft skylight');s.world.color=(.32,.32,.32)
w=s.world;w.use_nodes=True;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.68,.76,.87,1);bg.inputs[1].default_value=.28
me=bpy.data.meshes.new('Sweep');me.from_pydata([(-6,-6,0),(6,-6,0),(6,6,0),(-6,6,0)],[],[(0,1,2,3)])
stage=add('Studio • limestone',me);stone=bpy.data.materials.new('Limestone / buff');bs(stone).inputs['Base Color'].default_value=(.42,.378,.333,1);bs(stone).inputs['Roughness'].default_value=.86;me.materials.append(stone)
light('Window',(-.38,-.30,.495),(0,0,.1),5.1,.18,.22,(1,.86,.73))
light('Tall silk',(.28,-.27,.27),(0,.02,.12),2.2,.11,.42,(.84,.91,1))
light('Kicker',(.16,.24,.405),(0,0,.16),5.6,.26,.16,(1,.85,.65))
light('Edge strip',(-.23,.14,.24),(0,.03,.12),1.35,.047,.32,(1,.95,.89))
def camera(name,eye,target,lens):
    d=bpy.data.cameras.new(name);o=add(name,d);o.location=eye;aim(o,target);d.lens=lens;d.clip_start=.005;d.clip_end=25;return o
s.camera=camera('01    /    Headphone Arch',(.25,-.936,.49),(0,.002,.120),87)
camera('02    /    Rear • slide D01 + D02',(-.53,.59,.39),(-.004,.026,.126),75)
camera('03    /    Tray',(.24,-.375,.383),(0,-.003,.023),94)
camera('04    /    Contour',(-.335,-.263,.425),(-.002,.007,.224),90)
s.render.engine='CYCLES';cy=s.cycles;cy.device='CPU';cy.samples=144;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.022;cy.adaptive_min_samples=8;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.max_bounces=6;cy.diffuse_bounces=3;cy.glossy_bounces=4;cy.sample_clamp_indirect=5
s.render.resolution_x=1920;s.render.resolution_y=1440;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath='//renders/hero.png';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.1
bpy.ops.object.select_all(action='DESELECT');stage.hide_set(True)
for o in rig.objects:o.hide_set(True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.clip_start=.001;sp.clip_end=100;sp.region_3d.view_location=(0,0,.123);sp.region_3d.view_distance=.44;sp.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion();sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'scene.blend'),compress=True)
