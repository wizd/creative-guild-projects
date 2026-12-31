# SPDX-License-Identifier: MIT
# Run with work/02_assembly.blend. Two lighting scenes share the printable meshes.
import bpy,math,os,sys
from math import sin,cos,pi
from mathutils import Vector
C=bpy.context;night=C.scene;bpy.context.preferences.filepaths.save_version=0
night.name='01   |   Amber dusk';day=bpy.data.scenes.new('02   |   First light')
for col in list(night.collection.children):
    if col.name.startswith('01'):
        dst=bpy.data.collections.new('01   /   Printable shells   •   dawn');day.collection.children.link(dst)
        for o in col.objects:
            if o.name=='P05_Silk':
                ob=o.copy();ob.name='Dawn_Silk';dst.objects.link(ob);ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=o.active_material.copy();ob.active_material.name='Opal / sunrise'
            else:dst.objects.link(o)
    else:day.collection.children.link(col)
def node(t,n,x,y,**kw):
    a=t.nodes.new('ShaderNode'+n);a.location=(x,y)
    for k,v in kw.items():setattr(a,k,v)
    return a
def link(t,source,dest):t.links.new(source,dest)
def bs(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def ramp(t,source,colors,x,y):
    n=node(t,'ValToRGB',x,y);r=n.color_ramp;r.elements.remove(r.elements[1]);r.interpolation='B_SPLINE'
    for k,(f,c) in enumerate(colors):
        p=r.elements.new(f) if k else r.elements[0];p.position=f;p.color=(*c,1)
    link(t,source,n.inputs[0]);return n.outputs[0]
def op(t,func,a,b,x,y):
    m=node(t,'Math',x,y,operation=func)
    for i,v in enumerate([a,b]):
        if isinstance(v,(int,float)):m.inputs[i].default_value=v
        else:link(t,v,m.inputs[i])
    return m.outputs[0]
def texture(m,scale,detail=3,stretch=None,distortion=.15):
    t=m.node_tree;co=node(t,'TexCoord',-1250,300).outputs['Object']
    if stretch:
        vec=node(t,'VectorMath',-1050,260,operation='MULTIPLY');link(t,co,vec.inputs[0]);vec.inputs[1].default_value=stretch;co=vec.outputs[0]
    n=node(t,'TexNoise',-820,230);link(t,co,n.inputs[0]);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.59;n.inputs['Distortion'].default_value=distortion;return n.outputs[0]
def bump(m,tex,st,distance):
    t=m.node_tree;b=node(t,'Bump',-270,-330);b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=distance;link(t,tex,b.inputs['Height']);link(t,b.outputs[0],bs(m).inputs['Normal'])
clay=bpy.data.materials['Oat / ceramic matte'];n=texture(clay,1700,2.7);bump(clay,n,.32,.00014);link(clay.node_tree,ramp(clay.node_tree,n,[(.19,(.22,.115,.065)),(.345,(.46,.305,.20)),(.5,(.555,.397,.279)),(.78,(.62,.47,.35))],-520,280),bs(clay).inputs['Base Color'])
for name in ['Bone / touch','Champagne / brushed']:
    m=bpy.data.materials[name];bump(m,texture(m,2400,2),.14,.000045)
def opal(m,morning):
    t=m.node_tree;p=bs(m);p.inputs['Base Color'].default_value=(.43,.306,.181,1) if morning else (.20,.055,.014,1);p.inputs['Roughness'].default_value=.44;p.inputs['Transmission Weight'].default_value=.08
    z=node(t,'SeparateXYZ',-1060,-350);link(t,node(t,'TexCoord',-1300,-300).outputs['Generated'],z.inputs[0]);f=z.outputs[2]
    warm=[(0,(.48,.07,.009)),(.09,(3.4,.73,.095)),(.33,(5.2,1.87,.185)),(.62,(3.7,1.04,.088)),(.90,(1.68,.376,.029)),(1,(.45,.047,.009))]
    light=[(0,(.55,.15,.043)),(.10,(3.5,.80,.135)),(.3,(5.6,2.85,1.13)),(.58,(4.7,3.01,1.95)),(.86,(2.6,1.25,.49)),(1,(.68,.26,.08))]
    col=ramp(t,f,[(k,tuple(u/6 for u in rgb)) for k,rgb in (light if morning else warm)],-750,-330);link(t,col,p.inputs['Emission Color'])
    rib=node(t,'Attribute',-1040,-730,attribute_name='Rib').outputs['Fac'];view=node(t,'LayerWeight',-1030,-1000);view.inputs['Blend'].default_value=.35
    g=op(t,'SUBTRACT',1,op(t,'MULTIPLY',view.outputs['Facing'],.66,-790,-980),-605,-980)
    level=op(t,'MULTIPLY',op(t,'POWER',rib,1.94,-630,-700),g,-410,-730);link(t,op(t,'MULTIPLY',level,3.12 if morning else 3.65,-185,-720),p.inputs['Emission Strength']);bump(m,texture(m,2700,2),.12,.00004)
opal(bpy.data.materials['Opal / warm diffusion'],False);opal(bpy.data.materials['Opal / sunrise'],True)
def surface(name,color,rough):
    m=bpy.data.materials.new(name);p=bs(m);p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;return m
def stage(s,morning):
    label='Sunrise' if morning else 'Vesper';col=bpy.data.collections.new('04   /   '+label+' studio');s.collection.children.link(col)
    def add(name,data):o=bpy.data.objects.new(label+' '+name,data);col.objects.link(o);return o
    def geo(name,v,f,m):
        me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.materials.append(m);o=add(name,me);return o
    def aim(o,xyz,target):o.location=xyz;o.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    def area(name,xyz,target,c,en,size,h=None):
        data=bpy.data.lights.new(label+name,'AREA');data.energy=en*.31;data.color=c;data.shape='RECTANGLE' if h else 'DISK';data.size=size
        if h:data.size_y=h
        l=add(name,data);aim(l,xyz,target);return l
    wood=surface(label+' / veneer',(.21,.1,.05),.31);n=texture(wood,3.2,5,(3,116,3),3.1);bump(wood,n,.23,.00019)
    palette=[(.20,(.112,.052,.024)),(.42,(.32,.174,.086)),(.58,(.48,.284,.138)),(.79,(.65,.44,.27))] if morning else [(.18,(.035,.015,.009)),(.39,(.10,.036,.017)),(.58,(.176,.078,.044)),(.79,(.29,.15,.077))]
    link(wood.node_tree,ramp(wood.node_tree,n,palette,-470,350),bs(wood).inputs['Base Color'])
    geo('Nightstand',[(-1,-1,0),(1,-1,0),(1,.208,0),(-1,.208,0),(-1,.208,-.04),(1,.208,-.04)],[(0,1,2,3),(3,2,5,4)],wood)
    linen=surface(label+' / linen',(.395,.339,.30) if morning else (.026,.039,.075),.9)
    v=[];f=[]
    for i in range(601):
        x=-.95+i*.003;phase=x*54+1.7*sin(x*13)+.24*sin(68*x);y=.328+.019*cos(phase)+.006*sin(phase*2+.7)+.018*sin(17*x)
        for z in [-.60,.80]:v.append((x+.03*z,y,z))
        if i:f.append((2*i-2,2*i,2*i+1,2*i-1))
    curtain=geo('Fold',v,f,linen)
    for poly in curtain.data.polygons:poly.use_smooth=True
    cam=add('Portrait',bpy.data.cameras.new(label));cam.data.lens=77;cam.data.clip_start=.005;cam.data.clip_end=8
    loc=(-.230,-.590,.338) if morning else (.133,-.626,.218);aim(cam,loc,(0,0,.0745));s.camera=cam;cam.data.dof.use_dof=True;cam.data.dof.focus_distance=(Vector(loc)-Vector((0,-.042,.084))).length;cam.data.dof.aperture_fstop=10 if morning else 8;cam.data.dof.aperture_blades=9
    w=bpy.data.worlds.new(label);s.world=w;bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.67,.76,1,1) if morning else (.25,.32,.58,1);bg.inputs[1].default_value=.32 if morning else .035
    if morning:
        area('Soft skylight',(-.25,-.31,.55),(0,0,.065),(.79,.87,1),3.9,.44)
        area('Edge',(.26,.095,.33),(0,0,.16),(1,.78,.51),5.1,.16,.39)
        area('Window',(-.44,-.02,.31),(.08,.28,.05),(1,.715,.41),10,.065,.25)
        sun=bpy.data.lights.new('7 AM','SUN');sun.energy=3.8;sun.angle=.075;sun.color=(1,.705,.445);sl=add('Sunbeam',sun);aim(sl,(-.69,.002,.41),(0,.14,0))
        # Out-of-frame window mullions cast soft oblique shadows.
        for i,z in enumerate([.14,.245,.42]):
            m=geo('Shutter %d'%i,[(-.33,-.65,z),(-.33,.72,z+.2),(-.33,.72,z+.248),(-.33,-.65,z+.048)],[(0,1,2,3)],linen);m.visible_camera=False
    else:
        area('Warm card',(-.28,-.275,.255),(0,0,.05),(1,.747,.51),1.28,.15,.34)
        area('Edge',(.25,.12,.31),(0,0,.12),(.415,.60,1),2.4,.12,.32)
        area('Blue hour',(-.32,.18,.35),(0,.32,.135),(.31,.52,1),3.6,.26,.35)
        area('Front silk',(.18,-.35,.14),(0,0,.04),(.74,.8,1),.34,.29)
    if not morning:
        # Soft, warm bounced light around the luminous waist on the table.
        for i in range(8):
            a=i*pi/4;area('Spill %02d'%i,(.073*sin(a),.073*cos(a),.071),(.094*sin(a),.094*cos(a),0),(1,.244,.045),.08,.067)
    s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS';s.render.engine='CYCLES';cy=s.cycles;cy.device='CPU';cy.samples=144;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.033;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.max_bounces=6;cy.diffuse_bounces=3;cy.glossy_bounces=3;cy.transmission_bounces=4;cy.sample_clamp_indirect=5
    s.render.resolution_x=1800;s.render.resolution_y=1350;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.filepath='//renders/'+('sunrise' if morning else 'amber')+'.png'
    # Subtle optical diffusion in the camera only.
    ng=bpy.data.node_groups.new(label+' / halation','CompositorNodeTree');s.compositing_node_group=ng;ng.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor');im=ng.nodes.new('CompositorNodeRLayers');im.scene=s;gl=ng.nodes.new('CompositorNodeGlare');out=ng.nodes.new('NodeGroupOutput');im.location=(-310,0);out.location=(320,0);gl.inputs['Type'].default_value='Fog Glow';gl.inputs['Quality'].default_value='High';gl.inputs['Threshold'].default_value=1.0;gl.inputs['Strength'].default_value=.09 if morning else .24;gl.inputs['Size'].default_value=.44;link(ng,im.outputs['Image'],gl.inputs['Image']);link(ng,gl.outputs['Image'],out.inputs[0])
    col.hide_select=True
    return col
stage(night,False);stage(day,True);C.window.scene=night
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('output/scene.blend'),relative_remap=False)
if '--preview' in sys.argv:
    for s in [night,day]:
        s.render.resolution_percentage=40;s.cycles.samples=12;s.render.filepath=os.path.abspath('work/'+('dawn' if s==day else 'night')+'.png');bpy.ops.render.render(write_still=True,scene=s.name)
