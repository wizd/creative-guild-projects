# MIT · blender -b scene.blend -P source/folding.py
# Unloaded parallelogram experiment. The brush and tray detach before folding.
import bpy,math,os,sys,json
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;root=Path(__file__).resolve().parents[1];W=root.parent/'work';W.mkdir(exist_ok=True)
obs=[o for o in s.objects if o.users_collection[0].name.startswith('05') and o.name.startswith(('G0','Pivot','Hinge'))];origin=Vector((.324,.092,0));R=Matrix.Rotation(math.radians(-38),3,'Z');src={o:R.inverted()@(o.location-origin) for o in obs}
def pose(a):
    rot=Matrix.Rotation(math.radians(a),3,'Z')
    for o,p in src.items():
        turn=o.name.startswith(('G03','Pivot'));anchor=Vector((0,math.copysign(.117,p.y),0));v=Vector((math.copysign(.056,p.x),0,0))
        q=anchor+rot@(p-anchor) if turn else p-v+rot@v;o.location=origin+R@q;o.rotation_euler.z=math.radians(a) if turn else 0
    bpy.context.view_layer.update()
def bvh(o):return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.loop_triangles],all_triangles=True)
checks=[]
for a in range(76):
    pose(a);L=[bvh(o) for o in obs if o.name.startswith(('G01','G02','Hinge knob')) and src[o].x<0];H=[bvh(o) for o in obs if o.name.startswith(('G01','G02','Hinge knob')) and src[o].x>0];hits=sum(len(x.overlap(y)) for x in L for y in H);assert not hits;checks.append(hits)
print('fold tests',len(checks),'opposing rail collisions',sum(checks));(root/'checks'/'fold.json').write_text(json.dumps(dict(degrees=[0,75],step=1,tests=len(checks),opposite_rail_comb_knob_hits=sum(checks)),indent=2))
if 'OVM_BLENDER_SKILLS' in os.environ:
    sys.path.insert(0,os.environ['OVM_BLENDER_SKILLS']+'/blender-asset-qa/scripts');import review_shots
    s.world.color=(.46,.48,.49);s.view_settings.view_transform='Standard';s.view_settings.look='None'
    for angle in (0,45,75):
        pose(angle);review_shots.run(objects=[o.name for o in obs],out=str(W/f'fold{angle}.png'),mode='material',res=440,views=['top','three_quarter'])
