"""Approximate static tilt load from the released metre-scale GLB. Excludes wiring."""
from pathlib import Path
import json,sys
import trimesh as tm
import numpy as np
from model import PARAMS
from hardware import group

def estimate(path):
    sc=tm.load_scene(path); rows={}
    assignment={'T_camera':2.,'T_barrel':2.5,'T_glass':.4,'T_trim_mass':3.09}
    for name,m in sc.geometry.items():
        if group(name)!='T':continue
        xyz=m.center_mass[[0,2,1]]*[1000,-1000,1000]-[0,0,PARAMS['pivot']]
        mass=assignment.get(name,m.volume*1e6*(1.24 if name[0].isdigit() else 7.5))
        rows[name]={'g':mass,'relative_xyz_mm':xyz.tolist()}
    out={'components':rows}
    for flag in (False,True):
        subset=[v for k,v in rows.items() if flag or k!='T_trim_mass']
        w=sum(v['g'] for v in subset)
        cg=np.average([v['relative_xyz_mm'] for v in subset],axis=0,weights=[v['g'] for v in subset])
        out['trimmed' if flag else 'bare']={'mass_g':w,'cg_relative_mm':cg.tolist(),'gravity_bound_mNm':np.linalg.norm(cg[1:])*w*.00981}
    return out
if __name__=='__main__':print(json.dumps(estimate(Path(sys.argv[1])),indent=2))
