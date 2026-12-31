# SPDX-License-Identifier: MIT
"""Aquarium controller, in mm. +Z = lid, -Y = front.
The three manufacturing solids show the uncompressed ring and lid at first contact.
"""
from math import pi
import cadquery as cq

PARAMS = dict(
    width=130., depth=90., height=40., lid=4., corner=10., wall=3.2, floor=3.2,
    rim=12.6, throat_r=4.8, rim_top=2.6, ramp_rise=9.4,
    seal_inset=9.4, seal_r=8., cord=2.5, channel=3.3, groove_depth=2.,
    screw_inset=4.3, screw_end=9., cover_hole=3.6, insert_hole=4.1, insert_depth=6.8,
    pg_hole=12.8, pg_height=13.6, front_pitch=25., probe_pitch=64., nut_d=20.,
    bevel=0.7, edge_r=0.65, rim_break=0.35, post_bevel=0.5,
    legend_z=29., letter=5.2, engrave=0.45, wave_pitch=4., wave_width=21.,
    wave_thick=1.6, wave_amp=1.6, wave_z=17.,
    pcb_thick=1.6, gland_inside=6.,
    pcb_w=80., pcb_d=60., pcb_edge_x=4., pcb_edge_y=4., pcb_z=10.8,
    post_d=8.4, post_hole=2.4, post_depth=8.,
    cup_dx=100., cup_dy=42., cup_boss=10.4, cup_z=10., cup_pilot=3.3, cup_depth=7.5,
    extra=0.1,
)


def outline(w, d, r, z):
    x, y = w/2, d/2
    return (cq.Workplane('XY', origin=(0, 0, z)).moveTo(-x+r, -y)
            .lineTo(x-r, -y).radiusArc((x, -y+r), -r)
            .lineTo(x, y-r).radiusArc((x-r, y), -r)
            .lineTo(-x+r, y).radiusArc((-x, y-r), -r)
            .lineTo(-x, -y+r).radiusArc((-x+r, -y), -r).close())


def block(w, d, r, z, h):
    return outline(w, d, r, z).extrude(h)


def four(x, y):
    return [(sx*x, sy*y) for sx in (-1, 1) for sy in (-1, 1)]


def screws(p):
    x, y = p['width']/2, p['depth']/2
    a = p['screw_inset']
    return four(x-p['screw_end'], y-a) + [(0, y-a), (0, a-y), (x-a, 0), (a-x, 0)]


def ports(p):
    return [(n*p['front_pitch']/2, -1) for n in (-3,-1,1,3)] + [(s*p['probe_pitch']/2, 1) for s in (-1,1)]


def board_holes(p):
    return four(p['pcb_w']/2-p['pcb_edge_x'], p['pcb_d']/2-p['pcb_edge_y'])


def cups(p):
    return four(p['cup_dx']/2, p['cup_dy']/2)


def cylinders(pts, dia, z, h):
    return cq.Workplane('XY', origin=(0,0,z)).pushPoints(pts).circle(dia/2).extrude(h)


def seal(p, compressed=False):
    """Free circular section, or equal-area ellipse for closed-view illustration only."""
    i, r, c = p['seal_inset'], p['seal_r'], p['cord']
    w, d = p['width']-2*i, p['depth']-2*i
    h = p['groove_depth'] if compressed else c
    z = p['height']-p['lid']-p['groove_depth']+h/2
    profile = cq.Workplane('YZ', origin=(-w/2+r, -d/2, z))
    profile = profile.ellipse(c*c/(2*h), h/2) if compressed else profile.circle(c/2)
    return profile.sweep(outline(w,d,r,z), isFrenet=True)


def markings(p):
    """Labels and three water lines are cut from outside, clear of gland seats."""
    e, deep = p['extra'], p['engrave']
    cuts = []
    for (x, s), name in zip(ports(p), ('R1+2', 'R3', 'R4', 'DC', 'T', 'pH')):
        origin = (x, s*(p['depth']/2+e), p['legend_z'])
        plane = cq.Plane(origin, xDir=(-s,0,0), normal=(0,s,0))
        tool = cq.Workplane(plane).text(name, p['letter'], -deep-e, font='DejaVu Sans', kind='bold', combine=False)
        cuts.extend(tool.solids().vals())
    x, y, h = p['wave_width']/2, p['wave_amp'], p['wave_thick']/2
    for s in (-1,1):
        for j in (-1,0,1):
            origin = (s*(p['width']/2+e), 0, p['wave_z']+j*p['wave_pitch'])
            plane = cq.Plane(origin, xDir=(0,s,0), normal=(s,0,0))
            cuts.append(cq.Workplane(plane).moveTo(-x,h).threePointArc((-x/2,y+h),(0,h))
                        .threePointArc((x/2,h-y),(x,h)).lineTo(x,-h)
                        .threePointArc((x/2,-h-y),(0,-h)).threePointArc((-x/2,y-h),(-x,-h))
                        .close().extrude(-deep-e).val())
    return cq.Compound.makeCompound(cuts)


def build(p):
    w, d, r = p['width'], p['depth'], p['corner']
    z, t, f, e = p['height']-p['lid'], p['wall'], p['floor'], p['extra']
    a, b = p['rim'], p['throat_r']
    i, g, gd, c = p['seal_inset'], p['channel']/2, p['groove_depth'], p['cord']
    top, low = z-p['rim_top'], z-p['rim_top']-p['ramp_rise']
    lower = (w-2*t, d-2*t, b+a-t)
    upper = (w-2*a, d-2*a, b)
    assert min(upper[0]-p['pcb_w'], upper[1]-p['pcb_d']) >= 2, 'PCB entry too small'
    assert min(a-i-g, i-g-p['screw_inset']-p['insert_hole']/2) >= 1.2, 'seal land too narrow'
    assert p['pg_height']+p['nut_d']/2 <= low and p['pg_height']-p['nut_d']/2 >= f
    assert max(abs(x) for x,_ in ports(p))+p['nut_d']/2 <= lower[0]/2-lower[2]
    assert min(p['cup_z']-p['cup_depth'], p['pcb_z']-p['post_depth']) >= 2, 'blind hole breakthrough'
    assert 0 < gd < c and pi*c*c/(8*g*gd) < .85, 'check seal fill'
    # The sloped inner shoulder grows inward, avoiding a flat unsupported ledge.
    ramp = cq.Solid.makeLoft([outline(*lower, low).val(), outline(*upper, top).val()], ruled=True)
    cavity = block(*lower, f, low-f).union(ramp).union(block(*upper, top, z-top+e))
    outer = block(w, d, r, 0, z).edges('<Z').chamfer(p['bevel']).edges('>Z').chamfer(p['rim_break'])
    base = outer.cut(cavity)
    if p['engrave'] > 0:
        base = base.cut(markings(p))
    # Parallel offsets keep the groove width constant through all four corners.
    def offset(delta):
        return block(w-2*i+2*delta, d-2*i+2*delta, p['seal_r']+delta, z-gd, gd+e)
    base = base.cut(offset(g).cut(offset(-g)))
    base = base.cut(cylinders(screws(p), p['insert_hole'], z-p['insert_depth'], p['insert_depth']+e))
    for x, side in ports(p):
        tool = cq.Solid.makeCylinder(p['pg_hole']/2, t+2*e, (x, side*(d/2+e), p['pg_height']), (0,-side,0))
        base = base.cut(tool)
    for pts, dia, h in [(board_holes(p), p['post_d'], p['pcb_z']), (cups(p), p['cup_boss'], p['cup_z'])]:
        base = base.union(cylinders(pts, dia, f-e, h-f+e).edges('>Z').chamfer(p['post_bevel']))
    base = base.cut(cylinders(board_holes(p), p['post_hole'], p['pcb_z']-p['post_depth'], p['post_depth']+e))
    base = base.cut(cylinders(cups(p), p['cup_pilot'], -e, p['cup_depth']+e))
    first_contact = z+c-gd
    lid = block(w, d, r, first_contact, p['lid']).edges('>Z').fillet(p['edge_r'])
    lid = lid.cut(cylinders(screws(p), p['cover_hole'], first_contact-e, p['lid']+2*e))
    return {'base': dict(shape=base, color='#18566C'), 'lid': dict(shape=lid, color='#ABD9E3'),
            'gasket': dict(shape=seal(p), color='#F79540')}


def panel(p):
    """Planar CNC profile of the cover, before finishing the exposed edge."""
    path = outline(p['width'], p['depth'], p['corner'], 0)
    holes = cq.Workplane('XY').pushPoints(screws(p)).circle(p['cover_hole']/2)
    return path.add(holes)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description='Generate STEP, STL and the cover DXF in millimetres')
    parser.add_argument('--out', default='generated')
    parser.add_argument('--set', action='append', default=[], metavar='key=value')
    args = parser.parse_args()
    p = PARAMS.copy()
    for item in args.set:
        key, value = item.split('=', 1)
        if key not in p:
            parser.error('Unknown dimension ' + key)
        p[key] = float(value)
    out = Path(args.out)
    out.mkdir(exist_ok=True, parents=True)
    for name, item in build(p).items():
        solid = item['shape'].val()
        assert solid.isValid() and len(solid.Solids()) == 1
        cq.exporters.export(solid, str(out / (name+'.step')))
        printable = solid.translate((0, 0, -solid.BoundingBox().zmin))
        printable.exportStl(str(out / (name+'.stl')), tolerance=0.02, angularTolerance=0.08)
    cq.exporters.exportDXF(panel(p), str(out/'lid.dxf'))
