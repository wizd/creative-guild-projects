"""Optional short dry-fit pair cut from the actual centre lane. MIT."""
import runpy
from pathlib import Path
import cadquery as cq

grid = runpy.run_path(str(Path(__file__).with_name('griddock.py')))
PARAMS = dict(grid['PARAMS'], coupon_length=19., coupon_width=43., coupon_floor=6.)


def build(p):
    dock=grid['build'](p)
    z=p['rail_height']-p['groove_depth']-p['coupon_floor']
    centre=p['lane_y']+(p['latch_y']+p['snap_y'])/2
    clip=grid['rect'](p['coupon_width'],p['coupon_length'],p['rail_height']+p['deck']+1,y=centre,z=z)
    result={}
    for name,code in [('test_track','A_rail'),('test_key','B3_slide')]:
        piece=dock[code]['shape'].intersect(clip).translate((0,-centre,-z))
        result[name]=dict(shape=piece,color=dock[code]['color'])
    return result

if __name__=='__main__':
    import argparse
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from export import three_mf,tm
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=Path('test'))
    args=parser.parse_args();args.out.mkdir(exist_ok=True,parents=True)
    parts={}
    for name,obj in build(PARAMS).items():
        body=obj['shape'].val();cq.exporters.export(body,str(args.out/f'{name}.step'))
        pts,tris=body.tessellate(.01,.1);m=tm.Trimesh([p.toTuple() for p in pts],tris)
        m.apply_translation([0,0,-m.bounds[0,2]]);assert m.is_volume
        m.export(args.out/f'{name}.stl');parts[name]=(name,m)
    three_mf(args.out/'test.3mf',[('test',[('test_track',102,128),('test_key',152,128)])],parts)
