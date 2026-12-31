import bpy,os,math,mathutils
from math import sin,cos,sqrt,atan2,pi,acos
from mathutils import Vector
absfile=os.path.abspath
bpy.ops.wm.open_mainfile(filepath=absfile('work/02_seams.blend'))
eng=bpy.context.scene;eng.name='02 • SEAMS + UV | pulled apart';src=bpy.data.objects['PlushBody'];src.data.uv_layers.active.name='SLIM • head'
with bpy.data.libraries.load(absfile('work/abf.blend')) as (fr,to):to.meshes=[fr.meshes[0]]
other=to.meshes[0];lay=src.data.uv_layers.new(name='ABF • legs');assert len(lay.data)==len(other.loops)
for u,v in zip(lay.data,other.uv_layers.active.data):u.uv=v.uv
bpy.data.meshes.remove(other);src.data.uv_layers.active_index=0
eng.unit_settings.system='METRIC';eng.unit_settings.scale_length=.001;eng.unit_settings.length_unit='MILLIMETERS'
s=bpy.data.scenes.new('01 • MOOD TIDE | folded design');bpy.context.window.scene=s;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001;s.unit_settings.length_unit='MILLIMETERS';s.world=bpy.data.worlds.new('Porcelain');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.78,.83,1,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.49
s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.max_bounces=4;s.cycles.use_denoising=True;s.render.resolution_x=1720;s.render.resolution_y=690;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
def mat(name,col,fuzz=False):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True;nt=m.node_tree;B=nt.nodes['Principled BSDF'];B.inputs['Base Color'].default_value=(*col,1);B.inputs['Roughness'].default_value=.78
    if fuzz:
        B.inputs['Sheen Weight'].default_value=.29;B.inputs['Sheen Roughness'].default_value=.55
        ns=nt.nodes.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=290;ns.inputs['Detail'].default_value=2.5;ns.location=(-520,70);bump=nt.nodes.new('ShaderNodeBump');bump.location=(-280,60);bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=.75;nt.links.new(ns.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],B.inputs['Normal'])
    return m
pink=mat('01 • azalea velvet',(.98,.188,.325),True);iris=mat('02 • iris velvet',(.175,.052,.46),True);ink=mat('03 • plum embroidery',(.017,.005,.027));shine=mat('04 • highlights',(1,.94,.8));cheek=mat('05 • coral',(1,.07,.15));rose=mat('06 • petal',(.97,.235,.42));sand=mat('07 • backdrop',(.78,.78,.75))
def project(x,z,d=0):return (X+x,-90*sqrt(max(.01,1-((z-64)/86)**2-(x/90)**2))-d,z)
def oval(x,z,w,h,c,d):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=18,radius=1);o=bpy.context.object;o.name=c.name;o.data.materials.append(c)
    for v in o.data.vertices:
        a,b,f=v.co;v.co=project(x+a*w,z+f*h,d-b*1.4)
    for f in o.data.polygons:f.use_smooth=True
def cord(points,r,c):
    cu=bpy.data.curves.new('raised satin stitch','CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4;cu.use_fill_caps=True;cu.materials.append(c);sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for q,(x,z) in zip(sp.points,points):q.co=(*project(x,z,1.0),1)
    obj=bpy.data.objects.new('Embroidery',cu);s.collection.objects.link(obj)
    for x,z in (points[0],points[-1]):oval(x,z,r,r,c,1.0)
for color,X in enumerate([-146,146]):
    me=src.data.copy();ob=bpy.data.objects.new(['A • Joy','B • Storm'][color],me);s.collection.objects.link(ob);me.materials.clear();me.materials.append([pink,iris][color]);me.materials.append([iris,pink][color]);ob.location.x=X
    for face,original in zip(me.polygons,src.data.polygons):face.material_index=original.material_index
    for v in me.vertices:
        x,y,z=v.co;z-=150;r=math.hypot(x,y);a=atan2(x,-y);t=abs(z);sign=1 if z>=0 else -1
        if t>=15.9999:
            theta=acos(min(1,(t-64)/86));crease=1.15*math.exp(-((cos(2*a)*r/5)**2));R=r-crease;Z=t
            if sign<0:R=R*.834;Z=9+(t-16)*.89
        else:
            u=max(0,1-t/16)**(1/1.45);fade=sin(u*pi)**.72;R=r-(1-u)**2*(0 if sign>0 else 12.4);Z=15+(1-u)*(1 if sign>0 else -6)+sign*fade*(11+4*sin(a*4)**2)+(2 if sign>0 else 0)*sin(8*a)**2*fade
            R+=2.7*fade
        v.co=R*sin(a),-R*cos(a),Z
    sub=ob.modifiers.new('Soft finish','SUBSURF');sub.levels=2;sub.render_levels=2
    for side in [-1,1]:
        tx=side*31;oval(tx,85,9,9-color,ink,.6);oval(tx-2.7,88,2.45,2.45,shine,2.1);oval(side*43,71,6,3,[cheek,rose][color],.5)
        if color:cord([(side*17,97),(side*37,109),(side*45,104)],2.35,ink)
    cord([(x,71+(1 if color else -1)*7*(1-(x/12)**2)) for x in range(-12,13)],2,ink)
bpy.ops.mesh.primitive_plane_add(size=7000,location=(0,0,-2.7));bpy.context.object.data.materials.append(sand)
def point_at(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for x,y,z,pow,size,col in [(-350,-340,470,4800000,360,(1,.82,.73)),(340,-270,240,1900000,300,(.83,.88,1)),(20,310,400,3900000,330,(1,.93,.94))]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z));o=bpy.context.object;o.data.energy=pow;o.data.shape='DISK';o.data.size=size;o.data.color=col;point_at(o,(0,0,60))
bpy.ops.object.camera_add(location=(0,-850,295));cam=bpy.context.object;point_at(cam,(0,0,60));cam.data.type='ORTHO';cam.data.ortho_scale=625;cam.data.clip_end=5000;s.camera=cam
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.clip_end=5000;area.spaces.active.overlay.show_overlays=False;area.spaces.active.shading.color_type='MATERIAL'
s.render.filepath='//renders/moods.png';bpy.ops.wm.save_as_mainfile(filepath=absfile('output/scene.blend'));bpy.ops.render.render(write_still=True)
