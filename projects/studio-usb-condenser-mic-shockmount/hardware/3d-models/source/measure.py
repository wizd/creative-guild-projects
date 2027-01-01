# SPDX-License-Identifier: MIT
# Measure the saved product back in the microphone datum. Run with scene.blend.
import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Matrix as M
out=Path('output');spec=json.loads((out/'MECHANICAL_INTERFACE.json').read_text());inv=(M.Translation((0,0,131))@M.Rotation(math.radians(-12),4,'X')@M.Translation((0,0,-56))).inverted()
objects={o.name:o for o in bpy.context.scene.objects if 'plate' in o};local={name:[inv@((o.matrix_world@v.co)*1000) for v in o.data.vertices] for name,o in objects.items() if o['moving']}
get=lambda prefix:[v for n,vs in local.items() if n.startswith(prefix) for v in vs]
mic=get('M')+get('I');pcb=get('I06');span=lambda pts:[max(x)-min(x) for x in zip(*pts)];diameter=2*max(math.hypot(v.x,v.y) for v in mic)
def check(name,m,t,err=.0002):
    delta=abs(m-t);assert delta<err,(name,m,t);rows[name]=round(m,5)
rows={};check('diameter_mm',diameter,spec['microphone']['diameter_mm']);check('height_mm',span(mic)[2],spec['microphone']['height_mm']);check('bottom_z_mm',min(v.z for v in mic),0)
for i,d in enumerate([36,1.6,100]):check('pcb_'+'xyz'[i],span(pcb)[i],d)
for x,z in spec['pcb']['mounting']['hole_centres_xz_M']:
    ring=[p for p in pcb if math.hypot(p.x-x,p.z-z)<1.3];assert len(ring)==80
    check('hole_radius_'+str(x)+'_'+str(z),sum(math.hypot(p.x-x,p.z-z) for p in ring)/80,1.15)
for key,x,z in [('I01',7.5,29),('I04',-7.5,29)]:
    for k,val in [(0,x),(2,z)]:
        a=[p[k] for p in get(key)];check(key+'_'+'xyz'[k],(min(a)+max(a))*.5,val)
for n,pts in local.items():
    if n.startswith('S05'):
        centreline=[sum(pts[i:i+20],V())/20 for i in range(0,len(pts),20)];rows['cord_mm_'+n[-2:]]=round(sum((a-b).length for a,b in zip(centreline,centreline[1:])),3)
mesh=next(o.data for n,o in objects.items() if n.startswith('M12'));check('through_cells',(2-len(mesh.vertices)+len(mesh.edges)-len(mesh.polygons))/2-1,1620)
print(rows);(out/'qa/dimensions.json').write_text(json.dumps(rows,indent=2))
