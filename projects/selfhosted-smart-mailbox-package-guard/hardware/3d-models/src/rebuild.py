"""Portable constructor. Use a fresh directory: python src/rebuild.py build [parameters.json]."""
from pathlib import Path
import json, sys, subprocess
import numpy as np
import cadquery as cq
import trimesh as tm
import ezdxf
from model import build, PARAMS, mounts


def outlines(root,p):
    d=root/'patterns'; d.mkdir(exist_ok=True)
    for name in ('field','dock','window'):
        doc=ezdxf.new('R2010',units=ezdxf.units.MM); m=doc.modelspace()
        if name=='window':
            r=p['glass_r']; x=p['glass_w']/2-r; y=p['glass_h']/2-r
            for sign in (-1,1):
                m.add_line((-x,sign*(y+r)),(x,sign*(y+r)))
                m.add_line((sign*(x+r),-y),(sign*(x+r),y))
            for i,centre in enumerate([(x,y),(-x,y),(-x,-y),(x,-y)]):m.add_arc(centre,r,i*90,(i+1)*90)
        else:
            a,b,_=p[name+'_pcb'];x=a/2;y=b/2
            m.add_lwpolyline([(-x,-y),(x,-y),(x,y),(-x,y)],close=True)
            for centre in mounts(p,name):m.add_circle(centre,p['clear']/2)
        path=d/(name+'.dxf');doc.saveas(path)
        assert not ezdxf.readfile(path).audit().has_errors


def main():
    dest=Path(sys.argv[1]); out=dest/'parts'; out.mkdir(parents=True,exist_ok=False)
    (dest/'renders').mkdir(exist_ok=True); p=PARAMS.copy()
    if len(sys.argv)>2:
        overrides=json.loads(Path(sys.argv[2]).read_text()); unknown=overrides.keys()-p.keys()
        if unknown:raise ValueError(unknown)
        p.update(overrides)
    (dest/'params.json').write_text(json.dumps(p,indent=2));outlines(dest,p)
    view=tm.Scene(); up=tm.transformations.rotation_matrix(-np.pi/2,[1,0,0])
    for name,part in build(p).items():
        obj=part['shape'].val();assert obj.isValid() and len(obj.Solids())==1
        cq.exporters.export(obj,str(out/(name+'.step')))
        pts,idx=obj.tessellate(.01,.1);m=tm.Trimesh([v.toTuple() for v in pts],idx)
        assert m.is_volume
        printmesh=m.copy(); printmesh.apply_transform(tm.transformations.euler_matrix(*np.radians(part['print_rotate'])))
        centre=printmesh.bounds.mean(axis=0);centre[2]=printmesh.bounds[0,2]
        printmesh.apply_translation(-centre);printmesh.export(out/(name+'.stl'))
        rgba=list(bytes.fromhex(part['color'][1:]))+[255]
        m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=0.,roughnessFactor=.6))
        view.add_geometry(m.apply_transform(up),node_name=name,geom_name=name)
    view.export(dest/'assembly.glb')
    # Fixture verification is tied to the two released envelopes and hardware.
    if p==PARAMS:
        subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('verify.py')),str(dest)],check=True)
    else:print('Custom geometry: revisit hardware fixtures before running verify.py. STEP/STL/GLB/DXF generated.')

if __name__=='__main__':main()
