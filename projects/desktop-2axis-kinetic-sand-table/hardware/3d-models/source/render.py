# MIT Creative Guild Contributors 2026
import bpy,sys,time,os
from pathlib import Path
out=Path(__file__).resolve().parents[1];work=out.parent/'work';s=bpy.context.scene;r=s.render;cy=s.cycles
args=sys.argv[sys.argv.index('--')+1:];r.use_persistent_data=True
for t in args:
    k,w,spp,name=t.split(',');w=int(w);cy.samples=int(spp);cy.adaptive_min_samples=4;cy.adaptive_threshold=.04;scenes={'A':.75,'B':.75,'C':.5625,'D':.75};r.resolution_x=w;r.resolution_y=round(w*scenes[k]);r.resolution_percentage=100;s.camera=next(c for c in s.objects if c.type=='CAMERA' and c.name.startswith(k));r.filepath=str(out.parent/(name+'.png'))
    s.frame_set(145);s.view_settings.exposure=0
    bpy.data.objects['OPT Dust shield 218 x 3'].hide_render=k=='C'
    if k=='D':
        for c in ['01 Hull','02 Optics','06 Drawing']:
            for o in bpy.data.collections[c].objects:o.hide_render=not o.name.startswith(('P01','P02'))
        for o in s.objects:
            if o.name.startswith('Grazing'):o.hide_render=True
        s.frame_set(63)
    t0=time.time();bpy.ops.render.render(write_still=True);print('SAVED',name,time.time()-t0)
