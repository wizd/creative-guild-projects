"""Guild 16 / WiFi pixel clock. MIT. All lengths in mm.
Local XY is the display plane. Local Z = d runs from rear to face.
The public assembly looks toward -Y, with Z up and the case centred.
"""
import math
import cadquery as cq

PARAMS = dict(
    size=180., depth=30., corner=9., wall=2.2, back=2.6, bezel=5.2,
    lip=2., window=158.8, window_r=3.2, joint=16., fit=0.30,
    panel=164., panel_r=6., lens=1.6, grid=7., matrix=160., count=16,
    pcb=1.6, pad=0.4, board_fit=0.4, cell_web=1.4, cell_r=1.25,
    foot_x=56., foot_w=16., foot_front=14., foot_back=68., tilt=10.,
    lift=10., slot_fit=0.35, toe=7.6, heel=34., foot_wall=4.,
    screw_xy=82.95, tower=11., through=3.5, pilot=2.4, pilot_depth=11.,
    head=6.6, recess=3.2, screw_length=20., key_spacing=100., key_lower=52.,
    key_travel=10., key_entry=9., key_neck=4.5, key_rim=3., key_extra=1.8,
    vent_n=11, vent_pitch=5., vent_start=19., vent_d=9.5, vent_len=10.4, vent_w=2.8,
    jack_hole=8.4, jack_d=9.6, jack_z=0., jack_body=12., jack_len=23.,
    led=5., led_h=1.6, support_at=(31.,63.), shelf_w=3.8, shelf_l=17.,
    fence=1.5, fence_h=1.4, fence_rad=0.4, shelf_rad=0.65,
    esp=(55.,29.,11.), esp_pos=(-34.,16.), power=(50.,27.,12.), power_pos=(30.,-21.),
    tape=1., bay_fit=0.6, bay_wall=1.8, bay_h=4., bay_arm=6.,
    brace=5., brace_end=9., brace_top=8., foot_r=1.65, brace_r=2.5, edge=0.7, easing=0.35, tool=0.5,
)


def plate(w, h, a, b, r=0., x=0., y=0.):
    q = cq.Workplane('XY', origin=(x,y,a)).rect(w,h).extrude(b-a)
    return q.edges('|Z').fillet(r) if r else q


def square(w, a, b, r):
    return plate(w, w, a, b, r)


def orient(part, p):
    return part.rotate((0,0,0),(1,0,0),90).translate((0,p['depth']/2,0))


def foot(p, x):
    # In the YZ side profile t runs from the face towards the back.
    a = math.radians(p['tilt'])
    t0, t1 = -p['foot_front'], p['foot_back']
    l, r = -p['slot_fit'], p['depth']+p['slot_fit']
    w = p['foot_wall']
    def floor(t):
        return t*math.tan(a)-p['lift']/math.cos(a)
    path = [(t0,floor(t0)), (t1,floor(t1)), (t1,floor(t1)+w),
            (r+w,p['heel']), (r,p['heel']), (r,0), (l,0),
            (l,p['toe']), (l-w,p['toe']), (t0,floor(t0)+w)]
    origin = (x-p['foot_w']/2,-p['depth']/2,-p['size']/2)
    side = cq.Workplane('YZ',origin=origin)
    blank = side.polyline(path).close().extrude(p['foot_w'])
    u = r+p['brace']
    v = t1-p['brace_end']
    opening = [(u,floor(u)+p['brace']), (v,floor(v)+p['brace']), (u,p['heel']-p['brace_top'])]
    hole = side.polyline(opening).close().extrude(p['foot_w']+p['tool']).translate((-p['tool']/2,0,0))
    hole = hole.edges('|X').fillet(p['brace_r'])
    # Keep the two seat corners square so the case can fully bottom out.
    bottom = origin[2]
    outside = blank.edges('|X').filter(lambda ed: abs(ed.Center().z-bottom)>p['tool'])
    blank = outside.fillet(p['foot_r'])
    return blank.cut(hole).faces('|X').edges().chamfer(p['easing'])


def cylinder(x, y, diameter, a, b):
    return cq.Workplane('XY', origin=(x,y,a)).circle(diameter/2).extrude(b-a)


def join(base, stuff):
    return base.newObject([base.val().fuse(*(item.val() for item in stuff)).clean()])


def remove(base, tools):
    return base.newObject([base.val().cut(*(item.val() for item in tools)).clean()])


def pixel_mask(p, base, top):
    n = int(p['count'])
    pitch = p['matrix']/n
    opening = pitch-p['cell_web']
    centers = [(i-(n-1)/2)*pitch for i in range(n)]
    rim = square(p['panel'],base,top,p['panel_r'])
    cell = square(opening,base-p['tool'],top+p['tool'],p['cell_r'])
    return remove(rim,[cell.translate((x,y,0)) for x in centers for y in centers])


def board_rails(p, board_base):
    # Short ledges leave access for rear solder pads and side-to-side airflow.
    rails = []
    stop = p['matrix']/2+p['board_fit']
    end = board_base-p['pad']
    for pos in p['support_at']:
        for sign in (-1,1):
            for turn in range(0,360,90):
                width = p['shelf_w']+p['fence']
                shelf = plate(width,p['shelf_l'],p['back']-p['tool'],end,p['shelf_rad'],
                              stop+p['fence']-width/2,sign*pos)
                tab = plate(p['fence'],p['shelf_l'],end-p['tool'],end+p['fence_h'],
                            p['fence_rad'],stop+p['fence']/2,sign*pos)
                rails.append(shelf.union(tab).rotate((0,0,0),(0,0,1),turn))
    return rails


def module_stops(p, name):
    dx,dy,_ = p[name]
    x,y = p[name+'_pos']
    a,b = dx+2*p['bay_fit'],dy+2*p['bay_fit']
    w,t = p['bay_wall'],p['bay_arm']
    lo,hi = p['back']-p['tool'],p['back']+p['bay_h']
    pieces = []
    for i in (-1,1):
        for j in (-1,1):
            xc, yc = x+i*a/2, y+j*b/2
            arm = plate(t+w,w,lo,hi,0,xc+i*(w-t)/2,yc+j*w/2)
            edge = plate(w,t+w,lo,hi,0,xc+i*w/2,yc+j*(w-t)/2)
            pieces.append(arm.union(edge).edges('|Z').fillet(p['fence_rad']))
    return pieces


def hardware(p, front, rear, board_base):
    floor, e, shoulder = p['back'], p['tool'], p['joint']
    adds = board_rails(p,board_base)+module_stops(p,'esp')+module_stops(p,'power')
    cuts, pilots = [], []
    for i in (-1,1):
        for j in (-1,1):
            x,y = i*p['screw_xy'],j*p['screw_xy']
            adds.append(cylinder(x,y,p['tower'],floor-e,shoulder))
            cuts.extend([cylinder(x,y,p['through'],-e,shoulder+e),
                         cylinder(x,y,p['head'],-e,p['recess'])])
            pilots.append(cylinder(x,y,p['pilot'],shoulder-e,shoulder+p['pilot_depth']))
        # Insert both screw heads through the larger ends, then lower the case.
        x, y = i*p['key_spacing']/2,p['key_lower']
        z = floor+p['key_extra']
        travel, rim = p['key_travel'],p['key_rim']
        adds.append(cq.Workplane('XY',origin=(x,y+travel/2,floor-e)).slot2D(
            travel+p['key_entry']+2*rim,p['key_entry']+2*rim,90).extrude(z-floor+e))
        key = cylinder(x,y,p['key_entry'],-e,z+e).union(
            cq.Workplane('XY',origin=(x,y+travel/2,-e)).slot2D(travel+p['key_neck'],p['key_neck'],90).extrude(z+2*e))
        cuts.append(key)
    holes, cuts = cuts, []
    half = p['size']/2
    for i in (-1,1):
        for k in range(int(p['vent_n'])):
            h = i*(p['vent_start']+k*p['vent_pitch'])
            cuts.append(cq.Workplane('YZ',origin=(-half-e,h,p['vent_d'])).slot2D(
                p['vent_len'],p['vent_w'],90).extrude(p['size']+2*e))
    # Cut vents before adding rails. The barrel goes through the right side only.
    jack = cq.Workplane('YZ', origin=(half-p['wall']-e,p['jack_z'],p['jack_d']))
    cuts.append(jack.circle(p['jack_hole']/2).extrude(p['wall']+2*e))
    rear = remove(rear,cuts)
    rear = remove(join(rear,adds),holes)
    return remove(front,pilots),rear


def validate(p, board_base):
    # Reject settings that would silently pinch electronics or bottom a screw.
    if p['count'] != int(p['count']) or p['count'] <= 0:
        raise ValueError('count must be a positive integer')
    if p['matrix']/p['count']-p['cell_web'] <= p['led']+2*(p['board_fit']+p['fit']):
        raise ValueError('LED package too large for the optical cells')
    if p['grid'] <= p['led_h'] or p['joint'] >= board_base:
        raise ValueError('Check the LED / PCB depth stack')
    if p['panel']/2+p['fit'] <= p['matrix']/2+p['board_fit']+p['fence']:
        raise ValueError('Side fences would hit the front rim')
    for name in ('esp','power'):
        if p[name][2]+p['tape'] >= board_base-p['back']:
            raise ValueError('Module too tall: '+name)
    if not p['back']+p['jack_body']/2 < p['jack_d'] < p['joint']-p['jack_body']/2:
        raise ValueError('Jack body needs more room between back and front rim')
    engagement = p['screw_length']+p['recess']-p['joint']
    if not 0 < engagement < p['pilot_depth'] < p['depth']-p['joint']:
        raise ValueError('Check the screw length and pilot depth')


def build(p):
    s, d, rad, w, e = (p[k] for k in ('size','depth','corner','wall','tool'))
    face, seam = d-p['lip'], d-p['bezel']
    lens_base = face-p['lens']
    grid_base = lens_base-p['grid']
    board_base = grid_base-p['pcb']
    validate(p,board_base)
    q, qr = p['panel'], p['panel_r']
    clear = w+p['fit']
    pocket = q+2*p['fit']
    rear = square(s,0,seam,rad).cut(square(s-2*w,p['back'],seam+e,rad-w))
    rear = rear.faces('<Z').edges().chamfer(p['edge'])
    rear = rear.faces('>Z').edges().chamfer(p['easing'])
    front = square(s,seam,d,rad).faces('<Z').edges().chamfer(p['easing'])
    tongue = square(s-2*clear,p['joint'],seam+e,rad-clear).faces('<Z').edges().chamfer(p['easing'])
    front = front.union(tongue)
    front = front.cut(square(pocket,p['joint']-e,face,qr+p['fit']))
    front = front.cut(square(p['window'],face-e,d+e,p['window_r']))
    front = front.faces('>Z').edges().chamfer(p['edge'])
    lens = square(q,lens_base,face,qr)
    grid = pixel_mask(p,grid_base,lens_base)
    front,rear = hardware(p,front,rear,board_base)
    parts = {}
    for name, part, color, rot in [
            ('front_frame',front,'#254257',90), ('diffuser',lens,'#F3F3EB',90),
            ('diffuser_frame',grid,'#283540',-90), ('rear_shell',rear,'#344F61',-90)]:
        parts[name] = dict(shape=orient(part,p), color=color, print_rotate=[rot,0,0])
    for name, sign in [('stand_left',-1), ('stand_right',1)]:
        parts[name] = dict(shape=foot(p,sign*p['foot_x']),color='#20968E',print_rotate=[0,90,0])
    return parts


def export_local(out, p):
    """Standalone export without the optional cad runner."""
    from pathlib import Path
    import json
    import trimesh
    target = Path(out)
    target.mkdir(parents=True,exist_ok=True)
    layout = trimesh.Scene()
    x = 0.
    for name,item in build(p).items():
        part = item["shape"].val()
        if not part.isValid() or len(part.Solids()) != 1:
            raise ValueError("Invalid CAD part: "+name)
        part.exportStep(str(target/(name+".step")))
        for axis,angle in zip(((1,0,0),(0,1,0),(0,0,1)),item["print_rotate"]):
            if angle:
                part = part.rotate((0,0,0),axis,angle)
        vv,ff = part.tessellate(0.04,0.10)
        mesh = trimesh.Trimesh([v.toTuple() for v in vv],ff,process=True)
        if not mesh.is_volume:
            raise ValueError("Invalid triangulation: "+name)
        mesh.apply_translation(-mesh.bounds[0])
        mesh.export(target/(name+".stl"))
        scene = trimesh.Scene()
        scene.add_geometry(mesh.copy(),node_name=name,geom_name=name)
        scene.export(target/(name+".3mf"))
        mesh.apply_translation([x,0,0])
        layout.add_geometry(mesh,node_name=name,geom_name=name)
        x = mesh.bounds[1][0]+10.
    layout.export(target/"parts.3mf")
    (target/"params.json").write_text(json.dumps(p,indent=2))


if __name__ == "__main__":
    import argparse
    import json
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",default="guild16")
    cli.add_argument("--set",action="append",default=[],metavar="KEY=JSON")
    args = cli.parse_args()
    params = PARAMS.copy()
    for pair in args.set:
        key, raw = pair.split("=",1)
        if key not in params:
            cli.error("Unknown parameter: "+key)
        params[key] = json.loads(raw)
    export_local(args.out,params)
