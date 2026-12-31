"""Independent solid overlap check on the millimetre assembly plus a nominal acrylic insert."""
import bpy,bmesh,zipfile,json,itertools,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(__file__).resolve().parent.parent
bpy.ops.wm.read_factory_settings(use_empty=True)
with zipfile.ZipFile(root/'assembly.3mf') as z:doc=ET.fromstring(z.read('3D/3dmodel.model'))
objs=[]
for e in doc.findall('.//{*}object'):
    v=[tuple(float(a.attrib[k]) for k in 'xyz') for a in e.findall('.//{*}vertex')]
    f=[tuple(int(a.attrib[k]) for k in ('v1','v2','v3')) for a in e.findall('.//{*}triangle')]
    me=bpy.data.meshes.new(e.attrib['name']);me.from_pydata(v,[],f);me.update()
    o=bpy.data.objects.new(me.name,me);bpy.context.scene.collection.objects.link(o);objs.append(o)
xyz=list(zip(*[tuple(v.co) for o in objs for v in o.data.vertices]));size=[max(row)-min(row) for row in xyz];assert size==[115,185,225]
bpy.ops.mesh.primitive_cube_add(size=2,location=(57.5,4.05,112.25));pane=bpy.context.object;pane.name='PMMA';pane.dimensions=(107.4,1.5,212.5);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True);objs.append(pane)
boxes={o:[(min(q),max(q)) for q in zip(*[v.co for v in o.data.vertices])] for o in objs};pairs={};allpairs=0
for a,b in itertools.combinations(objs,2):
    allpairs+=1
    if any(min(r,s)-max(l,u)<=.00001 for (l,r),(u,s) in zip(boxes[a],boxes[b])):continue
    mod=a.modifiers.new('test','BOOLEAN');mod.operation='INTERSECT';mod.solver='MANIFOLD';mod.object=b
    dg=bpy.context.evaluated_depsgraph_get();ob=a.evaluated_get(dg);bm=bmesh.new();bm.from_mesh(ob.data);pairs[a.name+' / '+b.name]=abs(bm.calc_volume(signed=True)) if bm.faces else 0;bm.free();a.modifiers.clear()
result=dict(shell_mm=size,includes_pane_in_fit=True,pairs_checked=allpairs,positive_aabb_candidates=len(pairs),intersections_mm3=pairs);print('FIT',allpairs,len(pairs),[(k,v) for k,v in pairs.items() if v>0]);assert max(pairs.values())<.0001
(root/'qa'/'fit.json').write_text(json.dumps(result,indent=2))
