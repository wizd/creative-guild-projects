"""Rigid-body pose checks using the two released GLBs. Pass output directory."""
import itertools,json,math,sys
from pathlib import Path
from motion import read,rz,spin


def check(root):
    p=json.loads((root/'src/params.json').read_text())
    rows=[]
    for extended,filename in [(False,'folded.glb'),(True,'assembly.glb')]:
        original=read(root/filename)
        z=p['crown_z']+(p['leg_reach']-p['leg_z']+sum(p['travel']) if extended else 0)
        for tilt in (0,45,90,117,135,162,180):
            parts=original.copy()
            for i in range(3):
                for prefix in ('lens_','leaf_'):
                    k=prefix+str(i+1); angle=120*i
                    parts[k]=rz(spin(rz(original[k],-angle),(90 if extended else 0)-tilt,p['pivot_r'],z),angle)
            vol={}
            for (k,m),(j,n) in itertools.combinations(parts.items(),2):
                vol[k+' '+j]=abs((m^n).volume())
            bounds=[m.bounding_box() for m in parts.values()]
            rows.append(dict(extended=extended,tilt=tilt,height_mm=round(max(b[5] for b in bounds)-min(b[2] for b in bounds),3),pairs=len(vol),max_mm3=max(vol.values()),conflicts=[k for k,v in vol.items() if v>.001]))
    return rows

if __name__=='__main__':
    rows=check(Path(sys.argv[1]));print(json.dumps(rows,indent=2));assert not any(x['conflicts'] for x in rows)
