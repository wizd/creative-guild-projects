# SPDX-License-Identifier: MIT
# Blender Workbench, non-destructive subassembly inspection renders.
import bpy,os
from mathutils import Vector
s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=960;s.render.resolution_y=660;s.render.resolution_percentage=100;s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.view_settings.view_transform='Standard';sh=s.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH';sh.show_object_outline=False
cam=bpy.data.objects.new('Assembly review',bpy.data.cameras.new('Review'));s.collection.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.001;cam.data.clip_end=4
for k,(tags,vec) in enumerate([(('P01',),(.35,-1,.95)),(('H03','H04','H05','H06','H07','H08','H09','H10','P04'),(.5,-1,.82)),(('P04','H08','H09','H10'),(-.70,-1,.48)),(('P01','P02','H01','H04','H05','H06','H07'),(.38,1,.24)),(('P03','H11','H12','H13'),(.37,-1,.91)),(('P06','H14'),(.32,-1,-.84))]):
    corners=[]
    for o in s.objects:
        if o.type!='MESH':continue
        o.hide_render=not o.name.startswith(tags)
        if not o.hide_render:corners.extend([v.co.copy() for v in o.data.vertices])
    rot=(-Vector(vec)).to_track_quat('-Z','Y');u=[rot.inverted()@v for v in corners];lo=Vector([min(v) for v in zip(*u)]);hi=Vector([max(v) for v in zip(*u)]);cam.location=rot@((lo+hi)/2+Vector((0,0,.5)));cam.rotation_euler=rot.to_euler();cam.data.ortho_scale=max((hi.x-lo.x),(hi.y-lo.y)*960/660)*1.135;s.render.filepath=os.path.abspath('work/inspection%d.png'%k);bpy.ops.render.render(write_still=True)
