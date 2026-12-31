"""Exploded nominal dimensions. Quilted shapes show construction order, not heat behaviour."""
import bpy,numpy as np,math,os
from mathutils import Vector
from math import pi,sin,cos
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
sc.world=bpy.data.worlds.new('Window');sc.world.color=(.7,.75,.83);sc.render.film_transparent=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.9;bs.inputs['Base Color'].default_value=m.diffuse_color;noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=195;noise.inputs['Detail'].default_value=2;bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.4;bump.inputs['Distance'].default_value=.0006;nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal']);return m
cotton=mat('A | cotton',(.87,.68,.44));thread=mat('Thread',(.32,.17,.07));sleeve=mat('B | washed cotton',(.61,.41,.22));lining=mat('C | cotton lining',(.89,.75,.5));tape=mat('Tape',(.33,.19,.09));teeth=mat('Coil',(.67,.43,.22))
def sheet(name,L,W,Z,amp,m,n=1):
    V=[];F=[];nx=120;ny=50
    def top(u,v):return amp*(.07+.93*(max(0,sin(pi*u*n)**2*sin(pi*v)**2))**.25)
    for s in [1,-1]:
        for i in range(nx+1):
            for j in range(ny+1):
                u=i/nx;v=j/ny;k=len(V);V.append(((u-.5)*L,(v-.5)*W,Z+s*top(u,v)))
                if i*j:
                    f=(k-ny-2,k-1,k,k-ny-1);F.append(f if s>0 else f[::-1])
    h=len(V)//2;ring=list(range(0,h,ny+1))+list(range(h-ny,h))+list(range(h-ny-2,ny-1,-ny-1))+list(range(ny-1,0,-1))
    for a,b in zip(ring,ring[1:]+ring[:1]):F.append((b,a,a+h,b+h))
    me=bpy.data.meshes.new(name);me.from_pydata((np.array(V)*.001).tolist(),[],F);me.update();me.materials.append(m);o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
    for f in me.polygons:f.use_smooth=True
    for y in [-W/2+3,W/2-3]:
        for x in np.arange(-L/2+3,L/2-4,4):bar('Top stitch',(x,y,Z+top(x/L+.5,y/W+.5)+.3),(2.7,.45,.4),thread)
    for i in range(1,n):bar('Baffle',(L*(i/n-.5),0,Z+amp*.07+.5),(1.1,W,.8),thread)
    return o
def bar(name,c,size,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(c)*.001);o=bpy.context.object;o.name=name;o.dimensions=Vector(size)*.001;o.data.materials.append(m)
sheet('P17 | three chambers',172,106,176,13,cotton,3);sheet('P18 | sealed guard',186,120,88,10,sleeve);sheet('P15 / P16 | pocket',224,144,0,3,lining)
bar('Plain zipper tape',(0,0,3.4),(211,15,1.8),tape)
for i in range(-99,100,2):bar('Nylon coil',(i,0,4.75),(1.4,4,1.4),teeth)
bar('Pull',(91,0,6.8),(17,8,3),thread)
bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=os.path.abspath('output/insert.glb'),export_format='GLB',use_selection=True)
def aim(o):o.rotation_euler=(Vector((0,0,.079))-o.location).to_track_quat('-Z','Y').to_euler()
for pos,power,size in [((-.25,-.31,.56),5,.4),((.4,.1,.3),2,.35)]:
    bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;aim(o)
bpy.ops.object.camera_add(location=(.34,-.86,.60));cam=bpy.context.object;aim(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.314;cam.data.clip_start=.001
sc.render.resolution_x=1150;sc.render.resolution_y=1340;sc.render.resolution_percentage=100;sc.render.filepath=os.path.abspath('work/insert.png');bpy.ops.render.render(write_still=True)
