"""Recheck the release STEP solids and make three independent print beds. Run with the release directory as argument."""
from pathlib import Path
import itertools, json, math, sys
import cadquery as cq
import numpy as np
import trimesh as tm

root=Path(sys.argv[1]).resolve()
p=json.loads((root/'src/params.json').read_text())
solids={f.stem:cq.importers.importStep(str(f)).val() for f in sorted((root/'parts').glob('*.step'))}
report={}
for name,s in solids.items():
    m=tm.load(root/'parts'/f'{name}.stl')
    assert s.isValid() and len(s.Solids())==1 and m.is_volume and len(m.split())==1
    assert abs(m.volume/s.Volume()-1)<.002 and abs(m.bounds[0,2])<.001
    assert np.all(m.extents[:2]<=220)
report['step_cm3']={k:round(s.Volume()/1000,4) for k,s in solids.items()}
report['shell_mass_g_at_1.24']=round(sum(report['step_cm3'].values())*1.24,2)
report['static_pairs_mm3']={a+' / '+b:round(solids[a].intersect(solids[b]).Volume(),6) for a,b in itertools.combinations(solids,2)}
assert max(report['static_pairs_mm3'].values())<.0001
assembly=cq.Assembly(name='VoiceCanvas')
for name,s in solids.items(): assembly.add(s,name=name)
assembly.export(str(root/'assembly.step'))
# Front-view X, depth Y, height Z. These are keep-out gauges, not printable parts.
def block(x,z,w,h,a,b):
    return cq.Workplane('XY').box(w,b-a,h).translate((x,(a+b)/2,z)).val()

def rod(x,z,d,a,b):
    return cq.Solid.makeCylinder(d/2,b-a,(x,a,z),(0,1,0))

D=p['depth']; C=D-p['cover']; A=D-p['axle_inset']; H=p['pivot']
G=p['lip']+2*p['glue']+p['mat_t']; P=p['pcb_seat']; S=P-p['pcb_t']; W=p['pcb_w']; T=p['pcb_h']; X=p['pcb_x']
board=block(X,0,W,T,S,P)
for sx,sy in itertools.product((-1,1),repeat=2):
    board=board.cut(rod(X+sx*(W/2-p['pcb_offset']),sy*(T/2-p['pcb_offset']),2.9,S-1,P+1))
xs=p['btn_x']; z=-p['height']/2+p['wall']+p['travel']+p['flange_t']+p['sw_gap']; b=p['io_d']
ref={'Display':block(0,0,p['screen_w'],p['screen_h'],G,G+p['screen_t']),
     'PCB':board, 'ComponentArea':block(X,0,W-16,T-16,S-3.3,S),
     'Pouch':block(p['bat_x'],p['bat_z'],p['bat_w'],p['bat_h'],C-p['glue']-p['bat_t'],C-p['glue']),
     'TypeC':block(99,0,8,9,p['usb_d']-1.5,p['usb_d']+1.5),
     'Mic':block(p['mic_x'],-71,16,6,7,12.6),
     'Switch':block(xs,z+(p['sw_nose']+p['sw_face'])/2,6,p['sw_face']-p['sw_nose'],b-3,b+3),
     'Plunger':block(xs,z+p['sw_nose']/2,3,p['sw_nose'],b-1.5,b+1.5),
     'Axle':cq.Solid.makeCylinder(p['pin']/2,p['pin_length'],(-p['pin_length']/2,A,H),(1,0,0)),
     'LegMagnet':rod(0,p['magnet_z'],6,A,A+1),'FixedMagnet':rod(0,p['magnet_z'],6,C-p['glue']-1,C-p['glue'])}
for sx,sy in itertools.product((-1,1),repeat=2):
    ref[f'BoardScrew_{sx}_{sy}']=rod(X+sx*(W/2-p['pcb_offset']),sy*(T/2-p['pcb_offset']),4.9,S-1.5,S)
inter={}
for name,gauge in ref.items():
    for k,s in solids.items():
        v=gauge.intersect(s).Volume()
        if v>1e-5: inter[name+'/'+k]=v
for a,bn in itertools.combinations(ref,2):
    v=ref[a].intersect(ref[bn]).Volume()
    if v>1e-5: inter[a+'/'+bn]=v
report['gauges']=list(ref); report['gauge_clashes_mm3']=inter
print('Gauge clashes',inter,flush=True)
assert not inter
# Wall screw head and shank move from the entry to the seated end, per orientation.
vol=[]
for x,z,dx,dz in [(0,p['key_z'],0,1),(p['key_x'],0,-1,0)]:
    for u in np.linspace(0,p['key_run'],10):
        head=rod(x+u*dx,z+u*dz,7,C-2.8,C-.3).fuse(rod(x+u*dx,z+u*dz,3.5,C-.3,D+1))
        for k in ('Back','Bridge','Gallery'):
            vol.append(head.intersect(solids[k]).Volume())
        for k in ('Display','Pouch','PCB'): vol.append(head.intersect(ref[k]).Volume())
report['wall_head_worst_mm3']=round(max(vol),6)
assert max(vol)<1e-4
# Positive X rotation sends the lower end toward the back in CadQuery coordinates.
axis=((0,A,H),(1,A,H))
def swing(angle): return solids['Easel'].rotate(*axis,angle)
angles=np.linspace(0,p['angle'],41)
report['swing_mm3']={str(a):round(sum(swing(a).intersect(solids[k]).Volume() for k in ['Back','Bridge']),6) for a in angles}
report['overtravel_plus_1_mm3']=round(swing(p['angle']+1).intersect(solids['Bridge']).Volume(),5)
assert max(report['swing_mm3'].values())<1e-4 and report['overtravel_plus_1_mm3']>0
report['cap_clash_mm3']=max(solids['Talk'].translate((0,0,i)).intersect(solids['Gallery']).Volume() for i in np.arange(-p['travel'],.61,.05))
assert report['cap_clash_mm3']<1e-4
# Support points are computed from tessellated surfaces, including the cover bevel.
def verts(s): return np.array([v.toTuple() for v in s.tessellate(.02)[0]])[:,1:]
f=np.vstack([verts(solids[k]) for k in ['Back','Gallery','Talk']]); leg=verts(swing(p['angle']))
lo,hi=0,math.pi/3
for _ in range(40):
    a=(lo+hi)/2; n=np.array([-math.sin(a),math.cos(a)])
    if (f@n).min()<(leg@n).min():lo=a
    else:hi=a
l=np.array([math.cos(a),math.sin(a)])
report['lean_deg']=round(math.degrees(a),3)
report['base_span_mm']=round(float((leg[ (leg@n).argmin()]-f[(f@n).argmin()])@l),3)
report['table_key_clearance_mm']=round(float((verts(solids['Talk'])@n).min()-(f@n).min()),3)
report['support_height_delta_mm']=round(float(abs((leg@n).min()-(f@n).min())),6)
print({k:v for k,v in report.items() if k!='swing_mm3'},flush=True)
(root/'checks/verification.json').write_text(json.dumps(report,indent=2)+'\n')
# Independent 220 mm beds avoid relying on a slicer-specific multi-plate extension.
for n,plan in enumerate([{'Gallery':(110,110),'Easel':(110,110),'Talk':(65,110)},
                         {'Passepartout':(110,110)},
                         {'Back':(110,85),'Bridge':(110,190),'SwitchSeat':(185,190)}],1):
    scene=tm.Scene()
    for k,(x,y) in plan.items():
        mesh=tm.load(root/'parts'/f'{k}.stl')
        if k=='Bridge': mesh.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[0,0,1]))
        cx,cy,_=mesh.bounds.mean(axis=0)
        mesh.apply_translation((x-cx,y-cy,0)); scene.add_geometry(mesh,node_name=k,geom_name=k)
    path=root/'plates'/f'{n:02d}.3mf'; scene.export(path)
    loaded=tm.load(path); assert len(loaded.geometry)==len(plan)
    assert np.all(loaded.bounds[0,:2]>=3.9) and np.all(loaded.bounds[1,:2]<=216.1)
    for a,bn in itertools.combinations(loaded.dump(),2):
        assert tm.boolean.intersection([a,bn],engine='manifold').is_empty
    print(path.name,loaded.bounds.round(3))
