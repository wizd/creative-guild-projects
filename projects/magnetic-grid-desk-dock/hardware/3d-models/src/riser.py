"""Optional watch spacer. Use alone on the watch seat, with thin removable adhesive. MIT."""
from pathlib import Path
import runpy
import cadquery as cq

grid=runpy.run_path(str(Path(__file__).with_name('griddock.py')))
PARAMS=dict(grid['PARAMS'],inner_d=18.,charger_t=5.,proud=2.,riser_gap=0.25)


def build(p):
    dia=p['watch_d']+2*p['clearance']-2*p['riser_gap']
    height=p['tray_h']-p['tray_floor']+p['watch_depth']-p['charger_t']+p['proud']
    assert (dia-p['inner_d'])/2>=p['wall'] and height>=p['wall']
    ring=cq.Workplane('XY').circle(dia/2).circle(p['inner_d']/2).extrude(height)
    ring=ring.cut(grid['rect'](p['cord_w']+2*p['clearance'],dia,height+2,y=dia/2,z=-1))
    ring=ring.edges('|Z').fillet(2*p['edge']).faces('>Z').edges().fillet(p['edge'])
    ring=ring.faces('<Z').edges().chamfer(p['bed_edge'])
    return {'J_riser':dict(shape=ring,color=p['teal'])}

if __name__=='__main__':
    import argparse
    import trimesh as tm
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path('watch'))
    args=parser.parse_args();args.out.mkdir(exist_ok=True,parents=True)
    body=build(PARAMS)['J_riser']['shape'].val()
    cq.exporters.export(body,str(args.out/'J_riser.step'))
    pts,tris=body.tessellate(.01,.1);m=tm.Trimesh([p.toTuple() for p in pts],tris)
    m.export(args.out/'J_riser.stl');m.apply_translation([128,128,0]);tm.Scene(m).export(args.out/'J_riser.3mf')
