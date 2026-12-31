"""Pack the two cad run builds for A1. Call from release root with build directories as arguments."""
from pathlib import Path
import sys, shutil, json
import cadquery as cq
import trimesh as tm
import numpy as np

build,fold=map(Path,sys.argv[1:3]); root=Path('.')
for folder in ('checks','renders','plates','src','parts'): Path(folder).mkdir(exist_ok=True)
shutil.copytree(build/'parts','parts',dirs_exist_ok=True)
shutil.copyfile(build/'params.json','src/params.json')
for path,name in [(build,'assembly'),(fold,'folded')]:
    if (path/'sheet.png').exists():
        shutil.copyfile(path/'sheet.png', 'renders/'+('sheet' if name=='assembly' else name)+'.png')
    shutil.copyfile(path/'result.json',f'checks/{name}.json')
    shutil.copyfile(path/'assembly.glb',f'{name}.glb')
    spec=json.load(open(path/'result.json'))
    a=cq.Assembly(name='PocketBrew_'+name)
    for part,record in spec['parts'].items():
        obj=cq.importers.importStep(str(path/record['step'])).val(); c=record['color']
        a.add(obj,name=part,color=cq.Color(*[int(c[i:i+2],16)/255 for i in (1,3,5)]))
    a.export(f'{name}.step')
    if name=='assembly':
        stand=tm.load('assembly.glb',force='scene')
        stand.delete_geometry(['dose_clip','folio','fan_lid']);stand.export('stand.glb')
# Centre each component using its bed-space bounding box.
allparts=tm.Scene()
def plate(i,tag,parts):
    scene=tm.Scene()
    for key,x,y in parts:
        s=tm.load('parts/'+key+'.stl')
        s.apply_translation([x,y,s.extents[2]/2]-s.bounds.mean(axis=0))
        scene.add_geometry(s.copy(),geom_name=key,node_name=key)
        s.apply_translation([i*275,0,0]);allparts.add_geometry(s,geom_name=key,node_name=key)
    scene.export(f'plates/{i+1:02d}_{tag}.3mf')
plate(0,'stand',[('crown',69,70),('basin',187,70)]+[(label+str(i+1),68+(i+3*j)*24,177) for j,label in enumerate(['upper','lower']) for i in range(3)])
plate(1,'folio',[('folio',128,128)])
plate(2,'lid_and_clip',[('fan_lid',128,99),('dose_clip',128,212)])
allparts.export('parts.3mf')
