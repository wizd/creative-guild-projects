"""Sprout 80 | Maker Guild | MIT. All dimensions mm; front is -Y.

build(PARAMS) returns three independent CadQuery parts in assembly coordinates.
The 80 mm dimension is the inside of a purchased pot. No hardware is printed.
"""
import math
import cadquery as cq

PARAMS = dict(
    width=100., depth=100., height=120., corner=12.5,
    base_h=54., wall=3., floor=2.4, gasket=0.75, deck=3.0,
    pot_id=80., pot_wall=2., pot_gap=1., collar_wall=1.6,
    wet_front=-14., partition=4.6, dry_r=6.5, ledge=2., ledge_h=1.6,
    lid_thick=1.8, lid_drop=0.4, lid_gap=0.35,
    corner_fix=41.5, front_x=39.5, front_y=-44.5, side_fix_x=45., side_fix_y=-20.5, boss_r=4.5,
    flute_count=36, flute_depth=0.85, rim_bevel=0.18, deck_round=0.7,
    bottom_bevel=1.25, seam_bevel=0.4, panel_y=-31.7,
    ticks=6, tick_spacing=6., tick_first=14., tick_y=28., tick_length=6.,
    engraving=0.55, tick_thick=1.0, logo_z=45., logo_scale=1.0,
    pilot=2.4, pilot_depth=12., bolt_clear=3.5, head_r=3.25,
    screen_w=24., screen_h=14., screen_z=26., screen_r=2.,
    lens_w=34., lens_h=23., lens_r=3., recess=1.,
    gauge_w=9., gauge_h=39., gauge_z=27., gauge_r=4.,
    glass_w=18., glass_h=47., glass_r=4.5,
    usb_w=11.8, usb_h=6.2, usb_z=17., usb_r=2.6, probe_d=8.4, probe_z=36.,
    pump_lead=4.2, lead_x=26., lead_z=48.2,
    min_skin=1.2,
    pcb_x=24.5, pcb_w=18., pcb_d=24., pcb_lift=3., pcb_stop=2.,
    pump_w=23., pump_d=32., outlet_offset=8., pump_y=0., pump_x=0.,
    guide=1.8, guide_h=4., guide_len=10., fit=0.6,
    hose_bore=7.2, fill_y=26., fill_bore=16.,
    foot_x=21., foot_y=17., foot_w=9., foot_d=17., foot_r=3., foot_h=4.)


def slab(w,d,z,h,r,x=0,y=0):
    a = cq.Workplane('XY', origin=(x,y,z)).box(w,d,h,centered=(True,True,False))
    return a.edges('|Z').fillet(r) if r else a


def pin(x,y,z,r,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)


def sidecut(x,y,z,w,h,t,r,front=False):
    # Rectangular cuts normal to either -Y or +/-X, centred through a wall.
    a = cq.Workplane('XY',origin=(x,y,z)).box(*( (w,t,h) if front else (t,w,h) ))
    return a.edges('|Y' if front else '|X').fillet(r)


def fasteners(p):
    c = p['corner_fix']
    return [(sign*x,y) for sign in (-1,1) for x,y in
            ((p['front_x'],p['front_y']),(p['side_fix_x'],p['side_fix_y']),(c,c))]


def ports(p):
    return [(p['pump_x'],p['pump_y'],p['hose_bore']), (0,p['fill_y'],p['fill_bore'])]


def reservoir(iw,wd,wy,wr,b,seat,p):
    # A 1:1 inward ramp supports a narrow horizontal shelf beneath the lid.
    s = p['ledge']
    join = seat-p['ledge_h']
    cut = slab(iw,wd,b,join-s-b,wr,y=wy)
    neck = slab(iw-2*s,wd-2*s,join,p['ledge_h'],wr-s,y=wy)
    transition = cq.Solid.makeLoft([cut.faces('>Z').wires().val(),neck.faces('<Z').wires().val()],ruled=True)
    return cut.union(transition).union(neck).union(slab(iw,wd,seat,p['base_h'],wr,y=wy))


def guides(base,p,cy):
    b,t,g = p['floor'],p['guide'],p['fit']
    px = p['pump_x']
    py = p['pump_y'] + p['pump_d']/2-p['outlet_offset']
    # Open gaps between stops keep the pump intake clear and aid cleaning.
    for sign in (-1,1):
        x = px+sign*(p['pump_w']/2+g+t/2)
        y = py+sign*(p['pump_d']/2+g+t/2)
        base = base.union(slab(t,p['guide_len'],b,p['guide_h'],0.6,x,py))
        base = base.union(slab(p['guide_len'],t,b,p['guide_h'],0.6,px,y))
    pw,pd,bx = p['pcb_w'],p['pcb_d'],p['pcb_x']
    base = base.union(slab(pw+2*(g+t),pd+2*g,b,p['pcb_lift'],t,bx,cy))
    for sign in (-1,1):
        x = bx+sign*(pw/2+g+t/2)
        base = base.union(slab(t,p['guide_len'],b+p['pcb_lift'],p['pcb_stop'],0.6,x,cy))
    return base


def collar(p,bore,shell,z):
    # Two circular arcs per reed. The inside stays perfectly cylindrical.
    n = p['flute_count']
    height = p['height']-z
    step = math.pi/n
    hi = shell+p['flute_depth']
    def xy(r,i):
        return r*math.cos(i*step),r*math.sin(i*step)
    def left(i):
        a,b = (hi,shell) if i%2 else (shell,hi)
        return tuple((u+v)/2 for u,v in zip(xy(a,i),xy(b,i+1)))
    edge = cq.Workplane('XY',origin=(0,0,z)).moveTo(*left(-1))
    for i in range(2*n):
        edge = edge.threePointArc(xy(hi if i%2 else shell,i),left(i))
    tube = edge.close().circle(bore).extrude(height)
    return tube.edges('>Z').chamfer(p['rim_bevel'])


def details(base,p):
    # Engraved level references and a two-leaf maker's mark above the screen.
    for i in range(p['ticks']):
        size = p['tick_length']*(1 if i%2 else 0.6)
        z = p['tick_first']+i*p['tick_spacing']
        base = base.cut(sidecut(p['width']/2,p['tick_y']+size/2,z,size,
                         p['tick_thick'],2*p['engraving'],p['tick_thick']*0.4))
    scale = p['logo_scale']
    for k,ratio in ((1,1),(-1,0.78)):
        def pt(a,b):
            return k*(0.35+ratio*a)*scale,ratio*b*scale
        mark = (cq.Workplane('XZ',origin=(0,-p['depth']/2+p['engraving'],p['logo_z']))
                .moveTo(*pt(0,-2)).threePointArc(pt(1.5,1.7),pt(6,3))
                .threePointArc(pt(4,-0.8),pt(0,-2)).close().extrude(2*p['engraving']))
        base = base.cut(mark)
    return base


def build(p):
    w,d,h,R = (p[k] for k in ('width','depth','base_h','corner'))
    wall,b = p['wall'],p['floor']
    front,back = -d/2+wall,d/2-wall
    wet = p['wet_front']
    dry = wet-p['partition']
    iw,wr = w-2*wall,R-wall
    wd,wy,cy = back-wet,(wet+back)/2,(dry+front)/2
    g = p['lid_gap']
    seat = h-p['lid_thick']-p['lid_drop']
    z = h+p['gasket']
    top = z+p['deck']
    bore = p['pot_id']/2+p['pot_wall']+p['pot_gap']
    shell = bore+p['collar_wall']
    assert min(math.hypot(x,y) for x,y in fasteners(p)) > shell+p['flute_depth']+p['head_r'], 'M3 head hits pot collar'
    assert p['ledge']>g and wall-p['recess']>=p['min_skin']
    assert p['pcb_d'] + 2*p['fit'] < dry-front
    assert p['pcb_x']+p['pcb_w']/2+p['fit']+p['guide'] < iw/2
    assert p['collar_wall']-2*p['rim_bevel'] >= p['min_skin']
    assert top+p['foot_h'] < p['height']
    for x,y,diam in ports(p):
        assert wet+p['ledge'] < y-diam/2 and y+diam/2 < back-p['ledge']
        assert math.hypot(x,y)+diam/2 < bore
    assert p['pump_y']-p['outlet_offset']-p['fit']-p['guide'] > wet
    assert p['lead_z'] + p['pump_lead']/2 <= seat-p['min_skin']
    assert p['ledge'] < wall, 'pump wire cutter must cross the ledge'
    base = slab(w,d,0,h,R).edges('<Z').chamfer(p['bottom_bevel']).edges('>Z').chamfer(p['seam_bevel'])
    base = base.cut(slab(iw,dry-front,b,h,p['dry_r'],y=cy))
    tank = reservoir(iw,wd,wy,wr,b,seat,p)
    lid = slab(iw-2*g,wd-2*g,seat,p['lid_thick'],wr-g,y=wy)
    # Solid diagonal corners tie the two rear bosses into the tank wall.
    for sign in (-1,1):
        line = 2*p['corner_fix']-math.sqrt(2)*p['boss_r']
        def corner_block(diagonal):
            return (cq.Workplane('XY').polyline([(0,diagonal),(sign*diagonal,0),
                         (sign*diagonal,diagonal)]).close().extrude(h*2))
        tank = tank.cut(corner_block(line))
        lid = lid.cut(corner_block(line-g*math.sqrt(2)))
    base = base.cut(tank)
    lid = lid.edges('|Z').fillet(p['ledge'])
    cover = slab(w,d,z,p['deck'],R).edges('>Z').fillet(p['deck_round']).edges('<Z').chamfer(p['seam_bevel'])
    cover = cover.union(collar(p,bore,shell,top))
    for x,y in fasteners(p):
        if y < dry:
            base = base.union(pin(x,y,b,p['boss_r'],h-b))
        base = base.cut(pin(x,y,h-p['pilot_depth'],p['pilot']/2,h))
        cover = cover.cut(pin(x,y,h,p['bolt_clear']/2,h))
    for x,y,diam in ports(p):
        hole = pin(x,y,b,diam/2,p['height'])
        lid = lid.cut(hole)
        cover = cover.cut(hole)
    for i in (-1,1):
        for j in (-1,1):
            cover = cover.union(slab(p['foot_w'],p['foot_d'],top,p['foot_h'],
                                     p['foot_r'],i*p['foot_x'],j*p['foot_y']))
    base = guides(base,p,cy)
    base = base.cut(sidecut(0,-d/2,p['screen_z'],p['screen_w'],p['screen_h'],
                            wall*3,p['screen_r'],True))
    base = base.cut(sidecut(0,-d/2,p['screen_z'],p['lens_w'],p['lens_h'],
                            2*p['recess'],p['lens_r'],True))
    base = base.cut(sidecut(w/2,wy,p['gauge_z'],p['gauge_w'],p['gauge_h'],
                            wall*3,p['gauge_r']))
    base = base.cut(sidecut(w/2,wy,p['gauge_z'],p['glass_w'],p['glass_h'],
                            2*p['recess'],p['glass_r']))
    base = base.cut(sidecut(-w/2,p['panel_y'],p['usb_z'],p['usb_w'],p['usb_h'],wall*3,p['usb_r']))
    probe = cq.Workplane('YZ',origin=(-w/2-wall,p['panel_y'],p['probe_z'])).circle(p['probe_d']/2).extrude(wall*3)
    wire = cq.Workplane('XZ',origin=(p['lead_x'],wet+wall,p['lead_z'])).circle(p['pump_lead']/2).extrude(p['partition']+wall*2)
    base = details(base.cut(probe).cut(wire),p)
    return {'lower_base':dict(shape=base,color='#EADFC9'),
            'upper_cover':dict(shape=cover,color='#659889'),
            'tank_lid':dict(shape=lid,color='#F0AD5F')}


if __name__ == '__main__':
    # Plain CadQuery installation: export STEP and bed-oriented STL without the cad CLI.
    import argparse
    from pathlib import Path
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('rebuild'))
    parser.add_argument('--params', type=Path, help='JSON with numeric parameter overrides')
    args = parser.parse_args()
    params = dict(PARAMS)
    if args.params:
        changes = json.loads(args.params.read_text(encoding='utf-8'))
        if changes.keys()-params.keys():
            parser.error('unknown parameters: '+str(changes.keys()-params.keys()))
        params.update(changes)
    parts = build(params)
    args.out.mkdir(parents=True,exist_ok=True)
    for key,spec in parts.items():
        shape = spec['shape'].val()
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise RuntimeError('invalid solid: '+key)
        cq.exporters.export(shape,str(args.out/(key+'.step')))
        box = shape.BoundingBox()
        placed = shape.translate((-box.center.x,-box.center.y,-box.zmin))
        placed.exportStl(str(args.out/(key+'.stl')),tolerance=0.05,angularTolerance=0.1,relative=False)
        print(key,round(shape.Volume()/1000,3),'cm^3')
