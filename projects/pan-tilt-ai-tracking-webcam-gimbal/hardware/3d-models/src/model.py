"""TrackCam AI #83 · MIT · mm, Z up, -Y forward. Angles in degrees."""
import cadquery as cq
from math import sin,cos,asin,pi,radians,degrees,sqrt
PARAMS=dict(
    diameter=64.,height=98.,pivot=78.,deck=54.,pan_floor=49.,roof=48.5,
    bottom=9.,floor=11.4,seam=20.5,wall=3.6,tongue=2.6,fit=.25,
    pcb_d=54.,pcb_t=1.6,pcb_z=14.,post_r=3.25,post_pitch_r=22.5,post_drill=2.,
    usb_width=13.,usb_low=14.5,wire_width=9.,wire_z=29.,wire_height=5.,
    motor_side=20.,motor_len=20.,motor_face=39.,register_d=15.5,cage_wall=2.,cage_len=10.,
    bearing_od=22.,bearing_h=7.,bearing_id=8.,bearing_allow=.20,shaft=4.,shaft_depth=14.,
    sleeve_h=11.5,drive_fit=.15,pan_limit=140.,pan_track=26.,pan_pin_r=2.,pan_drop=3.,
    pan_slot_extra=.45,pin_len=6.,pan_slot_depth=3.,
    hinge_y=14.,hinge_z=4.5,hinge_hole=3.45,ear_x=20.5,ear_w=6.,ear_r=4.5,
    leg_w=34.,leg_front=-13.,leg_r=4.,weight_x=13.2,
    weight_d=4.4,weight_len=20.6,toe_back=-16.,toe_d=5.,toe_w=40.,insert_d=9.5,
    flange_d=14.,flange_t=1.5,lock_x=8.,lock_y=-9.,lock_hole=2.45,lock_head=4.6,
    lock_sink=1.7,lock_pilot=1.65,lock_pad=2.9,lock_top=13.2,
    arm=8.,gap=22.5,neck=12.,tilt_motor_d=12.,tilt_motor_l=16.,tilt_recess=5.8,park_r=6.,park_d=2.4,
    tilt_shaft=3.,pivot_d=3.4,tilt_track=8.,stop_pin=2.,slot_extra=.40,
    tilt_up=60.,tilt_down=-30.,privacy=-90.,
    shoe_half=22.,shoe_depth=21.,shoe_inner=18.6,shoe_drop=20.,shoe_t=4.8,
    magnet_pitch=18.,magnet_d=6.35,magnet_depth=2.15,key_r=1.55,key_y=6.2,key_h=1.6,
    head_w=36.,head_d=24.,hatch_t=2.4,head_r=6.,cavity_w=30.8,cavity_floor=67.2,
    face_t=2.5,top_t=2.6,exit_w=11.,exit_h=5.,lens_open=14.5,
    trim_r=12.3,trim_len=1.7,ring_r=11.1,ring_len=1.5,bezel_r=10.4,bezel_len=1.5,
    trap_r=14.,trap_h=2.,trap_lip=1.1,
    strap_width=10.8,strap_gap=1.5,strap_low=3.45,adapter_t=6.5,adapter_w=32.,
    cowl_r=8.6,cowl_end=2.2,cowl_cable=4.,cowl_margin=.6,usb_w=30.,usb_d=20.,usb_h=24.,
    optic_d=13.8,optic_reach=19.,imager_w=24.,imager_h=20.,imager_t=1.6,imager_back=-7.9,
    tilt_axle_l=6.,pan_pilot=15.,pan_pilot_h=1.6,rod_d=4.,rod_l=20.,mag_d=6.,mag_t=2.,
    usb_mode=False,finish=True,detail_pitch=5.1,flutes=15,groove=1.3)
INK='#233448'; NIGHT='#101F32'; WHITE='#DCE5E4'; COPPER='#EB7935'; GRAY='#536875'; BLACK='#101925'

def box(w,d,h,x,y,z):
    return cq.Workplane('XY').box(w,d,h).translate((x,y,z+h/2))
def Z(r,lo,hi,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,lo)).circle(r).extrude(hi-lo)
def X(r,lo,hi,y,z):
    return cq.Workplane('YZ',origin=(lo,y,z)).circle(r).extrude(hi-lo)
def Y(r,lo,hi,x,z):
    return cq.Workplane('XZ',origin=(x,hi,z)).circle(r).extrude(hi-lo)
def radial(plane,origin,r,half,lo,hi,depth):
    def point(rad,a):return (rad*cos(radians(a)),rad*sin(radians(a)))
    a,b=r+half,r-half; mid=(lo+hi)/2
    return (cq.Workplane(plane,origin=origin).moveTo(*point(a,lo))
            .threePointArc(point(a,mid),point(a,hi)).lineTo(*point(b,hi))
            .threePointArc(point(b,mid),point(b,lo)).close().extrude(depth))
def part(shape,color,rot=(0,0,0)):
    return dict(shape=shape,color=color,print_rotate=list(rot))
def features(p):
    return [(p.post_pitch_r*cos(radians(i)),p.post_pitch_r*sin(radians(i))) for i in (-90,30,150)]
def build(d):
    from types import SimpleNamespace
    p=SimpleNamespace(**d); R=p.diameter/2; ri=R-p.wall; h=p.pivot; g=p.gap; A=g+p.arm
    e=p.fit; f=p.finish; parts={}; z=p.bottom; y=p.hinge_y; u=p.hinge_z; l=p.leg_w/2
    assert p.pcb_d/2+e<ri and p.head_w/2<p.shoe_inner<p.shoe_half<g
    assert p.motor_face-p.motor_len>p.pcb_z+p.pcb_t and p.roof<p.pan_floor
    # Floor, three PCB pillars and two removable tripod interlocks
    tray=Z(R,z,p.seam).union(Z(R-p.wall/2,p.seam,p.seam+p.tongue)).cut(Z(ri,p.floor,p.seam+p.tongue+1))
    if f:tray=tray.edges('<Z').chamfer(.8)
    for x0,y0 in features(p):
        tray=tray.union(Z(p.post_r,p.floor-1,p.pcb_z,x0,y0)).cut(Z(p.post_drill/2,z+1.35,p.pcb_z+1,x0,y0))
    tray=tray.cut(box(p.usb_width,p.wall*3,p.seam+p.tongue+1-p.usb_low,0,R,p.usb_low).edges('|Y').fillet(1))
    for s in (-1,1):
        x=s*p.lock_x
        tray=tray.union(Z(p.lock_pad,p.floor-1,p.lock_top,x,p.lock_y)).cut(Z(p.lock_pilot/2,z-1,p.lock_top+1,x,p.lock_y))
    toe=box(p.toe_w,p.toe_d,z+1,0,p.toe_back-p.toe_d/2,0).edges('|Z').fillet(1.4)
    tray=tray.union(toe)
    pin=X(p.hinge_hole/2,-R,R,y,u)
    for s in (-1,1):
        xx=s*p.ear_x
        ear=X(p.ear_r,xx-p.ear_w/2,xx+p.ear_w/2,y,u).union(box(p.ear_w,2*p.ear_r,z+1-u,xx,y,u))
        tray=tray.union(ear)
    parts['01_plinth']=part(tray.cut(pin),NIGHT,(180,0,0))
    leaf=box(2*l,y-p.leg_front,2*p.leg_r,0,(y+p.leg_front)/2,u-p.leg_r).union(X(p.leg_r,-l,l,y,u))
    top=u+p.leg_r; base=u-p.leg_r
    leaf=leaf.cut(pin).cut(Z((p.insert_d+e)/2,0,z)).cut(Z((p.flange_d+e)/2,top-p.flange_t-.1,z))
    for s in (-1,1):
        x=s*p.lock_x
        leaf=leaf.cut(Z(p.lock_hole/2,0,z,x,p.lock_y)).cut(Z(p.lock_head/2,0,base+p.lock_sink,x,p.lock_y))
    if f:leaf=leaf.edges('|Z and <Y').fillet(1.1)
    for s in (-1,1): leaf=leaf.cut(Y(p.weight_d/2,p.leg_front-1,p.leg_front+p.weight_len,s*p.weight_x,u))
    parts['02_balance']=part(leaf,GRAY)
    # Stationary motor cage. Bottom access, bearing fitted from the top.
    roof=Z(R,p.seam,p.roof).cut(Z(ri,p.seam-1,p.motor_face)).cut(Z(R-p.wall/2+e,p.seam-1,p.seam+p.tongue+e))
    if f:roof=roof.edges('>Z').fillet(1.1)
    m=p.motor_side+2*e; w=m+2*p.cage_wall
    cage=box(w,w,p.cage_len+1,0,0,p.motor_face-p.cage_len).edges('|Z').fillet(1.7)
    roof=roof.union(cage).cut(box(m,m,p.cage_len+1,0,0,p.motor_face-p.cage_len-1))
    roof=roof.cut(Z(p.register_d/2,p.motor_face-1,p.roof+1)).cut(Z((p.bearing_od+p.bearing_allow)/2,p.roof-p.bearing_h,p.roof+1))
    roof=roof.cut(box(p.wire_width,R,p.wire_height,0,R/2+p.motor_side/2,p.wire_z).edges('|Y').fillet(1.5))
    limit=p.pan_limit+degrees(asin(p.pan_pin_r/p.pan_track))
    roof=roof.cut(radial('XY',(0,0,p.roof-p.pan_slot_depth),p.pan_track,p.pan_pin_r+p.pan_slot_extra,-90-limit,-90+limit,p.pan_slot_depth+1))
    if f:
        for j in range(p.flutes):
            a=(j-(p.flutes-1)/2)*p.detail_pitch
            tool=Z(p.groove,p.wire_z-2,p.motor_face+2,0,-R-.5).edges().fillet(.9)
            roof=roof.cut(tool.rotate((0,0,0),(0,0,1),a))
    parts['03_stator']=part(roof,INK,(180,0,0))
    # Rotating bearing journal, stop and two coaxial uprights
    deck=Z(R-1,p.pan_floor,p.deck)
    if f:deck=deck.edges().fillet(.7)
    deck=deck.cut(Z((p.bearing_id+p.drive_fit)/2,p.pan_floor-1,p.deck+1))
    deck=deck.cut(Z(p.pan_pin_r+p.drive_fit/2,p.pan_floor-p.pan_drop-1,p.pan_floor-p.pan_drop+p.pin_len,0,-p.pan_track))
    deck=deck.cut(Z(p.trap_r+e,p.deck-p.trap_h+p.trap_lip,p.deck+1))
    for s in (-1,1):
        x=s*(g+p.arm/2)
        arm=box(p.arm,2*p.neck,h-p.deck+1,x,0,p.deck-1).union(X(p.neck,x-p.arm/2,x+p.arm/2,0,h))
        if f:arm=arm.edges('|Z').fillet(1.5)
        deck=deck.union(arm)
    deck=deck.cut(X(p.pivot_d/2,-A-1,A+1,0,h)).cut(X(p.tilt_motor_d/2+e,A-p.tilt_recess,A+1,0,h))
    delta=degrees(asin(p.stop_pin/2/p.tilt_track))
    deck=deck.cut(radial('YZ',(-A-1,0,h),p.tilt_track,p.stop_pin/2+p.slot_extra,-p.tilt_up-delta,-p.privacy+delta,p.arm+2))
    deck=deck.cut(X(p.park_d/2,-A-1,-g+1,-p.park_r,h))
    parts['04_yoke']=part(deck,WHITE)
    parts['05_blackout']=part(Z(p.trap_r,p.deck-p.trap_h+p.trap_lip,p.deck+p.trap_lip),BLACK)
    # Tilt cradle. Opposing magnet pockets are blind and separated from electronics.
    b=h-p.shoe_drop; t=b+p.shoe_t; W=p.shoe_half; n=p.shoe_depth/2
    shoe=box(2*W,2*n,p.shoe_t,0,0,b)
    if f:shoe=shoe.edges('|X and <Z').fillet(1.7)
    for s in (-1,1):
        x=s*(W+p.shoe_inner)/2; q=W-p.shoe_inner
        side=box(q,2*n,h-t+1,x,0,t-1).union(X(n,x-q/2,x+q/2,0,h))
        shoe=shoe.union(side)
    shoe=shoe.cut(X((p.tilt_shaft+p.drive_fit)/2,-W-1,W+1,0,h)).cut(X((p.stop_pin+p.drive_fit)/2,-W-1,-p.shoe_inner+1,p.tilt_track,h))
    shoe=shoe.cut(X(p.park_d/2,-W-1,-p.shoe_inner+1,0,h+p.park_r))
    for s in (-1,1):
        x=s*p.magnet_pitch/2
        shoe=shoe.cut(Z(p.magnet_d/2,t-p.magnet_depth,t+1,x))
        shoe=shoe.union(Z(p.key_r,t-1,t+p.key_h,x,s*p.key_y))
    parts['06_cradle']=part(shoe,GRAY)
    def dock(v):
        for s in (-1,1):
            x=s*p.magnet_pitch/2
            v=v.cut(Z(p.magnet_d/2,t-1,t+p.magnet_depth,x))
            v=v.cut(Z(p.key_r+e,t-1,t+p.key_h+e,x,s*p.key_y))
        return v
    # A single, transverse loop clears the optics at the front.
    end=A-p.tilt_recess+p.tilt_motor_l+p.cowl_margin
    cowl=X(p.cowl_r,A,end+p.cowl_end,0,h)
    if f:cowl=cowl.faces('>X').edges().fillet(1.6)
    cowl=cowl.cut(X(p.tilt_motor_d/2+e,A-1,end,0,h))
    cowl=cowl.cut(X(p.cowl_cable/2,end-1,end+p.cowl_end+1,0,h))
    parts['13_motor_cap']=part(cowl,INK,(0,90,0))
    if p.usb_mode:
        ad=box(p.adapter_w,p.shoe_depth,p.adapter_t,0,0,t).edges('|Z').fillet(2)
        ad=ad.cut(box(p.adapter_w+2,p.strap_width,p.strap_gap,0,0,t+p.strap_low))
        parts['12_strap_clip']=part(dock(ad),COPPER,(180,0,0))
        return parts
    # Rear-opening camera cartridge and concentric light baffles
    front=-p.head_d/2; back=-front-p.hatch_t; H=p.height-t
    pod=box(p.head_w,back-front,H,0,(front+back)/2,t).edges('|Y').fillet(p.head_r)
    if f:pod=pod.faces('<Y').edges().fillet(2.2)
    hole=box(p.cavity_w,back-front-p.face_t+1,p.height-p.top_t-p.cavity_floor,0,(front+p.face_t+back+1)/2,p.cavity_floor).edges('|Y').fillet(2.5)
    # Swept-height constraint. Lower half stays flat to receive the magnetic shoe.
    def crown(rad):
        return X(rad,-p.head_w,p.head_w,0,h).union(box(2*p.head_w,2*p.head_d,h-t+1,0,0,t-1))
    envelope=crown(p.height-h)
    hole=hole.intersect(crown(p.height-h-p.top_t))
    pod=pod.intersect(envelope).cut(hole).cut(Y(p.lens_open/2,front-1,back,0,h))
    parts['07_capsule']=part(dock(pod),WHITE,(90,0,0))
    hatch=box(p.head_w,p.hatch_t,H,0,back+p.hatch_t/2,t).edges('|Y').fillet(p.head_r)
    if f:hatch=hatch.faces('>Y').edges().fillet(1.2)
    hatch=hatch.intersect(envelope).cut(box(p.exit_w,p.hatch_t+2,p.exit_h,0,back+p.hatch_t/2,h-p.exit_h/2).edges('|Y').fillet(1.6))
    parts['08_hatch']=part(hatch,INK,(90,0,0))
    for name,r,depth,color in [('09_hood',p.trim_r,p.trim_len,NIGHT),('10_copper',p.ring_r,p.ring_len,COPPER),('11_iris',p.bezel_r,p.bezel_len,BLACK)]:
        ring=Y(r,front-depth,front,0,h)
        if f:ring=ring.faces('<Y').edges().fillet(.28)
        ring=ring.cut(Y(p.lens_open/2,front-depth-1,front+1,0,h))
        parts[name]=part(ring,color,(90,0,0) if not f else (-90,0,0)); front-=depth
    return parts
