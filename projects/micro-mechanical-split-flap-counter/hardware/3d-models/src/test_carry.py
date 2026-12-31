"""Prescribed two-stage rollovers on the unpainted raw assembly. No elastic or torque model."""
from pathlib import Path
import json, sys, math
import manifold3d as mf
import numpy as np
import trimesh as tm

root = Path(sys.argv[1])
p = json.loads((root / 'params.json').read_text())
scene = tm.load(root / 'assembly.glb', process=False)
raw = {}
for name, mesh in scene.geometry.items():
    if name.endswith(('_wheel', '_stud', '_index')) or name.startswith(('transfer_', 'tower_')):
        mesh.apply_transform(tm.transformations.rotation_matrix(math.pi/2, [1,0,0]))
        m = mf.Manifold(mf.Mesh(mesh.vertices.astype('f'), mesh.faces.astype('uint32')))
        assert m.status() == mf.Error.NoError and m.volume() > 0, name
        raw[name] = m

def about_x(name, a):
    y = p['axis_y'] + (p['carry_dist'] if name.startswith('transfer_') else 0.)
    z = p['axis_z']
    return raw[name].translate((0,-y,-z)).rotate((a,0,0)).translate((0,y,z))

def sweep(delta):
    # Ideal star motion clipped to one slot pitch, measured from the start of the 9 -> 0 stroke.
    a = math.radians(delta - 18.)
    offset = math.atan2(p['drive_r']*math.sin(a), p['carry_dist']-p['drive_r']*math.cos(a))
    return float(np.clip(36 + math.degrees(offset), 0., 72.))

def overlap(a,b):
    return max(0., (a ^ b).volume())

result = {'assumptions':'Rigid bodies on slot-centre paths. Locking a star is a geometric engagement control only.',
          'reference':p['readout'], 'samples_per_case':145, 'cases':{}}
for initial in ('099','999'):
    start = {k:((int(n)-int(d))%10)*36 for k,n,d in zip('HTU',initial,str(p['readout']).zfill(3))}
    worst = {}
    blocked = [0.,0.]
    for step in np.linspace(0,36,145):
        star_1 = sweep(step)
        star_0 = sweep(star_1/2)
        angles = {'U':start['U']+step, 'T':start['T']+star_1/2, 'H':start['H']+star_0/2}
        for ix, lower, higher, travel in [(1,'U','T',star_1),(0,'T','H',star_0)]:
            train = 'transfer_'+str(ix)
            phi = -2*start[higher]
            cam = about_x(train,phi-travel)
            pin = about_x(lower+'_stud',angles[lower])
            gear = about_x(higher+'_wheel',angles[higher])
            rim = about_x(lower+'_index',angles[lower])
            post = raw['tower_'+str(ix)]
            for key, a, b in [('drive_pin_vs_train',pin,cam),('spur_mesh',gear,cam),('index_vs_train',rim,cam),
                              ('train_vs_post',cam,post),('drive_pin_vs_post',pin,post),('gear_vs_post',gear,post)]:
                label = lower+'_'+key
                worst[label] = max(worst.get(label,0.),overlap(a,b))
            blocked[ix] = max(blocked[ix],overlap(pin,about_x(train,phi)))
    result['cases'][initial] = {'end':'100' if initial=='099' else '000',
        'travel_deg':{k:float(angles[k]-start[k]) for k in 'HTU'},
        'max_overlap_mm3':{k:round(v,6) for k,v in worst.items()},
        'locked_star_control_mm3':{'T_to_H':round(blocked[0],5),'U_to_T':round(blocked[1],5)}}
    print(initial, result['cases'][initial],flush=True)
    assert max(worst.values()) < .01 and min(blocked) > .01
(root/'carry.json').write_text(json.dumps(result,indent=2))
