# MIT · blender -b scene.blend --python-exit-code 1 -P source/verify.py
import bpy,sys,os,json,math,struct,csv
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
from math import sin,cos,pi,sqrt
D=Path(__file__).resolve().parents[1];db=bpy.data.objects;s=bpy.context.scene
O=D/'checks';out={};bpy.context.view_layer.update()
assets=[o for o in s.objects if o.type=='MESH' and o.users_collection[0].name[:2] in ('01','02','03','04','05')]
if 'OVM_BLENDER_SKILLS' in os.environ:
    sys.path.insert(0,str(Path(os.environ['OVM_BLENDER_SKILLS'])/'blender-asset-qa'/'scripts'));import qa_check
    d=qa_check.run(objects=[o.name for o in assets],profile='print',eps=.000007,tol=.0006,uv=False);(O/'assembly.json').write_text(json.dumps(d,indent=1));assert d['pass'],d['errors']
    print('checked',len(assets),'components',len(d['warnings']),'warnings')
def get(o):return [o.matrix_world @ a.co*1000 for a in o.data.vertices],[tuple(a.vertices) for a in o.data.loop_triangles]
def tree(v,f):return BVHTree.FromPolygons(v,f,all_triangles=True)
selfx={}
for o in assets:
    pts,fs=get(o);b=tree(pts,fs);hits=sum(1 for i,j in b.overlap(b) if i<j and set(fs[i]).isdisjoint(fs[j]));selfx[o.name]=hits
out['self_intersections']=selfx;print('Self hits',[(k,v) for k,v in selfx.items() if v]);assert sum(selfx.values())==0
ring=tree(*get(db['E01_Annulus54']));sv,sf=get(db['E04_Sun18']);pv,pf=get(db['E03_Planet0']);center=Vector((0,0,176));x0=Vector((27,0,0));collisions=0;nearest=100
# In XZ the fundamental period is one tooth of relative motion, 20 degrees/3 of carrier travel.
for frame in range(81):
    theta=(2*pi/54)*(frame/80);M=Matrix.Rotation(-4*theta,3,'Y');sun=tree([M@(v-center)+center for v in sv],sf)
    for arm in range(3):
        phi=arm*2*pi/3;offset=Matrix.Rotation(-phi-theta,3,'Y')@x0;P=Matrix.Rotation(-phi+2*theta,3,'Y');verts=[P@(v-center-x0)+center+offset for v in pv];p=tree(verts,pf)
        for b in (ring,sun):
            collisions+=len(p.overlap(b))
            nearest=min(nearest,min(b.find_nearest(v)[3] for v in verts[:288]))
out['drive']={'carrier_step_deg':360/54/80,'carrier_positions':81,'mesh_pairs_tested':486,'intersecting_triangle_pairs':collisions,'sampled_planet_tip_and_flank_to_surface_min_mm':nearest};print(out['drive']);assert collisions==0
out['record_fit']=[]
for r,fill in zip((88.9,127,152.4),(102,109,116)):
    x=(r+10)*sin(math.radians(40));z=176-(r+10)*cos(math.radians(40));out['record_fit'].append(dict(radius_mm=r,x_mm=x,z_mm=z,fill_mm=fill,disc_clear_of_floor_mm=176-r-20,depth_mm=r-176+fill,freeboard_to_clamp_mm=120-fill,freeboard_to_seal_mm=120.3-fill,lowest_on_rack_mm=29+(sqrt(r*r-48*48)-r)/sqrt(1+.105**2)-.9*.105/sqrt(1+.105**2)))
# Mesh/mesh tests for nominal thickness discs sitting down the full width of the slotted combs. Leave 0.02 mm above low face tangent.
left=tree(*get(db['G02_Comb0']));right=tree(*get(db['G02_Comb1']));a=math.radians(-38);rx=Matrix.Rotation(a,3,'Z');t=Matrix.Rotation(-math.atan(.105),3,'X');osh=Vector((324,92,29.02+.9*.105/sqrt(1+.105**2)));hits=0
for name,r in [('LP SOLAR',127),('LP Mounted',152.4),('LP Mounted',88.9)]:
    o=db[name];v,f=get(o);center=o.location*1000;u=math.sqrt(r*r-48**2)
    if r==88.9:v=[center+Matrix.Diagonal(Vector((r/152.4,1,r/152.4)))@(p-center) for p in v]
    for k in range(10):
        offset=osh+rx@(Vector((0,(k-4.5)*21,0))+t@Vector((0,0,u)));verts=[p-center+offset for p in v] if r==127 else [rx@(t@(p-center))+offset for p in v];b=tree(verts,f);hits+=len(b.overlap(left))+len(b.overlap(right))
print('slot test',hits);out['comb_tests']={'tests':60,'triangle_hits':hits,'clearance_at_tangent_mm':.02};assert hits==0
out['folded_75_deg']={'rail_centres_mm':112*cos(math.radians(75)),'net_gap_mm':112*cos(math.radians(75))-16,'overall_length_mm':258+112*sin(math.radians(75))}
# round-trip glTF
scene_prod=[o for o in s.objects if o.type=='MESH' and o.users_collection[0].name[:2]<'08']
def bounds(objects):
    v=[o.matrix_world@a.co*1000 for o in objects for a in o.data.vertices];return [max(c)-min(c) for c in zip(*v)]
initial=bounds(scene_prod);expected=len(scene_prod);data=(D/'model.glb').read_bytes();assert data[:4]==b'glTF' and len(data)==struct.unpack_from('<I',data,8)[0];desc=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(D/'model.glb'));bpy.context.view_layer.update();obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];reloaded=bounds(obs);err=max(abs(a-b) for a,b in zip(initial,reloaded));out['glb']={'before_mm':initial,'after_mm':reloaded,'max_bbox_error_mm':err,'expected':expected,'actual':len(obs),'materials':len(desc['materials']),'triangles':sum(len(o.data.loop_triangles) for o in obs)};print(out['glb']);assert err<.001 and len(obs)==expected
(O/'verification.json').write_text(json.dumps(out,indent=2))
