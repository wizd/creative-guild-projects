"""Validate the stock release; run with python src/verify.py PATH_TO_RELEASE. MIT."""
import sys, json, itertools
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import cadquery as cq
import trimesh as tm
import manifold3d as mf
import numpy as np

root=Path(sys.argv[1]); log={}; mm={}; M=mf.Manifold

def manifold(m):
    v=M(mf.Mesh(m.vertices.astype('f'),m.faces.astype('uint32')))
    assert v.status()==mf.Error.NoError
    return v


def stock_estimate(m):
    # Approximate shells and skins, no generated toolpath or extrusion compensation.
    layer=.2; skin=5; width=.42*4
    v=manifold(m)
    slices=[v.slice(float(z)).simplify(.01) for z in np.arange(layer/2,m.extents[2],layer)]
    dense=0.; total=0.
    for i,cs in enumerate(slices):
        core=0.
        if skin<=i<len(slices)-skin:
            inner=cs.offset(-width,circular_segments=16)
            if not inner.is_empty(): core=(inner ^ slices[i-skin] ^ slices[i+skin]).area()
        total+=cs.area();dense+=cs.area()-.85*core
    return dict(layers=len(slices),solid_integral_cm3=round(total*layer/1000,3),PLA_g=round(dense*layer*.00124,2))


result={}; data={}; magnets={}
for path in sorted((root/'parts').glob('*.stl')):
    key=path.stem.split('_')[0];m=tm.load_mesh(path);assert m.is_volume and m.is_watertight and m.body_count==1
    assert m.area_faces.min()>0 and len(m.unique_faces().nonzero()[0])==len(m.faces)
    step=cq.importers.importStep(str(path.with_suffix('.step'))).val()
    assert step.isValid() and len(step.Solids())==1
    assert abs(m.volume/step.Volume()-1)<.001
    pockets=[]
    for face in step.Faces():
        if face.geomType()=='CYLINDER' and abs(face._geomAdaptor().Cylinder().Radius()-3.1)<1e-6:
            # Slide underside holes have a 0.28 mm lead-in chamfer. Check total depth to floor.
            box=face.BoundingBox(); pos=[round(i,4) for i in face.Center().toTuple()]
            if key.startswith('B') and pos[2]<20:
                assert abs(box.zmax-13-2.15)<1e-4 and abs(box.zmin-13-.28)<1e-4
            else: assert abs(box.zlen-2.15)<1e-4
            pockets.append(pos)
    magnets[key]=pockets
    result[key]=dict(volume_STL_mm3=round(m.volume,3),volume_STEP_mm3=round(step.Volume(),3),magnets=len(pockets),
                     estimate=(result['B1']['estimate'] if key.startswith('B') and key!='B1' else stock_estimate(m)))
    data[key]=m
    print(key,result[key],flush=True)
log['components']=result
log['PLA_g']=round(sum(v['estimate']['PLA_g'] for v in result.values()),2)
log['pockets']=sum(map(len,magnets.values()));assert log['pockets']==70
for i,k in enumerate('CEFHI',1):
    slide=magnets['B'+str(i)]
    for x,y,z in slide:
        if z>20:assert [x,y,26.675] in magnets[k]
        else:
            for dy in [0.,-15.]:assert [x,y+dy,11.925] in magnets['A']

step=cq.importers.importStep(str(root/'assembly.step')).val();assert step.isValid() and len(step.Solids())==13
stl=tm.load_mesh(root/'assembly.stl');assert stl.body_count==13 and stl.is_volume
scene=tm.load_scene(root/'assembly.glb');assert len(scene.geometry)==13
for name,g in scene.geometry.items():
    g.apply_scale(1000).apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
    key=name.split('_')[0];assert g.is_volume and abs(g.volume/data[key].volume-1)<.0001
    mm[key]=manifold(g)
log['assembly_mm']=np.round(scene.to_geometry().extents,4).tolist()
log['assembly_bodies']={'STEP':len(step.Solids()),'STL':int(stl.body_count),'GLB':len(scene.geometry)}
# Test actual nominal stock shapes against each other, not a union of the assembly.
checks={}
def probe(group,a,b):
    volume=abs((a^b).volume()); assert volume<.01,(group,volume)
    c=checks.setdefault(group,dict(pairs=0,maximum_overlap_mm3=0.0))
    c['pairs']+=1;c['maximum_overlap_mm3']=max(c['maximum_overlap_mm3'],round(volume,6))
for a,b in itertools.combinations(mm.values(),2):probe('assembly',a,b)
for i in range(1,6):
    for y in (0,-5,-10,-15,-25,-40,-55,-70,-82):
        probe('slide_vs_track',mm['B'+str(i)].translate([0,y,0]),mm['A'])
for angle in range(0,360,30):
    spun=mm['G'].translate([0,5,0]).rotate([0,0,angle]).translate([0,-5,0])
    for k in 'FEH':probe('rotation',spun,mm[k])
for dist in (0.,4.,8.,12.,16.,20.):
    probe('tongue',mm['D'].translate([0,dist*.5,dist*np.sqrt(.75)]),mm['C'])
for i,k in enumerate('CEFHI',1):
    for dz in (1,4,10,20):probe('lift',mm[k].translate([0,0,dz]),mm['B'+str(i)])
# Local probes: centre in XY, z from bottom of insertion, omit connector strain relief.
def gauge(key,w,d,h,x,y,z):
    probe('gauge_'+key,M.cube((w,d,h)).translate((x-w/2,y-d/2,z)),mm[key])
for sign in [-1,1]:
    for row in range(2):gauge('G',24,2.1,32,0,-5+sign*(10.1+5.95*row),50.65)
    for row in (-1,0,1):gauge('G',11,1,15,sign*8,-5+row*4.85,58.65)
    gauge('G',12,4.5,12,0,-5+sign*23.15,55.65)
    probe('pen',M.cylinder(110,6,circular_segments=80).translate([102.5+10.5*sign,17,33.65]),mm['I'])
gauge('I',38,38,8,102.5,-16,33.65)
gauge('E',17.5,92,38,-48,-5,32.65)
probe('watch',M.cylinder(6,14,circular_segments=120).translate([54,4,31.25]),mm['H'])
probe('puck',M.cylinder(5.5,28,circular_segments=160).translate([-9,108,5.65]).rotate([60,0,0]).translate([-96,-23.5,32.6]),mm['D'])
log['motion_and_gauges']=checks
print(checks,flush=True)
plates={}
for f in [root/'parts.3mf',*sorted((root/'plates').glob('*.3mf'))]:
    with ZipFile(f) as z:
        assert z.testzip() is None
        configs=ET.fromstring(z.read('Metadata/model_settings.config'))
        counts=[len(i.findall('model_instance')) for i in configs.findall('plate')]
    s=tm.load_scene(f); assert sum(counts)==len(s.geometry)
    for key,g in s.geometry.items():
        assert g.is_volume and abs(g.volume/data[key.split('_')[0]].volume-1)<.0001
    if len(counts)==1:
        bounds=[m.bounds for m in s.dump()]
        for lo,hi in bounds:assert min(lo[:2])>=3 and max(hi[:2])<=253 and abs(lo[2])<.0001
        for (lo,hi),(lo2,hi2) in itertools.combinations(bounds,2):
            assert ((hi[:2]+3<=lo2[:2])|(hi2[:2]+3<=lo[:2])).any()
    plates[f.name]=counts
log['plate_counts']=plates
print(plates,log['PLA_g'],flush=True)
(root/'checks').mkdir(exist_ok=True)
(root/'checks'/'verification.json').write_text(json.dumps(log,indent=2)+'\n')
