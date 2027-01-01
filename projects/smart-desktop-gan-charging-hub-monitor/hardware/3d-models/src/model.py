"""DockPower 140 | Creative Guild | MIT. All coordinates mm, front is -Y.
Local face coordinates (x,v,n): v up the slope, n outward from the cosmetic surface.
"""
from math import radians, sin, cos, tan, pi, sqrt
import cadquery as cq

PARAMS = dict(width=124., depth=82., height=44., tilt=15., knee=5.4,
    floor=1.6, roof=1.65, wall=2.2, back=1.4, nose=1.8, corner=4.,
    panel_w=112.,panel_h=34.5,panel_r=5.,panel_t=1.6,seat=1.8,fit=.22,
    front_t=3.6, ramp_bottom=6.03, ramp_top=6.28, face_lift=.62,head_clear=.20,head_z_clear=.15, throat_r=2.5,
    ips_x=-25., ips_w=41.6,ips_h=31.2,ips_r=1.6, ips_throat=51.,ips_clear_h=33.8,
    usb_x=31.,usb_w=10.,usb_h=4.4,usb_r=2.1,usb_pitch=9.,led_x=43.,led_d=2.6,
    io_throat=26.,io_clear_h=32.6,pcb_w=110.,pcb_d=68.,pcb_y=-4.8,pcb_z=4.25,pcb_t=1.6,
    post_dx=102.,post_dy=60.,post_d=8.4,m3_hole=3.4,m3_insert=4.1,
    latch_x=58.5,latch_front=-26.,latch_rear=32.5,latch_od=6.2,latch_pilot=2.,
    latch_depth=9.,latch_clear=2.8,latch_head=5.25,heat_w=82.,heat_d=48.,heat_r=3.,
    fan_x=22.,fan_z=22.,fan_pitch=32.,fan_hole=3.5,fan_d=38.,fan_pitch_v=4.15,
    grille_count=9,grille_slot=2.8,xt_x=-34.,dc_x=-9.,jack_z=23.,xt_w=16.6,xt_h=8.7,
    xt_r=1.6,xt_pitch=23.,xt_hole=3.4,dc_d=12.2,
    wheel_y=-6.,wheel_z=24.,wheel_d=23.,wheel_depth=7.4,wheel_inset=.15,
    cup_od=33.,cup_id=28.,cup_depth=10.5,cup_web=2.4,bushing=7.25,
    recess_d=13.,recess_t=2.65,shaft_d=6.2,shaft_flat=2.05,shaft_skin=1.5,
    vent_step=3.7,vent_w=2.15,vent_h=21.,vent_z=23.,vent_last=26.,n_left=13,n_right=4,
    rim=1.0,inner_r=1.1,edge_break=.35,grooves=52,knurl=.45,
    tick_r=8.25,tick_d=2.,tick_depth=.55,top_count=17,top_step=3.6,top_slot=1.9,
    top_x=-21.,top_y=-7.,top_len=15.,top_fall=6.,
    lcd_w=46.5,lcd_h=33.,lcd_t=3.1,lcd_gap=.18,glass_w=41.1,glass_h=30.7,glass_r=1.4,
    pipe_d=2.2,pipe_base=3.6,pipe_t=1.6,pipe_gap=.2,plate_w=88.,plate_d=54.,
    plate_t=2.,plate_glue=.15,slug_clear=.4,slug_bottom=.2,plate_r=4.,
    jack_w=9.35,jack_h=3.75,jack_depth=10.,jack_recess=.2,fan_size=40.,fan_depth=10.,
    board_head=5.5,board_head_h=.8,io_w=33.6,io_h=31.6,io_depth=1.0,io_x=34.,io_left=20.8,io_right=47.7,
    io_pilot=1.6,io_post=5.4,io_bore=2.3,io_screw_depth=6.,
    shaft_tip=2.0,encoder_side=13.,encoder_t=12.)


def prism(w,pts):
    return cq.Workplane('YZ').polyline(pts).close().extrude(w/2,both=True)


def block(a,b,c,x=0,y=0,z=0,r=0):
    v=cq.Workplane('XY').box(a,b,c)
    if r: v=v.edges('|Z').fillet(r)
    return v.translate((x,y,z))


def tube(d,z0,z1,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,z0)).circle(d/2).extrude(z1-z0)


def front(p,obj):
    h=(p['height']+p['knee'])/2+p['face_lift']
    y=-p['depth']/2+(h-p['knee'])*tan(radians(p['tilt']))
    return obj.rotate((0,0,0),(1,0,0),90-p['tilt']).translate((0,y,h))


def side(p,obj):
    return obj.rotate((0,0,0),(0,1,0),90).translate((p['width']/2,p['wheel_y'],p['wheel_z']))


def rear(p,obj):
    return obj.rotate((0,0,0),(1,0,0),90).translate((0,p['depth']/2,0))


def part(s,c,rx=0,ry=0):
    return dict(shape=s,color=c,print_rotate=[rx,ry,0])


def mounts(p):
    return [(i*p['latch_x'],y) for i in (-1,1) for y in (p['latch_front'],p['latch_rear'])]


def posts(p):
    return [(i*p['post_dx']/2,p['pcb_y']+j*p['post_dy']/2) for i in (-1,1) for j in (-1,1)]


def rows(p):
    return [(1.5-i)*p['usb_pitch'] for i in range(4)]


def countersink(part,x,y,bore,head,height):
    cone=cq.Solid.makeCone(head/2,bore/2,(head-bore)/2,(x,y,0),(0,0,1))
    return part.cut(tube(bore,-1,height+1,x,y)).cut(cone)


def bottom(p):
    b=p['floor']
    s=block(p['width'],p['depth'],b,z=b/2,r=p['corner'])
    s=s.faces('<Z').edges().chamfer(p['edge_break'])
    s=s.cut(block(p['heat_w'],p['heat_d'],b*3,y=p['pcb_y'],r=p['heat_r']))
    for x,y in posts(p):
        s=s.union(tube(p['post_d'],b/2,p['pcb_z'],x,y))
        s=s.cut(tube(p['m3_insert'],-1,p['pcb_z']+1,x,y))
    for x,y in mounts(p):
        s=countersink(s,x,y,p['latch_clear'],p['latch_head'],b)
    return s


def shell(p):
    w,d,h,k,b=p['width'],p['depth']/2,p['height'],p['knee'],p['floor']
    a=tan(radians(p['tilt']))
    body=prism(w,[(-d,b),(-d,k),(-d+(h-k)*a,h),(d,h),(d,b)])
    # Round the three upright runs at each end before rolling the roof edge.
    body=body.edges().filter(lambda e: e.BoundingBox().zlen>0.1).fillet(p['corner'])
    body=body.faces('>Z').edges().fillet(p['rim'])
    z=h-p['roof']
    def inside(v): return -d+(v-k)*a+p['front_t']/cos(radians(p['tilt']))
    void=prism(w-2*p['wall'],[(-d+p['nose'],0),(-d+p['nose'],p['ramp_bottom']),
        (inside(p['ramp_top']),p['ramp_top']),(inside(z),z),(d-p['back'],z),(d-p['back'],0)])
    void=void.edges('|Z').fillet(p['inner_r'])
    body=body.cut(void)
    for i in range(p['top_count']):
        u=i-(p['top_count']-1)/2
        length=p['top_len']-p['top_fall']*(2*u/(p['top_count']-1))**4
        slit=cq.Workplane('XY',origin=(p['top_x']+p['top_step']*u,p['top_y'],z)).slot2D(length,p['top_slot'],90).extrude(2*p['roof'],both=True)
        body=body.cut(slit)
    for x,y in posts(p):
        if y<p['pcb_y']:
            body=body.cut(tube(p['board_head']+2*p['head_clear'],0,
                p['pcb_z']+p['pcb_t']+p['board_head_h']+p['head_z_clear'],x,y))
    g=p['fit']
    body=body.cut(front(p,block(p['panel_w']+2*g,p['panel_h']+2*g,2*p['seat'],r=p['panel_r']+g)))
    for x,width,high in [(p['ips_x'],p['ips_throat'],p['ips_clear_h']),
                          ((p['usb_x']+p['led_x'])/2,p['io_throat'],p['io_clear_h'])]:
        body=body.cut(front(p,block(width,high,p['front_t']*4,x,r=p['throat_r'])))
    # Two axial screws carry the insertion load through a separate I/O board.
    mount=p['jack_recess']+p['jack_depth']
    for x in (p['io_left'],p['io_right']):
        body=body.union(front(p,tube(p['io_post'],-mount,-p['seat'],x)))
        body=body.cut(front(p,tube(p['io_pilot'],-mount-1,-mount+p['io_screw_depth'],x)))
    for x,y in mounts(p):
        body=body.union(tube(p['latch_od'],b,z+.5,x,y))
        body=body.cut(tube(p['latch_pilot'],0,b+p['latch_depth'],x,y))
    return body


def faceplate(p):
    t=p['panel_t']
    panel=block(p['panel_w'],p['panel_h'],t,z=-t/2,r=p['panel_r'])
    panel=panel.cut(block(p['ips_w'],p['ips_h'],t*4,p['ips_x'],r=p['ips_r']))
    for v in rows(p):
        panel=panel.cut(block(p['usb_w'],p['usb_h'],t*4,p['usb_x'],v,r=p['usb_r']))
        panel=panel.cut(tube(p['led_d'],-2*t,t,p['led_x'],v))
    return front(p,panel.faces('>Z').edges().chamfer(p['edge_break']/3))


def exhaust(p,s):
    t=p['back']*4
    def hole(x,z,diam): return rear(p,tube(diam,-t,t,x,z))
    for i in (-1,1):
        for j in (-1,1):
            s=s.cut(hole(p['fan_x']+i*p['fan_pitch']/2,p['fan_z']+j*p['fan_pitch']/2,p['fan_hole']))
        s=s.cut(hole(p['xt_x']+i*p['xt_pitch']/2,p['jack_z'],p['xt_hole']))
    s=s.cut(hole(p['dc_x'],p['jack_z'],p['dc_d']))
    s=s.cut(rear(p,block(p['xt_w'],p['xt_h'],t,p['xt_x'],p['jack_z'],r=p['xt_r'])))
    for i in range(p['grille_count']):
        offset=(i-(p['grille_count']-1)/2)*p['fan_pitch_v']
        span=sqrt(p['fan_d']**2-4*offset**2)
        slot=cq.Workplane('XY').center(p['fan_x']+offset,p['fan_z']).slot2D(span,p['grille_slot'],90).extrude(t,both=True)
        s=s.cut(rear(p,slot))
    return s


def intake(p,s):
    for sign,num in [(-1,p['n_left']),(1,p['n_right'])]:
        holes=[(p['vent_last']-i*p['vent_step'],p['vent_z']) for i in range(num)]
        tool=cq.Workplane('YZ',origin=(sign*p['width']/2,0,0)).pushPoints(holes).slot2D(p['vent_h'],p['vent_w'],90).extrude(p['wall']*2,both=True)
        s=s.cut(tool)
    depth=p['cup_depth']
    s=s.union(side(p,tube(p['cup_od'],-depth,-p['wall']/2)))
    s=s.cut(side(p,tube(p['cup_id'],-depth+p['cup_web'],1)))
    return s.cut(side(p,tube(p['bushing'],-depth-1,1)))


def wheel(p):
    outer=-p['wheel_inset']
    start=outer-p['wheel_depth']
    # Fine axial knurl with alternating flat lands and V cuts.
    path=[]
    for j in range(p['grooves']):
        for fraction,cut in [(0,0),(.23,0),(.61,p['knurl'])]:
            a=2*pi*(j+fraction)/p['grooves']
            rr=p['wheel_d']/2-cut
            path.append((rr*cos(a),rr*sin(a)))
    dial=cq.Workplane('XY',origin=(0,0,start)).polyline(path).close().extrude(p['wheel_depth'])
    dial=dial.cut(tube(p['tick_d'],outer-p['tick_depth'],outer+1,-p['tick_r']))
    dial=dial.cut(tube(p['recess_d'],start-1,start+p['recess_t']))
    shaft=tube(p['shaft_d'],start-1,outer-p['shaft_skin'])
    size=p['wheel_d']
    shaft=shaft.cut(block(size,size,size,y=size/2+p['shaft_flat']))
    return side(p,dial.cut(shaft))


def build(p):
    body=intake(p,exhaust(p,shell(p)))
    return dict(hood=part(body,'#96A9B8',180), tray=part(bottom(p),'#233243'),
                fascia=part(faceplate(p),'#1B2534',p['tilt']-90), dial=part(wheel(p),'#EF8935',ry=90))
