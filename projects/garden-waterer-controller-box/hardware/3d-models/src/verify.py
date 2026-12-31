"""Optional dimensional check, run from distribution root with cadpython -I src/verify.py ."""
import json,sys,runpy,itertools
from pathlib import Path
import cadquery as cq
import trimesh as tm
from math import pi
root=Path(sys.argv[1]); src=Path(__file__).parent
ns=runpy.run_path(str(src/'model.py')); p=json.load(open(root/'params.json' if (root/'params.json').exists() else src/'params.json'))
parts={}
for name in ('base','clear_lid','din_clip'):
    obj=cq.importers.importStep(str(root/'parts'/f'{name}.step')).val()
    m=tm.load(root/'parts'/f'{name}.stl')
    assert m.is_volume and len(m.split())==len(obj.Solids())==1 and obj.isValid()
    assert abs(m.volume/obj.Volume()-1)<.001
    parts[name]=obj
    print(name,'volume STEP / STL mm3',round(obj.Volume(),3),round(m.volume,3))
A,B=p['width']/2,p['depth']/2
print('seal centreline mm',ns['perimeter'](p,p['lip']/2).val().Length())
print('cover hole centres',ns['screws'](p),'board mounts',ns['boards'](p))
checks={}
for key,(w,d,h) in {'relay':(50,36,20),'esp':(28,51,14),'term':(10,26,12)}.items():
    checks[key]=ns['block'](*p[key+'_xy'],p['floor']+.5 if key=='term' else p['pcb_z'],w,d,h).val()
for key in ('relay','esp','term'):
    swept=cq.Workplane('XY').add(checks[key]).faces('>Z').wires().toPending().extrude(p['height'],combine=False).val()
    print('straight insertion above',key,'mm3',round(swept.intersect(parts['base']).Volume(),6))
    assert swept.intersect(parts['base']).Volume()<.001

def port(name,plane,pt,hole,stem,depth,od,wall):
    q=cq.Workplane(plane,origin=pt)
    a=q.circle(stem/2).extrude(-wall-.2)
    a=a.union(q.workplane(offset=-wall).circle(od/2).extrude(-depth))
    a=a.union(q.circle(od/2).extrude(5))
    checks[name]=a.val()
    print(name,'nominal hole, shank, collar OD, inboard depth mm',hole,stem,od,depth)
for i,x in enumerate(ns['water_x'](p)):
    port('water'+str(i+1),'XZ',(x,-B,p['water_z']),p['water_d'],14.,18.,20.,p['water_t'])
for i,x in enumerate(p['lower_x']):
    port('PG'+str(i+1),'XZ',(x,-B,p['lower_z']),p['gland_d'],12.5,8.,19.4,p['wall'])
for (key,stem,d,od),(y,z,hole) in zip([('dc',8.,10.,15.),('PG3',12.5,8.,19.4),('usb',16.,10.,23.)],ns['side_ports'](p)):
    port(key,'YZ',(A,y,z),hole,stem,d,od,p['wall'])
# Nominal TH35 top hat, simplified sharp bends, 27 mm wide central web.
rail=ns['block'](0,0,-p['clip_t']-.2-1,150,35,1).cut(ns['block'](0,0,-12,152,25,15))
for s in (-1,1): rail=rail.union(ns['block'](0,s*13,-p['clip_t']-.2-7.5,150,1,7.5))
rail=rail.union(ns['block'](0,0,-p['clip_t']-.2-7.5,150,27,1))
checks['TH35']=rail.val()
for i,(x,y) in enumerate(ns['screws'](p)):
    checks['cap'+str(i)]=ns['pins']([(x,y)],3,p['height']-p['cover'],p['cover']).val()
fail=[]
for (n1,m1),(n2,m2) in itertools.combinations(list(parts.items())+list(checks.items()),2):
    b,c=m1.BoundingBox(),m2.BoundingBox()
    if any(getattr(b,t+'max')<getattr(c,t+'min')+.0001 or getattr(c,t+'max')<getattr(b,t+'min')+.0001 for t in 'xyz'): continue
    v=m1.intersect(m2).Volume()
    if v>.001:fail.append((n1,n2,round(v,5)))
print('positive overlaps mm3',fail)
assert not fail
