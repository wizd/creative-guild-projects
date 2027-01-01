"""Portable build without the host's cad CLI. MIT, Creative Guild Contributors.
python src/rebuild.py scratch [--images]. Requires an unused target directory.
"""
from pathlib import Path
import json, sys, itertools, subprocess
import numpy as np
import trimesh as tm
import cadquery as cq
import model, seals

here=Path(__file__).resolve().parent

def export(lib, dest):
    (dest/'parts').mkdir(parents=True)
    parts=lib.build(lib.PARAMS); scene=tm.Scene(); summary={}
    for name,part in parts.items():
        q=part['shape'].val(); assert q.isValid() and len(q.Solids())==1
        cq.exporters.export(q,str(dest/'parts'/f'{name}.step'))
        points,tri=q.tessellate(.025,.10)
        mesh=tm.Trimesh([list(pt) for pt in points],tri);assert mesh.is_volume and mesh.body_count==1
        tray=mesh.copy(); tray.apply_transform(tm.transformations.euler_matrix(*np.radians(part.get('print_rotate',[0,0,0]))))
        x,y,_=tray.bounds.mean(0);tray.apply_translation([-x,-y,-tray.bounds[0,2]])
        tray.export(dest/'parts'/f'{name}.stl')
        mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        color=list(bytes.fromhex(part['color'][1:]))+[255]
        mesh.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(baseColorFactor=color,roughnessFactor=.6,metallicFactor=0))
        scene.add_geometry(mesh,node_name=name,geom_name=name);summary[name]={'color':part['color'],'volume_mm3':mesh.volume}
    scene.export(dest/'assembly.glb');(dest/'params.json').write_text(json.dumps(lib.PARAMS,indent=2))
    (dest/'result.json').write_text(json.dumps({'ok':True,'parts':summary,'scope':'independent STEP and manifold check'}))

def tools(source,destination):
    plate=tm.Scene()
    for i,key in enumerate(['tool_stem','tool_face']):
        mesh=tm.load(source/'parts'/f'{key}.stl');mesh.apply_translation([128,105+i*40,0]);plate.add_geometry(mesh,geom_name=key,node_name=key)
    plate.export(destination/'mold.3mf')
    # Flip face about the parting line. Confirm the two cavities reproduce the three masters.
    def get(name): return cq.importers.importStep(str(source/'parts'/f'{name}.step')).val()
    p=seals.PARAMS
    face=get('tool_face').translate((0,-p['row_step'],0)).rotate((0,0,0),(1,0,0),180)
    halves=face.fuse(get('tool_stem'))
    masters=[get('soft_'+n).translate((0,p['view_space'],0)) for n in ('A','B','USB')]
    assert all(halves.intersect(m).Volume()<1e-5 for m in masters)
    blank=seals.rr(p['tool_w'],p['tool_h'],p['tool_r'],-p['tool_t'],2*p['tool_t']).val()
    cavity=blank.Volume()-np.pi*p['locate_d']**2*2*p['tool_t']-halves.Volume()
    error=cavity-sum(m.Volume() for m in masters);assert abs(error)<.001
    (destination/'mold_check.json').write_text(json.dumps(dict(cavity_mm3=cavity,volume_error_mm3=error,master_interference=False),indent=2))

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve(); root.mkdir(parents=True,exist_ok=False)
    export(model,root);export(seals,root/'seals');tools(root/'seals',root/'seals')
    subprocess.run([sys.executable,here/'verify.py',root,root],check=True)
    if '--images' in sys.argv:
        (root/'renders').mkdir(exist_ok=True)
        for view,size in [('hero','2560'),('back','1600'),('inside','1600')]:
            subprocess.run([sys.executable,here/'studio.py',root,root,size,view],check=True)
