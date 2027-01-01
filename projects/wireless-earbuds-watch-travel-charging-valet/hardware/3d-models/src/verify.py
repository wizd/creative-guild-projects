"""Independent B-rep checks and test fixtures. Python verify.py DEST. Units mm.
Fixtures are envelopes only and are never inserted in print files.
"""
import sys, json, itertools
from pathlib import Path
import cadquery as cq
from model import PARAMS,leaves,pose,layout,rect,disc,axle,turn,cos,sin,radians


def hardware(p,fold=False):
    fy,fz,ry,rz,fr,sr,L,beta=layout(p); ang=radians(beta)
    r=p['pin_d']/2; a=p['lug_out']-p['pin_inset']; b=p['arm_out']-p['pin_inset']
    def pin(t,y,z):return axle(-t,t,y,z,r)
    def at(s):return (ry-s*cos(ang),rz+s*sin(ang)) if not fold else (ry-s,rz)
    pins={} if p['integral'] else dict(front_pin=pin(a,fy,fz),rear_pin=pin(b,ry,rz),watch_pin=pin(b,*at(p['watch_s'])))
    if not fold: pins['lock_pin']=pin(b,*at(L))
    return pins


def gauges(p):
    # Generic device bounds, no logos, strap, lens bump, cable or adhesive.
    fy,fz,ry,rz,fr,sr,L,beta=layout(p); ang=radians(beta)
    y=fy+p['phone_s']; z=p['height']-p['phone_depth']; a=p['tilt']
    def front(s):return turn(s,fy,fz,a)
    wy=ry-p['watch_s']*cos(ang)+p['wing_reach']; wz=rz+p['watch_s']*sin(ang)+sr-p['watch_depth']
    by=p['buds_y']; bz=p['deck_t']-p['tray_drop']-p['buds_depth']
    return dict(phone_pad=front(disc(28,y,z,z+5.5)),
        phone=front(rect(-80,80,y-39,y+39,z+5.5,z+14.5,10)),
        watch_pad=disc(14,wy,wz,wz+6),watch=rect(-19,19,wy-22,wy+22,wz+6,wz+17,8),
        buds_pad=disc(20,by,bz,bz+5.5),case=rect(-30.5,30.5,by-22.5,by+22.5,bz+5.5,bz+27.5,10),
        adapter=rect(-29.8,-5.8,11.9,29.9,2.85,7.65,.95),
        tf1=rect(-3.65,11.35,11.5,22.5,2.85,3.85,.7),tf2=rect(13.7,28.7,11.5,22.5,2.85,3.85,.7),
        sim_key=rect(-2,28,24.6,30.1,2.85,4.05,.85))


def measure(items):
    data={};bounds=[]
    for name,w in items.items():
        s=w.val();assert s.isValid() and len(s.Solids())==1,name
        b=s.BoundingBox();bounds.append([b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax])
    for (a,wa),(b,wb) in itertools.combinations(items.items(),2):
        x=wa.val();y=wb.val(); common=x.intersect(y)
        mm3=sum(abs(k.Volume()) for k in common.Solids()); dist=x.distance(y)
        data[a+' / '+b]={'common_mm3':mm3,'gap_mm':round(dist,6)}
        if mm3>1e-7: print('Overlap',a,b,mm3,flush=True)
    span=[round(max(b[i+3] for b in bounds)-min(b[i] for b in bounds),5) for i in range(3)]
    return dict(count=len(items),pairs=len(data),max_overlap_mm3=max(v['common_mm3'] for v in data.values()),size_xyz_mm=span,details=data)


def run(dest):
    out=Path(dest); out.mkdir(exist_ok=True,parents=True); results={}
    for linked in (False,True):
        p=dict(PARAMS,integral=linked); raw=leaves(p); beta=layout(p)[-1]
        for fold in (False,True):
            key=('linked_' if linked else 'fdm_')+('folded' if fold else 'open')
            specs=pose(p,raw,*((0,0,180) if fold else (p['tilt'],beta,0)))
            items={n:i['shape'] for n,i in specs.items()}
            items.update(hardware(p,fold));results[key]=measure(items)
            if not fold and not linked:
                results['with_gauges']=measure(dict(items,**gauges(p)))
                ext=dict(items);ext['drawer']=items['drawer'].translate((55,0,0))
                results['drawer_55mm']=measure(ext)
            print(key,results[key]['size_xyz_mm'],flush=True)
    path=out/'brep.json';path.write_text(json.dumps(results,indent=2))
    print([(k,v['pairs'],v['max_overlap_mm3']) for k,v in results.items()])
    assert all(v['max_overlap_mm3']<=1e-7 for v in results.values())

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'validation')
