"""Create a colored assembly STEP and millimetre 3MF layouts. Run on the output directory."""
from pathlib import Path
import sys, json, zipfile, itertools
import cadquery as cq
import numpy as np
import trimesh as tr
from xml.etree import ElementTree as ET
root=Path(sys.argv[1]); parts=root/'parts';plates=root/'plates';plates.mkdir(exist_ok=True)
colors=json.loads((root/'checks'/'result.json').read_text())['parts']
a=cq.Assembly(name='ArcanaBox')
for name,c in colors.items():
    sh=cq.importers.importStep(str(parts/(name+'.step'))).val();assert sh.isValid() and len(sh.Solids())==1,name
    a.add(sh,name=name,color=cq.Color(*[int(c['color'][i:i+2],16)/255 for i in (1,3,5)]))
a.export(str(root/'assembly.step'))
layout=[('01_midnight',{'plinth':(7,8),'frame':(108,8),'mask':(7,102),'rose':(114,103),'north':(7,193),'south':(7,208),'stop':(213,8)}),
        ('02_lagoon',{'cup':(7,8),'deck':(108,8),'lid':(7,102),'fork':(108,102),'foot':(8,194)}),
        ('03_brass',{'dial':(8,8),'tracery':(80,8),'cam':(8,85),'blade':(91,85),'key':(111,85),'gravity':(111,111)})]
assert sorted(colors)==sorted(k for n,plan in layout for k in plan)
def arrange(file,plan):
    sc=tr.Scene(); seen=[]
    for name,(x,y) in plan.items():
        m=tr.load(parts/(name+'.stl'));assert m.is_volume and m.body_count==1
        m.apply_translation((x,y,0)-m.bounds[0]);l,h=m.bounds
        for lo,hi in seen:assert np.any(h[:2]+4<=lo[:2]) or np.any(hi[:2]+4<=l[:2]), name
        seen.append((l,h));sc.add_geometry(m,node_name=name,geom_name=name)
    sc.export(file)
    with zipfile.ZipFile(file) as f:
        doc=ET.fromstring(f.read('3D/3dmodel.model'));assert doc.get('unit','millimeter')=='millimeter'
    test=tr.load(file,force='scene');assert len(test.geometry)==len(plan)
    print(file, len(plan),test.bounds);return test.bounds
allparts={}
for i,(name,plan) in enumerate(layout):
    limits=arrange(plates/(name+'.3mf'),plan);assert limits.max()<241
    allparts.update({k:(x+220*i,y) for k,(x,y) in plan.items()})
arrange(root/'parts.3mf',allparts)
