"""OCCT assembly validation, including nominal contacts. Run after assembly.py."""
import json,sys,itertools
from pathlib import Path
from model import *
from hardware import hardware

def test(p):
    items={**build(p),**hardware(p)}
    s={n:q['shape'].val() if isinstance(q['shape'],cq.Workplane) else q['shape'] for n,q in items.items()}
    bounds={k:v.BoundingBox() for k,v in s.items()}; pairs=[]
    for a,b in itertools.combinations(s,2):
        u,v=bounds[a],bounds[b]
        if any(getattr(u,k+'min')>getattr(v,k+'max')+1e-6 or getattr(v,k+'min')>getattr(u,k+'max')+1e-6 for k in 'xyz'):continue
        common=s[a].intersect(s[b]);vol=sum(abs(c.Volume()) for c in common.Solids())
        pairs.append((a,b,vol))
    return dict(test='OCCT Common / volume of solids mm3',nodes=len(s),boolean_pairs=len(pairs),max_volume=max(r[2] for r in pairs),nonzero=[r for r in pairs if r[2]>0],pairs=pairs)
if __name__=='__main__':
    dst=Path(sys.argv[1]); p=json.loads((dst/'src/params.json').read_text());data={}
    for a in [0,p['angle']]:
        rec=test(dict(p,angle=a));data[a]=rec;print(a,rec['boolean_pairs'],rec['max_volume'],rec['nonzero'][:5],flush=True)
    (dst/'checks'/'exact.json').write_text(json.dumps(data,indent=1));assert max(r['max_volume'] for r in data.values())<1e-6
