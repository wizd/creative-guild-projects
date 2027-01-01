# SPDX-License-Identifier: MIT
# Usage in Blender after -- : directory, percentage, one or more camera names
import bpy,sys
from pathlib import Path
s=bpy.context.scene
folder,pct,*names=sys.argv[sys.argv.index('--')+1:]
s.render.resolution_percentage=int(pct)
if int(pct)<60:s.cycles.samples=10;s.cycles.adaptive_min_samples=4;s.cycles.adaptive_threshold=.08
for name in names:
    if int(pct)>=60:
        s.cycles.samples=160 if name=='Cover' else 128
        s.cycles.adaptive_threshold=.023 if name=='Cover' else .041
    s.camera=bpy.data.objects[name];bpy.data.collections['06   /   Monitor + DAC'].hide_render=name!='Listening'
    s.render.resolution_x,s.render.resolution_y={'Cover':(2048,1152),'Listening':(1920,1440),'Return':(1800,1350)}[name]
    s.render.filepath=str(Path(folder).resolve()/({'Cover':'hero','Listening':'listening','Return':'return'}[name]+'.png'))
    bpy.ops.render.render(write_still=True)
