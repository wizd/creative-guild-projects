"""Check a release directory containing assembly.glb and extension/assembly.glb."""
import sys,json,math,itertools
from pathlib import Path
import trimesh as tm, numpy as np, manifold3d as mf
import model

def read(f):
    meshes=tm.load(f,force='scene').geometry
    for m in meshes.values(): m.apply_scale(1000).apply_transform(tm.transformations.rotation_matrix(math.pi/2,[1,0,0]))
    return meshes

def solid(m):
    s=mf.Manifold(mf.Mesh(m.vertices.astype('float32'),m.faces.astype('uint32')))
    assert s.status()==mf.Error.NoError and m.is_volume
    return s

def check(path):
    p=json.loads((path/'params.json').read_text()); mesh=read(path/'assembly.glb'); m={n:solid(i) for n,i in mesh.items()}
    data={'components':len(m),'bounds_mm':np.round(tm.util.concatenate(list(mesh.values())).bounds,4).tolist(),'pairs':0,'max_intersection_mm3':0,'overlap':[]}
    for a,b in itertools.combinations(m,2):
        if np.any(mesh[a].bounds[0]>mesh[b].bounds[1]+.01) or np.any(mesh[b].bounds[0]>mesh[a].bounds[1]+.01):continue
        vol=abs((m[a]^m[b]).volume());data['pairs']+=1
        data['max_intersection_mm3']=max(data['max_intersection_mm3'],vol)
        if vol>.01:data['overlap'].append([a,b,vol])
    P,B,R,A=model.transmission(p); cy=-p['half']-p['ded']*p['mn']-R
    data.update(pitch=P,beta_deg=math.degrees(B),radius=R,alpha_t=math.degrees(A),advance=P*p['teeth'],twist_deg=-math.degrees(p['face']*math.tan(B)/R))
    center=p['length']/2 if p['extended'] else 0
    def crop(obj): return obj ^ mf.Manifold.cube((40,20,12)).translate((center-20,cy-2,-1))
    rack=crop(m['rail']); gear=m['pinion'].translate((0,-cy,0))
    if p['extended']:rack=rack+crop(m['rail_B'])
    angles=[]
    for pos in np.linspace(center-P,center+P,65):
        turn=gear.rotate((0,0,math.degrees(pos/R))).translate((pos,cy,0)); angles.append(abs((rack^turn).volume()))
    data['gear_sweep']={'samples':len(angles),'center_x':center,'max_mm3':max(angles)}
    # Positive and negative backlash boundaries at the pitch circle.
    samples=[]
    for pos in np.linspace(center,center+P,5):
        for sign in (-1,1):
            lo,hi=0,.3
            for step in range(9):
                step=(lo+hi)/2; turn=gear.rotate((0,0,math.degrees((pos+sign*step)/R))).translate((pos,cy,0))
                if abs((rack^turn).volume())>1e-6: hi=step
                else: lo=step
            samples.append(hi)
    data['tangential_first_contact_mm']=[min(samples),max(samples)]
    data['clamp_endpoints']={}
    for size in [60,76,92]:
        dz=size-p['phone']; cap=['crown','thumb','ref_cushion1','ref_clamp_screw','ref_rod0','ref_rod1']; fixed=['cradle','ref_clamp_insert','ref_cushion0']
        vol=max(abs((m[a].translate((0,0,dz))^m[b]).volume()) for a in cap for b in fixed)
        data['clamp_endpoints'][size]=dict(gap=round(float(mesh['ref_cushion1'].bounds[0,2]+dz-mesh['ref_cushion0'].bounds[1,2]),4),rod_overlap=round(float(mesh['cradle'].bounds[1,2]-mesh['ref_rod0'].bounds[0,2]-dz),4),bolt_depth=round(float(mesh['cradle'].bounds[1,2]-mesh['ref_clamp_screw'].bounds[0,2]-dz),4),max_mm3=vol)
    for name in ['parts.3mf','extension.3mf']:
        if not (path/name).exists():continue
        bed=tm.load(path/name,force='scene'); data['print']={'bounds_mm':bed.bounds.round(3).tolist(),'count':len(bed.geometry)}
        assert all(i.is_volume and i.body_count==1 for i in bed.geometry.values())
    print(json.dumps(data,indent=2));(path/'validation.json').write_text(json.dumps(data,indent=2)+'\n')
    assert max(angles)<.001 and not data['overlap'] and all(i['max_mm3']<.01 for i in data['clamp_endpoints'].values())
if __name__=='__main__':
    root=Path(sys.argv[1]);check(root);check(root/'extension')
