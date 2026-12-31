"""Sample installation paths at 0.25 mm spacing. MIT 2026 Creative Guild Contributors."""
import json,sys
from pathlib import Path
from model import build
from package_air import references,mesh,to_man
import manifold3d as mf

def fit(p):
    p=dict(p,mark=0)
    part={k:to_man(mesh(v['shape'])) for k,v in build(p).items()}
    for n,s,_ in references(p):part[n]=to_man(mesh(s))
    def group(*keys):return mf.Manifold.compose([part[k] for k in keys])
    pcb=group('PCB','type_c','tongue','socket_back','switch','hood','pins','led_0','led_1','led_2')
    free=group('tray','magnet_1','magnet_-1')
    top=group('cover','key','power','wifi','trigger')
    plug=group('IDC10','cable_clip',*[f'wire_{i:02}' for i in range(10)])
    def sample(move,fixed,vec,n):
        a=[abs((move.translate(tuple(i*d for d in vec))^fixed).volume()) for i in range(n+1)]
        return dict(step_xyz_mm=vec,poses=n+1,worst_mm3=round(max(a),6))
    data={
        'pcb_down_to_tray':sample(pcb,free,(0,0,.25),60),
        'loaded_cover_to_pcb':sample(top,pcb,(0,0,.25),60),
        'plug_to_unit':sample(plug,mf.Manifold.compose([top,pcb,free]),(0,-.25,0),44),
        'key_to_switch_first_contact':sample(part['key'],mf.Manifold.compose([part['cover'],pcb]),(0,0,-.025),6),
        'rigid_snap_without_deflection':sample(top,free,(0,0,.25),60)}
    center=(p['jack_x'],0,p['pcb_z']+p['pcb_t']+p['jack_h']/2)
    flipped=part['IDC10'].translate(tuple(-i for i in center)).rotate((0,180,0)).translate(center)
    data['reversed_plug_blocked_mm3']=round((flipped^part['hood']).volume(),5)
    data['method']='Rigid poses sampled from seated position outward, except key. Blank cap. Positive collision expected for rigid snaps and inverted key only. No deflection simulation.'
    return data
if __name__=='__main__':
    folder=Path(sys.argv[1]);report=fit(json.loads((folder/'src/params.json').read_text()))
    print(report);(folder/'checks/paths.json').write_text(json.dumps(report,indent=2))
