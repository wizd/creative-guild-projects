"""Recheck exported PocketBrew files. Run from the release root. MIT."""
from pathlib import Path
import json, itertools, math
import cadquery as cq
import trimesh as tm
import manifold3d as m
import numpy as np

p=json.load(open('src/params.json'))
results={}
def load(path):
    a=tm.load(path,force='scene'); out={}
    for n,g in a.geometry.items():
        q=g.copy(); q.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[1,0,0]));out[n]=q
    return out

def solid(t):
    obj=m.Manifold(m.Mesh(np.array(t.vertices,dtype='float32'),np.array(t.faces,dtype='uint32')))
    assert obj.status()==m.Error.NoError
    return obj

def common(a,b): return max(0.,(a^b).volume())

def test_set(path,tag):
    parts=load(path); solids={k:solid(t) for k,t in parts.items()}
    ctr=np.concatenate([t.vertices for k,t in parts.items() if k not in ('dose_clip','folio','fan_lid')])
    v={a+' / '+b:round(common(solids[a],solids[b]),7) for a,b in itertools.combinations(parts,2)}
    results[tag]=dict(diameter_mm=2*np.linalg.norm(ctr[:,:2],axis=1).max(),height_mm=np.ptp(ctr[:,2]),pairs=len(v),max_overlap_mm3=max(v.values()),intersections_mm3=v)
    assert max(v.values())<.001
    return solids

opened=test_set('assembly.glb','open'); packed=test_set('folded.glb','folded')
# A 120-degree repeat gives three copies of the same joint.
# Move the upper key in the fixed ring frame, and the lower one in the fixed tray frame.
for label,fixed,sign in [('upper1','crown',1),('lower1','basin',-1)]:
    leg=opened[label]; socket=opened[fixed]
    # Test only the socket sector containing this key, retaining all material near it.
    local=socket ^ m.Manifold.cube((36,72,150)).translate((32,-36,0))
    scan=[]
    for dz in np.linspace(p['stem_h']+p['head_h']+1,0,15):
        scan.append(common(local,leg.rotate((0,0,sign*p['turn'])).translate((0,0,-sign*dz))))
    for yaw in np.linspace(p['turn'],0,33):
        scan.append(common(local,leg.rotate((0,0,sign*yaw))))
    results[label+'_scan']=dict(axial=15,turn=33,max_mm3=max(scan))
    assert max(scan)<.001
z=p['tray_h']+(p['height']-p['pack_h'])/2; r=p['leg_r']
leg=opened['lower1'].translate((-r,0,-z)); top=opened['upper1'].translate((-r,0,-z))
scan=[common(top,leg.rotate((0,float(a),0))) for a in range(181)]
results['free_hinge']=dict(samples=len(scan),max_mm3=max(scan),leaf_gap_mm=p['hinge_gap'])
assert max(scan)<.001
# 15-sheet stack gauge, deliberately shifted away from the nose magnet.
flat=cq.Workplane('XY',origin=(p['case_x'],p['case_y']+5,p['case_wall']+.1)).moveTo(0,0).lineTo(130/2**.5,130/2**.5).threePointArc((0,130),(-130/2**.5,130/2**.5)).close().extrude(15*.85).val()
def cqmesh(obj):
    v,f=obj.tessellate(.02,.06);return tm.Trimesh([x.toTuple() for x in v],f)
gauge=solid(cqmesh(flat)); results['paper_gauge']=dict(slant_mm=130,angle_deg=90,sheets=15,per_sheet_mm=.85,interference_mm3=sum(common(gauge,opened[k]) for k in ('folio','fan_lid')))
# Outside of 60 degree filter. Tangency is checked analytically; allow 0.10 mm for polygon chords.
zbase=p['height']-p['pack_h']+p['tray_h']; slope=math.tan(math.radians(p['cone_angle']/2))
cone=m.Manifold.cylinder(52/slope,0,52,360).translate((0,0,zbase-(p['throat']-.1)/slope))
# Straight-sided handleless cup; print props are deliberately excluded from the build.
mug=(m.Manifold.cylinder(95,41,41,256)-m.Manifold.cylinder(96,37,37,256).translate((0,0,4))).translate((0,0,p['floor']))
results['use_gauges']=dict(seat_lower_d=2*p['throat'],seat_upper_d=2*(p['throat']+slope*(p['pack_h']-p['tray_h'])),apex_z=zbase-p['throat']/slope,cup_mm=[82,74,95],cone_outer_d=104,radial_test_relief_mm=.1,cup_cone_mm3=common(mug,cone),cup_part_mm3=sum(common(mug,x) for x in opened.values()),cone_part_mm3=sum(common(cone,x) for x in opened.values()))
# Integrate the actual cavity, including the two lip and floor fillets.
spoon=cq.importers.importStep('parts/dose_clip.step').val()
R=p['scoop_r']+p['scoop_wall']/2
probe=cq.Solid.makeCylinder(R,p['scoop_depth'],(p['scoop_x'],p['scoop_y'],p['scoop_wall']))
results['scoop_ml']=probe.cut(spoon).Volume()/1000
results['stl']={}
for fn in sorted(Path('parts').glob('*.stl')):
    q=tm.load(fn); key=fn.stem
    b=cq.importers.importStep(str(fn.with_suffix('.step'))).val()
    assert b.isValid() and len(b.Solids())==1 and q.is_volume and q.body_count==1
    results['stl'][key]=dict(watertight=bool(q.is_watertight),bodies=int(q.body_count),step_volume_cm3=b.Volume()/1000,stl_volume_cm3=q.volume/1000,step_stl_delta_percent=abs(q.volume/b.Volume()-1)*100)
    assert abs(q.volume/b.Volume()-1)<.01
results['plates']={}
for fn in [Path('parts.3mf'),*sorted(Path('plates').glob('*.3mf'))]:
    meshes=tm.load(fn,force='scene').dump(); bounds=[x.bounds for x in meshes]; low,high=np.min(bounds,axis=(0,1)),np.max(bounds,axis=(0,1))
    assert all(a[1,0]<b[0,0] or a[1,1]<b[0,1] or b[1,0]<a[0,0] or b[1,1]<a[0,1] for a,b in itertools.combinations(bounds,2))
    assert min(low)>-.001 and (fn.name=='parts.3mf' or max(high)<256)
    results['plates'][fn.name]=dict(components=len(meshes),max_xyz_mm=high.tolist(),min_xyz_mm=low.tolist())
print(json.dumps({k:{a:b for a,b in v.items() if a!='intersections_mm3'} if isinstance(v,dict) else v for k,v in results.items() if k!='stl'},indent=1))
Path('checks/verification.json').write_text(json.dumps(results,indent=2)+'\n')
