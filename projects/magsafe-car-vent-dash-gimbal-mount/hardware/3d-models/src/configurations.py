"""Create isolated vent and dashboard previews from the released assembly. MIT."""
from pathlib import Path
import sys,json
import trimesh as tm
root=Path(sys.argv[1]);params=root/'params.json'
p=json.loads((params if params.exists() else root/'src/params.json').read_text())
source=tm.load_scene(root/'assembly.glb');names=sorted(source.geometry)
for variant,indices in [('vent',range(7)),('dash',[0,1,2,7])]:
    s=tm.Scene()
    for i in indices:
        key=names[i];m=source.geometry[key].copy()
        if i==7: m.apply_translation((-p['dash_x'],0,0))
        s.add_geometry(m,node_name=key,geom_name=key)
    filename=root/'renders'/(variant+'.glb');s.export(filename)
    test=tm.load_scene(filename)
    assert len(test.geometry)==len(indices) and all(m.is_volume for m in test.geometry.values())
    print(variant,test.extents)
