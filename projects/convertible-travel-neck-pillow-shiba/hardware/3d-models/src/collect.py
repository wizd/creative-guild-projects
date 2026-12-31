"""Collect Blender pressure data into portable metric files from an Opus run."""
from pathlib import Path
import json,shutil,sys,trimesh,numpy as np
base=Path(sys.argv[1]);target=Path('engineering');target.mkdir(exist_ok=True)
for key in 'AB':
    src=base/('preview'+key);dest=target/key;dest.mkdir(exist_ok=True)
    for suffix,name in [('_raw.json','slim.json'),('_stats.json','topology.json'),('_02.blend','seams.blend')]:shutil.copyfile(base/(key+suffix),dest/name)
    d=json.loads((src/'sim_report.json').read_text());g=trimesh.load(src/'model_inflated.glb',force='mesh');assert np.allclose(g.extents[[0,2,1]],d['inflated_dims_mm'],atol=.1)
    g.apply_scale(.001);g.export(dest/'pressure.glb');d['glb']=str(dest/'pressure.glb');d['glb_units']='m';(dest/'sim_report.json').write_text(json.dumps(d,indent=2)+'\n')
shutil.copyfile(base/'true_net.json',target/'true_net.json')
