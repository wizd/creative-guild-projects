# SPDX-License-Identifier: MIT
"""Repack and inspect a cad run directory. For the supplied 130 x 90 configuration."""
import json, runpy, sys
from pathlib import Path
import numpy as np
import trimesh as tm
import cadquery as cq
import ezdxf

src, out = map(Path, sys.argv[1:])
model = runpy.run_path(str(Path(__file__).with_name('model.py')))
p = json.loads((src/'params.json').read_text())
parts = src/'parts'
checks = out/'checks'
checks.mkdir(exist_ok=True, parents=True)
(out/'parts').mkdir(exist_ok=True, parents=True)
report = {}
shapes = {}
meshes = {}
for name in ('base','lid','gasket'):
    shape = cq.importers.importStep(str(parts/(name+'.step'))).val()
    mesh = tm.load_mesh(parts/(name+'.stl'))
    assert shape.isValid() and len(shape.Solids()) == 1 and mesh.is_volume
    assert abs(mesh.volume/shape.Volume()-1) < .003
    report[name] = {'step_mm3': round(shape.Volume(), 3), 'stl_mm3': round(mesh.volume, 3)}
    shapes[name] = shape
    meshes[name] = mesh
    scene = tm.Scene()
    scene.add_geometry(mesh.copy().apply_translation([128,128,0]), geom_name=name, node_name=name)
    scene.export(str(out/'parts'/(name+'.3mf')))

bed = tm.Scene()
for name, pos in zip(('base','lid','gasket'), ((69,80,0),(69,176,0),(195.85,128,0))):
    bed.add_geometry(meshes[name].copy().apply_translation(pos),geom_name=name,node_name=name)
bed.export(str(out/'parts.3mf'))
for file in [out/'parts.3mf', *sorted((out/'parts').glob('*.3mf'))]:
    check = tm.load_scene(file)
    assert len(check.geometry) == (3 if file.stem=='parts' else 1)
    assert all(m.is_volume for m in check.geometry.values())
    assert check.bounds.min() >= -1e-5 and check.bounds.max() < 256
    report[file.name] = check.bounds.round(4).tolist()

panel = out/'parts'/'lid.dxf'
cq.exporters.exportDXF(model['panel'](p), str(panel))
dxf = ezdxf.readfile(str(panel))
holes = dxf.modelspace().query('CIRCLE')
assert dxf.units==4 and len(holes)==8 and len(dxf.modelspace().query('ARC'))==4
assert np.allclose(sorted((q.dxf.center.x,q.dxf.center.y) for q in holes),sorted(model['screws'](p)))
assert all(abs(q.dxf.radius-p['cover_hole']/2)<1e-5 for q in holes)
report['dxf_holes'] = len(holes)
base = shapes['base']
closed = shapes['lid'].translate((0,0,p['groove_depth']-p['cord']))
ring = model['seal'](p,True).val()
assert ring.isValid() and abs(ring.Volume()/shapes['gasket'].Volume()-1) < 1e-4
assembly = cq.Assembly(name='Aqua')
for name, obj, rgba in [('base',base,(.07,.33,.42,1)), ('lid',closed,(.64,.88,.95,.35)), ('compressed_proxy',ring,(.99,.5,.16,1))]:
    assembly.add(obj,name=name,color=cq.Color(*rgba))
assembly.export(str(out/'closed.step'))
report['closed_height_mm'] = round(closed.BoundingBox().zmax,4)
report['compressed_proxy_mm3'] = round(ring.Volume(),3)

def overlap(a, b):
    vol = sum(x.Volume() for x in a.intersect(b).Solids())
    assert abs(vol)<1e-5, vol
    return round(vol,6)

report['closed_intersection_mm3'] = [overlap(x,y) for x,y in [(base,closed),(base,ring),(closed,ring)]]
# Sweep a solid rectangle down to the top of the four posts.
board = cq.Workplane('XY',origin=(0,0,p['pcb_z'])).box(p['pcb_w'],p['pcb_d'],p['height'],centered=(True,True,False)).val()
report['pcb_swept_intersection_mm3'] = overlap(board,base)
report['glands'] = []
for x,side in model['ports'](p):
    axis = (0,-side,0)
    origin = (x,side*(p['depth']/2-p['wall']),p['pg_height'])
    nut = cq.Solid.makeCylinder(p['nut_d']/2,p['gland_inside'],origin,axis)
    spigot = cq.Solid.makeCylinder(6.25,p['wall'],origin,(0,side,0))
    report['glands'].append(dict(x=x,side=side,intersections_mm3=[overlap(base,nut),overlap(base,spigot),overlap(board,nut)],board_gap=round(board.distance(nut),3)))
# A neutral, transparent, closed preview. GLTF uses metres and Y up.
preview = tm.Scene()
verts, tris = ring.tessellate(.01,.08)
proxy = tm.Trimesh(vertices=[v.toTuple() for v in verts],faces=tris)
assert proxy.is_volume
colors = {'base':[17,92,111,255],'lid':[152,218,231,74],'gasket':[247,137,51,255]}
for n,mesh in [('base',meshes['base']),('gasket',proxy),('lid',meshes['lid'].copy().apply_translation([0,0,p['height']-p['lid']]))]:
    m=mesh.copy()
    m.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
    m.apply_scale(.001)
    m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=colors[n],metallicFactor=0.,roughnessFactor=.22 if n=='lid' else .55,alphaMode='BLEND' if n=='lid' else 'OPAQUE',doubleSided=n!='lid'))
    preview.add_geometry(m,geom_name=n,node_name=n)
preview.export(str(out/'assembly.glb'))
reloaded = tm.load_scene(out/'assembly.glb')
assert len(reloaded.geometry)==3 and np.allclose(reloaded.extents,[.13,.04,.09])
report['glb_metres'] = reloaded.extents.round(6).tolist()
(checks/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=1))
