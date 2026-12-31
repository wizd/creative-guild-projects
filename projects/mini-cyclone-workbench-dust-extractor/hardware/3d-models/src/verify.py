"""Run after release.py. Check motion on the triangulated assembly (mm)."""
from pathlib import Path
import json, math, sys
import numpy as np
import trimesh as tr
import manifold3d as mf
import cadquery as cq
out=Path(sys.argv[1]); p=json.loads((out/'src/params.json').read_text())
scene=tr.load_scene(out/'assembly.glb');scene.apply_transform(tr.transformations.rotation_matrix(math.pi/2,[1,0,0])); meshes={n:scene.geometry[g].copy().apply_transform(mat) for n in scene.graph.nodes_geometry for mat,g in [scene.graph[n]]}

def solid(a):
    s=mf.Manifold(mf.Mesh(np.array(a.vertices,np.float32),np.array(a.faces,np.uint32)))
    assert s.status()==mf.Error.NoError
    return s
parts={}; info={}
for f in sorted((out/'parts').glob('*.step')):
    n=f.stem; obj=cq.importers.importStep(str(f)).val(); a=tr.load_mesh(f.with_suffix('.stl'))
    assert obj.isValid() and len(obj.Solids())==1 and a.is_volume and a.body_count==1 and abs(a.bounds[0,2])<.001 and a.extents.max()<256,n
    info[n]=dict(step_mm3=round(obj.Volume(),3),mesh_mm3=round(float(a.volume),3),error_percent=round(100*abs(float(a.volume)/obj.Volume()-1),4))
    parts[n]=solid(meshes[n])
print('Reimport',len(info),'largest volume discrepancy (%)',max(i['error_percent'] for i in info.values()),flush=True)

def vol(a,b):return max(0.,round((a^b).volume(),6))

a=parts['cup']; b=parts['collar']; thread=[]
for deg in range(0,961,30):
    dz=-deg*p['thread_pitch']/360; x=a.rotate((0,0,-deg)).translate((0,0,dz))
    thread.append([deg,round(dz,3),vol(x,b)])
print('Thread',max(row[2] for row in thread),'gap',a.min_gap(b,2),flush=True)
cup_path=[]
for dy in range(0,151,5):
    cup=a.translate((0,-dy,-16)); cup_path.append([dy,max(vol(cup,parts[n]) for n in ['sole','pod','dash','collar','cheek_left','cheek_right'])])
A=parts['inlet']; center=np.array([-p['eccentric'],p['pivot_y'],p['inlet_z']]);B=parts['link_1'].translate(-center); bends=[]
for deg in list(range(0,21))+[25,30]:
    ker=B.rotate((deg,0,0)); vals=[vol(A,ker.rotate((0,phi,0)).translate(center)) for phi in [0,22.5,45]]
    bends.append([deg,*vals])
print('Bend',bends,flush=True)
drawer=[]
for dy in range(0,161,5):
    drawer.append([dy,max(vol(parts[n].translate((0,-dy,0)),parts[other]) for n in ['drawer','fascia','pull'] for other in ['plenum','sleeve','flange','inlet','link_1','link_2','link_3'])])
R=p['ball_r']; lip=math.sqrt((R+p['socket_clear'])**2-p['lip']**2)
arm=[f'link_{i}' for i in range(1,7)]+['bell']
T=sum(-float(meshes[n].center_mass[1]-center[1])*info[n]['step_mm3'] for n in arm)*1.24e-6*9.81/1000
V=(np.pi*(p['cup_r']-p['cup_wall'])**2)*(p['cap_z']-p['seal']-p['cup_wall']-(p['cup_r']-p['neck_r'])-p['cup_floor']-p['cup_wall'])/1000
print('Cup travel',max(q[1] for q in cup_path),'drawer travel',max(q[1] for q in drawer),'torque',T,'lower volume',V)
res=dict(verification_units='mm, deg, mm3, N m',parts=info,thread_start_gap_mm=a.min_gap(b,2),thread_deg_drop_overlap=thread,cup_forward_overlap=cup_path,drawer_forward_overlap=drawer,ball_deg_overlap_azimuth_0_22_5_45=bends,lip_radius=lip,capture=R-lip,root_moment_solid_without_hardware_Nm=T,cup_lower_cylinder_ml=V,assembly_bounds=np.round(scene.bounds,3).tolist(),assembly_extents=np.round(scene.extents,3).tolist())
import itertools
allparts={name:solid(m) for name,m in meshes.items()}
pairs=[(vol(allparts[x],allparts[y]),x,y) for x,y in itertools.combinations(allparts,2)]
res['tested_pairs']=len(pairs);res['largest_pair_overlap_mm3']=max(pairs)[0]
res['plate_list']={}
for f in sorted((out/'plates').glob('A1_*.3mf')):
    plate=tr.load_scene(f)
    assert plate.bounds[0].min()>-.001 and plate.bounds[1].max()<256
    res['plate_list'][f.name]=list(plate.geometry)
assert sorted(sum(res['plate_list'].values(),[]))==sorted(info)
assert sorted(tr.load_scene(out/'parts.3mf').geometry)==sorted(info)
print('Full pair test',len(pairs),max(pairs))
assert max(pairs)[0]<.01
# Probe the empty printed passages. These tests establish connectivity, not flow.
def probe(points):
    return sum(len(s.ray_cast(a,b)) for a,b in zip(points,points[1:]) for s in parts.values())
axis=[center]
for angle in p['angles']+[p['mouth_angle']]:
    pitch=p['pitch'] if len(axis)<=len(p['angles']) else p['mouth_l']+1
    axis.append(axis[-1]+pitch*np.array([0,-math.cos(math.radians(angle)),-math.sin(math.radians(angle))]))
axis_hits={}
for radius in range(9,15):
    counts=[]
    for deg in range(0,360,15):
        rad=math.radians(deg); ring=[]
        for q,a0 in zip(axis,p['angles']+[p['mouth_angle']]*2):
            a0=math.radians(a0); ring.append(q+radius*np.array([math.cos(rad),-math.sin(a0)*math.sin(rad),math.cos(a0)*math.sin(rad)]))
        ring.insert(0,ring[0]+[0,-p['pivot_y'],0]);counts.append(probe(ring))
    axis_hits[radius]=counts
x=-p['eccentric'];h=p['inlet_z']; zz=p['cone_top']-4
path=list(reversed(axis))+[[x,0,h],[x,0,zz],[0,0,zz],[0,0,p['deck']+p['plenum_h']+p['case_h']+p['flange_t']+1]]
res['path_hits']={'axial_to_fan':probe(path),'drop_to_cup':probe([[0,0,zz],[0,0,p['cup_floor']+10]]), 'intake_offset_paths_by_radius_mm':axis_hits}
print(res['path_hits'])
assert sum(axis_hits[10])==0 and res['path_hits']['axial_to_fan']==res['path_hits']['drop_to_cup']==0
(out/'checks/motion.json').write_text(json.dumps(res,indent=2))
assert max(row[-1] for row in thread+cup_path+drawer)<.01 and max(max(row[1:]) for row in bends if row[0]<=13)<.01
