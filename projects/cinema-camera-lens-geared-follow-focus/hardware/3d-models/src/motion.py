"""Independent 3D spot checks of the default kinematics, using unscaled cad-run GLB."""
from pathlib import Path
import sys,json
import numpy as np,trimesh as tm,manifold3d as mf
from model import geometry,teeth,pol
root=Path(sys.argv[1]);p=json.loads((root/'params.json').read_text());t,D,b=geometry(p,p['lens']);G={}
for k,v in tm.load(root/'assembly.glb').geometry.items():
    G[k]=mf.Manifold(mf.Mesh(np.float32(v.vertices),np.uint32(v.faces))).rotate((0,0,t))
records={}
def spin(obj,a,x=0.,y=0.):return obj.translate((-x,-y,0)).rotate((0,0,float(a))).translate((x,y,0))
def test(k,u,v):
    d=max(0.,(u^v).volume());records.setdefault(k,[]).append(d);assert d<.0001,(k,d)
L=p['arm'];S=p['sun'];P=p['planet'];R=S+2*P;N=p['nplanet'];pitch=(S+P)*p['mod']/2
for a in np.linspace(-p['sweep'],p['sweep'],33):
    arm=spin(G['arm'],a,0,-L);x=(p['sector']+p['adjust'])*p['pivot_mod']/2+p['pivot_gap']
    trim=spin(G['trim'],-a*p['sector']/p['adjust'],x,-L)
    test('arm_trim',arm,trim);test('arm_journal',arm,G['rail_clamp']);test('arm_lock',arm,G['lock'])
    bolt=mf.Manifold.cylinder(11,2,2,80).translate((0,p['slot_r']-L,-1));test('arm_slot_M4',arm,bolt)
for a in np.linspace(-94.,94.,13):
    c=a*S/(S+R);out=spin(G['carrier100'],c);sun=spin(G['sun20'],a)
    lens=spin(G['tpu_%g'%p['lens']],-c*p['drive']/teeth(p,p['lens']),*pol(D,b));test('drive_ring',out,lens)
    for j in range(N):
        center=pol(pitch,j*360/N);q=spin(spin(G['planet_%d'%(j+1)],-(a-c)*S/P,*center),c)
        test('planet_sun',q,sun);test('planet_stator',q,G['stator60'])
    for key in ('wheel','dial','bezel','shoe_A','shoe_B'):
        test('finger_rotor',G['index'],spin(G[key],a))
result={k:{'poses_or_pairs':len(v),'max_volume_mm3':float(max(v))} for k,v in records.items()};print(result)
(root/'motion.json').write_text(json.dumps(result,indent=2))
