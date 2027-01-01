"""Build assembly with reference hardware and check every pair. MIT.
Run: python assembly.py --out folder [--params params.json]
"""
import argparse, json, itertools
from pathlib import Path
import numpy as np, trimesh as tm, manifold3d as mf
from model import PARAMS,build,kinematics,SimpleNamespace,cq
from hardware import hardware

def meshify(s):
    v,f=s.tessellate(.012,.10)
    return tm.Trimesh([q.toTuple() for q in v],f)

def verify(meshes):
    manifolds={}; result=[]; checks=0
    for name,m in meshes.items():
        assert m.is_volume,name
        man=mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
        assert man.status()==mf.Error.NoError,name
        manifolds[name]=man
    for a,b in itertools.combinations(meshes,2):
        la,ha=meshes[a].bounds;lb,hb=meshes[b].bounds
        if (np.maximum(la,lb)>np.minimum(ha,hb)+1e-5).any():continue
        checks+=1
        common=manifolds[a]^manifolds[b]; vol=abs(common.volume())
        if vol>1e-7: result.append((a,b,round(vol,7)))
    verts=np.vstack([m.bounds for m in meshes.values()]); n=len(meshes)
    return dict(nodes=n,pairs=n*(n-1)//2,booleans=checks,size_mm=np.round(np.ptp(verts,axis=0),3).tolist(),
                z_min=float(verts[:,2].min()),max_common_mm3=max([e[2] for e in result]+[0]),
                overlaps_over_0_01_mm3=[r for r in result if r[2]>.01],numerical_residuals=[r for r in result if r[2]<=.01])

def scene_export(meshes,colors,dst):
    scene=tm.Scene(); up=tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]);up[:3,:3]*=.001
    for n,m in meshes.items():
        t=m.copy().apply_transform(up); c=colors[n]
        metal=.6 if c in ['#A6B7C5','#D3DFE3'] else .04
        t.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=list(bytes.fromhex(c[1:]))+[255],metallicFactor=metal,roughnessFactor=.37 if metal>.1 else .56))
        scene.add_geometry(t,geom_name=n,node_name=n)
    scene.export(str(dst))

def make(p,dest):
    dest=Path(dest); (dest/'checks').mkdir(exist_ok=True,parents=True)
    summary={}
    for angle in dict.fromkeys([p['angle'],0,*p['settings']]):
        args=dict(p,angle=angle); parts={**build(args),**hardware(args)}
        shapes={n:d['shape'].val() if isinstance(d['shape'],cq.Workplane) else d['shape'] for n,d in parts.items()}
        meshes={n:meshify(s) for n,s in shapes.items()}; colors={n:d['color'] for n,d in parts.items()}
        report=verify(meshes); summary[angle]=report
        report['link_coordinates']=kinematics(SimpleNamespace(**args),angle)
        print(angle,{k:v for k,v in report.items() if k!='numerical_residuals'},flush=True)
        if angle in [0,p['angle']]:
            stem='assembly' if angle else 'folded'
            scene_export(meshes,colors,dest/(stem+'.glb'))
            assy=cq.Assembly(name='AeroCool')
            for n,s in shapes.items():assy.add(s,name=n,color=cq.Color(*[x/255 for x in bytes.fromhex(colors[n][1:])]))
            assy.export(str(dest/(stem+'.step')))
        (dest/'checks'/'fit.json').write_text(json.dumps(summary,indent=2))
        if report['overlaps_over_0_01_mm3']: raise ValueError('interference')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--params');a=ap.parse_args()
    make(json.loads(Path(a.params).read_text()) if a.params else PARAMS,a.out)
