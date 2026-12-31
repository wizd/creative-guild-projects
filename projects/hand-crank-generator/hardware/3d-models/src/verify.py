"""Run with cadpython src/verify.py DIR, where DIR is a cad run output directory."""
from pathlib import Path
import json,sys,math as m
import numpy as np, trimesh as tm, manifold3d as mf
from model import teeth
root=Path(sys.argv[1]); p=json.loads((root/'params.json').read_text()); S=p['driven']; B=p['driver']; L=(B+S)*p['module']/2; h=p['height']; ratio=B/S
A=mf.CrossSection([np.asarray(teeth(p,B,0))]); C=mf.CrossSection([np.asarray(teeth(p,S,.5))])
assert not A.is_empty() and not C.is_empty()
# Identical gear pairs. One tooth pitch gives a full period including transitions.
angles=np.linspace(0,360/B,361); overlap=[]; near=[]
for a in angles:
    big=A.rotate(a); small=C.rotate(-a*ratio).translate((L,0))
    overlap.append((big^small).area()); near.append((big.offset(.085)^small).area())
alpha=m.radians(p['pressure']); rp=[p['module']*z/2 for z in (B,S)]
eps=(sum(m.sqrt((r+p['tip'])**2-(r*m.cos(alpha))**2) for r in rp)-L*m.sin(alpha))/(m.pi*p['module']*m.cos(alpha))
scene=tm.load(root/'assembly.glb'); xyz={}
for name,obj in scene.geometry.items():
    if name.startswith('ref_'): continue
    v=obj.vertices[:,[0,2,1]].copy(); v[:,1]*=-1
    xyz[name]=mf.Manifold(mf.Mesh(np.array(v,dtype=np.float32),np.array(obj.faces,dtype=np.uint32)))
    assert xyz[name].status()==mf.Error.NoError,name
angle=round(p['angle']*B/360)*360/B; start=np.array([-L,0,h]); hinge=start+p['hinge']*np.array([m.cos(m.radians(angle)),0,-m.sin(m.radians(angle))]); moving=['lever','grip_pin','roller']
def turn(n,pt,t): return xyz[n].translate(-pt).rotate((0,t,0)).translate(pt)
def volume(x,y): return abs((x^y).volume())
fold=[]; spin=[]; min_z=1000
for a in range(0,181,2):
    for n in moving:
        q=turn(n,hinge,a)
        for name in ['crank','drive_D','front','plinth']:
            fold.append(volume(q,xyz[name]))
for a in range(0,360,2):
    for n in moving+['crank']:
        q=turn(n,start,a); min_z=min(min_z,q.bounding_box()[2])
        for name in ('plinth','front','idler_pin'):
            spin.append(volume(q,xyz[name]))
out=dict(gear_samples=len(angles),identical_pairs=2,speed_ratio=ratio**2,contact_ratio=eps,max_overlap_mm2=max(overlap),overlap_with_085mm_extra_mm2=max(near),fold_samples=91,fold_overlap_mm3=max(fold),rotation_samples=180,rotation_overlap_mm3=max(spin),arm_above_base_mm=min_z-p['base_h'],fold_radius_mm=abs(2*p['hinge']-p['reach']))
print(json.dumps(out,indent=2)); assert max(overlap)<1e-6 and max(fold)<.01 and max(spin)<.01
