"""Portable CAD builder. Run `python src/pack.py dist` from the project root.
No browser, services or external assets. Pass --use-existing only after cad run
has exported the matching seven STL/STEP pairs to DEST/parts.
"""
import sys, json, itertools, math
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
from model import PARAMS,leaves,pose,layout
from verify import hardware


def mesh(w):
    verts,faces=w.val().tessellate(.025,.12)
    m=tm.Trimesh([v.toTuple() for v in verts],faces,process=True)
    m.update_faces(m.nondegenerate_faces(height=1e-8));m.remove_unreferenced_vertices()
    assert m.is_volume
    return m


def rotate(m,x):
    return m.apply_transform(tm.transformations.rotation_matrix(math.radians(x),(1,0,0)))


def place(m,x,y):
    return m.apply_translation(np.array([x,y,0])-m.bounds[0])


def plate(ms,path):
    # Bed coordinates in mm. Do not let the slicer separate the locked shells.
    s=tm.Scene()
    for n,m in ms.items(): s.add_geometry(m,geom_name=n,node_name=n)
    s.export(str(path)); back=tm.load(str(path),force='scene')
    assert len(back.geometry)==len(ms)
    boxes=[m.bounds for m in back.dump()]
    for m in back.dump():assert m.is_volume and abs(m.bounds[0,2])<.01
    for a,b in itertools.combinations(boxes,2):assert (np.maximum(b[0]-a[1],a[0]-b[1])[:2]>5).any()
    assert (back.bounds[0,:2]>0).all() and (back.bounds[1]<256).all()
    return dict(bounds_mm=back.bounds.tolist(),objects=len(boxes),shells=sum(len(m.split()) for m in back.dump()))


def full(parts,p,fold,dest):
    sc=tm.Scene(); assembly=cq.Assembly(name='Valet'); frame={}
    hw=hardware(p,fold)
    specs={**parts,**{n:dict(shape=v,color='#E6B573') for n,v in hw.items()}}
    for n,sp in specs.items():
        w=sp['shape'];c=bytes.fromhex(sp['color'][1:]);assembly.add(w,name=n,color=cq.Color(*(v/255 for v in c)))
        m=mesh(w);frame[n]=m.copy()
        m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=[*c,255],metallicFactor=0.,roughnessFactor=.48))
        rotate(m,-90);m.apply_scale(.001);sc.add_geometry(m,geom_name=n,node_name=n)
    path=dest/('folded' if fold else 'assembly')
    sc.export(str(path)+'.glb');assembly.export(str(path)+'.step')
    check=cq.importers.importStep(str(path)+'.step').val()
    assert check.isValid() and len(check.Solids())==len(specs)
    assert len(tm.load(str(path)+'.glb',force='scene').geometry)==len(specs)
    return frame


def run(out,p=PARAMS,existing=False):
    out=Path(out); f=out/'parts'; g=out/'print-in-place'; log=out/'validation'
    for x in (f,g,log):x.mkdir(parents=True,exist_ok=True)
    pos={'deck':(11,39),'face':(92,39),'stay':(173,39),'bridge':(11,145),'drawer':(11,181),'halo':(96,145),'wing':(177,145)}
    report={};beta=layout(p)[-1]
    for linked in (False,True):
        settings=dict(p,integral=linked);raw=leaves(settings)
        open_parts=pose(settings,raw,p['tilt'],beta,0); closed=pose(settings,raw,0,0,180)
        dest=g if linked else out
        assembled=full(open_parts,settings,False,dest); folded=full(closed,settings,True,dest)
        if not linked:
            ms={}; rows={}
            for name,spec in open_parts.items():
                stl=f/(name+'.stl');step=f/(name+'.step')
                if not existing:
                    m=rotate(assembled[name],spec['print_rotate'][0]);place(m,*(-m.extents[:2]/2));m.export(str(stl));cq.exporters.export(spec['shape'],str(step))
                v=tm.load(str(stl));s=cq.importers.importStep(str(step)).val()
                assert s.isValid() and len(s.Solids())==1 and v.is_volume and len(v.split(only_watertight=False))==1
                assert abs(v.volume-s.Volume())/s.Volume()<.002
                rows[name]=dict(stl_mm3=v.volume,step_mm3=s.Volume(),size_mm=v.extents.tolist(),watertight=v.is_watertight)
                ms[name]=place(v,*pos[name])
            report['parts']=rows;report['parts.3mf']=plate(ms,out/'parts.3mf')
        else:
            ids=('deck','face','stay','wing'); linked_mesh=tm.util.concatenate([folded[n] for n in ids])
            assert len(linked_mesh.split())==4
            cq.exporters.export(cq.Compound.makeCompound([closed[n]['shape'].val() for n in ids]),str(g/'chassis.step'))
            linked_mesh.export(str(g/'chassis.stl'))
            back=tm.load(str(g/'chassis.stl'));assert back.is_volume and len(back.split())==4
            ms={'chassis':place(back,43,65)}
            for n,xy in [('halo',(136,65)),('drawer',(136,140)),('bridge',(136,177))]:ms[n]=place(tm.load(str(f/(n+'.stl'))),*xy)
            report['linked.3mf']=plate(ms,g/'linked.3mf')
    (log/'exports.json').write_text(json.dumps(report,indent=2,default=bool))
    print(report)

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'dist',existing='--use-existing' in sys.argv)
