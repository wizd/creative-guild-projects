"""Generate a separated cassette service view from the 25° assembly. MIT."""
import sys, tempfile, json
import numpy as np
import trimesh as tm
from pathlib import Path
from studio import studio

def service(root,angle):
    scene=tm.load(root/'assembly.glb');out=tm.Scene()
    for n,m in scene.geometry.items():
        prefix=n.split('_')[0]
        dz={'fastener':34,'plenum':20,'isolator':8,'fan':0,'motor':0,'impeller':0,'filter':-18,'screen':-39}.get(prefix)
        if dz is None:continue
        m.apply_transform(tm.transformations.rotation_matrix(np.radians(-angle),[1,0,0]))
        m.apply_translation([0,dz*.001,0]);out.add_geometry(m,node_name=n,geom_name=n)
    with tempfile.TemporaryDirectory(dir=root) as folder:
        tmp=Path(folder);out.export(str(tmp/'assembly.glb'))
        studio(tmp,False,[.65,-1,.79],str((root/'renders/cassette.png').resolve()),2080,4/3)
if __name__=='__main__':
    dest=Path(sys.argv[1]);service(dest,json.loads((dest/'src/params.json').read_text())['angle'])
