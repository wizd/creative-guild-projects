"""FUSE-03 default geometry QA. Usage: cadpython verify.py output"""
from pathlib import Path
import sys,json
import numpy as np
import trimesh as tm
import manifold3d as mf
from itertools import combinations
from scipy.spatial import ConvexHull

root=Path(sys.argv[1])
g=tm.load_scene(root/'assembly.glb')
m={k:v.copy().apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0])) for k,v in g.geometry.items()}
solids={k:mf.Manifold(mf.Mesh(np.asarray(v.vertices,np.float32),np.asarray(v.faces,np.uint32))) for k,v in m.items()}
assert all(v.status()==mf.Error.NoError for v in solids.values())
report={}
all_mesh=tm.util.concatenate(list(m.values()))
report['size_mm']=all_mesh.extents.round(4).tolist()
feet=[m[k] for k in ['P_boot','N_boot']]
fp=np.vstack([v.vertices[np.abs(v.vertices[:,2])<1e-4,:2] for v in feet]);eq=ConvexHull(fp).equations
for name,v in [('display',all_mesh),('powered_plastic',tm.util.concatenate([v for k,v in m.items() if 'dummy' not in k]))]:
    c=v.center_mass
    report[name]=dict(centroid_mm=c.round(3).tolist(),margin_mm=round(float(-(eq[:,:2]@c[:2]+eq[:,2]).max()),3))
print(report,flush=True)
def intersect(a,b):
    x=a.bounding_box();y=b.bounding_box()
    if any(x[i]>=y[i+3]-1e-6 or y[i]>=x[i+3]-1e-6 for i in range(3)): return 0.
    return max(0.,(a^b).volume())
report['pose_overlaps']={f'{i}/{j}':round(vol,5) for i,j in combinations(solids,2) if (vol:=intersect(solids[i],solids[j]))>.001}
print('static',report['pose_overlaps'],flush=True)
# Centered SG90 box approximation including flanges. 22.5 deep with flange from 15.5 to 18.0 from bottom.
report['hardware']={}
def box(dims,center):return mf.Manifold.cube(dims,center=True).translate(center)
for sign,side in ((1,'P_'),(-1,'N_')):
    case=box([22.5,12.2,23.0],[sign*12.95,0,97.5])+box([2.5,12.2,32.5],[sign*18.45,0,97.5])
    case+=mf.Manifold.cylinder(3.8,5.85).rotate([0,90*sign,0]).translate([24.2*sign,0,103])
    led=mf.Manifold.cylinder(5.1,2.5).rotate([90,0,0]).translate([6.2*sign,-9,130])+mf.Manifold.cylinder(1.1,3.05).rotate([-90,0,0]).translate([6.2*sign,-9,130])
    for name,mod in [('case',case),('led',led)]:
        report['hardware'][side+name]=round(sum(intersect(mod,b) for k,b in solids.items() if 'dummy' not in k),5)
    for axis,point,labels in [([90,0,0],[42.5*sign,0,103],['upper','yoke']),([0,90,0],[42.5*sign,0,75],['upper','gauntlet']),([0,90,0],[12.5*sign,0,43],['thigh','shin'])]:
        pin=mf.Manifold.cylinder(16,1.5,center=True).rotate(axis).translate(point)
        report['hardware'][side+labels[-1]+'_pin']=round(sum(intersect(pin,solids[side+k]) for k in labels),5)
print('hardware',report['hardware'],flush=True)
report['motion']={}
for sign,prefix in [(1,'P_'),(-1,'N_')]:
    for label,parts,axis,ps,pe,step in [('abduction',['upper','gauntlet','claw'],(0,-sign,0),(42.5*sign,0,103),70,5),('elbow',['gauntlet','claw'],(-1,0,0),(42.5*sign,0,75),90,5),('knee',['shin','greave','boot'],(1,0,0),(12.5*sign,0,43),90,5),('servo',['yoke','upper','gauntlet','claw'],(1,0,0),(42.5*sign,0,103),60,5)]:
        group={prefix+k for k in parts};bad=[]
        for deg in range(-pe if label=='servo' else 0,pe+1,step):
            for k in group:
                moving=solids[k].translate([-x for x in ps]).rotate([deg*x for x in axis]).translate(ps)
                for kk,fixed in solids.items():
                    if kk in group or (label=='servo' and 'dummy_drive' in kk):continue
                    v=intersect(moving,fixed)
                    if v>.01:bad.append([deg,k,kk,round(v,4)])
        report['motion'][prefix+label]=dict(range_deg=[-pe if label=='servo' else 0,pe],step_deg=step,collisions=bad)
        print(prefix,label,bad[:3],flush=True)
(root/'checks'/'motion.json').write_text(json.dumps(report,indent=2))
