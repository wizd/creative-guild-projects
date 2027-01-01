"""MIT. Run after cad run. Repack the 3MF, verify exported meshes and STEP files.
Usage: python src/verify.py [build-directory]. Angles are in degrees, lengths in mm.
"""
from pathlib import Path
import sys,json,itertools
import numpy as np
import cadquery as cq
import trimesh as tm
import manifold3d as mf

root=Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
params=root/'params.json'
p=json.loads((params if params.exists() else root/'src/params.json').read_text())
checks=root/'checks';checks.mkdir(exist_ok=True)
report={'units':'mm','motion':{}}
scene=tm.load_scene(root/'assembly.glb')
parts=sorted(scene.geometry)
assert len(parts)==8
# Place in rows with independent meshes and 10 mm separation. Preserve print orientations.
plate=tm.Scene(); shapes={}; bodies=[]; data={}
for name in parts:
    mesh=tm.load_mesh(root/'parts'/(name+'.stl'))
    assert mesh.is_volume and mesh.body_count==1 and mesh.is_winding_consistent
    step=cq.importers.importStep(str(root/'parts'/(name+'.step')))
    assert step.val().isValid() and len(step.solids().vals())==1
    dv=abs(mesh.volume/step.val().Volume()-1)*100
    assert dv<.5
    data[name]={'step_volume_mm3':round(step.val().Volume(),3),'stl_volume_mm3':round(mesh.volume,3),'difference_percent':round(dv,5)}
    shapes[name]=mesh
    m=scene.geometry[name]; assert m.is_volume
    # GLB coordinates to model-local XYZ.
    shape=mf.Manifold(mf.Mesh(np.array(m.vertices,dtype='f'),np.array(m.faces,dtype='I'))).rotate((180,0,0))
    assert shape.status()==mf.Error.NoError
    bodies.append(shape)
for row in [[0,3,7,2],[6,5,1,4]]:
    if row[0]==0:y=0
    x=0; ht=0
    for i in row:
        name=parts[i];m=shapes[name];m.apply_translation([x,y,0]-m.bounds[0]);x+=m.extents[0]+10;ht=max(ht,m.extents[1]);plate.add_geometry(m,node_name=name,geom_name=name)
    y+=ht+10
offset=(256-plate.extents[:2])/2
for mesh in plate.geometry.values():mesh.apply_translation([*offset,0])
plate.export(root/'parts.3mf')
reload=tm.load_scene(root/'parts.3mf'); assert len(reload.geometry)==8
assert all(m.is_volume for m in reload.geometry.values())
assert reload.bounds.min()>-1e-5 and reload.bounds.max()<256
for x,y in itertools.combinations(reload.geometry.values(),2):
    assert max(np.maximum(x.bounds[0]-y.bounds[1],y.bounds[0]-x.bounds[1]))>9.9
report.update(solids=data,plate_bounds=reload.bounds.round(3).tolist(),plate_size=reload.extents.round(3).tolist())
rotor,shoe,nut,frame,dial,hook,guide,dash=bodies
dash=dash.translate((-p['dash_x'],0,0))

def sample(name,a,b,pose,limit=.6):
    block=report['motion'].setdefault(name,dict(count=0,minimum_mm=limit,search_cap=limit,common_volume_max_mm3=0,closest_pose=None))
    gap=a.min_gap(b,limit)
    block['count']+=1
    if gap<=block['minimum_mm']:
        block.update(minimum_mm=gap,closest_pose=pose)
    if gap<.00001:
        intersection=(a^b).volume()
        block['common_volume_max_mm3']=max(intersection,block['common_volume_max_mm3'])
        if intersection>1e-5:print('Overlap',name,pose,intersection,flush=True)

for t in np.linspace(0,p['stroke'],49):
    rod=hook.translate((0,0,t-p['extension']))
    wheel=dial.rotate((0,0,-360*(t-p['extension'])/p['pitch']))
    for key,left,right in [('screw_dial',rod,wheel),('screw_yoke',rod,frame),('screw_guide',rod,guide),('wheel_yoke',wheel,frame),('wheel_guide',wheel,guide)]:sample(key,left,right,float(t))
# Include the unthreaded start and final preload. Elastomer strain is outside this rigid-body test.
for z in np.linspace(-.60,9.2,50):
    moving=nut.rotate((0,0,z*360/p['pitch'])).translate((0,0,z))
    sample('collar_thread',rotor,moving,float(z));sample('collar_vent',frame,moving,float(z));sample('collar_dash',dash,moving,float(z))
for i in np.linspace(0,1,13):
    sample('dial_side_entry',dial.translate(((1-i)*32,0,0)),frame,float(i))
    # Pass the loose collar over the ball before stretching the silicone ring on.
    sample('nut_over_ball',nut.translate((0,0,-19+28.2*i)),frame,float(i))
    sample('guide_entry',hook.translate((0,0,(1-i)*30)),guide,float(i))
for tilt in (0,10,15,20):
    for azimuth in (range(0,360,45) if tilt else [0]):
        for mount,label in [(frame,'vent'),(dash,'dash')]:
            base=mount.rotate((0,0,-azimuth)).rotate((tilt,0,0)).rotate((0,0,azimuth))
            for target,key in [(rotor,'head'),(nut,'collar'),(shoe,'shoe')]:
                sample(label+'_'+key+'_tilt',base,target,[tilt,azimuth])
# Sample a 76 x 154 x 10 mm phone envelope, and a matched louver inside the clamp.
phone=mf.Manifold.cube((76,2*p['drop']-.4,p['phone_t']),center=True).translate((0,0,p['face']-p['phone_t']/2-.15))
sample('phone_face',rotor,phone,0);sample('phone_saddle',shoe,phone,0)
for t in [0,p['extension'],p['stroke']]:
    depth=p['min_depth']+t-.2
    leaf=mf.Manifold.cube((100,2.4,depth),center=True).translate((0,p['flat_h']/2+1.4,p['guide_start']+p['guide_t']+p['pad']+depth/2))
    sample('leaf_hook',hook.translate((0,0,t-p['extension'])),leaf,float(t))
report['sample_pairs']=sum(x['count'] for x in report['motion'].values())
report['passed']=all(x['common_volume_max_mm3']<=1e-5 and x['minimum_mm']>0 for x in report['motion'].values())
(checks/'motion.json').write_text(json.dumps(report,indent=2))
print('Plate',report['plate_size'],'samples',report['sample_pairs'],'pass',report['passed'])
for k,x in report['motion'].items():print(k,round(x['minimum_mm'],4),x['closest_pose'],x['common_volume_max_mm3'])
assert report['passed']
