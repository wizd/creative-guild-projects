"""Standalone CadQuery exporter. Usage: python -I src/rebuild.py NEW_DIRECTORY [--images]."""
import json,sys,subprocess,math,shutil
from pathlib import Path
import cadquery as cq
import trimesh as tm
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
import model,tooling
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
for folder in ('parts','checks','plates','renders','tooling','src'):(out/folder).mkdir()
for f in src.glob('*.py'): shutil.copy2(f,out/'src'/f.name)
p=model.PARAMS.copy();(out/'src/params.json').write_text(json.dumps(p,indent=2))
scene=tm.Scene();data={}
for folder,module in [('parts',model),('tooling',tooling)]:
    for name,spec in module.build(p).items():
        solid=spec['shape'].val();assert solid.isValid() and len(solid.Solids())==1
        cq.exporters.export(solid,str(out/folder/(name+'.step')))
        v,f=solid.tessellate(.025,.12);mesh=tm.Trimesh([i.toTuple() for i in v],f);assert mesh.is_volume and mesh.body_count==1
        if folder=='parts':
            web=mesh.copy();web.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]));web.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=[*bytes.fromhex(spec['color'][1:]),255],roughnessFactor=.6,metallicFactor=0))
            scene.add_geometry(web,node_name=name,geom_name=name)
        for axis,angle in zip([(1,0,0),(0,1,0),(0,0,1)],spec.get('print_rotate',[])):
            mesh.apply_transform(tm.transformations.rotation_matrix(math.radians(angle),axis))
        mesh.apply_translation([-mesh.bounds.mean(axis=0)[0],-mesh.bounds.mean(axis=0)[1],-mesh.bounds[0,2]])
        mesh.export(out/folder/(name+'.stl'))
        data[name]=dict(size_mm=mesh.extents.round(4).tolist(),cm3=round(mesh.volume/1000,4),watertight=bool(mesh.is_watertight));print(name,data[name],flush=True)
scene.export(out/'checks/raw.glb');(out/'checks/rebuilt.json').write_text(json.dumps(data,indent=2))
for file in ['verify','interface']:
    subprocess.run([sys.executable,'-I',str(src/(file+'.py')),str(out)],check=True)
if '--images' in sys.argv:
    for args in [['2800'],['2200','--inside']]:subprocess.run([sys.executable,'-I',str(src/'studio.py'),str(out),*args],check=True)
