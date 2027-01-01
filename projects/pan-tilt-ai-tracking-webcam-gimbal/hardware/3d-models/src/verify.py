"""Recompute swept-volume checks for both cartridges. Run in a clean output directory."""
import os,json,itertools,math,sys
import numpy as np, trimesh as tm, manifold3d as mf
from model import PARAMS,build,X
from hardware import references,group,move
from pathlib import Path
from types import SimpleNamespace
p=SimpleNamespace(**PARAMS)
def mesh(o):
    v,f=o.val().tessellate(.008,.105)
    m=tm.Trimesh(np.array([a.toTuple() for a in v]),np.array(f),process=True)
    assert o.val().isValid() and m.is_volume
    return m

def man(m):
    v=mf.Manifold(mf.Mesh64(np.ascontiguousarray(m.vertices),np.ascontiguousarray(m.faces,dtype=np.uint64)))
    assert v.status()==mf.Error.NoError
    return v

def intersect(a,b):
    x=a.bounding_box();y=b.bounding_box()
    if any(x[k]>=y[k+3]-1e-8 or y[k]>=x[k+3]-1e-8 for k in range(3)):return 0.
    return max(0.,(a^b).volume())

def span(ms):
    q=np.concatenate([m.vertices for m in ms.values()]); return np.round([q.min(0),q.max(0)],5).tolist()

def tilt_check(ms,v):
    # All rotating geometry inside the fork except three cylindrical shafts.
    inside={k:m for k,m in ms.items() if group(k)=='T' and k not in ('T_output','T_pivot','T_travel')}
    points=np.concatenate([m.vertices for m in inside.values()]); h=p.pivot
    lateral=p.gap-abs(points[:,0]).max(); assert lateral>0
    yz=np.unique(np.round(points[:,1:]-[0,h],7),axis=0)
    angles=list(range(int(p.privacy),int(p.tilt_up)+1)); low=[]; high=[]; volumes=[]
    slot=v['04_yoke'];pin=v['T_travel'].translate((0,0,-h))
    def check(i):return intersect(slot,pin.rotate((-i,0,0)).translate((0,0,h)))
    for i in angles:
        a=math.radians(i); z=h-yz[:,0]*math.sin(a)+yz[:,1]*math.cos(a)
        low.append(z.min()); high.append(z.max()); volumes.append(check(i))
    # 0.5 degree worst-case incremental motion over half a sample interval.
    loss=2*np.linalg.norm(yz,axis=1).max()*math.sin(math.pi/720)
    gz=min(low)-p.deck-p.trap_lip
    assert gz>loss and min(low)>p.roof
    plug=man(mesh(X(1,-30.7,-18.7,-p.park_r,h)))
    park=intersect(plug,slot)+intersect(plug,v['06_cradle'].translate((0,0,-h)).rotate((90,0,0)).translate((0,0,h)))
    return dict(count=len(angles),min_x_clearance_mm=lateral,min_z_mm=min(low),min_at_deg=angles[np.argmin(low)],max_z_mm=max(high),max_at_deg=angles[np.argmax(high)],
        lower_bound_to_pad_sample_mm=gz,lower_bound_to_pad_continuous_mm=gz-loss,park_lock_intersection_mm3=park,
        stop_overlap_max_mm3=max(volumes),overtravel_1deg_mm3=[check(angles[0]-1),check(angles[-1]+1)],
        stops_at_deg={i:dict(zmin_mm=low[angles.index(i)],zmax_mm=high[angles.index(i)],overlap_mm3=volumes[angles.index(i)]) for i in [-90,-30,0,60]})

def once(ms,v):
    a=int(p.pan_limit)
    def check(i):return intersect(v['R_pan_stop'].rotate((0,0,i)),v['03_stator'])
    pan=[check(i) for i in range(-a,a+1)]
    # Disk and cowl lie above roof. Coaxial shaft/sleeve are rotationally invariant.
    assert min(m.bounds[0,2] for k,m in ms.items() if group(k)=='R' and k not in ('R_pan_stop','R_sleeve','R_shaft'))>=p.pan_floor-1e-6
    assert max(m.bounds[1,2] for k,m in ms.items() if group(k)=='F')<=p.roof+1e-6
    out={'pan':dict(count=len(pan),min_deck_gap_mm=p.pan_floor-p.roof,stop_overlap_max_mm3=max(pan),overtravel_1deg_mm3=[check(-a-1),check(a+1)])}
    fold=[];lo=(0,-p.hinge_y,-p.hinge_z);hi=(0,p.hinge_y,p.hinge_z)
    for i in range(91):
        vv={k:m.translate(lo).rotate((i,0,0)).translate(hi) for k,m in v.items() if group(k)=='L'}
        # Coaxial pin, spacers and retaining nut invariant and touching at sliding faces.
        volume=sum(intersect(q,v['01_plinth']) for q in vv.values())
        gap=min(q.bounding_box()[1] for q in vv.values())-p.toe_back
        fold.append((volume,gap))
    out['fold']=dict(count=len(fold),max_overlap_mm3=max(v[0] for v in fold),bare_jaw_mm={i:fold[i][1] for i in [45,55,65,75,85,90]})
    return out

def assess(folder):
    data={'units':'mm, degrees, mm^3','step_deg':1,'tolerance_mm3':1e-5}
    for usb,key in ((False,'module'),(True,'usb')):
        parts=build(dict(PARAMS,usb_mode=usb)); refs=references(usb=usb)
        ms={k:mesh(o['shape']) for k,o in (parts|refs).items()};v={k:man(m) for k,m in ms.items()}
        vol={(a,b):intersect(v[a],v[b]) for a,b in itertools.combinations(v,2)}
        problems={f'{a} / {b}':n for (a,b),n in vol.items() if n>data['tolerance_mm3']}
        print(key,'home',span(ms),problems,flush=True)
        if not usb:data.update(once(ms,v));print(data,flush=True)
        test=tilt_check(ms,v)
        data[key]=dict(home_bounds=span(ms),home_pairs=len(vol),home_max_mm3=max(vol.values()),failures=problems,tilt=test,
            equivalent_grid_poses=data['pan']['count']*test['count'])
        print(key,test,flush=True)
    data['passed']=all(not data[k]['failures'] and data[k]['tilt']['park_lock_intersection_mm3']<1e-5 for k in ('module','usb')) and all(q['stop_overlap_max_mm3']<1e-5 and min(q['overtravel_1deg_mm3'])>1e-5 for q in (data['pan'],data['module']['tilt'],data['usb']['tilt'])) and data['fold']['max_overlap_mm3']<1e-5
    (folder/'motion.json').write_text(json.dumps(data,indent=2,default=float))
    assert data['passed']
if __name__=='__main__':assess(Path(sys.argv[1] if sys.argv[1:] else '.'))
