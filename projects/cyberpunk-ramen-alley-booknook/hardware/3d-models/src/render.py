import bpy,sys,os,time
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent;W=ROOT.parent/'work';s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:];size=float(args[0]);s.cycles.samples=int(args[1]);s.render.use_persistent_data=True
if s.cycles.samples<12:s.cycles.max_bounces=3;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2;s.cycles.use_adaptive_sampling=False
s.render.image_settings.compression=20
if size<1:s.cycles.adaptive_threshold=.1
for view in args[2:]:
 movie=view.isdigit();name='Orbit' if movie else view;s.camera=bpy.data.objects[name];wx,hy={'Front':(1050,1800),'Broth':(1600,1200),'Lane':(1200,1600),'Plan':(1400,1600),'Exploded':(1840,1512),'Orbit':(640,720)}.get(name,(1600,1200))
 s.frame_set(int(view) if movie else 72)
 path=(W/'frames'/('frame_%04d.png'%int(view)) if movie else (ROOT/'thumbnail.png' if name=='Cover' else ROOT/'renders'/(view.lower()+'.png'))) if size==1 else W/('test_'+view+'.png')
 if name in ['Plan','Exploded']:
  for o in bpy.data.collections['36 • NeoRamen / mm'].objects:
   if 'explode_mm' not in o:continue
   if name=='Plan':o.hide_render=o.name[0] in 'DFTLNPR'
   else:o.location=Vector(o['explode_mm'])*.001
  if name=='Exploded':
   bpy.data.objects['Studio / ink'].location.z=-.022
   for l in bpy.data.lights:
    if l.type=='AREA' and l.energy>1:l.energy*=1.47
    if l.type=='POINT':l.energy*=.15
 s.render.resolution_x=round(size*wx);s.render.resolution_y=round(size*hy);s.render.filepath=str(path);t=time.time();bpy.ops.render.render(write_still=True);print('RENDER',view,round(time.time()-t,2),flush=True)
 if name=='Plan':
  for o in bpy.data.collections['36 • NeoRamen / mm'].objects:o.hide_render=False
