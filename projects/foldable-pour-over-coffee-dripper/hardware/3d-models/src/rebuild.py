"""Build and verify a fresh release using public libraries. No network access. MIT."""
from pathlib import Path
import argparse,json,subprocess,sys
import numpy as np
import cadquery as cq
import trimesh as tm
from scipy.spatial.transform import Rotation
import model

src=Path(__file__).resolve().parent

def export(folder,params):
    (folder/'parts').mkdir(parents=True)
    parts=model.build(params); spec={}; scene=tm.Scene()
    for key,rec in parts.items():
        shape=rec['shape']; assert shape.isValid() and len(shape.Solids())==1,key
        v,f=shape.tessellate(.01,.1)
        mesh=tm.Trimesh([x.toTuple() for x in v],f)
        assert mesh.is_volume and mesh.body_count==1,key
        cq.exporters.export(shape,str(folder/'parts'/f'{key}.step'))
        bed=mesh.copy(); rot=Rotation.from_euler('xyz',rec.get('print_rotate',(0,0,0)),degrees=True)
        bed.vertices=rot.apply(bed.vertices); center=bed.bounds.mean(axis=0);center[2]=bed.bounds[0,2]
        bed.apply_translation(-center);bed.export(folder/'parts'/f'{key}.stl')
        mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        color=rec['color'];rgba=list(bytes.fromhex(color[1:]))+[255]
        material=tm.visual.material.PBRMaterial(name=key,baseColorFactor=rgba,roughnessFactor=.6,metallicFactor=0.)
        mesh.visual=tm.visual.TextureVisuals(material=material)
        scene.add_geometry(mesh,node_name=key,geom_name=key)
        spec[key]={'step':f'parts/{key}.step','stl':f'parts/{key}.stl','color':color}
    scene.export(folder/'assembly.glb')
    (folder/'params.json').write_text(json.dumps(params,indent=2))
    (folder/'result.json').write_text(json.dumps({'parts':spec,'params':params},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path)
    parser.add_argument('--set',nargs='*',default=[],metavar='name=value')
    parser.add_argument('--photos',action='store_true');args=parser.parse_args()
    out=args.directory.resolve();out.mkdir(parents=True,exist_ok=False)
    p=model.PARAMS.copy()
    for item in args.set:
        k,val=item.split('=',1)
        if k not in p or k in ('folded','accessories'):raise ValueError(k)
        p[k]=float(val) if type(p[k])==float else int(val)
    for closed in [False,True]:
        export(out/'intermediate'/('folded' if closed else 'open'),dict(p,folded=closed,accessories=not closed))
    def run(name,*args):subprocess.run([sys.executable,str(src/name),*args],cwd=out,check=True)
    run('pack.py','intermediate/open','intermediate/folded');run('verify.py')
    if args.photos:run('photos.py','all')
