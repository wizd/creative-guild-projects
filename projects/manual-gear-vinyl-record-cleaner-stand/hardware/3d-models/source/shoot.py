# blender -b scene.blend -P source/shoot.py -- hero drive bath [preview]
import bpy,sys,os,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:];preview='preview' in args
for name,tag,size,spp in [('hero','01',1920,128),('drive','02',1600,88),('bath','03',1600,88)]:
    if name not in args:continue
    s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(tag));s.render.resolution_x=size;s.render.resolution_y=size*9//16;s.cycles.samples=spp;s.render.resolution_percentage=100
    if name=='bath':
        for o in s.objects:
            col=o.users_collection[0].name[:2]
            if col=='03' and not o.name.startswith(('D01','D02','Rail stud')) or col=='04' and not o.name.startswith('F03') or col in ('05','07') or o.name in ('04 : 01','P L A N E T A R Y','A I R     /     1 0') or (col=='06' and o.location.x>.18):o.hide_render=True
    path=root/'renders'/(name+'.png')
    if preview:s.cycles.samples=8;s.render.resolution_percentage=43;path=root.parent/'work'/(name+'-test.png')
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    if name=='hero' and not preview:shutil.copyfile(path,root/'thumbnail.png')
