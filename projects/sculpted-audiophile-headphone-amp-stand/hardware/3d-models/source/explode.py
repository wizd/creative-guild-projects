# SPDX-License-Identifier: MIT
# Render an exploded plate from the clean assembled project, no saved changes.
import bpy,sys
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
for o in s.objects:
    if o.name.startswith('Studio'):o.hide_render=True
    if o.type!='MESH':continue
    k=o.name[:3];o.constraints.clear();offset={'A01':(0,0,0),'A02':(0,0,100),'F01':(0,-20,166),'B01':(-16,0,208),'B02':(16,0,208),'C01':(0,0,273),'C02':(0,0,335),'D01':(-16,79,208),'D02':(-16,79,208),'H07':(-54,0,208),'H08':(-54,0,208)}.get(k,(0,0,-119))
    o.location+=Vector(offset)*.001
eye=Vector((-.74,-1.1,.86));target=Vector((0,.016,.213));c=s.camera;c.data.type='ORTHO';c.data.ortho_scale=.713;c.location=target+eye;c.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA';s.render.resolution_x=1000;s.render.resolution_y=2000;s.render.filepath=str(Path(sys.argv[-1]).resolve());s.cycles.samples=96;s.cycles.adaptive_threshold=.033
bpy.ops.render.render(write_still=True)
