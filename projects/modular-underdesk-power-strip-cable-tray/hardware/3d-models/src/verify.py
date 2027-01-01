"""Recheck the standard kit exports independently. Usage: python src/verify.py ."""
import sys,json,itertools
from pathlib import Path
from math import sin,cos,pi
import numpy as np, trimesh, manifold3d as mf, cadquery as cq
root=Path(sys.argv[1]); p=json.loads((root/'src/params.json').read_text()); report={}
scene=trimesh.load(root/'assembly.glb'); M=mf.Manifold

def man(mesh):
    m=M(mf.Mesh(np.asarray(mesh.vertices,np.float32),np.asarray(mesh.faces,np.uint32)))
    assert m.status()==mf.Error.NoError and m.volume()>0
    return m

def overlap(a,b): return abs((a^b).volume())
def box(pos,size): return M.cube(size,True).translate(pos)

a={}; report['parts']={}
for name,g in scene.geometry.items():
    print(name,flush=True)
    a[name]=man(g).rotate((90,0,0))
    stl=trimesh.load(root/'parts'/(name+'.stl')); cad=cq.importers.importStep(str(root/'parts'/(name+'.step'))).val()
    assert cad.isValid() and len(cad.Solids())==1 and stl.is_volume and stl.body_count==1 and abs(stl.bounds[0,2])<1e-4
    assert max(stl.extents)<=256 and abs(stl.volume/cad.Volume()-1)<0.002
    report['parts'][name]=dict(step_mm3=round(cad.Volume(),3),stl_mm3=round(stl.volume,3),stl_triangles=len(stl.faces))
assert len(a)==17
pairs=[(i,j,overlap(a[i],a[j])) for i,j in itertools.combinations(a,2)]
report['checked_pairs']=len(pairs); report['max_common_volume_mm3']=max(x[2] for x in pairs);assert report['max_common_volume_mm3']<1e-4
print('joints',flush=True)
report['dovetail']=[(dz,a['basket_L'].translate((0,0,dz)).min_gap(a['basket_R'],1)) for dz in [0,1,3,5,6,15,45]]
centre=(p['post'],p['axis'],0); rev=(-p['post'],-p['axis'],0)
frame=a['frame_R']; spindle=a['screw_R'].translate(rev); shoe=a['shoe_R']; report['travel']=[]
for desk in [15,15.625,16.25,16.875,17.5,18.125,18.75,19.375,20,22.4,25,27.6,30,32.9,35,38,40,42.7,45,47.5,48]:
    dz=p['desk']-desk; turn=dz/p['pitch']; rod=spindle.rotate((0,0,360*turn)).translate(centre).translate((0,0,dz))
    pad=shoe.translate((0,0,dz)); board=box((0,150,-desk/2),(400,300,desk))
    print(desk,flush=True)
    gap=rod.min_gap(frame,0.38); v=max(overlap(rod,frame),overlap(pad,frame),overlap(rod,pad),overlap(board,rod),overlap(board,pad),overlap(board,frame),overlap(board,a['liner_R']))
    g=rod.bounding_box()[2]-a['basket_R'].bounding_box()[5]
    assert gap>0.28 and v<1e-4 and g>=5.9,(desk,gap,v,g)
    report['travel'].append(dict(desk=desk,turn=turn,gap=round(gap,5),basket_z_clearance=round(g,4),max_common_mm3=v))
report['carrier_slide']=[]
for dx in [-6,0,4,8]:
    r=a['carrier_R'].translate((dx,0,0)); l=a['carrier_L'].translate((-dx,0,0))
    v=max(overlap(r,x) for x in [l,a['basket_R'],a['frame_R'],a['basket_L']]); assert v<1e-4
    report['carrier_slide'].append((dx,v))
report['test_blocks']={}
for name,b in [('strip',box((0,63,-166),(320,76,40))),('brick_R',box((82,152.85,-170.5),(142,64,35))),('brick_L',box((-82,152.85,-170.5),(142,64,35)))]:
    v=max(overlap(b,x) for x in a.values());report['test_blocks'][name]=v;assert v<1e-4,(name,v)
for folder in [root/'optional/plus120']:
    if not folder.exists():continue
    for stl in folder.glob('*.stl'):
        assert trimesh.load(stl).is_volume and cq.importers.importStep(str(stl.with_suffix('.step'))).val().isValid()
(root/'checks').mkdir(exist_ok=True);(root/'checks'/'verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='parts'},indent=1))
