"""Mesh sweep for the linked chassis. Run with python sweep.py [step in degrees]."""
import json,math,itertools,sys
from pathlib import Path
import numpy as np
import manifold3d as mf
from model import PARAMS,leaves,layout


def poly(s):
    v,f=s.val().tessellate(.05,.26)
    m=mf.Mesh(np.array([v.toTuple() for v in v],np.float32),np.asarray(f,np.uint32))
    m.merge(); q=mf.Manifold(m)
    assert q.status()==mf.Error.NoError
    return q


def run(p,step=2):
    raw={n:poly(s) for n,s in leaves(dict(p,integral=True)).items()}
    fy,fz,ry,rz,fr,sr,length,beta=layout(p)
    def rot(s,y,z,a):return s.translate([0,-y,-z]).rotate([a,0,0]).translate([0,y,z])
    def pose(a,b,w):
        s=dict(raw)
        for n in ('face','halo'):s[n]=rot(s[n],fy,fz,a)
        s['stay']=rot(s['stay'],ry,rz,-b)
        s['wing']=rot(s['wing'].rotate([w,0,0]).translate([0,ry-p['watch_s'],rz]),ry,rz,-b)
        return s
    def seq(a,b):return np.linspace(a,b,math.ceil(abs(b-a)/step)+1)
    op=125
    moves=[('lift',[(a,0,180) for a in seq(0,op)],['face','halo']),
           ('raise',[(op,b,180) for b in seq(0,beta)],['stay','wing']),
           ('extend',[(op,beta,w) for w in seq(180,beta)],['wing']),
           ('lock',[(a,beta,beta) for a in seq(op,p['tilt'])],['face','halo'])]
    info=[]
    for action,path,which in moves:
        worst={}; total=0
        for row in path:
            m=pose(*row); boxes={k:o.bounding_box() for k,o in m.items()}
            for i,j in itertools.product(which,set(m)-set(which)):
                a,b=boxes[i],boxes[j]; key=i+' / '+j
                if any(a[k]>=b[k+3] or b[k]>=a[k+3] for k in range(3)): continue
                vol=(m[i]^m[j]).volume();total+=1
                if vol>1e-6 and (key not in worst or vol>worst[key]['volume']):worst[key]=dict(volume=vol,angles=row)
        info.append(dict(action=action,poses=len(path),tested=total,collisions=worst))
        print(info[-1],flush=True)
    return info

if __name__=='__main__':
    p=dict(PARAMS)
    if len(sys.argv)>2:p['watch_s']=float(sys.argv[2])
    data=run(p,float(sys.argv[1]) if len(sys.argv)>1 else 2)
    Path('sweep.json').write_text(json.dumps(data,indent=2))
    assert not any(d['collisions'] for d in data)
