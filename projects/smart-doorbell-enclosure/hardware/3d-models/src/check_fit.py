# SPDX-License-Identifier: MIT
"""Check nominal component envelopes for the released, default size only."""
import cadquery as cq
import numpy as np
import trimesh as tm
import json, sys
from pathlib import Path
from itertools import combinations
from model import disc,rect


def test(root):
    names=['front_shell','rear_shell','button_cap']
    parts={}
    checks={}
    path=root/'parts'
    scene=tm.load_scene(root/'parts.3mf')
    assert len(scene.geometry)==3 and max(scene.extents)<256
    assert len(tm.load_scene(root/'assembly.glb').geometry)==3
    for n in names:
        obj=cq.importers.importStep(str(path/(n+'.step'))).val()
        assert obj.isValid() and len(obj.Solids())==1
        parts[n]=obj.translate((0,0,-45)).rotate((0,0,0),(1,0,0),-90)
        stl=tm.load_mesh(path/(n+'.stl'))
        single=tm.load_scene(path/(n+'.3mf')).to_geometry()
        assert stl.is_volume and single.is_volume and abs(stl.bounds[0,2])<1e-4
        plated=next(m for m in scene.dump() if abs(m.volume-stl.volume)<.1)
        for m in (stl,single,plated):
            assert abs(m.volume/obj.Volume()-1)<.002 and m.is_volume
            assert np.allclose(m.extents,stl.extents,atol=.002) and abs(m.bounds[0,2])<.001
        checks[n]=dict(step_mm3=round(obj.Volume(),3),mesh_mm3=round(stl.volume,3),single_3mf_mm3=round(single.volume,3))
    for a,b in combinations(scene.dump(),2):
        assert np.any((a.bounds[1]<b.bounds[0])|(b.bounds[1]<a.bounds[0]))
    board=rect(46,32,15,16.6,0,-20,7)
    for x in (-20.5,20.5):
        board=board.cut(disc(2.3,14,17,x,-20))
    seat=rect(12,15.5,3.85,5.05,0,-34.05)
    connector=rect(9,3.2,0,7,r=1.5).rotate((0,0,0),(1,0,0),90).translate((0,-38,6.65))
    fixtures={'cam_pcb':rect(40.5,27,14.4,16,0,22), 'cam_rear':rect(35,23,10.6,14.4,0,22),
              'optic':disc(9,16,24.2,0,22), 'cover':disc(20,24.6,25.6,0,22),
              'speaker':rect(15,8,20.3,24.3,0,2), 'membrane':rect(15.4,8.4,24.3,24.6,0,2),
              'switch_pcb':board, 'switch':rect(6,6,16.6,20.9,0,-20),
              'led_zone':disc(25,16.6,18.6,0,-20).cut(disc(21,16,19,0,-20)),
              'usb_pcb':seat, 'usb_c':connector}
    for x in (-15,15):
        # Swept head and shank while moving down 8 mm on the wall.
        head=cq.Workplane('XY',origin=(x,19,3.15)).slot2D(15.5,7.5,90).extrude(2.25)
        shank=cq.Workplane('XY',origin=(x,19,-1)).slot2D(11.5,3.5,90).extrude(4.15)
        fixtures['mount'+str(x)]=head.union(shank)
    parts.update({k:v.val() for k,v in fixtures.items()})
    def common(a,b):
        return round(sum(s.Volume() for s in a.intersect(b).Solids()),6)
    hits={}
    tests=0
    for (a,v),(b,u) in combinations(parts.items(),2):
        tests+=1
        gap=common(v,u)
        if gap>1e-5: hits[a+'/'+b]=gap
    travel={}
    for t in [0,.1,.2,.3,.4]:
        moved=parts['button_cap'].translate((0,0,-t))
        frame={n:u for n,u in parts.items() if n not in ['button_cap','switch']}
        frame['switch']=rect(6,6,16.6,20.9-t,0,-20).val()
        travel[t]=sum(common(moved,o) for o in frame.values())
    gaps={a+'/'+b:round(parts[a].distance(parts[b]),4) for a,b in [
        ('front_shell','rear_shell'),('front_shell','button_cap'),('rear_shell','cam_rear'),
        ('front_shell','speaker'),('front_shell','usb_c'),('optic','cover'),('button_cap','led_zone')]}
    result=dict(formats=checks,plate_mm=np.round(scene.extents,3).tolist(),envelope_pairs=tests,
                interference_mm3=hits,press_overlap_mm3=travel,selected_distances_mm=gaps)
    print(json.dumps(result,indent=2))
    assert not hits and max(travel.values())<1e-5


if __name__=='__main__':
    test(Path(sys.argv[1]) if len(sys.argv)>1 else Path('.'))
