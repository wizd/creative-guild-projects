# MIT · Creative Guild Contributors 2026
# Contact plan: case resting at Z0; desk supports book boards and lamp plinth at z0.
# Closed volumes share board end sheets. Foil is a thin finish on front. Set excluded from export.
import bpy,sys,os,bmesh,math,json
from pathlib import Path
from mathutils import Vector,Matrix
from math import sin,cos,pi,radians
root=Path.cwd();work=root/'work';out=root/'output';data=json.loads((work/'basis.json').read_text());C=data['C'];S=data['S'];Y0=data['Y0']
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
else:ah=None
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;obs=bpy.data.objects;ms=bpy.data.materials
def collect(n):a=bpy.data.collections.new(n);sc.collection.children.link(a);return a
setc=collect('03   /   STUDY   •   still life');rig=collect('04   /   STUDIO   •   cameras and lights');trim=collect('02b   /   BOOKBINDING   •   gilt transfer')
def link(n,me,c):o=bpy.data.objects.new(n,me);c.objects.link(o);return o
def mat(n,col,rough=.45,metal=0,grain=0,img=None,pwr=.00009):
    m=ms.get(n) or ms.new(n);m.diffuse_color=(*col,1);m.use_nodes=True;nodes=m.node_tree.nodes;ln=m.node_tree.links.new
    b=next(j for j in nodes if j.type=='BSDF_PRINCIPLED');b.location=(40,180)
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    if img:
        tx=nodes.new('ShaderNodeTexImage');tx.location=(-680,420);tx.image=bpy.data.images.load(str(work/'art'/img),check_existing=True);ln(tx.outputs[0],b.inputs['Base Color'])
    if grain or img:
        if img and not grain:
            tx=nodes.new('ShaderNodeTexImage');tx.location=(-680,0);tx.image=bpy.data.images.load(str(work/'art'/(img[:-4]+'_relief.jpg')),check_existing=True);tx.image.colorspace_settings.name='Non-Color'
        if grain:
            tx=nodes.new('ShaderNodeTexNoise');tx.location=(-700,0);tx.inputs['Scale'].default_value=grain;tx.inputs['Detail'].default_value=2.4
            tc=nodes.new('ShaderNodeTexCoord');tc.location=(-970,0);ln(tc.outputs['Object'],tx.inputs[0])
        bump=nodes.new('ShaderNodeBump');bump.location=(-260,-60);bump.inputs['Strength'].default_value=.32;bump.inputs['Distance'].default_value=pwr;ln(tx.outputs[0],bump.inputs['Height']);ln(bump.outputs['Normal'],b.inputs['Normal'])
        ramp=nodes.new('ShaderNodeMapRange');ramp.location=(-250,220);ramp.inputs[3].default_value=rough+.08;ramp.inputs[4].default_value=rough-.08 if grain else max(.07,rough-.33);ln(tx.outputs[0],ramp.inputs[0]);ln(ramp.outputs[0],b.inputs['Roughness'])
    return m
wood=mat('Walnut',(.135,.052,.024),.355,img='walnut.jpg',pwr=.00024)
next(t for t in wood.node_tree.nodes if t.type=='BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value=.235
oc=mat('Clay',(.71,.621,.48),.68,0,6350,pwr=.000066)
br=mat('Brass',(.82,.495,.17),.264,1,8600,pwr=.000012)
mat('Bronze',(.059,.023,.009),.41,.0);mat('Graphite',(.025,.024,.022),.53);mat('Steel',(.52,.53,.52),.39,1)
mat('Paper',(.73,.73,.66),.81,0,7900,'folio.png',.000015)
oak=mat('Smoked oak',(.22,.10,.037),.43,img='oak.jpg',pwr=.00031)
bron=mat('Antiquarian brass',(.55,.31,.105),.31,1,3800,pwr=.000024)
page=mat('Book block',(.53,.384,.227),.78,0,1800)
leathers=[mat('Cloth %02d'%i,c,.59,0,3300) for i,c in enumerate([(.032,.068,.05),(.082,.019,.011),(.028,.038,.042),(.069,.034,.015),(.080,.058,.027)])]
wall=mat('Muted green',(.047,.068,.052),.81,0,800)
def uvmap(o,kind):
    me=o.data;uv=me.uv_layers.new(name='Surface');me.update()
    for p in me.polygons:
        n=p.normal;ax=max(range(3),key=lambda j:abs(n[j]))
        for k in p.loop_indices:
            v=me.vertices[me.loops[k].vertex_index].co*1000;x,y,z=v
            q=(z-52)*C+(y-Y0)*S;d=(y-Y0)*C-(z-52)*S
            if kind=='Paper' and ax==1:u=x/84.8+.5;w=q/63.6+.5
            elif kind=='desk':u=.51+x/377+y/2500;w=.53+y/283-x/2500
            elif kind in ('02_Case','03_Door'):
                u=.492+(x+((1 if x>0 else -1)*d if ax==0 else 0))/244;w=.49+((q if ax!=2 else (z-52)+(1 if z>52 else -1)*d))/162
                if kind=='03_Door':u=.5+(x if ax!=0 else 62-y)/225;w=.45+((z-52) if ax!=2 else y)/168
            else:u=.5+v[(ax+1)%3]/230;w=.45+v[(ax+2)%3]/170
            uv.data[k].uv=(u,w)
product=list(sc.objects)
for o in product:uvmap(o,o.name)
def geo(n,v,f,m,col=setc,smooth=False):
    me=bpy.data.meshes.new(n);me.from_pydata([Vector(t)*.001 for t in v],[],f);me.update();o=link(n,me,col);me.materials.append(m);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.normal_update()
    if smooth:
        for face in bm.faces:face.smooth=True
        for e in bm.edges:e.smooth=e.calc_face_angle(0)<.85
    bm.to_mesh(me);bm.free();return o
def block(n,ctr,size,m,b=.45,ang=0):
    if ah:
        o=ah.make_box(n,tuple(i*.001 for i in ctr),tuple(i*.0005 for i in size),collection=setc,bevel=b*.001,bevel_segments=4);o.data.materials.append(m)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,0));o=bpy.context.object;o.name=n;o.data.transform(Matrix.Translation(Vector(ctr)*.001)@Matrix.Diagonal([i*.0005 for i in size]+[1]));o.data.materials.append(m);o.users_collection[0].objects.unlink(o);setc.objects.link(o)
        if b:mod=o.modifiers.new('Rounding','BEVEL');mod.width=b*.001;mod.segments=4
    if ang:
        t=Matrix.Translation(Vector(ctr)*.001);o.data.transform(t@Matrix.Rotation(radians(ang),4,'Z')@t.inverted())
    if b:o.modifiers[-1].harden_normals=True
    return o
def turn(n,prof,func,m,N=96):
    vs=[func(r*cos(a*2*pi/N),r*sin(a*2*pi/N),z) for z,r in prof for a in range(N)];fs=[list(range(N)),list(range(len(vs)-N,len(vs)))]
    for j in range(len(prof)-1):
        for k in range(N):a=j*N+k;b=j*N+(k+1)%N;fs.append((a,b,b+N,a+N))
    return geo(n,vs,fs,m,smooth=True)
# Original open folio symbol blocked in foil at the foot of the case.
def gilt(poly):
    def page(x,z,d):q=z-47.35;return (x,Y0+q*S+d*C,52+q*C-d*S)
    L=len(poly);v=[page(x,z,d) for d in [0,-.046] for x,z in poly];f=[list(range(L)),list(range(L,2*L))]+[(i,(i+1)%L,(i+1)%L+L,i+L) for i in range(L)];return geo('Folio',v,f,br,trim)
for s in (-1,1):
    gilt([(s*x,z) for x,z in [(.17,-.94),(.17,1.28),(1.15,1.86),(2.03,2.1),(2.03,-.08),(1.2,-.28)]])
    gilt([(s*x,z) for x,z in [(.04,-1.9),(.04,-1.42),(1.6,-.69),(2.62,-.55),(2.62,1.33),(3.15,1.33),(3.15,-1.03),(1.71,-1.17)]])
    gilt([(s*4.8,0),(s*5.36,.5),(s*5.86,0),(s*5.36,-.5)])
    gilt([(s*6.6,.085),(s*18,.014),(s*18,-.014),(s*6.6,-.085)])
# Desk and bookbindings.
desk=block('Writing table',(0,25,-15),(1700,1500,30),oak,1);uvmap(desk,'desk')
block('Wainscot',(0,510,208),(1700,25,510),wall,0)
for i in range(-6,7):block('Stile',(i*108,492,205),(8,11,469),wall,1)
for i,(x,w,h,y) in enumerate([(-261,37,212,95),(-223,35,221,100),(-189,30,167,99),(-157,31,198,107),(-125,28,190,113),(-92,36,231,121),(-59,27,196,126)]):
    m=leathers[(i+2)%5];block('Bound volume',(x,y+90,h/2),(w,153,h),m,2);block('Hollow back',(x,y+9,h/2),(w-.1,18,h-.4),m,6)
    for z in (14,20,46,h-19,h-59,h-65):block('Gilt rule',(x,y-.05,z),(w-9,.25,.85),bron,.105)
    for z in (24,52,h-72):block('Raised cord',(x,y+.22,z),(w-6,2.5,3),m,1.2)
# Brass reading lamp with turned foot and lacquer stem
lamp=lambda x,y,z:(x+75,y+193,z)
turn('Lamp bass',[(0,61),(2,63),(5,63),(6,62.5),(7,60),(7.4,60),(8,61),(9,61),(10,58),(11,54),(12,52),(13,51),(15,50),(17,44),(21,30),(22,21),(25,20),(26,24),(30,24),(31,21),(34,19),(38,15),(48,11),(52,11),(53,14),(56,14),(57,12),(62,10),(183,10),(190,13)],lamp,bron)
turn('Stem sleeve',[(62,10.08),(65,10.8),(176,10.8),(179,10.08)],lamp,leathers[0]);turn('Library shade',[(157,81),(159,82),(170,81),(238,50)],lamp,leathers[0]);turn('Shade welt',[(155,81),(156,82),(157,82),(158,81.3)],lamp,br)
# Notebook and lacquer fountain pen
for z,h,m in [(1,2,leathers[0]),(5,6,page),(9,2,leathers[0])]:block('Journal',(143,-41,z),(143 if z!=5 else 140,96 if z!=5 else 92,h),m,.75,-22)
a=radians(-25);pen=lambda u,v,s:(88+s*cos(a)-u*sin(a),-25+s*sin(a)+u*cos(a),v+16.0)
turn('Lacquer cap',[(-6,4),(-5.5,5.3),(-4.5,5.9),(0,6),(46,6),(47,5.55),(116,5.2),(123,4.8),(127,4),(129,2.6)],pen,mat('Evergreen lacquer',(.009,.034,.022),.185))
for z,w,r in [(-4,1,6.05),(1,2,6.08),(37,.75,6.08),(39,4,6.16),(44,.9,6.07),(119,2,5.1)]:turn('Cap ring',[(z,r-.11),(z+.1,r),(z+w-.12,r),(z+w,r-.11)],pen,br,48)
turn('Cap clip',[(0,1.18),(27,1.25),(30,1.5),(32,.78)],lambda x,y,z:pen(x-2,y+6.3,z),br,36)
# Lighting in SI units
sc.world.use_nodes=True;bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.29,.34,.41,1);bg.inputs[1].default_value=.26
def light(n,loc,target,w,col,width,height=None):
    l=bpy.data.lights.new(n,'AREA');l.shape='RECTANGLE';l.size=width*.001;l.size_y=(height or width)*.001;l.energy=w;l.color=col;o=link(n,l,rig);o.location=Vector(loc)*.001;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
light('01   |   Window',(-235,-157,241),(0,22,51),3.08,(1,.868,.725),158,171)
light('02   |   Linen card',(242,-94,129),(22,30,54),.645,(.78,.877,1),85,234)
light('03   |   Silk shade',(75,131,151),(0,50,30),.905,(1,.573,.239),92,68)
light('04   |   Strip',(-95,72,193),(0,20,68),.73,(1,.752,.52),123,36)
light('05   |   Glint',(237,119,98),(45,30,55),.315,(1,.80,.55),42,175)
light('06   |   Page',(-30,-235,55),(0,0,55),.265,(1,.94,.83),150,85)
def camera(n,loc,target,lens,fstop,focus):
    cam=bpy.data.cameras.new(n);o=link(n,cam,rig);o.location=Vector(loc)*.001;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();cam.lens=lens;cam.clip_start=.003;cam.clip_end=6;cam.dof.use_dof=True;cam.dof.focus_distance=(Vector(focus)-Vector(loc)).length*.001;cam.dof.aperture_fstop=fstop;cam.dof.aperture_blades=9;return o
sc.camera=camera('01   |   Reading room',(216,-405,176),(1,24,51),87,10,(7,16,52))
camera('02   |   Crown',(253,-157,129),(35,23,53),103,19,(67,25,52))
camera('03   |   Folio',(4,-408,142),(1,12,52),85,11,(0,14,52))
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.samples=128;cy.use_adaptive_sampling=True;cy.adaptive_threshold=.022;cy.adaptive_min_samples=12;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.max_bounces=7;cy.diffuse_bounces=4;cy.glossy_bounces=4;cy.sample_clamp_indirect=5
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.32
sc.render.resolution_x=2048;sc.render.resolution_y=1536;sc.render.resolution_percentage=100;sc.render.filepath='//renders/hero.png';sc.render.image_settings.color_mode='RGB'
if ah:
    for o in list(trim.objects)+list(setc.objects):ah.finalize_object(o)
    print(ah.audit_transforms());assert ah.audit_transforms()['ok'];print(ah.world_bounds(desk))
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        r=area.spaces.active;r.region_3d.view_perspective='CAMERA';r.shading.color_type='TEXTURE';r.region_3d.view_camera_zoom=16
for im in bpy.data.images:
    if im.source=='FILE' and im.filepath: im.pack();im.filepath='//'+Path(im.filepath).name
bpy.ops.wm.save_as_mainfile(filepath=str(work/'02_study.blend'))
