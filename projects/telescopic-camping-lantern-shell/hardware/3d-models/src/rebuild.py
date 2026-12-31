"""Standalone MIT geometry export. No dependency on the sandbox CLI."""
import argparse
import itertools
import json
import shutil
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tr
from scipy.spatial.transform import Rotation
from model import build, PARAMS
from package import plates
from motion import read, audit


def pose(dest, params, print_parts):
    dest.mkdir(parents=True, exist_ok=True)
    (dest/'params.json').write_text(json.dumps(params,indent=2))
    scene=tr.Scene()
    specs={}
    for key,rec in build(params).items():
        shape=rec['shape'].val()
        assert shape.isValid() and len(shape.Solids())==1,key
        v,f=shape.tessellate(.01,.1)
        mesh=tr.Trimesh([x.toTuple() for x in v],f)
        assert mesh.is_volume,key
        specs[key]={'color':rec['color']}
        if print_parts:
            parts=dest/'parts';parts.mkdir(exist_ok=True)
            cq.exporters.export(shape,str(parts/(key+'.step')))
            m=mesh.copy(); mat=np.eye(4)
            mat[:3,:3]=Rotation.from_euler('xyz',rec['print_rotate'],degrees=True).as_matrix()
            m.apply_transform(mat); shift=-m.bounds.mean(axis=0);shift[2]=-m.bounds[0,2]
            m.apply_translation(shift);m.export(parts/(key+'.stl'))
        mesh.apply_transform(tr.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        rgba=list(bytes.fromhex(rec['color'][1:]))+[255]
        mesh.visual=tr.visual.TextureVisuals(material=tr.visual.material.PBRMaterial(name=key,baseColorFactor=rgba,metallicFactor=0.,roughnessFactor=.6))
        scene.add_geometry(mesh,geom_name=key,node_name=key)
    scene.export(dest/'assembly.glb')
    (dest/'result.json').write_text(json.dumps({'parts':specs},indent=2))
    shapes=read(dest/'assembly.glb');errors={}
    for (i,a),(j,b) in itertools.combinations(shapes.items(),2):
        v=abs((a^b).volume())
        if v>.01:errors[i+' / '+j]=v
    if errors: raise ValueError(errors)
    return dict(parts=len(shapes),dimensions_xyz=scene.extents[[0,2,1]].round(3).tolist(),errors=errors)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--params',type=Path,help='A JSON object of PARAMS overrides')
    args=parser.parse_args(); out=args.out
    out.mkdir(parents=True,exist_ok=False)
    p=PARAMS.copy()
    if args.params:
        updates=json.loads(args.params.read_text())
        unknown=updates.keys()-p.keys()
        if unknown:raise ValueError(unknown)
        p.update(updates)
    summary={'expanded':pose(out,dict(p,open_fraction=1.,tilt=90.),True),
             'folded':pose(out/'travel',dict(p,open_fraction=0.,tilt=0.),False)}
    shutil.copy(out/'travel/assembly.glb',out/'folded.glb')
    (out/'src').mkdir();shutil.copy(out/'params.json',out/'src')
    (out/'renders').mkdir()
    summary['plate']=plates(out,out)
    summary['motion']=audit(out/'travel')
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
    if summary['motion']['conflicts']: raise ValueError(summary['motion']['conflicts'])

if __name__=='__main__': main()
