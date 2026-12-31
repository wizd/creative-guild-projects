# SPDX-License-Identifier: MIT
"""Build with stock CadQuery + trimesh, or re-pack the STL files of a cad run."""
from pathlib import Path
import json
import argparse
import numpy as np
import trimesh as tm


def rebuild(dst):
    import cadquery as cq
    from model import PARAMS,build
    (dst/'parts').mkdir(exist_ok=True,parents=True)
    (dst/'params.json').write_text(json.dumps(PARAMS,indent=2),encoding='utf-8')
    for key,spec in build(PARAMS).items():
        shape=spec['shape'].val()
        assert shape.isValid() and len(shape.Solids())==1
        cq.exporters.export(shape,str(dst/'parts'/(key+'.step')))
        v,f=shape.tessellate(.01,.1)
        m=tm.Trimesh([p.toTuple() for p in v],f)
        if spec.get('print_rotate'):
            m.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate'])))
        m.apply_translation([-m.bounds.mean(0)[0],-m.bounds.mean(0)[1],-m.bounds[0,2]])
        m.export(dst/'parts'/(key+'.stl'))


def pack(dst):
    meshes={k:tm.load_mesh(dst/'parts'/(k+'.stl')) for k in ('base','deck','shade')}
    def plate(path,rows):
        gap=12.
        scene=tm.Scene()
        heights=[max(meshes[n].extents[1] for n in row) for row in rows]
        y=(256-sum(heights)-gap*(len(rows)-1))/2
        for row,height in zip(rows,heights):
            x=(256-sum(meshes[n].extents[0] for n in row)-gap*(len(row)-1))/2
            for n in row:
                m=meshes[n].copy()
                m.apply_translation(np.array([x,y+(height-m.extents[1])/2,0])-m.bounds[0])
                assert m.is_volume and m.bounds.min()>=-1e-5 and m.bounds.max()<=256
                scene.add_geometry(m,node_name=n,geom_name=n)
                x+=m.extents[0]+gap
            y+=height+gap
        scene.export(str(path))
        check=tm.load_scene(path)
        assert set(check.geometry)==set(scene.geometry) and np.allclose(check.bounds,scene.bounds)
        for n,m in check.geometry.items():
            assert m.is_volume and np.isclose(m.volume,meshes[n].volume) and np.isclose(m.bounds[0,2],0)
        print(path,check.extents.round(3))
    plate(dst/'parts.3mf',[['base','deck'],['shade']])
    plate(dst/'base_set.3mf',[['base','deck']])
    for k in meshes:
        plate(dst/'parts'/(k+'.3mf'),[[k]])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--rebuild',action='store_true',help='Generate fresh STEP and STL from src/model.py before packing')
    args=parser.parse_args()
    if args.rebuild:
        rebuild(args.output)
    pack(args.output)
