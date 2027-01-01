"""MIT | BiasSync TV r1 regression gauges, STEP aggregation and A1 plate layout.
Run with a build directory argument containing parts/*.stl, *.step and assembly.glb.
Gauges are absolute release dimensions. Update them deliberately on interface changes.
"""
import json, sys, itertools
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
D=Path(sys.argv[1]);files=D/'parts';checks=D/'verification';checks.mkdir(exist_ok=True)
layout={'shell':(11,20),'cover':(99,20),'foot_1':(187,20),
        'dock':(11,78),'foot_2':(131,78),'corner_1':(193,78),
        'corner_2':(11,136),'corner_3':(58,136),'corner_4':(105,136),
        'optic':(216,136),'lead_A':(230,136),'lead_B':(230,154)}
for i in range(8):
    layout[f'rail_{i+1}']=(152 if i<2 else 11+(i-2)%3*64,136+i*19 if i<2 else 183+(i-2)//3*19)
assert {s.stem for s in files.glob('*.stl')}==set(layout)
plate=tm.Scene();assembly=cq.Assembly(name='BiasSync');q={};stat={};gaps=[]
web=tm.load_scene(D/'assembly.glb')
for name,(x,y) in layout.items():
    stl=tm.load_mesh(files/(name+'.stl'));sh=cq.importers.importStep(str(files/(name+'.step'))).val()
    assert stl.is_volume and stl.body_count==1 and sh.isValid() and len(sh.Solids())==1
    q[name]=sh;assembly.add(sh,name=name)
    gl=web.geometry[name];gl.merge_vertices()
    assert gl.is_volume
    err=max(abs(stl.volume/gl.volume-1),abs(stl.volume/sh.Volume()-1))
    assert err<.001 and abs(stl.bounds[0,2])<1.e-5
    stat[name]=dict(STEP_mm3=round(sh.Volume(),3),STL_mm3=round(stl.volume,3),GLB_mm3=round(gl.volume,3),plate_xy=[x,y])
    stl.apply_translation([x,y,0]-stl.bounds[0]);plate.add_geometry(stl,node_name=name,geom_name=name)
assembly.export(str(D/'assembly.step'))
assert len(cq.importers.importStep(str(D/'assembly.step')).val().Solids())==len(layout)
plate.export(D/'parts.3mf')
re=tm.load_scene(D/'parts.3mf');meshes=re.dump();assert len(meshes)==20
assert np.all(re.bounds[0,:2]>=5) and np.all(re.bounds[1,:2]<=251)
for m in meshes:
    assert m.is_volume and abs(m.bounds[0,2])<1.e-5
for a,b in itertools.combinations(meshes,2):
    gaps.append(float(np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1]).max()))
assert min(gaps)>=3.8-1e-5

def box(x,y,z,w,d,h):
    return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False)).val()
def group(names):return cq.Compound.makeCompound([q[n] for n in names.split()])
def bounds(s):
    bb=s.BoundingBox();return [round(n,4) for n in (bb.xlen,bb.ylen,bb.zlen)]
gauges={}
def check(key,a,b):
    vol=abs(a.intersect(b).Volume());gauges[key]=round(vol,6)
    assert vol<1e-5,(key,vol)
body=group('shell cover lead_A lead_B optic');assert bounds(body)==[84,54,24]
check('PCB',body,box(0,0,8.4,74,44,1.6))
check('board_loading',q['shell'],box(0,0,8.4,74,44,30))
check('USB_plug_through',body,box(-12,-29,9.05,13,10,5.5))
check('DC_plug_through',body,cq.Solid.makeCylinder(4.75,10,(12,-34,14),(0,1,0)))
for i,y in enumerate([-8,8]):check('SM_tail_'+str(i),body,box(40,y,12.1,16,6.5,2))
for x,y in itertools.product([-33,33],[-18,18]):
    check(f'screw_clear_{x}_{y}',body,cq.Solid.makeCylinder(1.25,18,(x,y,8.4)))
    check(f'pilot_{x}_{y}',q['shell'],cq.Solid.makeCylinder(.99,5.4,(x,y,3)))
for offset in [45,36,29,22,15,8,1,0,-.3]:
    check('slide_Y_'+str(offset),q['dock'],q['shell'].translate((0,offset,0)))
for x in [-50,-37.5,37.5,50]:
    check('VESA_'+str(x),q['dock'],cq.Solid.makeCylinder(2,10,(x,0,-9)))
    check('head_'+str(x),group('shell dock'),cq.Solid.makeCylinder(4.5,3,(x,0,-3.65)))
check('post_tube',q['foot_1'],box(-34,-57,6,20,10,50))
check('pedestal_wire',q['foot_1'],box(-34,-43,3.4,6.5,28,2.2))
for i,(x,y,u,v) in enumerate([(26,0,32,16),(0,26,16,32)]):
    check('clip_feed_'+str(i),q['corner_1'],box(x-134,y-111,2.2,u,v,6))
strip=box(0,0,0,72,12,2.5).rotate((0,0,0),(1,0,0),-45).translate((-34,111,2.4+8.3*2**-.5))
check('strip_sweep',q['rail_1'],strip)
result=dict(body_mm=bounds(body),mounted_mm=bounds(group('shell cover optic lead_A lead_B dock')),n_parts=len(layout),
            plate_bounds_mm=re.bounds.round(4).tolist(),min_plate_gap_mm=round(min(gaps),4),
            gauges_intersection_mm3=gauges,exchange=stat)
(checks/'gauges.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
