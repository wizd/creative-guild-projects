"""MIT • Optional gauge for the two retention interfaces. Run via cad run, or standalone."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import PARAMS as defaults,box,through,guide,key
PARAMS=dict(defaults,test_depth=20.,test_width=30.,test_ear=6.)


def build(p):
    c=p['fit']; y=p['guide_y']; lo=p['bridge_z']; hi=p['shelf']; width=p['mast_w']+2*p['collar']
    slot=box(p['peg_w']+2*c,p['peg_d']+2*c,lo-1,hi+1,0,y)
    test=box(p['test_width'],p['test_depth'],lo,hi,0,y,2).cut(slot)
    cy=p['mast_y']+p['pin_y'];th=p['test_ear'];z=p['pin_h']/2+3
    ears=box(width,p['test_depth'],-z,z,0,cy).cut(box(width-2*th,p['test_depth']+2,-z+2,z+1,0,cy)).cut(through(p))
    return dict(socket_test=dict(shape=test,color=p['white'],print_rotate=[-90,0,0]),
                ear_test=dict(shape=ears,color=p['dark']),
                test_key=dict(shape=key(p,width).translate((0,cy,0)),color=p['accent']),
                test_guide=dict(shape=guide(p),color=p['accent'],print_rotate=[0,90,0]))


if __name__=='__main__':
    import sys,json,trimesh as tm,numpy as np
    from pathlib import Path
    from export import write3mf
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
    p=PARAMS.copy()
    if len(sys.argv)>2:p.update(json.loads(Path(sys.argv[2]).read_text()))
    meshes={}
    for n,spec in build(p).items():
        sh=spec['shape'].val();assert sh.isValid();sh.exportStep(str(dest/f'{n}.step'))
        vs,fs=sh.tessellate(.01,.1);g=tm.Trimesh([v.toTuple() for v in vs],fs);assert g.is_volume
        g.apply_transform(tm.transformations.euler_matrix(*np.radians(spec.get('print_rotate',[0,0,0]))))
        g.apply_translation([-g.bounds[:,0].mean(),-g.bounds[:,1].mean(),-g.bounds[0,2]])
        g.export(dest/f'{n}.stl');meshes[n]=g
    write3mf(dest/'fit.3mf',[('Fit',[('socket_test',80,80),('ear_test',110,111),('test_key',110,142),('test_guide',135,80)])],meshes)
