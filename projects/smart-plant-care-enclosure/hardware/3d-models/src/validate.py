"""Validate the issued 80 mm variant, against explicit hardware envelope assumptions.
Run from the release directory: python -I src/validate.py
"""
from pathlib import Path
import cadquery as cq
import trimesh, json, itertools, math, runpy
root=Path(__file__).resolve().parent.parent
model=runpy.run_path(str(root/'cad_source.py'))
p=json.loads((root/'src/params.json').read_text())
parts={f.stem:cq.importers.importStep(str(f)).val() for f in sorted((root/'parts').glob('*.step'))}
assert len(parts)==3
base,cap,lid=[parts[k] for k in ('lower_base','upper_cover','tank_lid')]
checks={}
for key,shape in parts.items():
    m=trimesh.load(root/'parts'/(key+'.stl'))
    assert shape.isValid() and len(shape.Solids())==1 and m.is_volume and m.body_count==1
    assert abs(m.volume/shape.Volume()-1)<0.01 and abs(m.bounds[0,2])<1e-5
    checks[key]=dict(step_mm3=round(shape.Volume(),2),stl_mm3=round(float(m.volume),2),single_solid=True,mesh_is_volume=True)

def box(x,y,z,a,b,h):
    return cq.Workplane('XY',origin=(x,y,z)).box(a,b,h,centered=(True,True,False)).val()

def cyl(x,y,z,r,h):
    return cq.Solid.makeCylinder(r,h,(x,y,z))

def overlap(a,b):
    return abs(a.intersect(b).Volume())

items={'pump':box(0,8,2.9,23,32,27), 'hose':cyl(0,0,29.9,3,44),
       'pot':cyl(0,0,61.75,42,58.25).cut(cyl(0,0,61,4,61)),
       'vented_plug':cyl(0,26,57.75,10,3).fuse(cyl(0,26,49,7.8,8.75)),
       'esp32_c3':box(24.5,-32.8,5.9,18,24,10), 'oled':box(0,-42.8,12,28,8,28),
       'usb_body':box(-40.8,-31.7,13,12,13,8),
       'usb_nose':cq.Workplane('XY',origin=(-48.4,-31.7,17)).box(3.2,9.5,4.2).edges('|X').fillet(1.8).val(),
       'probe_tail':cq.Solid.makeCylinder(3.8,15,(-51,-31.7,36),(1,0,0)),
       'pump_cable':cq.Solid.makeCylinder(1.5,10,(26,-21,p['lead_z']),(0,1,0)),
       'front_lens':model['sidecut'](0,-49.6,26,33.4,22.4,0.8,2.7,True).val(),
       'level_lens':model['sidecut'](49.6,16.5,27,17.4,46.4,0.8,4.2).val()}
for i,(x,y) in enumerate(model['fasteners'](p)):
    items['head_'+str(i)]=cyl(x,y,57.75,3.25,3)
    items['shaft_'+str(i)]=cyl(x,y,54,1.5,3.75)
positive={}
for (n,a),(k,b) in itertools.combinations({**parts,**items}.items(),2):
    aa,bb=a.BoundingBox(),b.BoundingBox()
    if any(getattr(aa,ax+'max')<getattr(bb,ax+'min') or getattr(bb,ax+'max')<getattr(aa,ax+'min') for ax in 'xyz'):continue
    v=overlap(a,b)
    if v>1e-5: positive[n+' vs '+k]=round(v,5)
print('Nonzero intersections, mm3:',positive,flush=True)
assert not positive
# Build a closed control volume just inside the tank walls, excluding the two rear screw islands.
# Clip at the nominal inside planes to avoid counting the window, wire bore or the screw pilots.
prism=model['slab'](94,61,2.4,49.4,9.5,y=16.5)
diag=83-math.sqrt(2)*4.5
for sign in (-1,1):
    prism=prism.cut(cq.Workplane('XY').polyline([(0,diag),(sign*diag,0),(sign*diag,diag)]).close().extrude(55))
water=prism.val().cut(base)
empty=water.Volume()/1000
installed=water.cut(items['pump']).cut(items['hose'])
reserve=3.0
net=installed.Volume()/1000-reserve
assert net>200
lo,hi=2.4,51.8
for _ in range(14):
    mid=(lo+hi)/2
    if overlap(installed,box(0,0,0,105,105,mid))/1000-reserve<200:lo=mid
    else:hi=mid
checks['capacity']=dict(gross_to_lid_ml=round(empty,2),extra_displacement_allowance_ml=reserve,estimated_net_to_lid_ml=round(net,2),design_fill_ml=200,waterline_z_mm=round(hi,2),air_height_mm=round(51.8-hi,2),pump_lead_lowest_z_mm=round(p['lead_z']-p['pump_lead']/2,2))
checks['envelope_test']=dict(checked=list(items),positive_intersections_mm3=positive,scope='Static assumed envelopes only. Threads, bend radii, gaskets, wiring runs and variations in hardware are excluded.')
print(json.dumps(checks,indent=2))
(root/'qa/validation.json').write_text(json.dumps(checks,indent=2)+'\n')
