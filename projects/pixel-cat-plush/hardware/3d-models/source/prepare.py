from art import *
import json,os,shutil,math
from pathlib import Path
from shapely.geometry import Polygon
import trimesh
W=Path('work');O=Path('output');F=Path(os.environ['OVM_PLUSH'])/'references'/'fabrics.json'
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
d=json.loads((W/'abf.json').read_text()); ss=json.loads((W/'soft/sim_report.json').read_text()); dims=trimesh.load(W/'soft/model_inflated.glb').extents[[0,2,1]]*1000
ss.update(target_dims_mm=[144,88,148],inflated_dims_mm=[round(float(x),3) for x in dims],glb='model_inflated.glb',scope='Core only. Solver in metres. XYZ measured from glTF XZY bounds in mm.');save(W/'sim_report.json',ss);shutil.copy(W/'soft/model_inflated.glb',O/'model_inflated.glb')
# Constrain grain to the box axes after ABF. Validate original boundary and paired seam lengths before rounding.
names=['Front','Back','Left','Right','Crown','Base','Ear','Arm','Paw','Tail A','Tail B','Bib','Eye']
for i,(p,(w,h)) in enumerate(zip(d['islands'],[(144,148)]*2+[(88,148)]*2+[(144,88)]*2)):
 g=Polygon(p['boundary_mm']);assert abs(g.length-2*(w+h))<.03 and abs(g.area-w*h)<1
 p.update(name=names[i],boundary_mm=rect(0,0,w,h))
assert max(x['delta_mm'] for x in d['seam_pairs'])<=.5
for i,poly in enumerate([[(-40,0),(40,0),(22,28),(-22,28)],rect(-32,0,64,50),rect(-44,0,88,24),tail,flip(tail,0),bib,eye],7):
 d['islands'].append(dict(id=f'P{i:02}',name=names[i-1],boundary_mm=poly,cut_qty=2 if i in [7,8,9,13] else 1,distortion=dict(min_stretch=1.,max_stretch=1.,max_angle_deg=0.,source='planar construction; no UV operation')))
d['islands'][0]['landmarks']=[{'name':k,'xy':v} for k,v in [('eye_L',[42,104]),('eye_R',[102,104])]]
save(W/'base.json',dict(islands=d['islands'][:11],seam_pairs=d['seam_pairs']));save(W/'patches.json',dict(islands=d['islands'][11:]))
fabrics=json.loads(F.read_text());fabrics['crystal_velvet_1_5mm'].update(weft_scale=1.,warp_scale=1.,seam_allowance_mm=7,cutting_note='CG07: precondition low-stretch short pile. Square box edges locked 1:1. Cut with nap.')
save(W/'stock.json',fabrics)
if not (W/'revise.json').exists():save(W/'revise.json',{'global':{'weft_scale':1,'warp_scale':1},'pieces':{}})
