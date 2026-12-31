"""Short, unmodified sections of the production guide and saddle for fit testing."""
import model as M
PARAMS={**M.PARAMS,'sample_teeth':12,'sample_width':16.,'sample_x':-48.}

def build(p):
    pitch,beta,radius,angle=M.transmission(p)
    cy=-p['half']-p['ded']*p['mn']-radius
    length=pitch*p['sample_teeth']; width=p['sample_width']; x=p['sample_x']
    assert abs(x)+length/2 < p['length']/2-p['key_len'] and abs(x)-length/2>p['bush']/2
    rail=M.rail_body(p).intersect(M.box(x,0,-1,length,p['half']*3,p['rail_top']+2)).translate((-x,0,0))
    slide=M.saddle(p,cy)[0].intersect(M.box(0,0,0,width,p['skirt']*2,p['deck']))
    return {'guide_sample':M.part(rail,M.NAVY),'fit_sample':M.part(slide,M.TEAL,(0,90,0))}

if __name__=='__main__':
    import argparse, json
    from pathlib import Path
    import release
    import trimesh as tm, numpy as np, cadquery as cq
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--params',type=Path);args=parser.parse_args()
    p=PARAMS.copy()
    if args.params:p.update(json.loads(args.params.read_text()))
    folder=args.out/'parts';folder.mkdir(parents=True,exist_ok=True)
    scene=tm.Scene()
    for i,(name,spec) in enumerate(build(p).items()):
        m=release.mesh(spec['shape']);m.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate'])))
        x,y,z=m.bounds.mean(axis=0);m.apply_translation([-x,-y,-m.bounds[0,2]])
        assert m.is_volume and m.body_count==1
        m.export(str(folder/(name+'.stl')));cq.exporters.export(spec['shape'],str(folder/(name+'.step')))
        m.apply_translation([55+65*i,53,0]);scene.add_geometry(m,node_name=name,geom_name=name)
    scene.export(str(args.out/'fit.3mf'))
