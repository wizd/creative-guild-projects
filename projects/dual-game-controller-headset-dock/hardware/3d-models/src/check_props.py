"""MIT • Check only the original display proxies against the nominal stand."""
from pathlib import Path
import sys, json, warnings
import numpy as np
import trimesh as tm
import props

root=Path(sys.argv[1] if len(sys.argv)>1 else 'build')
scene=tm.load(root/'assembly.glb')
for g in scene.geometry.values():
    props.rotate(g,[1,0,0],90)
results={}
for title,group in [('pad_A',props.pad(98)),('pad_B',props.pad(209,True)),('headset',props.headset()),('tips',props.equipment())]:
    volumes=[]
    for i,(g,color) in enumerate(group):
        for k,b in scene.geometry.items():
            if np.all(g.bounds[1]>b.bounds[0]) and np.all(g.bounds[0]<b.bounds[1]):
                intersection=tm.boolean.intersection([g,b],engine='manifold')
                volumes.append(0. if intersection.is_empty else abs(float(intersection.volume)))
                assert volumes[-1]<.001,(title,i,k,volumes[-1])
    results[title]={'max_overlap_mm3':max(volumes,default=0.),'components':len(group),'bounding_box_candidates':len(volumes)}
(root/'checks').mkdir(exist_ok=True)
(root/'checks'/'display_proxies.json').write_text(json.dumps(results,indent=2))
print(results)
