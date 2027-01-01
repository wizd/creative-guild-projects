"""MIT • Numerical checks on the STEP solids at assembly coordinates. Usage: python src/verify.py build"""
import sys, json, itertools, math
from pathlib import Path
import numpy as np
import cadquery as cq
from model import PARAMS, box

root=Path(sys.argv[1] if len(sys.argv)>1 else 'build'); p=PARAMS.copy()
for path in (root/'src'/'params.json',root/'params.json'):
    if path.exists(): p.update(json.loads(path.read_text()))
parts={f.stem:cq.importers.importStep(str(f)).val() for f in sorted((root/'parts').glob('*.step'))}
assert len(parts)==14
for name,m in parts.items(): assert m.isValid() and len(m.Solids())==1, name

def overlap(a,b):
    return sum(abs(s.Volume()) for s in a.intersect(b).Solids())

pairs={a+' / '+b:overlap(parts[a],parts[b]) for a,b in itertools.combinations(parts,2)}
print('STEP pairs',len(pairs),'maximum mm3',max(pairs.values()),flush=True)
assert max(pairs.values())<1e-5
# Complete swept rectangular envelope, including the projecting handle inside the drawer width.
back=-p['depth']/2+p['drawer_d']; front=-p['depth']/2-p['grip_projection']-p['drawer_d']
sweep=box(p['drawer_w'],back-front,p['floor'],p['rim']-p['drawer_clear'],0,(front+back)/2).val()
checks={'drawer_full_sweep':sum(overlap(sweep,b) for a,b in parts.items() if a!='drawer')}

def test(name,solid,targets):
    if isinstance(solid,cq.Workplane):solid=solid.val()
    checks[name]=sum(overlap(solid,parts[n]) for n in targets)

test('hub_80x26x17',box(80,26,4,21,0,75),['deck','chassis','column_A'])
test('ballast_pair',box(56,34,3,24,32,-27).union(box(56,34,3,24,-32,-27)),['deck','chassis','column_A'])
for i in range(4):
    test('card_'+str(i),box(21,31,5.5,9.5,(i-1.5)*(p['drawer_w']-p['bin_wall'])/4,(-p['depth']+p['drawer_d'])/2),['drawer','deck'])
for i,tag in enumerate('AB'):
    # Barrel axis is +Y tilted toward +Z. The short magnetic nose protrudes 2 mm.
    L=p['head_len']/2; shoulder=-L+p['guide_lip']+.1
    head=cq.Workplane('XZ',origin=(0,shoulder,0)).circle(p['head_d']/2).extrude(shoulder-L)
    tip=cq.Workplane('XZ',origin=(0,-L-2,0)).circle(p['nose_d']/2).extrude(-p['guide_lip']-2.5)
    fit=head.union(tip).rotate((0,0,0),(1,0,0),p['head_angle']+i*p['upper_da']).translate((0,p['guide_y']+p['head_shift']+i*p['upper_dy'],p['low']+i*p['pitch']+p['head_z']+i*p['upper_dz']))
    test('plug_'+tag,fit,['guide_'+tag,'column_'+tag,'cradle_'+tag])
    test('wire_lane_'+tag,box(4,4,13,p['low']+p['pitch']*i+19,5-10*i,22),[k for k in parts if k.startswith(('column','lock','cradle'))])
print('envelopes mm3',checks,flush=True)
assert max(checks.values())<1e-5
# Uniform per-part effective density proxy. Solid fraction reflects thin shells, walls and infill.
weights={}; bodies=[]
for name,s in parts.items():
    mat,frac=next((v for k,v in [('chassis',(1.24,.84)),('deck',(1.27,.60)),('drawer',(1.24,.92)),('column',(1.24,.84)),('cradle',(1.24,.48)),('arch',(1.24,.50))] if name.startswith(k)),(1.27,1.))
    g=mat*frac*s.Volume()/1000; center=np.array(s.Center().toTuple()); bodies.append((g,center))
    weights[name]=dict(g=g,center=center.tolist(),fraction=frac,density=mat)
# Use an inscribed support rectangle. The four corners are inside the chamfered floor outline.
support=np.array([p['width']/2-20,p['depth']/2-15]); base_g=sum(m for m,_ in bodies)
cases=[]
for ballast,lower,upper,phones,draw in itertools.product([0,250],[0,300],[0,300],[0,400],[0,40]):
    # Lateral offsets are all to the same side to challenge the right edge.
    extra=[(ballast,[0,-27,13]),(lower,[15,-65,p['low']+4]),(upper,[15,-65,p['low']+p['pitch']+4]),(phones,[20,85,p['crown']-95])]
    total=base_g+sum(m for m,_ in extra)
    cg=(sum(m*np.array(l) for m,l in bodies+extra)-[0,draw*weights['drawer']['g'],0])/total
    margin=min(support-abs(cg[:2])); moment=margin*total*9.81e-6
    cases.append(dict(ballast_g=ballast,lower_g=lower,upper_g=upper,headset_g=phones,drawer_open_mm=draw,total_g=total,cg_mm=cg.tolist(),edge_mm=margin,tilt_deg=math.degrees(math.atan2(margin,cg[2])),restoring_Nm=moment,top_force_N=moment*1000/p['crown']))
assert all(c['edge_mm']>0 for c in cases)
print('mass',base_g,'cases',len(cases))
for c in [cases[0],cases[-2],min(cases,key=lambda c:c['tilt_deg']),min(cases,key=lambda c:c['edge_mm']),min(cases,key=lambda c:c['top_force_N'])]:print(c)
(root/'checks').mkdir(exist_ok=True)
(root/'checks'/'engineering.json').write_text(json.dumps(dict(step_pairs_mm3=pairs,envelope_overlap_mm3=checks,support_half_mm=support.tolist(),estimated_parts=weights,cases=cases),indent=2))
