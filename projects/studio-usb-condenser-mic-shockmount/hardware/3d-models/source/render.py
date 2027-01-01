# SPDX-License-Identifier: MIT
# Run after loading scene.blend. Output selects camera A, B, C or D.
import bpy,sys,math,shutil
from pathlib import Path
from mathutils import Matrix as M, Vector as V
s=bpy.context.scene;out=Path.cwd()/'output';work=Path.cwd()/'work';code=sys.argv[sys.argv.index('--')+1];proof='--proof' in sys.argv
s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.name.startswith(code));file={'A':'hero','B':'monitor','C':'touch','D':'assembly'}[code]
if code!='A':s.render.resolution_x=1600;s.render.resolution_y=1200;s.cycles.samples=96
if code=='D':
    # A three-column disassembly, changing only rigid transforms and visibility.
    inv=(M.Translation((0,0,.131))@M.Rotation(math.radians(-12),4,'X')@M.Translation((0,0,-.056))).inverted()
    for o in s.objects:
        if o.type!='MESH' or 'plate' not in o:continue
        n=o.name[:3];c=n[0];i=int(n[1:])
        if c in 'YBS':o.hide_render=True;continue
        x=0;y=0;z=-6;a=0
        if c=='I' or n in ['M05','M06']:x=0;z=-6;a=17
        elif i<=11:x=-79;z=0;a=42
        else:
            x=78;z=-96;a=0
            if n=='M13':z=-85
            if i>=14:z=-64
            if i in (16,17,18):z=-46
        o.matrix_world=M.Translation(V((x,y,z))*.001)@M.Rotation(math.radians(a),4,'Z')@inv@o.matrix_world
    target=V((0,0,.071));s.camera.location=target+V((.12,-.78,.274));s.camera.rotation_euler=(target-s.camera.location).to_track_quat('-Z','Y').to_euler();s.camera.data.lens=108
    # Softbox positions stay fixed across both setups.
if proof:s.render.resolution_percentage=40;s.cycles.samples=10
p=(work if proof else out/'renders')/(file+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True)
if code=='A' and not proof:shutil.copy2(p,out/'thumbnail.png')
