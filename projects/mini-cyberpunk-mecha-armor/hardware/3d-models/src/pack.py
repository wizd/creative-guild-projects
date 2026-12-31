"""Run with cadpython pack.py PATH_TO_BUILD. Pack exported print meshes on an A1 bed."""
from pathlib import Path
from itertools import combinations
import sys,json
import numpy as np
import trimesh as tm

def pack(root):
    files = sorted((root/'parts').glob('*.stl'))
    parts = {p.stem: tm.load_mesh(p) for p in files}
    for name,mesh in parts.items():
        assert mesh.is_volume and mesh.body_count==1 and abs(mesh.bounds[0,2])<1e-4,name
        scene=tm.Scene()
        m=mesh.copy().apply_translation([-mesh.bounds[0,0],-mesh.bounds[0,1],0])
        scene.add_geometry(m,geom_name=name,node_name=name)
        path=root/'parts'/(name+'.3mf')
        scene.export(path)
        check=tm.load_scene(path).to_geometry()
        assert check.is_volume and np.allclose(check.extents,mesh.extents,atol=1e-4)
    for target,full in [('parts',True),('powered',False)]:
        names=sorted((k for k in parts if full or 'dummy' not in k),key=lambda k:-parts[k].extents[1])
        rows=[[]]; gap=11.; width=0.
        for key in names:
            dx=parts[key].extents[0]
            if width+dx>232:
                rows.append([]);width=0
            rows[-1].append(key);width+=dx+gap
        heights=[max(parts[k].extents[1] for k in r) for r in rows]
        y=(256-sum(heights)-gap*(len(rows)-1))/2
        sc=tm.Scene()
        for row,h in zip(rows,heights):
            x=(256-sum(parts[k].extents[0] for k in row)-gap*(len(row)-1))/2
            for key in row:
                m=parts[key].copy()
                m.apply_translation([x,y+(h-m.extents[1])/2,0]-m.bounds[0])
                sc.add_geometry(m,node_name=key,geom_name=key)
                x+=m.extents[0]+gap
            y+=h+gap
        path=root/(target+'.3mf');sc.export(path)
        check=tm.load_scene(path); meshes=check.dump()
        assert (check.bounds[0,:2]>5).all() and (check.bounds[1,:2]<251).all()
        assert len(meshes)==len(names) and all(m.is_volume and abs(m.bounds[0,2])<.001 for m in meshes)
        spacing=min(max(np.maximum(a.bounds[0,:2]-b.bounds[1,:2],b.bounds[0,:2]-a.bounds[1,:2])) for a,b in combinations(meshes,2))
        assert spacing>gap-.001
        print(path,len(meshes),check.bounds.round(3),spacing,rows)
        (root/(target+'_layout.json')).write_text(json.dumps(dict(rows=rows,bed_mm=256,box_spacing_mm=gap,bounds=check.bounds.round(3).tolist()),indent=2))
if __name__=='__main__':pack(Path(sys.argv[1]))
