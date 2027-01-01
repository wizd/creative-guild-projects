"""Run with Blender on work/02_solids.blend. Optional studio lint scripts via OVM_BLENDER_SKILLS."""
import bpy, bmesh, os,sys,json,itertools,pathlib
from mathutils.bvhtree import BVHTree
from mathutils import Vector
out=pathlib.Path('output/qa').resolve(); work=pathlib.Path('work').resolve()
solids=[o for o in bpy.context.scene.objects if not o.users_collection[0].name.startswith('04')];parts=[o for o in solids if o.get('manufacture')=='print'];names=[o.name for o in parts];qa=os.getenv('OVM_BLENDER_SKILLS')
if qa:
 sys.path.insert(0,qa+'/blender-asset-qa/scripts');import qa_check,review_shots
 data=qa_check.run(objects=names+['Encoder hub'],profile='print',eps=.0001,tol=.34,uv=False);print('PRINT',data['pass'],data['errors'],data['warnings'][:2]);json.dump(data,open(out/'print_profile.json','w'),indent=2)
 if 'views' in sys.argv:
  for sty,res,views in [('material',540,['top','bottom','three_quarter','front','back','right']),('wire',370,['top','bottom','three_quarter']),('random',370,['top','bottom','three_quarter'])]:review_shots.run(out=str(work/(sty+'.png')),mode=sty,views=views,res=res)
# Solid interference measured on clamped parts only. Nominal fastener thread engagement excluded.
if 'fit' in sys.argv:
 tree={o:BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons],all_triangles=True) for o in solids}; tests=[]
 for a,b in itertools.combinations(solids,2):
  if not(a in parts or b in parts) or set([a.name,b.name])&{'01_Front'} and any(o.name.startswith('M2.') for o in (a,b)):continue
  if not all(min(a.bound_box[6][i],b.bound_box[6][i])-max(a.bound_box[0][i],b.bound_box[0][i])>.0001 for i in range(3)):continue
  if not tree[a].overlap(tree[b]):continue
  o=a.copy();o.data=a.data.copy();bpy.context.scene.collection.objects.link(o);mod=o.modifiers.new('validation','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
  with bpy.context.temp_override(active_object=o,object=o):bpy.ops.object.modifier_apply(modifier=mod.name)
  bm=bmesh.new();bm.from_mesh(o.data);v=bm.calc_volume();bm.free();bpy.data.objects.remove(o,do_unlink=True);tests.append([a.name,b.name,v]);
  if abs(v)>.0001:print('INTERFERENCE',tests[-1])
 print('Narrow phase:',len(tests));json.dump(tests,open(out/'intersections.json','w'),indent=2)
