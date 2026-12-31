"""Validate exported STEP files and mating envelopes. Run from the release root after rebuilding. MIT."""
import json, itertools, sys
from pathlib import Path
import cadquery as cq
import trimesh
import numpy as np

root = Path(sys.argv[1] if len(sys.argv)>1 else '.')
params=root/'params.json'
p=json.loads((params if params.exists() else root/'src/params.json').read_text())

def block(w,d,h,x,y,z):
    return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False))

def circle(d,h,x,y,z):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(h)

def socket(w,h,l,y,r):
    return cq.Workplane('XZ',origin=(p['usb_x'],y,p['usb_z'])).rect(w,h).extrude(-l).edges('|Y').fillet(r)

def valid(s):
    return s.isValid() and len(s.Solids())==1 and s.Volume()>0

def pairs(a,b):
    return [(i,j) for i in a for j in b]

parts={}; summary={}; assembly=cq.Assembly(name='PipoCube'); demo=cq.Assembly(name='Fit_Reference')
colors=dict(tray='273348',deck='354258',halo='34e1d7',pad='ff602d',key='ff602d',shield='7a8a96')
for n,col in colors.items():
    f=root/'parts'/n
    solid=cq.importers.importStep(str(f.with_suffix('.step'))).val()
    assert valid(solid),n
    mesh=trimesh.load_mesh(f.with_suffix('.stl'))
    diff=abs(mesh.volume/solid.Volume()-1)*100
    assert mesh.is_volume and mesh.body_count==1 and diff<0.5,n
    summary[n]=dict(valid_step=True,step_mm3=round(solid.Volume(),4),stl_mm3=round(mesh.volume,4),volume_delta_percent=round(diff,5))
    parts[n]=solid
    color=cq.Color(*[int(col[i:i+2],16)/255 for i in (0,2,4)],.72 if n=='halo' else 1.)
    for obj in [assembly,demo]: obj.add(solid,name=n,color=color)

z=p['post_z']; t=p['pcb_t']; ix=p['pitch']/2
pcb=block(p['pcb'],p['pcb'],t,0,0,z)
for x,y in itertools.product([-ix,ix],repeat=2): pcb=pcb.cut(circle(2.4,t+2,x,y,z-1))
cz=sum(p[k] for k in ['nut_z','glue','shield_t','foam'])
nut=(cq.Workplane('XY',origin=(0,0,p['nut_base'])).polygon(6,11.1125,circumscribed=True).extrude(4.)
     .cut(circle(6.35,8,0,0,0)))
fsrz=p['deck']-p['fsr_depth']
fsr=circle(p['fsr'],.6,0,0,fsrz).union(block(6,12,.35,0,6,fsrz))
ref={'board':pcb,'battery':block(p['cell_x'],p['cell_y'],p['cell_t'],0,0,cz),
     'jam_nut':nut,'pressure_film':fsr,'receptacle':socket(9.2,3.2,7.3,-21.4,1.48),
     'switch':block(4.5,3.5,3.6,p['key_x'],-19.73,z+t),
     'emitter_L':block(1.6,2.2,1.8,-20,0,z-1.8),'emitter_R':block(1.6,2.2,1.8,20,0,z-1.8),
     'emitter_F':block(2.2,1.6,1.8,0,-20,z-1.8),'emitter_B':block(2.2,1.6,1.8,0,20,z-1.8)}
ref={n:s.val() for n,s in ref.items()}
for n,s in ref.items():
    color={'battery':'b3bdcb','board':'17715f','pressure_film':'e5903c','jam_nut':'d1a571','switch':'434650','receptacle':'c6cdd8'}.get(n,'58eeed')
    demo.add(s,name='REF_'+n,color=cq.Color(*[int(color[i:i+2],16)/255 for i in (0,2,4)]))
probe={'plug':socket(12,5,7.6,-29,1.95).val(),
       'strap_L':block(1.5,20,30,-p['slot_x'],0,-2).val(),
       'strap_R':block(1.5,20,30,p['slot_x'],0,-2).val(),
       'button_sweep_end':parts['key'].translate((0,p['key_travel'],0))}
allparts={**parts,**ref,**probe}
checks=list(itertools.combinations(parts,2))+pairs(parts,ref)+list(itertools.combinations(ref,2))
checks+=pairs(['plug','strap_L','strap_R'],parts)+pairs(['button_sweep_end'],['deck','board','halo'])
clear={}
for i,j in checks:
    a,b=allparts[i],allparts[j]
    dist=a.distance(b)
    if dist < 1.e-5:
        common=a.intersect(b).Volume()
        assert common < 1.e-5, (i,j,common)
    clear[i+'/'+j]=round(dist,5)
assert len(checks)==len(clear)
scene=trimesh.load(root/'assembly.glb'); assert len(scene.geometry)==6
assert np.allclose(scene.extents,[p['size'],p['height'],p['size']],atol=.001)
layout=trimesh.load(root/'parts.3mf'); assert len(layout.geometry)==6
boxes=[m.bounds for m in layout.to_geometry().split()];assert len(boxes)==6
for a,b in itertools.combinations(boxes,2): assert np.any((np.minimum(a[1],b[1])-np.maximum(a[0],b[0]))[:2]<=0)
assert abs(layout.bounds[0][2])<1.e-4 and np.max(layout.extents)<256
results=dict(parts=summary,glb_size_Y_up=scene.extents.round(4).tolist(),layout_mm=layout.extents.round(4).tolist(),
             tested_pairs=len(checks),intersections_over_1e_5_mm3=0,distances_mm=clear)
(root/'checks').mkdir(exist_ok=True)
(root/'checks/fit.json').write_text(json.dumps(results,indent=2)+'\n')
assembly.export(str(root/'assembly.step')); demo.export(str(root/'checks/fit_reference.step'))
print('PASS',len(checks),'checks',summary,layout.extents)
