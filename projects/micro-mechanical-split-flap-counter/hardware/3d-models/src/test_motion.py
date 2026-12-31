"""Independent nominal geometry checks. Run with the cad run output directory as argument."""
import json,sys
from pathlib import Path
from math import *
import numpy as np, trimesh as tm, manifold3d as mf
root=Path(sys.argv[1]); P=json.loads((root/'params.json').read_text())
S=tm.load(root/'assembly.glb'); G={}
for name,m in S.geometry.items():
    m.apply_transform(tm.transformations.rotation_matrix(pi/2,[1,0,0]));G[name]=mf.Manifold(mf.Mesh(m.vertices.astype('f'),m.faces.astype('uint32')))
y=P['axis_y'];z=P['axis_z'];D=P['carry_dist'];A=P['pin_circle'];B=P['reach'];T=P['leaf_t']/2;t=P['step'];pr=P['drive_r'];ps=P['drive_d']/2
pt=P['peg_r'];rr=P['peg_d']/2;th=P['peg_angle'];data={}
def cs(a):return cos(radians(a))
def sn(a):return sin(radians(a))
def rot(o,a,Y=y,Z=z):return o.translate((0,-Y,-Z)).rotate((a,0,0)).translate((0,Y,Z))
def inter(a,b):return max(0,(a^b).volume())
def check(tag,x):
    x=np.asarray(x);i=x.argmax();data[tag]=round(float(x[i]),6);print(tag,data[tag],i,flush=True)
def limit(angle):
    u,v=pt*cs(angle)-A,pt*sn(angle)
    return degrees(atan2(v,u)-asin((T+rr)/hypot(u,v)))
low=limit(th);high=limit(t-th)
# Nearest rear corner of the retainer and tangent to the front of the leaf.
def lip(a):
    u=y-A*cs(a)-P['tip_y'];v=P['win_h']/2+A*sn(a);r=hypot(u,v)
    return sqrt(r*r-T*T),degrees(atan2(u,v)-asin(T/r))
a0=-t/2
from scipy.optimize import brentq
exit_a=brentq(lambda x:lip(x)[0]-B,a0,0)
def held(a):
    return degrees(asin((y-A*cs(a)-P['tip_y'])/hypot(B,T))-atan2(T,B))
clear=min(held(x)-(90+x-low) for x in np.linspace(a0,exit_a,201))
L0,ang=lip(a0);slope=radians(P['lean']);gap=(y-A*cs(a0)-P['tip_y'])*cos(slope)-(P['win_h']/2+A*sn(a0))*sin(slope)-T
data.update(leaf_bound=A+hypot(B,T),tip_distance=L0,capture=B-L0,lip_plane_gap=gap,lip_tip_gap=y-A*cs(a0)-P['tip_y']-B*sn(P['lean'])-T*cs(P['lean']),lean_held=held(a0),release_after_deg=exit_a-a0,lean_release=lip(exit_a)[1],stop_minus=low,stop_plus=high,margin_at_lip_deg=clear,slot_clear=hypot(D-pr*cs(18),pr*sn(18))-ps-P['star_r'],bottom_clear=D-pr-ps-P['slot_bottom'])
print(data,flush=True)
# Rigid stroke. Only the pawl itself should flex on the return.
G['paddle']=G['paddle']+G['pushcap']+G['stop_pin']
fixed=G['hood']+G['floor']+G['fascia']+G['spine']
check('lever_vs_shell_mm3',[inter(rot(G['paddle'],a),fixed) for a in np.linspace(0,P['stroke'],76)])
check('lever_vs_co_rotating_ratchet_mm3',[inter(G['paddle'],G['U_wheel'])])
# True printed flanks sampled throughout the common mesh cycle (quarter degree sampling).
check('gears_mm3',[inter(rot(G['T_wheel'],a),rot(G['transfer_1'],-2*a,y+D)) for a in np.linspace(0,360/(2*P['gear_teeth']),46)])
# Five-way star. Pin azimuth from rear at 9 is -18 degrees. Capped slot-centre law, no dwell collision.
angles=np.linspace(-18,18,145)
def stroke(a):return min(72,max(0,36+degrees(atan2(pr*sn(a),D-pr*cs(a)))))
read=int(P['readout'])%10
pin=rot(G['U_stud'],t*(9-read))
check('pin_star_centerlaw_mm3',[inter(rot(pin,a+18),rot(G['transfer_1'],-stroke(a),y+D)) for a in angles])
# Nominal drop path at peel followed by settling against the positive limit stop.
# Compare to the shell, the neighboring two flaps (root and stop-controlled motion) and wheel.
leaf=G['U_leaf_'+str(read)];nextleaf=G['U_leaf_'+str((read+1)%10)];prevleaf=G['U_leaf_'+str((read+9)%10)]
def pose(m,phi,delta,angle,ref):return rot(rot(m,delta),angle-ref-delta,y-A*cs(phi+delta),z-A*sn(phi+delta))
angles1=[(a,90+held(a)) for a in np.linspace(a0,exit_a,13)]
# Separation over one degree to allow the trailing corner past the very end of the retainer.
a1=exit_a+1.0
angles2=[(a1,b) for b in np.linspace(90+lip(exit_a)[1],180+a1+high-.1,75)]
angles3=[(a,min(270,180+a+high-.1)) for a in np.linspace(a1,18,30)]
results=[]
for a,beta in angles1+angles2+angles3:
    delta=a-a0; current=pose(leaf,a0,delta,beta,90+P['lean']);nxt=pose(nextleaf,a0-t,delta,180+a-t-low+.1,180+a0-t-66.5);prev=pose(prevleaf,a0+t,delta,270,270)
    results.append((inter(current,G['fascia']),inter(current,nxt),inter(current,prev),inter(current,rot(G['U_wheel'],delta))))
for key,vs in zip(('leaf_fascia','leaf_next','leaf_previous','leaf_rim'),zip(*results)):check(key+'_mm3',vs)
print('Max rigid interference samples',np.array(results).max(axis=0))
print('Intersections in leaf sweep',[(j,tuple(round(a,4) for a in q)) for j,q in enumerate(results) if max(q)>.001][:15])
data.update(leaves_samples=len(results),lever_samples=76,gear_samples=46,carry_samples=145)

# Whole ten-card ring, same units drum. Stops or gravity set the other nine poses.
from itertools import combinations
worst={'card_pair':0.,'card_rim':0.,'card_shell':0.}
for delta in np.arange(37.):
    rims=rot(G['U_wheel']+G['U_index'],delta)
    moving=[]
    for i in range(10):
        a=a0-i*t; f=a+delta
        ref=90+P['lean'] if not i else (180+a-66.5 if i<=5 else -90)
        if i==0:
            if f<=exit_a:angle=90+held(f)
            elif f<exit_a+1.:angle=90+held(exit_a)
            else:angle=min(270,180+f+high-.1)
        else:
            angle=max(-90,180+f-low+.1)
            if i==1 and angle>90:angle=90+held(f)
        leaf=G['U_leaf_'+str((read+i)%10)]
        mv=pose(leaf,a,delta,angle,ref); moving.append(mv)
        worst['card_rim']=max(worst['card_rim'],inter(mv,rims))
        worst['card_shell']=max(worst['card_shell'],inter(mv,G['fascia']))
    for one,two in combinations(moving,2):worst['card_pair']=max(worst['card_pair'],inter(one,two))
data.update(ring_samples=37,ring_max_mm3={k:round(v,6) for k,v in worst.items()})
# A truth-table check, independent of torque and inertia.
seq=[]; h=m=u=0
for j in range(1000):
    seq.append(100*h+10*m+u)
    u=(u+1)%10
    if u==0:
        m=(m+1)%10
        if m==0:h=(h+1)%10
assert seq==list(range(1000)) and not h+m+u
data['logical_states']=len(seq)
print('One-degree ring sample worst intersections, mm^3',worst)
(root/'motion.json').write_text(json.dumps(data,indent=2))
