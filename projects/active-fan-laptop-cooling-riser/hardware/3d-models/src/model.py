"""AeroCool Stand | 2026 Creative Guild Contributors | MIT | mm, Z up."""
from math import sin,cos,tan,radians,degrees,atan2,sqrt,pi
from types import SimpleNamespace
import cadquery as cq

PARAMS = dict(angle=25, settings=[15,21,25,29,32,35],low_stop=False,
    axle=13, half=106, rail=14, depth=20, span=186, bridge_centers=[28,152],bridge_width=20,bridge_top=6,bridge_thick=11,
    gap=.5,foot=1,base=12,base_end=181,base_top=10.5,heel=150,
    stay=113,stay_r=5.8,stay_w=10,seat=7.5,pin=3,seat_gap=.35,
    claw_w=10,claw_r=5.7,claw_len=28,adjust=7.2,pad=2.5,
    fan=80,fan_depth=15,fan_y=90,fan_pitch=88,fan_holes=71.5,case_w=178,case_d=102,cover=3.6,
    guide_w=5,guide_z=-12.4,guide_offset=43.5,
    wing_y=172,wing_len=168,wing_r=31,wing_w=23,wing_t=4.8,wing_floor=1,wing_boss=11.8,
    hinge_d=5.6,stay_pin_hole=3.2,wing_d=4.6,head_d=9.2,heel_under=6.4,heel_top=13,
    strip_w=3.5,strip_h=12.4,strip_len=136,strip_y=89,
    rack_nose=8, ramp_end=22, tooth_run=.8,
    latch_x=68,ear_w=12,ear_l=15,pocket_gap=.45,mag_d=8.4,mag_depth=2.15,mag_t=2,ear_y=8,
    vent_start=11,vent_pitch=7,vent_gap=5.05,vent_n=4,vent_sectors=5,vent_sweep=62,spiral=10,
    grommet_d=8.6,grommet_sink=.4,fan_bore=4.7,
    rebate=3.1,track_h=1.5,track_bottom=-11,wall=3,skirt_bottom=-8.8,
    cable_w=7,cable_exit=-6,cable_web=1.6,web_gap=4.2,web_height=11,
    wing_cut=117,wing_cut_w=10,wing_cut_x=72,
    dock_angle=55,hinge_tape=.2,leaf_t=2.2,leaf_w=54,leaf_half=28,leaf_r=19,stay_hinge=22,
    socket=42,tongue=1.8,prop_t=2,prop_w=14,prop_clear=.6,slot_span=3.6,slot_offset=-.8,
    bevel=.55,wing_relief=3.6,wing_space=26,beam_slot=86,beam_slot_w=8,
    key_flange=2,key_extra=5,link_slot=77,link_slot_w=4,tip=5,edge_round=1.2)
INK='#24374D'; FOG='#D8E3EA'; TEAL='#08B6AA'; BLUE='#375572'

def box(w,d,h,x,y,z,r=0):
    b=cq.Workplane('XY').box(w,d,h)
    if r: b=b.edges('|Z').fillet(r)
    return b.translate((x,y,z))

def side(x,w,pts):
    return cq.Workplane('YZ',origin=(x-w/2,0,0)).polyline(pts).close().extrude(w)

def roundbar(x,w,L,r):
    return cq.Workplane('YZ',origin=(x-w/2,L/2,0)).slot2D(L+2*r,2*r).extrude(w)

def rx(s,a):
    return s.rotate((0,0,0),(1,0,0),a) if a else s

def kinematics(d,a):
    t=radians(a); y=d.span*cos(t); z=d.span*sin(t)+d.axle
    if not a: return y,z,y-d.stay,z,0
    dy=sqrt(d.stay**2-(z-d.seat)**2)
    return y,z,y-dy,d.seat,degrees(atan2(z-d.seat,dy))

def hole(x,y,z,r,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)

def bore(x,w,y,z,dia,peak=False):
    r=dia/2
    wp=cq.Workplane('YZ',origin=(x-w/2-1,y,z))
    if peak:
        k=r/sqrt(2)
        return wp.moveTo(-k,-k).threePointArc((0,r),(k,-k)).lineTo(0,-2*k).close().extrude(w+2)
    return wp.circle(r).extrude(w+2)

def slot(x,y,z,r,R,start,stop,h):
    def pt(r,a):return r*cos(radians(a)),r*sin(radians(a))
    mid=(start+stop)/2
    return (cq.Workplane('XY',origin=(x,y,z)).moveTo(*pt(r,start)).threePointArc(pt(r,mid),pt(r,stop))
        .lineTo(*pt(R,stop)).threePointArc(pt(R,mid),pt(R,start)).close().extrude(h))

def cutmany(s,tools):
    return s.cut(cq.Compound.makeCompound([v.val() for v in tools]))

def build(p):
    d=SimpleNamespace(**p); a=d.angle; O={}
    assert not a or a in d.settings
    assert d.case_w/2 < d.half-d.rail and d.fan_pitch+d.fan < d.case_w-2*d.wall
    assert d.fan_depth + d.bridge_top*(-1) < -d.track_bottom-d.track_h
    teeth=[kinematics(d,u)[2] for u in d.settings]
    assert min(v-u for u,v in zip(teeth,teeth[1:])) > d.pin+d.seat_gap+d.tooth_run+2
    assert d.wing_floor+d.wing_t < min(d.heel_under,d.axle-d.depth/2+d.wing_relief)
    def emit(n,s,col,angle=0,mode='up'):
        rot=[-angle,0,0]
        if mode=='side': rot[1]=90
        if mode=='down': rot[0]+=180
        if mode=='front': rot[0]+=90
        if mode=='rear': rot[0]-=90
        O[n]=dict(shape=s,print_rotate=rot,color=col)
    def deck(s): return rx(s,a).translate((0,0,d.axle))
    edge=d.half-d.rail; rail_x=d.half-d.rail/2
    bx=d.half+d.gap+d.base/2; sx=bx+d.base/2+d.gap+d.stay_w/2
    top=d.depth/2; z0=d.bridge_top; h=d.cover
    Y,Z,y,z,b=kinematics(d,a)
    frame=None
    for i,label in [(-1,'L'),(1,'R')]:
        arm=side(i*rail_x,d.rail,[(-top,-top+d.tip),(-top,top-d.tip),(-top+d.tip-1,top),
            (d.span+top-d.tip+1,top),(d.span+top,top-d.tip),(d.span+top,-top+d.tip),
            (d.span+top-d.tip,-top),(-top+d.tip,-top)])
        arm=arm.edges('|X').fillet(d.edge_round)
        arm=arm.faces('<Z').edges('|Y').chamfer(d.bevel)
        if i>0:
            arm=arm.cut(box(d.rail+2,d.wing_space,d.wing_relief+1,rail_x,d.wing_y,-top+(d.wing_relief-1)/2))
        arm=arm.cut(box(d.strip_w,d.strip_len,d.strip_h+1,i*rail_x,d.strip_y,-top+(d.strip_h-1)/2))
        for yy in [0,d.span]: arm=arm.cut(bore(i*rail_x,d.rail,yy,0,d.hinge_d,True))
        frame=arm if frame is None else frame.union(arm)
        # Load is toward the vertical nose of each seat. The rear flank is relieved.
        pts=[(-d.rack_nose,d.foot),(d.heel,d.foot),(d.heel,d.heel_under),(d.base_end,d.heel_under),
             (d.base_end,d.heel_top),(d.heel,d.heel_top),(d.heel-d.rack_nose/2,d.base_top)]
        for setting in reversed(d.settings):
            pin_y=kinematics(d,setting)[2]; q=d.pin/2
            pts.extend([(pin_y+q+d.seat_gap+d.tooth_run,d.base_top),(pin_y+q+d.seat_gap,d.seat-q),
                        (pin_y-q,d.seat-q),(pin_y-q,d.base_top)])
        pts.extend([(d.ramp_end,d.base_top),(d.rack_nose,d.axle+d.rack_nose),(-d.rack_nose,d.axle+d.rack_nose)])
        sole=side(i*bx,d.base,pts).cut(bore(i*bx,d.base,0,d.axle,d.hinge_d))
        corners=[e for e in sole.edges('|X').vals() if e.Center().y < d.rack_nose+.01 or e.Center().y > d.base_end-.01]
        sole=sole.newObject(corners).fillet(d.edge_round)
        if i>0:
            r=d.wing_d/2; k=r/sqrt(2)
            sole=sole.cut(cq.Workplane('XY',origin=(bx,d.wing_y,0)).moveTo(-k,k).threePointArc((r,0),(-k,-k)).lineTo(-2*k,0).close().extrude(d.heel_top+1))
        emit('rack_'+label,sole,BLUE,mode='side')
        link=roundbar(i*sx,d.stay_w,d.stay,d.stay_r)
        link=link.faces('<X').edges().chamfer(d.bevel)
        link=link.cut(cq.Workplane('YZ',origin=(i*sx-d.stay_w/2-1,d.stay/2,0)).slot2D(d.link_slot,d.link_slot_w).extrude(d.stay_w+2))
        link=link.cut(bore(i*sx,d.stay_w,0,0,d.stay_pin_hole)).cut(bore(i*sx,d.stay_w,d.stay,0,d.hinge_d))
        emit('stay_'+label,rx(link,b).translate((0,y,z)),TEAL,b,'side')
        c=0 if a else 90
        stop=roundbar(i*(edge-d.gap-d.claw_w/2),d.claw_w,d.claw_len-d.claw_r,d.claw_r)
        stop=stop.faces('<X').edges().chamfer(d.bevel)
        for yy in [0,d.adjust]: stop=stop.cut(bore(i*(edge-d.gap-d.claw_w/2),d.claw_w,yy,0,d.hinge_d))
        stop=rx(stop,90).translate((0,0,-d.adjust if d.low_stop else 0))
        emit('stop_'+label,deck(rx(stop,c)),TEAL,a+c,'side')
    cap=box(d.case_w,d.case_d,h,0,d.fan_y,z0+h/2,5)
    for j,cy in zip((-1,1),d.bridge_centers):
        beam=box(2*edge+2,d.bridge_width,d.bridge_thick,0,cy,top-d.bridge_thick/2)
        beam=beam.cut(cq.Workplane('XY',origin=(0,cy,top-d.bridge_thick-1)).slot2D(d.beam_slot,d.beam_slot_w).extrude(d.bridge_thick+2))
        mouth=d.fan_y+j*d.case_d/2
        for i in [-1,1]:
            mx=i*d.latch_x; my=mouth+j*d.ear_y
            notch=box(d.ear_w+2*d.pocket_gap,d.ear_l+2*d.pocket_gap+2,d.bridge_thick+2,
                      mx,mouth+j*(d.ear_l/2-1),top-d.bridge_thick/2)
            beam=beam.cut(notch)
            floor=top-d.bridge_thick
            key=box(d.ear_w+d.key_extra,d.ear_l+d.key_extra,d.key_flange,mx,my,floor-d.key_flange/2,2)
            key=key.union(box(d.ear_w,d.ear_l-1,z0-floor+1,mx,my,(floor+z0-1)/2,1))
            key=key.cut(hole(mx,my,z0-d.mag_depth,d.mag_d/2,d.mag_depth+1))
            emit('key_'+('F' if j<0 else 'B')+('L' if i<0 else 'R'),deck(key),TEAL,a)
            ear=box(d.ear_w,d.ear_l+2,h,mx,mouth+j*(d.ear_l/2-1),z0+h/2,2)
            cap=cap.union(ear).cut(hole(mx,my,z0-1,d.mag_d/2,d.mag_depth+1))
        frame=frame.union(beam)
    emit('yoke',deck(frame),FOG,a,'down')
    for i,label in [(-1,'front'),(1,'rear')]:
        gy=d.fan_y+i*d.guide_offset
        guide=box(d.case_w,d.guide_w,z0-d.guide_z,0,gy,(z0+d.guide_z)/2)
        guide=guide.cut(box(d.case_w+2,d.rebate+1,d.track_h,0,gy-i*(d.guide_w-d.rebate+1)/2,d.track_bottom+d.track_h/2))
        if i<0: guide=guide.cut(box(d.cable_w,d.guide_w+2,z0-d.cable_exit+1,0,gy,(z0+d.cable_exit+1)/2))
        emit('filter_'+label,deck(guide),BLUE,a,label)
    holes=[]
    for i in (-1,1):
        fx=i*d.fan_pitch/2
        for m in range(d.vent_n):
            r=d.vent_start+m*d.vent_pitch
            for k in range(d.vent_sectors):
                t=360*k/d.vent_sectors+d.spiral*m
                holes.append(slot(fx,d.fan_y,z0-1,r,r+d.vent_gap,t,t+d.vent_sweep,h+2))
        for u in (-1,1):
            for v in (-1,1):
                xx=fx+u*d.fan_holes/2; yy=d.fan_y+v*d.fan_holes/2
                holes.append(hole(xx,yy,z0-1,d.fan_bore/2,h+2).union(hole(xx,yy,z0-1,d.grommet_d/2,1+d.grommet_sink)))
        cap=cap.union(box(d.wall,2*d.guide_offset-d.guide_w-1,z0-d.skirt_bottom+1,
                     i*(d.case_w-d.wall)/2,d.fan_y,(z0+d.skirt_bottom+1)/2))
        cap=cap.union(box(d.cable_web,d.fan, d.web_height+1,i*(d.web_gap+d.cable_web)/2,d.fan_y,z0-(d.web_height-1)/2))
    cap=cutmany(cap,holes)
    emit('plenum',deck(cap),INK,a,'down')
    wing=box(d.wing_len,d.wing_w,d.wing_t,d.wing_len/2,0,d.wing_t/2)
    for x,r in [(0,d.wing_boss),(d.wing_len,d.wing_r)]:
        wing=wing.union(cq.Workplane('XY').center(x,0).circle(r).extrude(d.wing_t))
    wing=wing.faces('>Z').edges().chamfer(d.bevel)
    wing=wing.cut(hole(0,0,-1,d.wing_d/2,d.wing_t+2))
    wing=wing.cut(cq.Solid.makeCone(d.head_d/2,d.wing_d/2,(d.head_d-d.wing_d)/2))
    wing=wing.cut(cq.Workplane('XY',origin=(d.wing_cut_x,0,-1)).slot2D(d.wing_cut,d.wing_cut_w).extrude(d.wing_t+2))
    # Two fabric hinges along X. The short brace engages a through-slot from the back.
    pitch=radians(d.dock_angle); A=d.leaf_half+d.stay_hinge-d.socket*cos(pitch); B=d.socket*sin(pitch)
    L=sqrt(A*A+B*B)+d.tongue; slope=degrees(atan2(B,A)) if a else 0
    incline=d.dock_angle if a else 0; wp=d.wing_len
    wing=wing.cut(box(d.prop_w+2*d.prop_clear,L+2*d.prop_clear,d.prop_t+d.prop_clear+1,
                    wp,d.stay_hinge-L/2,d.wing_t+(1-d.prop_t-d.prop_clear)/2))
    pad=box(d.leaf_w,2*d.leaf_half,d.leaf_t,0,d.leaf_half,d.leaf_t/2,d.leaf_r)
    pad=pad.cut(box(d.prop_w+2*d.prop_clear,d.slot_span,d.leaf_t+2,0,d.socket+d.slot_offset,d.leaf_t/2))
    blade=box(d.prop_w,L,d.prop_t,0,-L/2,-d.prop_t/2)
    def pivot(s):return s.rotate((0,0,0),(0,0,1),0 if a else 180).translate((bx,d.wing_y,d.wing_floor))
    emit('wing',pivot(wing),BLUE)
    emit('phone_leaf',pivot(rx(pad,incline).translate((wp,-d.leaf_half,d.wing_t+d.hinge_tape))),INK,incline)
    emit('phone_prop',pivot(rx(blade,-slope).translate((wp,d.stay_hinge,d.wing_t+d.hinge_tape))),TEAL,-slope)
    return O
