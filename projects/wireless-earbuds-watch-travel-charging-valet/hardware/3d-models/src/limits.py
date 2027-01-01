"""Secondary checks using rigid envelopes. No physical or electrical testing."""
import json,sys
from pathlib import Path
from model import PARAMS,leaves,pose,layout,turn,disc,cq
from verify import measure,hardware,gauges


def run(path):
    p=PARAMS;raw=leaves(p);beta=layout(p)[-1]
    def make(fold):
        angles=(0,0,180) if fold else (p['tilt'],beta,0)
        return {**{k:v['shape'] for k,v in pose(p,raw,*angles).items()},**hardware(p,fold)}
    folded=make(True);opened=make(False);g=gauges(p)
    fy,fz,ry,rz,fr,sr,L,beta=layout(p)
    def stem(pt,axis,length):
        return cq.Workplane(obj=cq.Solid.makeCylinder(1.5,length,cq.Vector(*pt),cq.Vector(*axis)))
    w=g['watch_pad'].val().Center();b=g['buds_pad'].val().Center()
    # Start the stems at the tangent plane, thus do not count any moulded boot.
    cables=dict(phone_wire=turn(stem((28,fy+p['phone_s'],p['height']-p['phone_depth']+2.75),(1,0,0),15),fy,fz,p['tilt']),
        watch_wire=stem((0,w.y+14,w.z),(0,1,0),15),buds_wire=stem((0,b.y+20,b.z),(0,1,0),23))
    loaded=measure({**opened,**g,**cables})
    # Flat, theoretical travel gauges with no wire. Pads may need to be removed.
    z1=p['height']-p['phone_depth'];z2=rz-sr+p['watch_depth'];z3=p['deck_t']-p['tray_drop']-p['buds_depth']
    slim=measure({**folded,'slim_phone':disc(28,fy+p['phone_s'],z1,z1+4.6),
        'slim_watch':disc(14,ry-p['watch_s']-p['wing_reach'],z2-4,z2),
        'slim_buds':disc(20,p['buds_y'],z3,z3+4.2)})
    # Check the rear feed as a single long swept prism, then pivot down
    # about the front lower edge in 0.25 deg steps and lower vertically.
    from model import rect,radians,tan
    items={**opened,**g,**cables}; items.pop('case')
    bottom=16.15-(92-37.1)*tan(radians(5))
    feed=turn(rect(-30.5,30.5,37.1,176,bottom,bottom+22),37.1,bottom,5)
    level=rect(-30.5,30.5,37.1,82.1,bottom,bottom+22,10)
    drop=rect(-30.5,30.5,37.1,82.1,10,bottom+22,10)
    def clearance(s):
        gaps={}
        for n,v in items.items():
            if n not in ('deck','stay','wing','buds_pad','rear_pin','buds_wire','face'): continue
            gap=s.val().distance(v.val());gaps[n]=gap
            if gap<1e-6: assert s.val().intersect(v.val()).Volume()<1e-7
        return gaps
    passage=dict(feed=clearance(feed),pivot=[clearance(turn(level,37.1,bottom,j/4)) for j in range(21)],lower=clearance(drop))
    print(passage['feed'],min(min(g.values()) for g in passage['pivot']))
    # Geometric centre of uniform solids. Pins and cables omitted for mass estimate.
    weight={k:s.val().Volume()*.00124 for k,s in opened.items() if not k.endswith('_pin')}
    def cog(masses):
        parts={**opened,**g};mass=sum(masses.values());centres={k:parts[k].val().Center().toTuple() for k in masses}
        xyz=[sum(masses[k]*centres[k][i] for k in masses)/mass for i in range(3)]
        return dict(mass_g=mass,xyz_mm=xyz,masses_g=masses)
    info=dict(straight_wires=loaded,flat_pads_only=slim,case_insertion=passage,empty=cog(weight),phone_only=cog(dict(weight,phone=220,phone_pad=30)),
              full=cog(dict(weight,phone=220,phone_pad=30,watch=50,watch_pad=15,case=55,buds_pad=20)))
    print('Wire and flat max overlaps',loaded['max_overlap_mm3'],slim['max_overlap_mm3'])
    print(info['empty'],info['phone_only'],info['full'])
    Path(path).write_text(json.dumps(info,indent=2))
    assert max(loaded['max_overlap_mm3'],slim['max_overlap_mm3'])<1e-7

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'limits.json')
