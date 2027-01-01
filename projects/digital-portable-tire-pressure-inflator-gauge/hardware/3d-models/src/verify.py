"""MIT. Run after cad run: python -I src/verify.py BUILD_DIRECTORY.
Read back every STEP and STL. Produce packaging reference solids and an A1 layout.
"""
from pathlib import Path
from itertools import combinations
import runpy,sys,json
import cadquery as cq
import numpy as np
import trimesh as tm
m=runpy.run_path(str(Path(__file__).with_name('model.py')))
box,cyl,tilt,pattern,keys=[m[k] for k in ('box','cyl','tilt','pattern','keys')]
root=Path(sys.argv[1]); report=root/'checks';report.mkdir(exist_ok=True)
p=json.loads(next(x for x in (root/'params.json',root/'src/params.json') if x.is_file()).read_text())
parts={}; stls={}; audit={}; ref={}
for f in sorted((root/'parts').glob('*.step')):
    n=f.stem; a=cq.importers.importStep(str(f)).val()
    b=tm.load_mesh(f.with_suffix('.stl'))
    assert a.isValid() and len(a.Solids())==1 and b.is_volume and b.body_count==1,n
    assert abs(b.bounds[0,2])<.001 and abs(a.Volume()/b.volume-1)<.005,n
    parts[n]=a; stls[n]=b
    audit[n]={'STEP_mm3':round(a.Volume(),3),'STL_mm3':round(b.volume,3),'watertight':b.is_watertight,'one_solid':True}
assy=cq.Compound.makeCompound(list(parts.values())); bb=assy.BoundingBox()
size=np.array([bb.zlen,bb.xlen,bb.ylen]);assert np.allclose(size,[p[k] for k in ['height','width','depth']],atol=.001),size
cq.exporters.export(assy,str(root/'assembly.step'))
# The verification solids describe static keep-outs, not component models for manufacturing.
for name in ['pump','battery']:
    w,h,d=p[name];z=p[name+'_d'];ref[name]=box(w,h,z,z+d,y=p[name+'_y'])
z=p['split']+p['post_h'];top=z+p['pcb_t']
board=box(p['pcb_w'],p['pcb_h'],z,top,y=p['pcb_y'])
for i,(x,y) in enumerate(pattern(p['pcb_pitch_x']/2,p['pcb_pitch_y']/2,p['pcb_y'])):
    board=board.cut(cyl(p['pcb_clear'],z-1,top+1,x,y))
    ref['head'+str(i)]=cyl(p['pcb_head'],top,top+p['pcb_head_h'],x,y)
ref['PCB']=board
w,h,t=p['lcd'];d=-p['lens_seat']-p['lcd_bond']; ref['LCD']=tilt(box(w,h,d-t,d),p)
ref['fitting_nut']=m['end'](cyl(18,-p['port_thick']-5,-p['port_thick'],p['port_x']),p['height']/2,p['port_d'])
ref['LED']=m['end'](box(18,8,-p['lamp_seat']-5,-p['lamp_seat'],x=p['lamp_x']),p['height']/2,p['lamp_d'])
ref={k:q.rotate((0,0,0),(1,0,0),90).val() for k,q in ref.items()}
cq.exporters.export(cq.Compound.makeCompound(list(ref.values())),str(report/'envelopes.step'))
# Use analytic solids instead of bounding boxes for very close pairs.
objects=parts|ref
summary={};collisions=[];tested=0
def check(k,a,l,b):
    global tested
    tested+=1
    A=a.BoundingBox();B=b.BoundingBox()
    if any(getattr(A,axis+'max')<getattr(B,axis+'min')-1e-5 or getattr(A,axis+'min')>getattr(B,axis+'max')+1e-5 for axis in 'xyz'):return
    amount=a.intersect(b).Volume()
    if amount>1e-5:collisions.append([k,l,round(amount,6)])
for (k,a),(l,b) in combinations(objects.items(),2):check(k,a,l,b)
for k,x,y in keys(p):
    # Union of all key positions during travel (extruded shoulders).
    travel=p['key_travel'];deck=p['face']-p['deck']
    sw=box(p['key_w'],p['key_h'],deck-travel,p['key_d'],p['key_r'],x,y)
    g=p['key_step'];sw=sw.union(box(p['key_w']+2*g,p['key_h']+2*g,deck-p['key_lip']-travel,deck,p['key_r']+g,x,y))
    for l,b in objects.items():
        if l!=k:check(k+'_sweep',sw.rotate((0,0,0),(1,0,0),90).val(),l,b)
for name in ('battery','pump','PCB','LCD','head2','fitting_nut'):
    summary[name]={n:round(ref[name].distance(objects[n]),4) for n in ('tray','divider','cover','glass','bezel','PCB') if n!=name}
# A1 placement. All files retain the same part names and local orientation.
layout={}
def row(names,x,y,gap=6):
    for n in names:
        layout[n]=(x,y); x+=stls[n].extents[0]+gap
row(['tray','cover','divider'],12,9)
row(['grip_left','grip_right'],10,153)
row(['bezel','glass','lamp','badge'],62,153)
row(['minus','plus','mode','power','keeper'],62,203)
row([n for n in parts if n.startswith('guard_')],62,227)
assert set(layout)==set(parts)
scene=tm.Scene(); bounds={}
for n,(x,y) in layout.items():
    a=stls[n].copy();a.apply_translation(np.array([x,y,0])-a.bounds[0]); bounds[n]=a.bounds[:,:2]
    assert np.all(bounds[n]>=4) and np.all(bounds[n]<=252),n
    scene.add_geometry(a,node_name=n,geom_name=n)
for a,b in combinations(bounds.values(),2):assert np.any((a[0]-b[1]>=4)|(b[0]-a[1]>=4))
scene.export(str(root/'parts.3mf'))
s=tm.load(root/'parts.3mf',force='scene');assert len(s.geometry)==len(parts) and np.allclose(s.bounds,scene.bounds,atol=.001)
result=dict(size_HWD_mm=size.round(4).tolist(),tests=tested,interference_mm3=collisions,distances_mm=summary,parts=audit,layout_bounds_mm=s.bounds.round(4).tolist(),layout_xy={n:b.round(4).tolist() for n,b in bounds.items()})
(report/'fit.json').write_text(json.dumps(result,indent=2))
print(size, tested,collisions,summary,s.bounds);assert not collisions
