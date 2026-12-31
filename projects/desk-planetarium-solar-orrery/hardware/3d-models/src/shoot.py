import bpy,sys,math,os,time
from pathlib import Path
from mathutils import Vector
OUT=Path(__file__).resolve().parent.parent;W=OUT.parent/'work';s=bpy.context.scene;c=s.cycles;r=s.render;args=sys.argv[sys.argv.index('--')+1:];mode=args[0];r.use_persistent_data=True

def expose(frame,cam,x,y,spp,out):
 s.frame_set(frame);s.camera=bpy.data.objects[cam];r.resolution_x=x;r.resolution_y=y;c.samples=spp;r.filepath=str(out);t=time.time();bpy.ops.render.render(write_still=True);print('EXPOSE',frame,round(time.time()-t,2),flush=True)
if mode in ('hero','dial','exploded','preview'):
 for n,f,cam,x,y in [('hero',1,'Hero',1600,1200),('dial',72,'Dial',1600,1200),('exploded',1,'Exploded',1440,1800)]:
  if mode not in (n,'preview'):continue
  if n=='exploded':
   s.frame_set(1)
   for o in s.objects:
    if o.type!='MESH' or o.name=='Backdrop':continue
    lift=o['lift']*19
    if o.name.startswith(('02_','04_','H1')):lift=5
    if o.name.startswith(('H2','11')):lift=65 if o.name.startswith('H2') else 45
    if o.name.startswith(('17','18','19','20_','21_')):lift=83
    if o.name.startswith(('53_','54_')):lift=185
    if o.name.startswith('52'):lift=152
    if o.name.startswith('42'):lift=108
    if o.name.startswith(('44','45')):lift=180
    if o.name.startswith('43_'):lift=158
    if o.parent:o.location+=o.parent.matrix_world.to_quaternion().inverted()@Vector((0,0,lift/1000))
    else:o.location.z+=lift/1000
  if mode=='preview':expose(f,cam,x//2,y//2,5,W/(n+'.png'))
  else:expose(f,cam,x,y,48,OUT/'renders'/(n+'.png'))
else:
 (W/'frames').mkdir(exist_ok=True);c.max_bounces=2;c.diffuse_bounces=1;c.glossy_bounces=1;c.adaptive_threshold=.12;c.adaptive_min_samples=2;r.image_settings.compression=16
 for f in range(int(args[1]),int(args[2])+1,int(args[3]) if len(args)>3 else 1):
  path=W/'frames'/('frame_%04d.png'%f);expose(f,'Transit',960,720,3,path)
