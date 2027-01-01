"""Run with cadpython verify.py BUILD_DIR. Checks the nominal polyline design."""
from pathlib import Path
import sys,json,math,itertools
from model import outline,geometry,teeth
import numpy as np, trimesh as tm, manifold3d as mf
from scipy.spatial import cKDTree
root=Path(sys.argv[1]);p=json.loads((root/'params.json').read_text());t,D,ang=geometry(p,p['lens'])
N=256

def dot(a,b):return (a.conjugate()*b).real
def cross(a,b):return (a.conjugate()*b).imag
def project(a,c,d):
    e=d-c;return np.min(abs(a-c-e*np.clip(dot(a-c,e)/dot(e,e),0,1)))
def xy(v):return np.column_stack((v.real,v.imag))
def min_dist(A,B):
    # Segment midpoint broadphase: if closer than .5 the midpoint pair is within this radius.
    C=np.roll(A,1);D=np.roll(B,1);r=.5+max(abs(A-C))/2+max(abs(B-D))/2
    q=cKDTree(xy((A+C)/2)).sparse_distance_matrix(cKDTree(xy((B+D)/2)),r,output_type='ndarray')
    i=q['i'];j=q['j'];a=A[i];b=C[i];c=B[j];d=D[j]
    if np.any((cross(b-a,c-a)*cross(b-a,d-a)<0)&(cross(d-c,a-c)*cross(d-c,b-c)<0)):return 0.
    return min(project(a,c,d),project(b,c,d),project(c,a,b),project(d,a,b),.5)
def gear_pair(n,k,m,internal=False,extra=0,scale=1):
    # In the carrier frame, an internal wheel pair rotates in the same direction.
    a=np.array([complex(x,y) for x,y in outline(p,n,180/n if internal else 0,internal,m)])
    b=np.array([complex(x,y) for x,y in outline(p,k,180/k if internal else 180+180/k,False,m)])*scale
    dist=(n+(-k if internal else k))*m/2+extra
    vals=[min_dist(a*np.exp(2j*np.pi*f/n),dist+b*np.exp((1 if internal else -1)*2j*np.pi*f/k)) for f in np.arange(N)/N]
    # Any time within a half step of the nearest sample, including wraparound.
    bound=min(vals)-np.pi*(max(abs(a))/n+max(abs(b))/k)/N
    out=dict(pair=[n,k],internal=internal,center_mm=dist,ring_scale=scale,min_mm=round(float(min(vals)),6),continuous_lower_mm=round(float(bound),6)); print(out,flush=True)
    assert bound>0
    return out
S=p['sun'];P=p['planet'];R=S+2*P; m=p['mod'];count=p['nplanet'];assert (S+R)%count==0
checks=[gear_pair(S,P,m),gear_pair(R,P,m,True),gear_pair(p['sector'],p['adjust'],p['pivot_mod'],extra=p['pivot_gap'])]
for d in sorted({55.,85.,p['lens'],*p['spares']}):
    for f in (1.,d/(d-p['bore_relief'])):checks.append(gear_pair(p['drive'],teeth(p,d),m,extra=p['mesh_extra'],scale=f))
scene=tm.load(root/'assembly.glb');solids={}
for name,v in scene.geometry.items():
    w=tm.load(root/'parts'/(name+'.stl')); assert w.is_volume and w.body_count==1 and abs(w.bounds[0,2])<.0001
    vol=mf.Manifold(mf.Mesh(np.array(v.vertices,dtype=np.float32),np.array(v.faces,dtype=np.uint32)));assert not vol.is_empty(),name
    solids[name]=vol
# Physical end stops. The table uses the actual triangulation of exported parts, in mm.
lo=-90+p['finger_angle']+p['pad_angle']-p['stop_b'];hi=-90-p['finger_angle']-p['pad_angle']-p['stop_a']
def touch(a):return sum(max(0,(solids[s].rotate([0,0,float(a)]) ^ solids['index']).volume()) for s in ('stop_A','stop_B'))
values=[touch(a) for a in np.linspace(lo,hi,round(hi-lo)*4+1)]
stop=dict(range_deg=[lo,hi],samples=len(values),max_intersection_mm3=max(values),past_by_quarter_deg_mm3=[touch(lo-.25),touch(hi+.25)])
print(stop);assert max(values)<.0001 and min(stop['past_by_quarter_deg_mm3'])>.1
assert math.degrees(math.asin(4.5/p['track']))<p['pad_angle']
# Check the loaded arms against a full solid barrel throughout the specified family.
angles=[]
for d in range(55,86):
    q,dist,beta=geometry(p,d);assert abs(q-t)<p['sweep'];x,y=dist*np.exp(1j*np.radians(beta-t)).real,dist*np.exp(1j*np.radians(beta-t)).imag
    if d in (55,67,72,77,85):angles.append([d,teeth(p,d),round(q,3),round(dist,3)])
    # Frame fixed to the arm: the clamp rotates around the rail. Use a conservative 35 mm handwheel envelope.
    assert dist-d/2>p['wheel']
    barrel=mf.Manifold.cylinder(90,d/2,d/2,120).translate((x,y,-40))
    for name in ['wheel','bezel','index','arm','stator60','carrier100']:
        assert (barrel^solids[name]).volume()<.00001,(d,name)
static=json.loads((root/'result.json').read_text())['check'];assert static['ok'] and all(f['interference_mm3']==0 for f in static['fit'])
out=dict(steps=N,pairs=checks,stops=stop,angles=angles,static_pairs=len(static['fit']),watertight=len(solids))
(root/'verification.json').write_text(json.dumps(out,indent=2));print(angles)
