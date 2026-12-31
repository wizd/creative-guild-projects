# SPDX-License-Identifier: MIT
"""Public Python-only build. No cad CLI, proprietary files or network required."""
import argparse, itertools, json, subprocess, sys
from pathlib import Path
import cadquery as cq
import manifold3d as mf
import numpy as np
import trimesh as tr
from model import PARAMS, build

arg=argparse.ArgumentParser(description=__doc__)
arg.add_argument('build_dir',type=Path)
arg.add_argument('export_dir',type=Path)
arg.add_argument('--params',type=Path,help='JSON overrides for PARAMS')
opts=arg.parse_args();root=opts.build_dir
if root.resolve()==opts.export_dir.resolve():raise ValueError('Use distinct build and release directories')
p=dict(PARAMS)
if opts.params:
    updates=json.loads(opts.params.read_text());unknown=updates.keys()-p.keys()
    if unknown:raise ValueError(unknown)
    p.update(updates)
(root/'parts').mkdir(parents=True,exist_ok=True)
scene=tr.Scene();meta={};mani={};fit={}
for name,item in build(p).items():
    s=item['shape'].val();assert s.isValid() and len(s.Solids())==1,name
    stl='parts/'+name+'.stl';step='parts/'+name+'.step';cq.exporters.export(s,str(root/step))
    v,f=s.tessellate(.025,.12);m=tr.Trimesh([u.toTuple() for u in v],f)
    assert m.is_volume and m.body_count==1,name
    mani[name]=mf.Manifold(mf.Mesh(np.asarray(m.vertices,dtype='float32'),np.asarray(m.faces,dtype='uint32')))
    assert mani[name].status()==mf.Error.NoError
    b=m.copy();b.apply_transform(tr.transformations.euler_matrix(*np.deg2rad(item.get('print_rotate') or [0,0,0])))
    b.apply_translation([0,0,-b.bounds[0,2]]);b.export(root/stl)
    m.apply_transform(tr.transformations.rotation_matrix(-np.pi/2,[1,0,0]));rgba=list(bytes.fromhex(item['color'][1:]))+[255]
    m.visual=tr.visual.TextureVisuals(material=tr.visual.material.PBRMaterial(name=name,baseColorFactor=rgba,roughnessFactor=.6,metallicFactor=0))
    scene.add_geometry(m,node_name=name,geom_name=name)
    meta[name]=dict(color=item['color'],step=step,stl=stl)
for a,b in itertools.combinations(mani,2):
    overlap=(mani[a]^mani[b]).volume();assert overlap<.001,(a,b,overlap)
    fit[a+' / '+b]=round(overlap,7)
scene.export(root/'assembly.glb')
(root/'params.json').write_text(json.dumps(p,indent=2))
(root/'result.json').write_text(json.dumps(dict(ok=True,source='portable.py',parts=meta,params=p,overlap_mm3=fit),indent=2))
subprocess.run([sys.executable,str(Path(__file__).with_name('release.py')),str(root),str(opts.export_dir)],check=True)
