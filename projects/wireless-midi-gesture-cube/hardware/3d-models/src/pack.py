"""Lay out the actual printable STLs on one 256 mm bed, plus separate material plates. MIT."""
from pathlib import Path
import sys
import trimesh
import numpy as np

root=Path(sys.argv[1] if len(sys.argv)>1 else '.')
(root/'plates').mkdir(exist_ok=True)
sets={'parts':[['tray','deck','shield'],['halo','pad','key']],
      'plates/rigid':[['tray','deck','shield']], 'plates/lens':[['halo']], 'plates/soft':[['pad','key']]}
for label,rows in sets.items():
    group=trimesh.Scene()
    gap=14
    rows=[[(n,trimesh.load_mesh(root/'parts'/(n+'.stl'))) for n in row] for row in rows]
    heights=[max(m.extents[1] for n,m in row) for row in rows]
    y=(256-sum(heights)-gap*(len(rows)-1))/2
    for row,height in zip(rows,heights):
        x=(256-sum(m.extents[0] for n,m in row)-gap*(len(row)-1))/2
        for name,m in row:
            m.units='mm'; m.apply_translation(np.array([x,y+(height-m.extents[1])/2,0])-m.bounds[0])
            assert m.bounds.min()>-1e-5 and m.bounds.max()<256
            group.add_geometry(m,node_name=name,geom_name=name)
            x+=m.extents[0]+gap
        y+=height+gap
    path=root/(label+'.3mf'); group.export(path)
    test=trimesh.load(path); assert len(test.geometry)==len(group.geometry)
    assert np.allclose(test.bounds,group.bounds,atol=1e-4)
    print(label,test.bounds)
