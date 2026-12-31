"""Numerical regression checks for the supplied sets. Run from the release directory."""
import json
from pathlib import Path
import cadquery as cq
import trimesh as tm
import manifold3d as mf
import numpy as np
import model


def mesh(s):
    v,f=s.val().tessellate(.01,.1)
    m=tm.Trimesh([tuple(i) for i in v],f)
    assert m.is_volume
    solid=mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
    assert solid.status()==mf.Error.NoError
    return solid


def union(parts):
    return mf.Manifold.batch_boolean(list(parts),mf.OpType.Add)


def validate(root,folders):
    checks={}
    def sweep(title,pairs):
        overlap=[abs((a^b).volume()) for a,b in pairs]
        checks[title]={'samples':len(overlap),'max_mm3':round(max(overlap),6)}
        print(title,checks[title],flush=True)
        assert max(overlap)<.01, (title,np.argmax(overlap))
    sets=[]
    for folder in folders:
        path=root/folder
        plate=tm.load_scene(path/'parts.3mf')
        assert np.max(plate.extents)<256 and abs(plate.bounds[0,2])<.001
        pieces={}
        for step in sorted((path/'parts').glob('*.step')):
            part=cq.importers.importStep(str(step))
            assert part.val().isValid() and len(part.solids().vals())==1
            m=tm.load(step.with_suffix('.stl'))
            assert m.is_volume and len(m.split())==1 and abs(m.bounds[0,2])<.001
            assert abs(part.val().Volume()/m.volume-1)<.001
            pieces[step.stem]=mesh(part)
        assert len(plate.geometry)==len(pieces)
        if 'coupon_A' not in pieces:
            sets.append(pieces)
    drawer,flip,op=sets
    units=[union(v for k,v in kit.items() if not k.startswith('key')) for kit in sets]
    sweep('drawer | 0..50 mm',[(drawer['drawer'].translate((0,-i,0)),drawer['frame']+drawer['deck']) for i in range(51)])
    def lid(i):
        return flip['lid'].translate((0,-18.7,-36.7)).rotate((-i,0,0)).translate((0,18.7,36.7))
    axle=mf.Manifold.cylinder(69,.875,circular_segments=48,center=True).rotate((0,90,0)).translate((0,18.7,36.7))
    sweep('lid | 0..100 degrees',[(lid(i),flip['bin']+axle) for i in range(101)])
    sweep('axle',[(axle,flip['bin'])])
    for offset,names in [((70,0,0),['key_side']),((0,50,0),['key_left','key_right']),((0,0,40),[])]:
        ab=[(a,b.translate(offset)) for a in units for b in units]
        sweep('grid '+str(offset),ab)
        if names:
            for name in names:
                sweep(name+' insertion',[(drawer[name].translate((0,0,i)),part) for i in (0,1,3,6,10,12,14) for part in [*units,*[u.translate(offset) for u in units]]])
    p=model.PARAMS
    paper_y=-p['module_depth']/2+p['reveal']-p['grip_depth']+p['bezel']+p['paper_gap']/2
    sheet=mf.Manifold.cube((35,.25,11.5)).translate((-17.5,paper_y-.125,p['label_base']))
    sweep('paper | fitted, 20 mm drawer extension or open lid',[(sheet.translate((0,-20,i)),drawer['drawer'].translate((0,-20,0))+drawer['deck']+drawer['frame']) for i in range(26)]+[(sheet.translate((0,0,i)),u) for i in range(26) for u in (flip['bin']+lid(90),op['bin'])])
    washer=mf.Manifold.cylinder(1.6,8,circular_segments=64)
    sweep('16 mm gauge | all cells',[(washer.translate((x,y,z)),u) for u,xx,yy,z in [(units[0],[-12.65,12.65],[2],3.4),(units[1],[-13.25,13.25],[-7.85,13.45],1.8),(units[2],[0],[2.8],1.8)] for x in xx for y in yy])
    # Verify the additional layout, dimension and clearance parameters.
    for variant in ('drawer','flip','none'):
        params=dict(model.PARAMS,lid_type=variant,divider_count=2,module_width=76,module_height=44,module_depth=54,label_slot_height=14,dovetail_clearance=.3)
        alt=model.build(params)
        assert all(s['shape'].val().isValid() and len(s['shape'].solids().vals())==1 for s in alt.values())
        unit=[mesh(s['shape']) for s in alt.values()]
        sweep(variant+' | 76x54x44, n=2',[(v,w) for i,v in enumerate(unit) for w in unit[:i]])
    return checks


if __name__=='__main__':
    output=validate(Path('.'),['.','variants/flip','variants/none','fit-test'])
    print(json.dumps(output,indent=2))
