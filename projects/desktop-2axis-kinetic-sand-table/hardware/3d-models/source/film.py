# MIT | actual Cycles moving-region render, same lens and pixel grid as hero
import bpy,sys,os,numpy as np,time,json
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
src=Path(__file__).resolve().parent;sys.path.insert(0,str(src));import sand
work=src.parents[1]/'work';dest=work/'layers';dest.mkdir(exist_ok=True)
s=bpy.context.scene;r=s.render;cy=s.cycles;r.use_persistent_data=True;W,H=2160,1620;r.resolution_x=W;r.resolution_y=H;r.resolution_percentage=100;r.use_border=True;r.use_crop_to_border=True;r.image_settings.compression=8;cy.adaptive_min_samples=4;cy.adaptive_threshold=.055;cy.max_bounces=3;cy.glossy_bounces=2;cy.diffuse_bounces=1
ball=bpy.data.objects['Orb | 10 mm steel'];bed=bpy.data.objects['Spiral | growing furrow']
# Use a continuous narrow moving contact patch in place of the portable GLB basis interpolation.
xyz=np.empty(len(bed.data.vertices)*3,dtype='f');bed.data.shape_keys.key_blocks[0].data.foreach_get('co',xyz);xyz=xyz.reshape(-1,3);bed.shape_key_clear();r0=np.hypot(xyz[:,0],xyz[:,1])*1000;a=np.arctan2(xyz[:,1],xyz[:,0]);delta,t=sand.spiral(r0,a);delta*=.001
for c in ['03 Base and control','04 Theta','05 Rho']:
    for ob in bpy.data.collections[c].objects:ob.hide_render=True
# Upper housing and opaque tray isolate those parts from this camera.
def project(x,y,z):
    p=world_to_camera_view(s,s.camera,Vector((x,y,z))*.001);return [float(p.x*W),float((1-p.y)*H)]
bpy.context.view_layer.update();corners=[project(x,y,59.39) for x,y in [(-40,-40),(40,-40),(40,40),(-40,40)]];print('corners',corners);json.dump(corners,open(dest/'corners.json','w'))
frames=[int(f) for f in sys.argv[sys.argv.index('--')+1:]]
if len(frames)==2 and frames[0]>0:frames=range(frames[0],frames[1]+1)
for f in frames:
    name=dest/('%04d.png'%f)
    if name.exists():continue
    s.frame_set(max(1,f));t0=time.time();ball.hide_render=f<=0
    if f<=0:
        x0=760;y0=438;w=640;h=472;cy.samples=22;u=float(-f)
    else:
        u=sand.timecurve(f);bx,by=sand.path(u);cx,cyy=project(bx,by,63.28);x0=int(cx)-100;y0=int(cyy)-82;w=200;h=180;cy.samples=9
    v=xyz.copy();v[:,2]+=delta*(np.clip((u-t)*sand.travel*np.maximum(r0,3.5)/3+.62,0,1) if f>0 and u<1 else u);bed.data.vertices.foreach_set('co',v.ravel());bed.data.update();bpy.context.view_layer.update()
    r.border_min_x=(x0+.05)/W;r.border_max_x=(x0+w+.05)/W;r.border_min_y=(H-y0-h+.05)/H;r.border_max_y=(H-y0+.05)/H;r.filepath=str(name);bpy.ops.render.render(write_still=True);json.dump([x0,y0,w,h],open(name.with_suffix('.json'),'w'));print('render',f,round(time.time()-t0,2),flush=True)
