# MIT | Blender 5.3 | run after studio.py
import bpy,sys,time
from pathlib import Path
out=Path(__file__).resolve().parents[1];work=out.parent/'work';s=bpy.context.scene;R=s.render;cy=s.cycles
args=sys.argv[sys.argv.index('--')+1:];mode=args[0];(work/'frames').mkdir(exist_ok=True)
def shot(camera,n,x,y,spp,path):
    t=time.time();s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(camera));s.frame_set(n);R.resolution_x=x;R.resolution_y=y;cy.samples=spp;R.filepath=str(path);bpy.ops.render.render(write_still=True);print('SHOT',camera,n,spp,round(time.time()-t,2),flush=True)
if mode=='proof':
    for a,n in [('A',1),('A',17),('D',32),('B',50),('C',1)]:shot(a,n,640,480,8,work/f'{a}{n}.png')
if mode in ('master','hero','detail'):
    cy.adaptive_threshold=.036;cy.adaptive_min_samples=6
    if mode!='detail':shot('A',23,1920,1440,128,out/'thumbnail.png')
    if mode!='hero':
        shot('B',50,1800,1350,64,out/'renders/ripple.png');shot('C',1,1600,1200,64,out/'renders/drive.png')
if mode=='draft':
    for n in [1,17,33,49,65,81,97,113,129,144]:shot('D',n,480,360,3,work/f'draft{n:03}.png')
if mode=='movie':
    cy.max_bounces=3;cy.diffuse_bounces=1;cy.glossy_bounces=2;cy.adaptive_threshold=.09;cy.adaptive_min_samples=3
    for n in range(int(args[1]),int(args[2])+1):shot('D',n,1024,768,int(args[3]),work/f'frames/frame_{n:04d}.png')
