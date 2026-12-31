"""Creative Guild · 01 / 32 | Atmos | MIT. CadQuery, dimensions in mm.
Local coordinates for both mouldings: right, up, distance from outer face.
World coordinates: X right, Y back, Z up. All offsets refer to the finished case.
"""
import cadquery as cq

PARAMS = dict(
    width=120., height=80., depth=45., front_depth=21., wall_thickness=2., corner_radius=10.,
    oled_width=35., oled_height=18., oled_z=42., oled_radius=1.8,
    oled_pitch_x=40., oled_pitch_z=24., oled_standoff=4.,
    pcb_width=55., pcb_height=28., pcb_inset=3.5, pcb_standoff=4., pcb_z=42.,
    pcb_thickness=1.6, pcb_edge_gap=0.6, board_post_d=5.8, board_pilot=1.6,
    usb_width=13., usb_height=7.2, usb_radius=2.4, usb_offset=1.7, usb_z_shift=0.,
    battery_diameter=18.6, battery_length=65.5, holder_extra_length=12.,
    holder_extra_dia=2., holder_clearance=0.45, holder_wall=2., wire_exit=9.,
    foot_x=43., foot_d=9.6, foot_recess=0.6,
    vent_slot_width=2.6, vent_slot_count=15, vent_pitch=4.4, vent_length=13.,
    vent_x=-15., vent_depth=11., intake_width=2.4, intake_pitch=4.6,
    intake_count=15, intake_length=8., intake_z=14.,
    bme_x=-28.2, bme_width=16., bme_length=13., bh_x=31., bh_width=20., bh_length=15.,
    light_d=8., sensor_drop=6., rail_width=3., rail_wall=1.6, rail_gap=0.35,
    screw_x=50., screw_z=12., screw_post_d=8.6, screw_pilot=2.4, screw_clear=3.5,
    screw_head_d=6.6, screw_drill=12., joint_gap=0.25,
    clip_z=64., clip_width=8., clip_thickness=2., clip_gap=0.9, clip_bite=0.65,
    clip_rise=1.75, clip_lead=2., clip_flat=0.8, clip_reach=6.8, clip_start=1.55,
    clip_slot_gap=0.35, clip_slot_end=5.7,
    stop_width=4., stop_height=10., guide_x=46.5, guide_width=6., guide_thickness=2., guide_length=3.,
    guide_gap=0.3, face_bevel=1., joint_bevel=0.35, window_bevel=0.7,
    bezel_width=49., bezel_height=32., bezel_radius=6., reveal_width=1.4, engraving=0.6,
    mark_z=65.5, mark_scale=1.,
)


def block(x, v, a, b, w, h, r=0):
    part = cq.Workplane('XY', origin=(x, v, a)).rect(w, h).extrude(b-a)
    return part.edges('|Z').fillet(r) if r else part


def pin(x, v, a, b, diameter):
    return cq.Workplane('XY', origin=(x, v, a)).circle(diameter/2).extrude(b-a)


def shell(p, length):
    w, h, t, r = (p[k] for k in ('width','height','wall_thickness','corner_radius'))
    outer = block(0, h/2, 0, length, w, h, r)
    outer = outer.faces('<Z').edges().chamfer(p['face_bevel'])
    outer = outer.faces('>Z').edges().chamfer(p['joint_bevel'])
    return outer.cut(block(0, h/2, t, length+1, w-2*t, h-2*t, r-t))


def row(cx, pitch, n):
    return [cx + (i-(n-1)/2)*pitch for i in range(n)]


def posts(body, p, x, v, pitch_x, pitch_v, length):
    t = p['wall_thickness']
    for u in row(x, pitch_x, 2):
        for z in row(v, pitch_v, 2):
            boss = pin(u,z,t-.2,t+length,p['board_post_d'])
            body = body.union(boss).cut(pin(u,z,t,t+length+1,p['board_pilot']))
    return body


def feet(body, p, depth):
    for sign in (-1,1):
        pocket = cq.Workplane('XZ', origin=(sign*p['foot_x'],p['foot_recess'],depth/2))
        body = body.cut(pocket.circle(p['foot_d']/2).extrude(p['foot_recess']+1))
    return body


def details(s, p):
    # An inset reveal with narrow spans keeps the printed face flat on the bed.
    z = p['oled_z']
    w,h,r = p['bezel_width'],p['bezel_height'],p['bezel_radius']
    g,cut = p['reveal_width'],p['engraving']
    ring = block(0,z,-1,cut,w,h,r).cut(block(0,z,-2,cut+1,w-2*g,h-2*g,r-g))
    s = s.cut(ring)
    # Rising sun above two offset breeze lines, engraved into the front.
    a,y = p['mark_scale'],p['mark_z']
    def pen(x,v):
        return cq.Workplane('XY',origin=(x*a,y+v*a,-1))
    sun = (pen(0,0).moveTo(-3.8*a,0).threePointArc((0,3.8*a),(3.8*a,0))
           .lineTo(2.5*a,0).threePointArc((0,2.5*a),(-2.5*a,0)).close().extrude(1+cut))
    s = s.cut(sun)
    for x,v,length in ((0,-1.7,14),(-1.3,-4,8)):
        s = s.cut(pen(x,v).slot2D(length*a,1.2*a).extrude(1+cut))
    for x,v in ((-5.5,1.5),(-3.6,4.5),(0,5.7),(3.6,4.5),(5.5,1.5)):
        s = s.cut(pen(x,v).circle(.7*a).extrude(1+cut))
    return s


def instruments(s, p):
    t, h = p['wall_thickness'], p['height']
    window = block(0,p['oled_z'],-1,t+1,p['oled_width'],p['oled_height'],p['oled_radius'])
    s = s.cut(window)
    z = p['oled_z']
    ax,az = p['oled_width']/2+0.1,p['oled_height']/2+0.1
    border = cq.selectors.BoxSelector((-ax,z-az,-0.1),(ax,z+az,0.1))
    s = details(s.edges(border).chamfer(p['window_bevel']),p)
    s = posts(s,p,0,p['oled_z'],p['oled_pitch_x'],p['oled_pitch_z'],p['oled_standoff'])
    intake = cq.Workplane('XY',origin=(0,0,-1)).pushPoints([(x,p['intake_z']) for x in
                  row(0,p['intake_pitch'],p['intake_count'])])
    s = s.cut(intake.slot2D(p['intake_length'],p['intake_width'],90).extrude(t+2))
    roof = cq.Workplane('XZ',origin=(0,h+1,p['vent_depth']))
    grille = roof.pushPoints([(x,0) for x in row(p['vent_x'],p['vent_pitch'],p['vent_slot_count'])])
    s = s.cut(grille.slot2D(p['vent_length'],p['vent_slot_width'],90).extrude(t+2))
    s = s.cut(roof.center(p['bh_x'],0).circle(p['light_d']/2).extrude(t+2))
    # Two small shelves per sensor. Solder tails sit in the open central channel.
    ledge, lip, gap = p['rail_width'], p['rail_wall'], p['rail_gap']
    support_z = h-t-p['sensor_drop']
    for key in ('bme','bh'):
        x, w = p[key+'_x'], p[key+'_width']
        end = p['vent_depth']+p[key+'_length']/2
        for side in (-1,1):
            edge = x+side*(w/2+gap)
            s = s.union(block(edge-side*(ledge-lip)/2,support_z-lip/2,t-.2,end,ledge+lip,lip))
            s = s.union(block(edge+side*lip/2,support_z+lip/2,t-.2,end,lip,2*lip))
    return s


def electronics(s,p):
    t, w = p['wall_thickness'], p['width']
    cx = w/2-t-p['pcb_edge_gap']-p['pcb_width']/2
    s = posts(s,p,cx,p['pcb_z'],p['pcb_width']-2*p['pcb_inset'],
              p['pcb_height']-2*p['pcb_inset'],p['pcb_standoff'])
    d = t+p['pcb_standoff']+p['pcb_thickness']+p['usb_offset']
    port = cq.Workplane('YZ',origin=(w/2-t-1,p['pcb_z']+p['usb_z_shift'],d))
    s = s.cut(port.rect(p['usb_width'],p['usb_height']).extrude(t+2).edges('|X').fillet(p['usb_radius']))
    # A wired, insulated cell holder slips into this U. An upper gap takes the leads.
    room = p['holder_clearance']*2
    length = p['battery_length']+p['holder_extra_length']+room
    high = p['battery_diameter']+p['holder_extra_dia']+room
    rib = p['holder_wall']
    # The cell pocket can cross the split. Its ribs must stay on the rear side.
    end = min(t+high, p['depth']-p['front_depth']-p['joint_gap'])
    for side in (-1,1):
        s = s.union(block(side*(length+rib)/2,t+(high+rib)/2,t-.2,end,rib,high+rib))
        run = (length+rib-p['wire_exit'])/2
        s = s.union(block(side*(run+p['wire_exit'])/2,t+high+rib/2,t-.2,end,run,rib))
    return s


def locate(s,p):
    # Close the open side of the battery box when the halves meet.
    t = p['wall_thickness']
    clear = 2*p['holder_clearance']
    pocket = p['battery_diameter']+p['holder_extra_dia']+clear
    half = (p['battery_length']+p['holder_extra_length']+clear)/2
    for side in (-1,1):
        x = side*(half-p['stop_width']/2-p['guide_gap'])
        s = s.union(block(x,t+pocket/2,t-.2,p['depth']-t-pocket,
                          p['stop_width'],p['stop_height']))
    # The upper key sits beside the light sensor, clear of the air path.
    k = p['guide_thickness']
    guide = block(p['guide_x'],p['height']-t-p['guide_gap']-k/2,t-.2,
                  p['front_depth']+p['guide_length'],p['guide_width'],k)
    return s.union(guide.faces('>Z').edges().chamfer(.5))


def fasten(front, rear, p):
    f,t = p['front_depth'],p['wall_thickness']
    back = p['depth']-f
    for side in (-1,1):
        x,z = side*p['screw_x'],p['screw_z']
        front = front.union(pin(x,z,t-.2,f,p['screw_post_d']))
        front = front.cut(pin(x,z,f-p['screw_drill'],f+1,p['screw_pilot']))
        rear = rear.union(pin(x,z,t-.2,back-p['joint_gap'],p['screw_post_d']))
        rear = rear.cut(pin(x,z,-1,back+1,p['screw_clear']))
        sink = cq.Solid.makeCone(p['screw_head_d']/2,p['screw_clear']/2,
                (p['screw_head_d']-p['screw_clear'])/2,(x,z,0),(0,0,1))
        rear = rear.cut(sink)
    # The two inclined faces give a push fit and an accessible release ramp.
    inside = p['width']/2-t
    edge = inside-p['clip_gap']
    bump = inside+p['clip_bite']
    tip = f+p['clip_reach']
    base = f+p['clip_start']
    crest = base+p['clip_rise']
    profile = [(edge-p['clip_thickness'],t-.2),(edge,t-.2),(edge,base),(bump,crest),
               (bump,crest+p['clip_flat']),(edge,crest+p['clip_flat']+p['clip_lead']),
               (edge,tip),(edge-p['clip_thickness'],tip)]
    for side in (-1,1):
        tab = cq.Workplane('XZ', origin=(0,p['clip_z']+p['clip_width']/2,0))
        front = front.union(tab.polyline([(side*x,d) for x,d in profile]).close().extrude(p['clip_width']))
    start = p['clip_start']+p['clip_rise']*p['clip_gap']/(bump-edge)-p['clip_slot_gap']
    slot = block(0,p['clip_z'],back-p['clip_slot_end'],back-start,p['width']+2,
                 p['clip_width']+2*p['clip_slot_gap'])
    return front, rear.cut(slot)


def validate(p):
    t,w,h,f = p['wall_thickness'],p['width'],p['height'],p['front_depth']
    def need(ok, reason):
        if not ok:
            raise ValueError(reason)
    need(t>=max(1.2+p['engraving'],1.2+p['foot_recess'])-1e-6 and t<p['corner_radius'],
         'Check wall thickness, face relief and foot recesses')
    need(f>t+p['screw_drill'] and p['depth']-f>t+p['clip_reach'], 'Insufficient depth')
    need(isinstance(p['vent_slot_count'],int) and p['vent_slot_count']>0 and
         0<p['vent_slot_width']<p['vent_length'] and p['vent_pitch']-p['vent_slot_width']>=1.2,
         'Use a positive integer slot count and leave ribs >=1.2 mm')
    vents = row(p['vent_x'],p['vent_pitch'],p['vent_slot_count'])
    need(max(map(abs,vents))+p['vent_slot_width']/2<w/2-p['corner_radius'] and
         vents[-1]+p['vent_slot_width']/2+1.2<p['bh_x']-p['light_d']/2, 'Grille outside roof')
    need(t+1.2 <= p['vent_depth']-p['vent_length']/2 and
         p['vent_depth']+p['vent_length']/2 <= f-1.2, 'Grille too close to edge')
    for a,b,c in [('width','pitch_x','bezel_width'),('height','pitch_z','bezel_height')]:
        opening = p['oled_'+a]
        need(opening+2*p['window_bevel']+2*p['reveal_width']+2.4 <= p[c] and
             opening < p['oled_'+b], 'Change bezel and OLED post pitches with the window')
    room = 2*p['holder_clearance']
    pocket = p['battery_diameter']+p['holder_extra_dia']+room
    half = (p['battery_length']+p['holder_extra_length']+room)/2
    need(half+p['holder_wall']+p['screw_post_d']/2 < p['screw_x'] and
         half-p['stop_width']-p['guide_gap'] > (p['intake_count']-1)*p['intake_pitch']/2+p['intake_width']/2,
         'Battery compartment conflicts with lower screws or intake')
    need(t+pocket+p['holder_wall'] < p['pcb_z']-p['pcb_height']/2 and
         p['pcb_z']+p['pcb_height']/2 < p['clip_z']-p['clip_width']/2, 'Check board height and Z')
    need(2*p['pcb_inset'] < min(p['pcb_width'],p['pcb_height']) and
         p['pcb_width']+p['pcb_edge_gap']+2*t+p['clip_thickness'] < w, 'Check PCB dimensions')
    need(pocket < p['depth']-2*t and p['stop_width']>0,'Insufficient battery depth')
    need(p['guide_x']-p['guide_width']/2 > p['bh_x']+p['bh_width']/2+p['rail_gap']+p['rail_wall']
         and p['guide_x']+p['guide_width']/2 <= w/2-p['corner_radius'], 'Move guide beside BH1750')
    need(p['vent_depth']-max(p['bh_length'],p['bme_length'])/2 > t,
         'Sensors too far forward')
    need(min(abs(x-p['bme_x']) for x in vents) < p['bme_width']/2-p['rail_width'],
         'Adjust BME position to lie under grille')
    need(p['pcb_standoff']+p['pcb_thickness']+p['usb_offset'] > p['usb_height']/2 and
         t+p['pcb_standoff']+p['pcb_thickness']+p['usb_offset']+p['usb_height']/2 < p['depth']-f,
         'USB-C cutout outside rear wall')
    need(p['screw_x']+p['screw_post_d']/2 <= w/2-t and
         p['clip_z']+p['clip_width']/2 <= h-p['corner_radius'], 'Check side clearances')
    need(p['clip_rise']+p['clip_lead']+p['clip_start']+p['clip_flat'] < p['clip_reach'] and
         p['clip_bite']<p['clip_gap'], 'Check hook profile and deflection room')


def build(p):
    validate(p)
    d, f = p['depth'], p['front_depth']
    front = instruments(feet(shell(p,f),p,f),p)
    rear = electronics(feet(shell(p,d-f),p,d-f),p)
    front,rear = fasten(locate(front,p),rear,p)
    return assembly(front, rear, d)


def assembly(front, rear, d):
    def place(s, side):
        if side < 0:
            s = s.mirror('XY')
        return s.rotate((0,0,0), (1,0,0), 90).translate((0,side*d/2,0))
    return {'weather_station_case_top': dict(shape=place(front,-1), color='#EBE4D4', print_rotate=[90,0,0]),
            'weather_station_case_bottom': dict(shape=place(rear,1), color='#27525A', print_rotate=[-90,0,0])}


def export_files(out, p):
    """Standalone millimetre exports. Only CadQuery and trimesh are required."""
    import json
    from pathlib import Path
    import trimesh
    folder = Path(out)
    parts = folder / 'parts'
    parts.mkdir(exist_ok=True, parents=True)
    scene = trimesh.Scene()
    x = 0.
    for name, item in build(p).items():
        shape = item['shape'].val()
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise ValueError('Invalid body: '+name)
        shape.exportStep(str(parts/(name+'.step')))
        oriented = shape.rotate((0,0,0),(1,0,0),item['print_rotate'][0])
        v, f = oriented.tessellate(0.03,0.12)
        mesh = trimesh.Trimesh([a.toTuple() for a in v],f,process=True)
        if not mesh.is_volume:
            raise ValueError('Check tessellation: '+name)
        mesh.apply_translation(-mesh.bounds[0])
        mesh.export(str(parts/(name+'.stl')))
        one = trimesh.Scene()
        one.add_geometry(mesh, geom_name=name,node_name=name)
        one.export(str(parts/(name+'.3mf')))
        laid = mesh.copy().apply_translation([x,0,0])
        scene.add_geometry(laid,geom_name=name,node_name=name)
        x = laid.bounds[1,0]+10
    scene.export(str(folder/'parts.3mf'))
    (folder/'params.json').write_text(json.dumps(p, indent=2),encoding='utf-8')


if __name__ == '__main__':
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default='build')
    parser.add_argument('--set', action='append', default=[], metavar='KEY=VALUE')
    args = parser.parse_args()
    values = PARAMS.copy()
    for arg in args.set:
        key, value = arg.split('=',1)
        if key not in values:
            parser.error('Unknown parameter: '+key)
        values[key] = json.loads(value)
    export_files(args.out,values)
