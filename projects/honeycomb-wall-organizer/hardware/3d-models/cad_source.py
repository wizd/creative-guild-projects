"""Hive 60 | Maker Guild | MIT. Dimensions in mm.
Constructed back down in XY, then set upright for the wall assembly.
"""
from math import sqrt, hypot
import cadquery as cq
from OCP.BRepFilletAPI import BRepFilletAPI_MakeChamfer

PARAMS = dict(
    hex_inner_radius=30., depth=50., wall_thickness=2., snap_clearance=.25,
    divider_count=0, layout='trio', back=2.,
    rail_height=2.9, rail_length=21., rail_offset=6.85, rail_half_neck=2.,
    rail_round=.52, lead=.34, corner=3.8, rim=.65, foot_chamfer=.28, foot_height=.40,
    pad_chamfer=.85, scoop_blend=4., shelf_round=.62,
    rail_slope=.55, rail_half_pad=6.5,
    hole_pitch=24., hole_diameter=4.5, countersink_diameter=9.2,
    mount_height=2.6, pad_radius=7., hole_level=.68,
    shelf_thickness=2., shelf_recess=3., scoop_half_width=15., scoop_depth=6.,
    coupon_width=28., coupon_length=9., overlap=.65)
COLORS = ('#247B78', '#E6AB53', '#99CABB')
O, X, Z = (0,0,0), (1,0,0), (0,0,1)


def hexagon(r, height, z=0.):
    return cq.Workplane('XY',origin=(0,0,z)).polygon(6,4*r/sqrt(3)).extrude(height).val()


def pitch(p):
    return 2*(p['hex_inner_radius']+p['wall_thickness'])+p['rail_height']+p['snap_clearance']


def tracks(p, length):
    # Local y is outward. A 180 degree turn exchanges tongue and socket.
    h, c, m = p['rail_height'], p['snap_clearance'], p['rail_slope']
    u, n, a = p['rail_offset'], p['rail_half_neck'], p['rail_half_pad']
    foot = -p['overlap']
    def tongue(y):
        return n+m*y
    def socket(y):
        return tongue(h+c-y) + c*hypot(1,m)  # true offset perpendicular to flank
    def rail(interval):
        lo, hi = interval(foot)
        left, right = interval(h)
        points = [(lo,foot),(hi,foot),(right,h),(left,h)]
        block = cq.Workplane('XY').polyline(points).close().extrude(length)
        return (block.edges('|Z and >Y').fillet(p['rail_round'])
                .faces('>Z').edges().chamfer(p['lead']).val())
    return [rail(lambda y:(-u-tongue(y), -u+tongue(y))),
            rail(lambda y:(u-a, u-socket(y))), rail(lambda y:(u+socket(y), u+a))]


def mounting(p):
    b, ht, r = p['back'], p['mount_height'], p['pad_radius']
    hole, mouth = p['hole_diameter']/2, p['countersink_diameter']/2
    pad = cq.Solid.makeCylinder(r, ht+p['overlap'], (0,0,b-p['overlap']))
    pad = cq.Workplane(obj=pad).edges('>Z').chamfer(p['pad_chamfer']).val()
    z = b+ht-(mouth-hole)
    e = p['overlap']
    bore = cq.Solid.makeCylinder(hole, b+ht+2*e, (0,0,-e))
    sink = cq.Solid.makeCone(hole, mouth+e, mouth-hole+e, (0,0,z))
    return pad, bore.fuse(sink)


def foot(solid, p):
    # Refer every asymmetric chamfer to the same planar face, including the rails.
    face = cq.Workplane(obj=solid).faces('<Z').val()
    builder = BRepFilletAPI_MakeChamfer(solid.wrapped)
    for edge in face.Edges():
        builder.Add(p['foot_chamfer'],p['foot_height'],edge.wrapped,face.wrapped)
    return cq.Shape.cast(builder.Shape())


def validate(p):
    r, t, c = p['hex_inner_radius'], p['wall_thickness'], p['snap_clearance']
    if p['divider_count'] not in (0,1,2) or type(p['divider_count']) is not int:
        raise ValueError('divider_count = 0, 1 or 2 (number of shelves)')
    if not (.12 <= c <= .40) or t < 1.6 or p['back'] < 1.6:
        raise ValueError('Use .12 to .40 clearance, wall and back >= 1.6 mm')
    if p['rail_offset']+p['rail_half_pad'] >= (r-p['corner'])/sqrt(3):
        raise ValueError('Insufficient straight length for rails: increase hex_inner_radius')
    if p['depth'] <= max(p['rail_length'],p['scoop_depth']+p['shelf_recess']+p['shelf_thickness']):
        raise ValueError('Increase depth or shorten rails and shelves')
    y = r*p['hole_level']
    if min(r-y,r-(sqrt(3)*p['hole_pitch']/4 + y/2)) <= p['pad_radius']:
        raise ValueError('Mounting pads would reach a side wall')
    if (p['layout']=='trio' or p['divider_count']==2) and y-p['pad_radius'] <= (r+2*p['shelf_thickness'])/3:
        raise ValueError('Increase top compartment clearance around screw pads')


def base(p):
    r, t = p['hex_inner_radius'], p['wall_thickness']
    b, d = p['back'], p['depth']
    outer = cq.Workplane(obj=hexagon(r+t,d+b)).edges('|Z').fillet(p['corner']+t)
    cavity = cq.Workplane(obj=hexagon(r, d+p['overlap'], b)).edges('|Z').fillet(p['corner'])
    shell = outer.cut(cavity).faces('>Z').edges().fillet(p['rim']).val()
    row = tracks(p, p['rail_length'])
    ribs = [s.translate((0,r+t,0)).rotate(O,Z,angle) for s in row for angle in range(0,360,60)]
    pad, bore = mounting(p)
    centers = [(sign*p['hole_pitch']/2, r*p['hole_level'], 0) for sign in (-1,1)]
    shell = shell.fuse(*ribs, *(pad.translate(v) for v in centers))
    shell = foot(shell.clean(),p)
    return shell.cut(*(bore.translate(v) for v in centers)).clean()


def shelves(p, count):
    r, b, t = p['hex_inner_radius'], p['back'], p['shelf_thickness']
    span = 4*r/sqrt(3)
    end = b+p['depth']-p['shelf_recess']
    e = p['overlap']
    panel = cq.Solid.makeBox(span, t, end-b+e, (-span/2,-t/2,b-e))
    w, h = p['scoop_half_width'], p['scoop_depth']
    radius = (w*w+h*h)/(2*h)
    scoop = cq.Solid.makeCylinder(radius, t+2*e, (0,-t/2-e,end+radius-h), (0,1,0))
    panel = panel.cut(scoop)
    shoulders = [edge for edge in panel.Edges() if abs(edge.Center().z-end)<1e-5
                 and abs(abs(edge.Center().x)-w)<1e-5]
    panel = panel.Solids()[0].fillet(p['scoop_blend'],shoulders)
    rims = [edge for edge in panel.Edges() if edge.geomType()=='CIRCLE' and edge.Center().z<end-h/2]
    panel = panel.fillet(p['shelf_round'],rims)
    clip = hexagon(r+e, end+e)
    step = (2*r+t)/(count+1)
    return [panel.translate((0, (i-(count-1)/2)*step, 0)).intersect(clip) for i in range(count)]


def coupon(p):
    w, t, d = p['coupon_width'], p['wall_thickness'], p['coupon_length']
    strip = cq.Solid.makeBox(w,t,d,(-w/2,-t,0))
    bar = strip.fuse(*tracks(p,d)).clean()
    return foot(bar,p)


def upright(s, i):
    return dict(shape=s.rotate(O,X,90), color=COLORS[i], print_rotate=[-90,0,0])


def build(p):
    validate(p)
    a = pitch(p)
    if p['layout'] == 'coupon':
        test = coupon(p)
        mate = test.rotate(O,Z,180).translate((0,p['rail_height']+p['snap_clearance'],0))
        return {'fit_a':upright(test,0), 'fit_b':upright(mate,1)}
    if p['layout'] == 'single':
        sites = [(0, 0, p['divider_count'])]
    elif p['layout'] == 'trio':
        sites = [(0, a/2, 0), (0, -a/2, 1), (sqrt(3)*a/2, 0, 2)]
    else:
        raise ValueError('layout: single, trio or coupon')
    blank = base(p)
    parts = {}
    for x, y, count in sites:
        cell = blank.fuse(*shelves(p,count)).clean() if count else blank
        parts[f'cell_{count+1}'] = upright(cell.translate((x,y,0)),count)
    return parts


def export(p, folder):
    """Standalone export with CadQuery and trimesh. No dependency on cad run."""
    import trimesh as tm
    from pathlib import Path
    out = Path(folder)
    out.mkdir(exist_ok=True, parents=True)
    plate, example = tm.Scene(), tm.Scene()
    shapes = cq.Assembly(name=p['layout'])
    x = 0.
    for name, item in build(p).items():
        shape = item['shape']
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise ValueError(f'Invalid solid: {name}')
        rgb = bytes.fromhex(item['color'][1:])
        shapes.add(shape, name=name, color=cq.Color(*(v/255 for v in rgb)))
        verts, faces = shape.tessellate(.01,.1)
        m = tm.Trimesh([v.toTuple() for v in verts],faces)
        if not m.is_volume:
            raise ValueError(f'Check tessellation: {name}')
        # Transform to back down, preserving relative positions in the example.
        m.apply_transform(tm.transformations.rotation_matrix(-3.141592653589793/2,X))
        example.add_geometry(m.copy(), geom_name=name,node_name=name)
        shift = tuple(-m.bounds[0])
        m.apply_translation(shift)
        m.export(out / f'{name}.stl')
        cq.exporters.export(shape.rotate(O,X,-90).translate(shift),str(out / f'{name}.step'))
        m.apply_translation((x,0,0))
        x = m.bounds[1][0]+10.
        plate.add_geometry(m,geom_name=name,node_name=name)
    plate.export(str(out / 'parts.3mf'))
    if len(example.geometry)>1:
        shapes.export(str(out / 'assembly.step'))
        example.export(str(out / 'assembly.3mf'))
        example.to_geometry().export(out / 'assembly.stl')


def main():
    import argparse, json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',default='build')
    parser.add_argument('--set',action='append',default=[],metavar='key=value')
    args = parser.parse_args()
    p = PARAMS.copy()
    for assignment in args.set:
        key, value = assignment.split('=',1)
        if key not in p:
            parser.error(f'Unknown key: {key}')
        p[key] = value if isinstance(p[key],str) else json.loads(value)
    export(p,args.out)


if __name__ == '__main__':
    main()
