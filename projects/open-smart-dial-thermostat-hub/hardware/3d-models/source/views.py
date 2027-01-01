# Copyright 2026 Creative Guild Contributors. MIT
import bpy,sys,os,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]).resolve();s=bpy.context.scene
def render(n,x,y,spp,threshold):
    s.cycles.samples=spp;s.cycles.adaptive_threshold=threshold;s.render.resolution_x=x;s.render.resolution_y=y;s.render.filepath=str(root/'renders'/(n+'.png'));bpy.ops.render.render(write_still=True)
if 'main' in args:render('hero',1920,1440,128,.022)
if 'detail' in args:
    s.camera=bpy.data.objects['02 | Tactile'];render('detail',1600,1200,72,.035)
if 'layers' in args:
    for o in s.objects:
        if o.type=='MESH':
            if o.name[0] in 'ABCDE':o.location.y+=.014+.066*(2-'ABCDE'.index(o.name[0]))
            else:o.hide_render=True
        if o.type=='LIGHT':o.hide_render=True
    c=s.camera;c.location=(-.48,-.30,.18);c.rotation_euler=(-c.location).to_track_quat('-Z','Y').to_euler();c.data.type='ORTHO';c.data.ortho_scale=.325;c.data.dof.use_dof=False
    for pos,power,size,color in [((-.18,-.18,.32),5.4,.27,(1,.93,.83)),((.16,.1,.14),3.5,.22,(.72,.84,1)),((-.18,.24,.04),2.8,.11,(1,.86,.69))]:
        d=bpy.data.lights.new('Softbox','AREA');o=bpy.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler();d.energy=power;d.size=size;d.color=color
    world=s.world.node_tree;w=next(n for n in world.nodes if n.type=='BACKGROUND');w.inputs[0].default_value=(.53,.6,.69,1);w.inputs[1].default_value=.57;s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA';s.view_settings.exposure=.15
    render('layers',2048,1024,48,.04)
