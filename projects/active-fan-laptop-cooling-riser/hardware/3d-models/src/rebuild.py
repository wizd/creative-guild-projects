"""Reproduce the printable solids, plates and assemblies without the hosted cad CLI. MIT."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import trimesh as tm
import cadquery as cq
from model import PARAMS,build
from assembly import meshify,make,scene_export
from plates import make as pack
from exact import test

def main():
    ap=argparse.ArgumentParser();ap.add_argument('folder',type=Path);ap.add_argument('--params',type=Path);ap.add_argument('--render',action='store_true');ap.add_argument('--parts-only',action='store_true');args=ap.parse_args()
    dest=args.folder
    if dest.exists() and any(dest.iterdir()):raise SystemExit('Choose an empty build directory')
    p=PARAMS.copy()
    if args.params:
        overrides=json.loads(args.params.read_text()); assert not set(overrides)-set(p);p.update(overrides)
    for sub in ['parts','checks','src','renders','plates']:(dest/sub).mkdir(exist_ok=True,parents=True)
    (dest/'src/params.json').write_text(json.dumps(p,indent=2))
    nodes=build(p); meshes={};colors={}
    for n,entry in nodes.items():
        obj=entry['shape'].val();assert obj.isValid() and len(obj.Solids())==1,n
        cq.exporters.export(obj,str(dest/'parts'/(n+'.step')))
        m=meshify(obj);meshes[n]=m.copy();colors[n]=entry['color']
        m.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(entry['print_rotate']),axes='sxyz'))
        m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]])
        assert m.is_volume and max(m.extents)<220,n
        m.export(dest/'parts'/(n+'.stl'))
    scene_export(meshes,colors,dest/'printed-only.glb');pack(dest)
    if args.parts_only:return
    assert p['angle']!=0,'Use a working detent as angle. The folded pose is built automatically.'
    make(p,dest)
    full={a:test(dict(p,angle=a)) for a in [0,p['angle']]}
    (dest/'checks'/'exact.json').write_text(json.dumps(full,indent=1))
    assert all(item['max_volume']<1e-6 for item in full.values())
    if args.render:
        import studio
        for fold,view,name in [(False,[.52,-1,.73],'thumbnail.png'),(True,[.61,-1,.48],'renders/folded.png'),(False,[.8,-1,.44],'renders/working.png'),(False,[.38,-1,-1.1],'renders/underside.png')]:
            studio.studio(dest,fold,view,name,2560,16/9,'underside' in name)
if __name__=='__main__':main()
