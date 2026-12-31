# SPDX-License-Identifier: MIT
"""Use CadQuery B-reps to check the default assemblies and the insertion paths."""
import itertools, json, math, runpy
from pathlib import Path
import cadquery as cq
model=runpy.run_path(str(Path(__file__).with_name('model.py')))

def volume(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())

def test(bare):
    p=dict(model['PARAMS'],raw=bare)
    w,h,d=model['size'](p)
    parts={k:v['shape'].val() for k,v in model['build'](p).items()}
    gauges={k:v.val() for k,v in model['envelopes'](p).items()}
    all_parts={**parts,**gauges}
    result={'body_mm':[w,h,d],'gaps_mm':{},'clashes_mm3':{},'path_collisions':[]}
    for i,j in itertools.combinations(all_parts,2):
        a,b=all_parts[i],all_parts[j]
        name=i+' / '+j
        gap=a.distance(b)
        result['gaps_mm'][name]=round(gap,4)
        if gap<1e-6:
            v=volume(a,b)
            if v>1e-6: result['clashes_mm3'][name]=v
    tray=parts['rear_shell']
    # Insert from the inside, then slide outward into the two openings.
    for key,travel in [('charger',2.),('switch',2.8)]:
        for dx,dy in [(-travel,-n) for n in range(9,-1,-1)]+[(-n*travel/10,0) for n in range(9,-1,-1)]:
            a=gauges[key].translate((dx,dy,0))
            if volume(a,tray)>1e-6: result['path_collisions'].append([key,dx,dy])
    # Seat the screen with its protective border, then close the case.
    screen=gauges['glass' if bare else 'module']
    for dy in (9,6,4,3,2,1,.5,.2,0):
        if volume(screen.translate((0,dy,0)),parts['front_cover'])>1e-6: result['path_collisions'].append(['panel',dy])
        if volume(parts['front_cover'].translate((0,-dy,0)),tray)>1e-6: result['path_collisions'].append(['close',dy])
    # Traverse a low-profile hanging screw head behind the keyhole.
    for i in range(11):
        z=p['hang_z']+i*p['neck_len']/10
        face=d-p['back']-.3
        head=model['bore'](0,z,5.8,face-2,face).val()
        shank=model['bore'](0,z,3.,face,d+1).val()
        if volume(shank,tray)>1e-6 or any(volume(head,b)>1e-6 for b in all_parts.values()):
            result['path_collisions'].append(['hang',z])
    stand=parts['stand']
    sole=max((f for f in stand.Faces() if f.geomType()=='PLANE' and f.normalAt().z<-.9),key=lambda f:f.Area())
    n=sole.normalAt()
    result['tilt_deg']=round(math.degrees(math.atan2(n.y,-n.z)),5)
    assert abs(result['tilt_deg']-p['stand_angle'])<.001
    def desk(shape): return shape.rotate((0,0,0),(1,0,0),-p['stand_angle'])
    support=desk(sole).BoundingBox()
    result['support_depth_mm']=round(support.ylen,3)
    result['sole_z_mm']=round(support.zmin,3)
    result['support_Y']=[round(support.ymin,3),round(support.ymax,3)]
    result['case_bottom_above_desk_mm']=round(desk(tray).BoundingBox().zmin-support.zmin,3)
    cg=desk(cq.Compound.makeCompound(list(parts.values()))).Center()
    result['solid_empty_centre_xy_mm']=[round(cg.x,3),round(cg.y,3)]
    assert support.ymin<cg.y<support.ymax and abs(cg.x)<p['stand_w']/2
    return result

if __name__=='__main__':
    results={key:test(raw) for key,raw in [('module',False),('raw',True)]}
    print(json.dumps(results,indent=2))
    assert all(not r['clashes_mm3'] and not r['path_collisions'] for r in results.values())
