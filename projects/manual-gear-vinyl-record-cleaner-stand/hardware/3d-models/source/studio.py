# MIT · Studio styling, original record sleeves and audio set
from mathutils import Quaternion
from bpy_extras.object_utils import world_to_camera_view
# controls with metric units
s.world=bpy.data.worlds.new('Late afternoon');s.world.use_nodes=True
bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.26,.33,.43,1);bg.inputs[1].default_value=.38
def shader(k):
    nt=M[k].node_tree;return nt.nodes.new,nt.links.new,next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
def wood(k,c1,c2,scale):
    new,join,b=shader(k);t=new('ShaderNodeTexCoord');w=new('ShaderNodeVectorMath');w.operation='MULTIPLY';w.inputs[1].default_value=scale;join(t.outputs['Object'],w.inputs[0]);noise=new('ShaderNodeTexNoise');join(w.outputs[0],noise.inputs[0]);noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=5;noise.inputs['Distortion'].default_value=.46
    r=new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.22;r.color_ramp.elements[1].position=.805;r.color_ramp.elements[0].color=(*c1,1);r.color_ramp.elements[1].color=(*c2,1);join(noise.outputs[0],r.inputs[0]);join(r.outputs[0],b.inputs[0]);bump=new('ShaderNodeBump');bump.inputs['Strength'].default_value=.19;bump.inputs['Distance'].default_value=.00015;join(noise.outputs[0],bump.inputs['Height']);join(bump.outputs[0],b.inputs['Normal'])
wood('Walnut',(.057,.015,.007),(.32,.128,.048),(2.5,76,100));wood('Cherry',(.16,.015,.005),(.68,.126,.024),(200,17,240))
new,join,b=shader('Vinyl');b.inputs['Anisotropic'].default_value=.96
coord=new('ShaderNodeTexCoord');geo=new('ShaderNodeNewGeometry');tangent=new('ShaderNodeVectorMath');tangent.operation='CROSS_PRODUCT';join(coord.outputs['Object'],tangent.inputs[0]);join(geo.outputs['Normal'],tangent.inputs[1]);join(tangent.outputs[0],b.inputs['Tangent']);length=new('ShaderNodeVectorMath');length.operation='LENGTH';join(coord.outputs['Object'],length.inputs[0])
def calc(op,sock,a=0):
    n=new('ShaderNodeMath');n.operation=op;join(sock,n.inputs[0]);n.inputs[1].default_value=a;return n.outputs[0]
wave=calc('SINE',calc('MULTIPLY',length.outputs[1],12800));join(calc('ADD',calc('MULTIPLY',wave,.05),.235),b.inputs['Roughness']);bump=new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.000014;join(wave,bump.inputs['Height']);join(bump.outputs[0],b.inputs['Normal'])
mat('Lacquer','171620',.155);mat('Saffron','FFAA2E',.6);mat('Red paper','ED4920',.58);mat('Celadon','85C9B7',.6);mat('DeepSea','182F34',.8);mat('Wall','254447',.82);mat('Speaker wool','403734',.8);mat('Cocoa','361F1B',.45)
new,join,guard=shader('Lens');guard.inputs['Specular IOR Level'].default_value=.055;guard.inputs['Alpha'].default_value=.046
# Physical ink details kept separate from the print set. Text follows the local face normal.
def lettering(text,x,y,z,size,m,space=1,turn=0):
    f=bpy.data.curves.new('Screen print','FONT');f.body=text;f.align_x='CENTER';f.align_y='CENTER';f.size=size/1000;f.space_character=space;f.extrude=.000045;f.resolution_u=7
    o=bpy.data.objects.new(text,f);G.objects.link(o);o.location=V(T((x,y,z)))*.001
    orig=V(T((0,0,0)));ux=V(T((1,0,0)))-orig;uy=V(T((0,0,1)))-orig;o.rotation_euler=(Matrix((ux,uy,ux.cross(uy))).transposed() @ Matrix.Rotation(turn,3,'Z')).to_euler();f.materials.append(M[m]);return o
def strip(x,y,z,w,h,m):return box('Ink strip',(x,y,z),(w,.115,h),m,axis='Y')
group('06   /   Silk screen')
lettering('VinylSpin',-101,-38.08,79,19.8,'Milk',.95);lettering('C L E A N    /    1 0 9',-101,-38.09,61,5.1,'Butter',1.12)
for i,h in enumerate((4,8,12,9,5,9,12,8,4)):strip(-113+3*i,-38.07,101,1.65,h,'Ochre' if i<5 else 'Milk')
for i in range(3):
    z=102+7*i;strip(127,-38.08,z,24,1.3,'Milk');lettering(['7','10','12'][i],108,-38.08,z,6,'Milk');strip(141,-38.08,z,2.4,2.4,'Ochre');strip(129,31.94,z,27,1.2,'Butter')
lettering('F I L L    /    I N',120,-38.08,91,4.7,'Butter')
lettering('04 : 01',0,-48.08,106,8.8,'Ink',1.16);lettering('P L A N E T A R Y',0,-48.08,98,3.4,'Jade');lettering('T W I N    P A D     /     M A N U A L',0,-38.08,41,4.6,'Butter')
for i in range(14):strip(73+5*i,-38.08,58,2,12+8*(.5+.5*cos(i*.7)),'Jade')
for i in (-1,1):
    for k in range(3):strip(i*141,-38.08,32+3*k,13,1.2,['Butter','Ochre','Cayenne'][k])
T=rack;lettering('A I R     /     1 0',0,-154.06,14,6.7,'Milk',1.08)
for i in (-1,1):strip(42*i,-154.06,14,26,1,'Ochre')
# Landing is defined by the inside upper edge of each comb. tilt about local X by −atan(.105)
group('07   /   Demo records')
T=lambda p:p
def record(r,title,color):
    disk('LP '+title,0,0,r,-.9,.9,'Vinyl',ri=3.65,N=384)
    for q in [r-1.9,r-3.1]+[55+(r-56)*a for a in (.19,.37,.6,.81)]:disk('Track change',0,0,q,-.936,-.9,'Lacquer',ri=q-(.52 if q<r-4 else 1.05),N=256)
    if title=='Mounted':return
    lr=40 if r<100 else 49
    disk('Label '+title,0,0,lr,-1.02,-.9,color,ri=3.65,N=128)
    for q in (lr-2,lr-3.2,9):disk('Keyline',0,0,q,-1.065,-1.02,'Milk',ri=q-.44,N=120)
    for i in range(7):strip(0,-1.09,lr*.69-i*1.9,13+sqrt(i)*7,1.17,'Milk')
    lettering(title,0,-1.12,lr*.255,8.4,'Milk',1.06);lettering('A',-lr*.61,-1.11,0,8,'Milk');lettering('33',lr*.61,-1.11,0,6,'Milk');lettering('S T E R E O',0,-1.11,-lr*.37,4.6,'Milk')
    for i,w in enumerate([30,36,21]):strip(0,-1.093,-lr*.5-i*2.3,w,.65,'Milk')
T=lambda p:(p[0],p[1],p[2]+Z);record(152.4,'Mounted','Red paper')
for i,r,title,col in [(3,127,'SOLAR','Red paper'),(5,152.4,'TIDAL','Celadon'),(7,152.4,'BASIN','Saffron'),(9,152.4,'DAYBREAK','Red paper')]:
    ca=1/sqrt(1+slope*slope);sa=ca*slope;z0=sqrt(r*r-48**2)
    def T(p):
        x,y,z=p;return rack((x,slots[i]+(z0+z)*sa+y*ca,29+.9*sa+(z0+z)*ca-y*sa))
    record(r,title,col)
T=lambda p:p
# Export only product, ink and records. Source geometry has no external file dependencies.
for o in list(s.objects):
    if o.type=='FONT':
        with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):bpy.ops.object.convert(target='MESH')
        if ah:ah.finalize_object(o)
bpy.context.view_layer.update();prod=list(s.objects)
# Preserve Cycles procedural inputs when giving GLB a portable constant roughness.
removed=[]
for k in ('Vinyl','Cherry'):
    nt=M[k].node_tree
    for li in list(nt.links):
        if li.to_node.type=='BSDF_PRINCIPLED':removed.append((nt,li.from_socket,li.to_socket));nt.links.remove(li)
bpy.ops.export_scene.gltf(filepath=str(OUT/'model.glb'),export_format='GLB',export_animations=False,export_yup=True,export_apply=True)
for nt,a,d in removed:nt.links.new(a,d)
# Audio bench (set only)
group('08   /   Listening room')
box('Walnut console',(0,0,-22),(4000,2700,44),'Walnut',bev=3);box('Panelling',(0,850,420),(4000,20,950),'Wall')
for j in range(35):box('Slat',(-1150+55*j,836,430),(4,10,890),'DeepSea')
b=mat('Dial glow','F49A32',.48);b.inputs['Emission Color'].default_value=(1,.34,.045,1);b.inputs['Emission Strength'].default_value=1.5
# receiver
T=lambda p:(p[0]-50,p[1]+163,p[2])
box('Receiver',(12,561,113),(535,242,188),'Walnut',r=8,bev=5);box('Faceplate',(12,435,113),(511,13,167),'Nickel',r=5,axis='Y',bev=1.5)
for x in (-202,221):disk('Amp feet',x,515,25,0,19,'Shadow',axis='Z')
box('Tuner',(12,426,148),(474,6,59),'Shadow',r=3,axis='Y');strip(67,422.7,146,299,1.1,'Dial glow')
for j in range(54):strip(-78+5.5*j,422.7,157,1.1,10 if j%5==0 else 4,'Butter')
strip(60,422.55,150,1.8,43,'Dial glow')
for x in (-182,-125):
    box('Meter',(x,421,148),(51,3,35),'Dial glow',r=2,axis='Y');strip(x,419,139,30,1,'Ink')
    for i in range(13):strip(x-19+i*3.1,419,152+4*cos((i-6)/6),.9,4,'Cocoa')
for x,r in [(-189,22),(-109,16),(-47,16),(25,16),(125,21),(202,32)]:
    disk('Dial recess',x,76,r+3,425,429,'Shadow');disk('Volume control',x,76,r,397,425,'Steel',bev=1.9);disk('Hairline',x,76,r-3,396.7,397,'Nickel');strip(x,396.5,76+r*.67,1.1,r*.36,'Ink')
for x in (-430,724):
    box('Monitor',(x,540,227),(305,290,454),'Walnut',r=8,bev=6);box('Baffle',(x,391,227),(276,10,423),'Shadow',r=7,axis='Y')
    for z,r in ((151,118),(345,53)):
        disk('Outer rim',x,z,r,377,386,'Nickel');disk('Driver',x,z,r-3,373,377,'Carbon');disk('Surround',x,z,r-10,362,373,'Shadow',ri=r*.78,bev=3);disk('Cap',x,z,r*.36,358,373,'Cocoa',bev=5)
        for j in range(5):disk('Diaphragm',x,z,r*(.41+j*.076),370,373,'Shadow',ri=r*(.4+j*.076))
for j in range(19):
    x=295+j*13.4;box('LP sleeve',(x,596,170),(13,320,340),['Cocoa','DeepSea','Butter','Cherry','Shadow','Ochre','Ink','Carbon'][j%8],r=3,bev=1)
    for z in (34,51,287):strip(x,435.75,z,9,3,'Butter' if j%3 else 'Cayenne')
T=lambda p:p
# lighting
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=128;s.cycles.adaptive_threshold=.035;s.cycles.use_adaptive_sampling=True;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=3;s.cycles.sample_clamp_indirect=4
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath='//renders/hero.png';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
group('09   /   Photography')
def aim(o,pos,target):
    o.location=V(pos)*.001;o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
def light(n,pos,target,en,w,h,c):
    l=bpy.data.lights.new(n,'AREA');l.shape='RECTANGLE';l.energy=en;l.size=w*.001;l.size_y=h*.001;l.color=c;o=bpy.data.objects.new(n,l);G.objects.link(o);aim(o,pos,target)
light('Window',(-395,-380,630),(80,0,80),9,380,480,(1,.84,.68));light('Rake',(260,230,550),(120,0,130),12,650,125,(1,.63,.34));light('Sky',(690,-276,420),(250,30,100),5,300,450,(.61,.84,1));light('Ribbon',(-308,-545,100),(0,0,170),1.45,44,235,(.8,.93,1));light('Bounce',(0,-650,440),(0,5,120),1.5,570,520,(1,.96,.93))
light('Highlight',(-605,-95,113),(279,80,123),2.6,76,170,(1,.82,.66))
def camera(n,pos,target,lens,stop):
    d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);G.objects.link(o);d.lens=lens;d.clip_start=.01;aim(o,pos,target);d.dof.use_dof=True;d.dof.focus_distance=(V(pos)-V(target)).length*.001;d.dof.aperture_fstop=stop;return o
s.camera=camera('01   VinylSpin',(565,-1320,529),(176,35,148),65,5.6)
camera('02   Gear study',(-217,-645,323),(0,-33,170),89,13)
camera('03   Inside the bath',(83,-234,693),(0,0,70),55,14)
camera('04   Air rack',(783,-315,370),(325,65,138),54,11)
s.render.film_transparent=False
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.shading.color_type='MATERIAL';a.spaces.active.overlay.show_overlays=False
bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT')
with (OUT/'checks'/'inventory.csv').open('w',newline='') as stream:
    w=csv.writer(stream);w.writerow('collection,object,X_mm,Y_mm,Z_mm,polygons,triangles,material,plate'.split(','))
    for o in s.objects:
        if o.type=='MESH':w.writerow([o.users_collection[0].name,o.name,*[round(q*1000,4) for q in o.dimensions],len(o.data.polygons),len(o.data.loop_triangles),o.data.materials[0].name,o.get('Print','')])
print('PRODUCT meshes',len(prod),'total materials',len(M))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene.blend'),compress=True)
