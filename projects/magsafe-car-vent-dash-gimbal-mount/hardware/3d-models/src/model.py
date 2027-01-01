"""MagVent Pro #96 | MIT | Creative Guild Contributors, 2026.
Local axes X right, Y down the phone, Z into the vent. Dimensions in mm.
"""
import cadquery as cq
from math import cos, sin, radians, sqrt

PARAMS=dict(
    ball_d=17., stem_r=4.65, cup_gap=.28, face=-17.5, back=-10.5,
    head_d=65.6, magnet_od=56., magnet_id=46., magnet_thickness=2.2,
    ring_gap=.25, pocket=2.25, hub=15.3, window_r=21.4, spoke_count=6,
    drop=77., keel_width=34., keel_end_gap=2., foot_height=5., shoe_t=5.,
    toe_x=13., toe_w=11., phone_t=10., lip_gap=1.4, lip_h=3.6, lip_t=2.6,
    shoe_bolt_x=10.5, shoe_bolt_inset=9., shoe_top_inset=15., shoe_gap=.2,
    cable_d=3.5, clip_gap=.18, throat=3., clip_wall=2.25,
    socket_root=12., socket_end=1.15, collar_r=16.6, collar_front=-8.,
    collar_bore=8.85, seal_id=14.5, seal_cs=3.5, seal_play=.26,
    pitch=3., thread_h=1.25, base_width=2.02, crest_width=.88,
    radial_play=.28, flank_play=.23, collar_grips=40, grip_r=1.15,
    frame_front=19., wall=5., frame_w=21., rail_y=18., rail_h=6.4, rail_w=14.,
    guide_start=48., guide_t=8., thrust_t=3.6, wheel_t=10.2, wheel_r=14.,
    float_gap=.34, wheel_grips=32, screw_root=5., flat_h=5.4, guide_gap=.28,
    min_depth=14., stroke=12., extension=6., tip_gap=.8, blade_w=9.6,
    tip_t=3.6, barb=5.8, pad=1.5, wing_reach=27., wing_w=12., pad_drop=15.,
    pilot=2.45, clearance=3.45, head_recess=6.5, counter_depth=2.2, drill=9.,
    dash_x=80., dash_z=26., deck_top=32., deck_t=5.6, curvature=220.,
    deck_w=57., deck_len=50., deck_centre=42., arm_w=16., arm_t=15.,
    edge=.7, round_end=3., rail_round=1.5, spoke_span=43., spoke_sweep=13.,
    slot_w=12., slot_start=34., slot_end=60., vane_groove=1.3, vane_length=11.,
    pole_trim=.08, base_round=10., dash_sweep=20., seam=.2, clip_offset=3.2,
    heel_skin=1.5, foot_round=1.8, cap_extra=4.6, guide_round=.8,
    knurl_offset=.58, thread_overlap=.16, seal_clearance=.16, lead=.55,
    mark_count=3, mark_pitch=4., mark_width=2.25, mark_angle=26.,
    deck_line=2., deck_inset=4., line_depth=.75, arch_window=4.2,
    hook_round=1.2, shoulder=2.1, spoke_fillet=1.5, deck_rise=2.3)

INK='#283949'; STEEL='#93a8b6'; DARK='#182635'; AMBER='#f58535'; BLUE='#466174'

def box(w,h,a,b,x=0,y=0,r=0):
    s=cq.Workplane('XY',origin=(x,y,a)).box(w,h,b-a,centered=(True,True,False))
    return s.edges('|Z').fillet(r) if r else s

def cyl(rad,a,b,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,a)).circle(rad).extrude(b-a)

def sphere(r,trim):
    # A tiny non-contact pole flat avoids degenerate spherical-pole STL facets.
    return cq.Workplane('XY').sphere(r).intersect(cyl(r+1,-r+trim,r+1))

def sided(s): return s.rotate((0,0,0),(1,0,0),-90)

def polar(r,deg):
    t=radians(deg)
    return (r*cos(t),r*sin(t))

def turn(s,deg): return s.rotate((0,0,0),(0,0,1),deg)

def teeth(a,root,low,high,female=False):
    # Both mating helices use the same phase at Z=0. Extend and trim on flat ends.
    pitch=a.pitch
    z=(int(low//pitch)-1)*pitch
    rise=(int(high//pitch)+2)*pitch-z
    r=root+(a.radial_play if female else 0)
    w=a.flank_play if female else 0
    h=a.thread_h
    dr=a.thread_overlap
    wide=a.base_width/2+w+dr*(a.base_width-a.crest_width)/(2*h)
    narrow=a.crest_width/2+w
    assert 2*wide < pitch
    path=cq.Wire.makeHelix(pitch,rise,r,center=(0,0,z))
    pts=[(r-dr,z-wide),(r+h,z-narrow),(r+h,z+narrow),(r-dr,z+wide)]
    rib=cq.Workplane('XZ').polyline(pts).close().sweep(path,isFrenet=True)
    return cyl(r,z-pitch,z+rise+pitch).union(rib).intersect(cyl(r+h+1,low,high))

def fluted(a,r,lo,hi,count):
    pts=[polar(r+a.knurl_offset,360*i/count) for i in range(count)]
    grooves=cq.Workplane('XY',origin=(0,0,lo-1)).pushPoints(pts).circle(a.grip_r).extrude(hi-lo+2,combine=False)
    return cyl(r,lo,hi).edges('%Circle').fillet(a.edge).cut(grooves)

def rotor(a):
    face,back=a.face,a.back
    end=a.drop-a.keel_end_gap
    disk=cyl(a.head_d/2,face,back).edges('%Circle').fillet(a.edge)
    keel=box(a.keel_width,end,face,back,0,end/2,a.round_end).edges("not |Z").fillet(a.edge)
    oval=box(a.slot_w,a.slot_end-a.slot_start,face-1,back+1,0,(a.slot_start+a.slot_end)/2,a.slot_w/2-.01)
    head=disk.union(keel).cut(oval)
    for d in [-1,1]:
        head=head.cut(cyl(a.pilot/2,face+a.heel_skin,back+1,d*a.shoe_bolt_x,a.drop-a.shoe_bolt_inset))
    ring=cyl(a.magnet_od/2+a.ring_gap,face-1,face+a.pocket).cut(cyl(a.magnet_id/2-a.ring_gap,face-2,back+1))
    head=head.cut(ring)
    # Broad curved vanes preserve continuous bridges between hub and bezel.
    ri,ro,span,sweep=a.hub,a.window_r,a.spoke_span,a.spoke_sweep
    port=(cq.Workplane('XY',origin=(0,0,face-1)).moveTo(*polar(ri,0))
          .threePointArc(polar(ri,span/2),polar(ri,span)).lineTo(*polar(ro,span+sweep))
          .threePointArc(polar(ro,span/2+sweep),polar(ro,sweep)).close().extrude(back-face+2)
          .edges('|Z').fillet(a.spoke_fillet))
    for i in range(a.spoke_count): head=head.cut(turn(port,i*360/a.spoke_count))
    # Three indexing cuts in the raised boss, below the phone contact plane.
    for i in range(a.mark_count):
        dx=(i-(a.mark_count-1)/2)*a.mark_pitch
        mark=box(a.mark_width,a.vane_length,face-1,face+a.vane_groove,dx,0,a.mark_width/2-.02)
        head=head.cut(turn(mark,a.mark_angle))
    socket=teeth(a,a.socket_root,back-.5,a.socket_end)
    return head.union(socket).cut(sphere(a.ball_d/2+a.cup_gap,a.pole_trim))

def saddle(a):
    bottom=a.drop
    z=a.back+a.shoe_gap; rear=z+a.shoe_t
    front=a.face-a.phone_t-a.lip_gap-a.lip_t
    shoe=box(a.keel_width,a.foot_height+a.shoe_top_inset,z,rear,0,bottom+(a.foot_height-a.shoe_top_inset)/2,a.round_end)
    for d in [-1,1]:
        x=d*a.toe_x
        toe=box(a.toe_w,a.foot_height,front,rear,x,bottom+a.foot_height/2).edges('|Y').fillet(a.foot_round)
        lip=box(a.toe_w,a.lip_h+a.foot_height/2,front,front+a.lip_t,x,bottom+(a.foot_height/2-a.lip_h)/2).edges('|Z').fillet(a.foot_round)
        shoe=shoe.union(toe).union(lip).cut(cyl(a.clearance/2,z-1,rear+1,d*a.shoe_bolt_x,bottom-a.shoe_bolt_inset))
    # C opening lies outboard. The central 15 mm stays clear for the connector.
    r=a.cable_d/2+a.clip_gap; rout=r+a.clip_wall
    x=a.toe_x+a.toe_w/2+a.clip_offset; zc=a.face-a.phone_t/2
    tab=(cq.Workplane('XZ',origin=(0,bottom+a.foot_height,0)).center(x,zc).circle(rout).extrude(a.foot_height))
    web=box(a.clip_offset+a.toe_w/2,a.foot_height,zc-rout,zc+rout,x-(a.clip_offset+a.toe_w/2)/2,bottom+a.foot_height/2)
    core=cq.Workplane('XZ',origin=(0,bottom+a.foot_height+1,0)).center(x,zc).circle(r).extrude(a.foot_height+2)
    opening=box(rout+1,a.foot_height+2,zc-a.throat/2,zc+a.throat/2,x+(rout+1)/2,bottom+a.foot_height/2)
    return shoe.union(web).union(tab).cut(core).cut(opening)

def seal_z(a):
    return sqrt(((a.ball_d+a.seal_cs)/2)**2-((a.seal_id+a.seal_cs)/2)**2)

def collar(a):
    seat=seal_z(a)+a.seal_cs/2
    back=seat+a.shoulder
    top=a.socket_end+a.seal_play+a.lead
    shell=fluted(a,a.collar_r,a.collar_front,back,a.collar_grips)
    screw=teeth(a,a.socket_root,a.collar_front-1,top,True)
    relief=cyl(a.seal_id/2+a.seal_cs+a.seal_clearance,top-.5,seat)
    return shell.cut(screw).cut(relief).cut(cyl(a.collar_bore,0,back+1))

def ball_stem(a,z):
    return sphere(a.ball_d/2,a.pole_trim).union(cyl(a.stem_r,0,z))

def yoke(a,front,stop):
    v=a.rail_y; high=2*v+a.rail_h
    frame=ball_stem(a,front-.5).union(box(a.frame_w,high,a.frame_front,front,r=a.round_end))
    for d in [-1,1]:
        rail=box(a.rail_w,a.rail_h,front-1,a.guide_start,0,d*v,a.rail_round)
        frame=frame.union(rail).cut(cyl(a.pilot/2,a.guide_start-a.drill,a.guide_start+1,0,d*v))
    bridge=box(a.frame_w,high,stop-a.thrust_t,stop,r=a.round_end)
    bridge=bridge.cut(cyl(a.screw_root+a.thread_h+a.guide_gap,front,stop+1))
    return frame.union(bridge)

def wings(a):
    u=a.guide_start; g=u+a.guide_t; v=a.rail_y; high=2*v+a.rail_h
    cap=box(a.frame_w,high+a.cap_extra,u+a.seam,g,r=a.round_end)
    for d in [-1,1]:
        wing=box(a.wing_reach+a.wing_w,a.wing_w,u+a.seam,g,d*a.wing_reach/2,a.pad_drop,a.round_end)
        cap=cap.union(wing)
        vent=box(a.wing_w*.55,a.wing_w*.53,u-1,g+1,d*a.wing_reach*.61,a.pad_drop,a.foot_round)
        cap=cap.cut(vent)
    # Guide is flat on two sides. Crest tips clear even when the hook extends.
    cap=cap.cut(box(2*(a.screw_root+a.thread_h+a.guide_gap),a.flat_h+2*a.guide_gap,u-1,g+1,r=a.guide_round))
    for d in [-1,1]:
        cap=cap.cut(cyl(a.clearance/2,u-1,g+1,0,d*v)).cut(cyl(a.head_recess/2,g-a.counter_depth,g+1,0,d*v))
    return cap

def drive(a,front,w0,w1):
    k=front+a.tip_gap
    end=a.guide_start
    h=end+a.guide_t+a.pad+a.min_depth
    wheel=fluted(a,a.wheel_r,w0,w1,a.wheel_grips).cut(teeth(a,a.screw_root,w0-1,w1+1,True))
    rod=teeth(a,a.screw_root,k,end)
    flat=box(2*(a.screw_root+a.thread_h+1),a.flat_h,k-1,end+1)
    rod=rod.intersect(flat)
    blade=box(a.blade_w,a.flat_h,end-.1,h+a.tip_t).edges("|Z").fillet(a.edge)
    tip=box(a.blade_w,a.barb+a.flat_h,h,h+a.tip_t,0,a.barb/2).edges('|X').fillet(a.hook_round)
    hook=rod.union(blade).union(tip).translate((0,0,a.extension))
    return turn(wheel,-360*a.extension/a.pitch),hook

def plinth(a):
    z=a.deck_centre; top=a.deck_top; arm=a.dash_z
    # Cut an exact cylindrical underside. Adhesive follows the convex dash.
    underside=top+a.deck_t
    length=a.deck_len; start=z-length/2; finish=z+length/2
    block=(cq.Workplane('XZ',origin=(0,top+a.deck_t+a.deck_rise,z)).rect(a.deck_w,length)
           .extrude(a.deck_t+a.deck_rise).edges('|Y').fillet(a.base_round))
    block=block.cut(cyl(a.curvature,start-1,finish+1,0,underside+a.curvature))
    # Recessed continuous outline on the top face, clear of the adhesive.
    def race(inset):
        return (cq.Workplane('XZ',origin=(0,top+a.line_depth,z))
                .rect(a.deck_w-2*inset,length-2*inset).extrude(a.line_depth+1)
                .edges('|Y').fillet(a.base_round-inset))
    block=block.cut(race(a.deck_inset).cut(race(a.deck_inset+a.deck_line)))
    # Swept-back arch, with a rounded crest at the ball neck.
    profile=(cq.Workplane('YZ',origin=(-a.arm_w/2,0,0)).moveTo(0,arm-a.arm_t/2)
        .threePointArc((-a.arm_t/2,arm),(0,arm+a.arm_t/2))
        .lineTo(top+.5,arm+a.arm_t/2+a.dash_sweep).lineTo(top+.5,arm-a.arm_t/2+a.dash_sweep/2)
        .close().extrude(a.arm_w).edges('not |X').fillet(a.round_end))
    port=cq.Workplane('YZ',origin=(-a.arm_w,top*.58,arm+a.dash_sweep*.43)).circle(a.arch_window).extrude(2*a.arm_w)
    profile=profile.cut(port)
    return ball_stem(a,arm).union(profile).union(block).translate((a.dash_x,0,0))

def build(p):
    a=type('Dimensions',(),p)
    assert a.pocket>=a.magnet_thickness and a.head_d/2-a.magnet_od/2-a.ring_gap>2
    assert 0<=a.extension<=a.stroke
    assert a.guide_start-a.float_gap-a.wheel_t > a.frame_front+a.wall+a.tip_gap+a.stroke
    assert a.magnet_id/2-a.ring_gap-a.window_r >= 1.2
    assert a.deck_rise > a.curvature-sqrt(a.curvature**2-(a.deck_w/2)**2)
    front=a.frame_front+a.wall
    w1=a.guide_start-a.float_gap; w0=w1-a.wheel_t
    stop=w0-a.float_gap
    wheel,hook=drive(a,front,w0,w1)
    def part(s,c,rx=90,ry=0):
        assert len(s.solids().vals())==1 and s.val().isValid(), 'Invalid solid '+str(s.val().Center())
        return dict(shape=sided(s),color=c,print_rotate=[rx,ry,0])
    return {'01_rotor':part(rotor(a),INK),'02_saddle':part(saddle(a),BLUE,-90),
            '03_collar':part(collar(a),AMBER,-90),'04_yoke':part(yoke(a,front,stop),INK,0),
            '05_dial':part(wheel,AMBER),'06_hook':part(hook,STEEL,180),
            '07_wings':part(wings(a),BLUE),'08_plinth':part(plinth(a),INK,-90)}
