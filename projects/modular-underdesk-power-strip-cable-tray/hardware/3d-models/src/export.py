"""Portable CadQuery builder, independent of the hosted CAD command. MIT."""
from pathlib import Path
import argparse,json,sys,runpy
import cadquery as cq
import numpy as np
import trimesh as tm
base=Path(__file__).resolve().parent
model=runpy.run_path(str(base/'model.py'))
parser=argparse.ArgumentParser()
parser.add_argument('out',type=Path)
parser.add_argument('--params',type=Path,help='JSON overrides for model.PARAMS')
parser.add_argument('--set',action='append',default=[],help='key=JSON scalar')
args=parser.parse_args();cfg=model['PARAMS'].copy();over=json.loads(args.params.read_text()) if args.params else {}
for kv in args.set:
    k,v=kv.split('=',1);over[k]=json.loads(v)
if set(over)-cfg.keys():parser.error('Unknown parameters '+str(set(over)-cfg.keys()))
cfg.update(over);parts=model['build'](cfg);dest=args.out; (dest/'parts').mkdir(exist_ok=True,parents=True)
(dest/'src').mkdir(exist_ok=True);(dest/'renders').mkdir(exist_ok=True)
(dest/'src'/'params.json').write_text(json.dumps(cfg,indent=1))
preview=tm.Scene();assembly=cq.Assembly(name='BrickTidy')
for name,desc in parts.items():
    shape=desc['shape'].val();color=desc['color'];rgb=bytes.fromhex(color[1:]);assembly.add(shape,name=name,color=cq.Color(color))
    cq.exporters.export(shape,str(dest/'parts'/(name+'.step')))
    points,faces=shape.tessellate(.01,.1);mesh=tm.Trimesh([q.toTuple() for q in points],faces)
    if not mesh.is_volume:raise ValueError(name)
    laid=mesh.copy();laid.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(desc['print_rotate'])))
    shift=-laid.bounds.mean(axis=0);shift[2]=-laid.bounds[0,2];laid.apply_translation(shift)
    laid.export(dest/'parts'/(name+'.stl'))
    mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,(1,0,0)))
    mat=tm.visual.material.PBRMaterial(name=name,baseColorFactor=[*rgb,255],metallicFactor=0.,roughnessFactor=.6)
    mesh.visual=tm.visual.TextureVisuals(material=mat);preview.add_geometry(mesh,geom_name=name,node_name=name)
preview.export(dest/'assembly.glb');assembly.export(str(dest/'assembly.step'))
print('Exported',len(parts),'parts to',dest)
