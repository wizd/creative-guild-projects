"""Render each assembled kit at its own scale with the optional cad CLI."""
import sys, subprocess, tempfile
from pathlib import Path
import trimesh as tm
import numpy as np
from model import NAMES

root=Path(sys.argv[1]); scene=tm.load_scene(root/'assembly.glb')
(root/'renders').mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=root) as temp:
    for kit in NAMES:
        paths=[]; colors=[]
        for name,m in scene.geometry.items():
            if not name.startswith(kit):continue
            colors.append('#'+bytes(m.visual.material.baseColorFactor[:3]).hex())
            obj=m.copy().apply_scale(1000).apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
            path=Path(temp)/(name+'.stl'); obj.export(path); paths.append(str(path))
        subprocess.run(['cad','render',*paths,'--out',str(root/'renders'/(kit+'.png')),'--views','top,front,right,iso','--exploded','--colors',','.join(colors),'--title',kit.replace('_','  /  ').upper()+'     +     mm','--size','440'],check=True)
