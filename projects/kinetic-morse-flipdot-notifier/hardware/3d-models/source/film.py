# Run in Blender with 03_final.blend. Same motion track as GLB. Two locked cameras.
import os,sys,bpy,math,json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
s=bpy.context.scene;argv=sys.argv[sys.argv.index('--')+1:];mode=argv[0];work=Path.cwd()/'work';out=Path.cwd()/'output';d=bpy.data.objects
c=d['Detail'];c.location=Vector((-.094,-.241,.054));c.rotation_euler=(Vector((-.057,-.018,.0305))-c.location).to_track_quat('-Z','Y').to_euler();c.data.lens=92
r=s.render;r.use_persistent_data=True;r.image_settings.compression=18;r.resolution_percentage=100
s.cycles.use_animated_seed=False
if mode=='stills':
 for a in argv[1:]:
  s.camera=d[a];s.frame_set(14 if a=='Detail' else 119);r.filepath=str(out/'renders'/(a.lower()+'.png'));s.cycles.samples=128;s.cycles.adaptive_min_samples=12;s.cycles.adaptive_threshold=.035;bpy.ops.render.render(write_still=True)
 sys.exit(0)
preview=mode=='workprint';folder=work/mode;folder.mkdir(exist_ok=True);W,H=(480,270) if preview else (1280,720);r.resolution_x=W;r.resolution_y=H;s.cycles.samples=2 if preview else 16;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.adaptive_threshold=.06
s.cycles.adaptive_min_samples=2 if preview else 6
if preview:s.cycles.use_denoising=False
starts=[1,11,21,51,61,81,101];shots=[(1,38,'Detail'),(39,120,'Hero')];rects={}
for shot,(a,b,name) in enumerate(shots):
 s.camera=d[name];s.frame_set(a);bpy.context.view_layer.update();cams=s.camera
 for f in range(a,b+1):
  idx=next((i for i,start in enumerate(starts) if start<f<=start+5),-1)
  if idx<0 and f!=a:continue
  s.frame_set(f);r.use_border=idx>=0;r.use_crop_to_border=idx>=0
  if idx>=0:
   pts=[world_to_camera_view(s,cams,Vector(((-75+25*idx+x)*.001,y*.001,z*.001))) for x in (-13,13) for y in (-27,-12) for z in (23,50)]
   l=max(0,int(min(q.x for q in pts)*W)-7);u=min(W,int(max(q.x for q in pts)*W)+8);bot=max(0,int(min(q.y for q in pts)*H)-7);top=min(H,int(max(q.y for q in pts)*H)+8)
   r.border_min_x=(l+.02)/W;r.border_max_x=min(1,(u+.02)/W);r.border_min_y=(bot+.02)/H;r.border_max_y=min(1,(top+.02)/H)
  else:l=0;u=W;bot=0;top=H
  rects[str(f)]=[l,H-top,u,H-bot]
  if len(argv)>1 and not int(argv[1])<=f<=int(argv[2]):continue
  r.filepath=str(folder/f'{f:04}.png');bpy.ops.render.render(write_still=True)
(folder/'rects.json').write_text(json.dumps(rects))
