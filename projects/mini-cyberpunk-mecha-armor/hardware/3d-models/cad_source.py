"""FUSE-03 | Maker Guild | MIT | mm. Front -Y, floor Z0. P is +X.
All parts are in assembly coordinates. Optional plugs replace bought hardware for posing.
"""
from types import SimpleNamespace
import cadquery as cq

PARAMS = dict(
    # Axis stations, split planes and extents
    knee=43., elbow=75., shoulder=103., hip=76., roof=118., crown=140., tip=151.,
    leg_x=12.5, arm_x=42.5, chest_half=24.5, depth=15., boot_w=23., ankle=14.,
    eye_pitch=12.4, led_d=5., eye_clear=.15, eye_z=130., pin=3., bore_extra=.4,
    fork_gap=.40, fork_half=8., slot_half=4., pivot_r=5.4, root=9.,
    pilot=1.6, through=2.4, screw_head=4.5, seat_y=11., post_fit=.25,
    # Servo long dimension vertical, output positive X before mirroring
    servo_long=23., servo_width=12.2, servo_clear=.4, servo_zero=1.25,
    shaft_offset=5.5, ear_in=16.5, ear_out=20.2, ear_span=33.5,
    pad_x=30., plate=4., horn_pitch=16., horn_hole=1.85, hub_access=6.,
    hip_key_x=11., hip_key_w=7.5, key_half_y=5., hip_rise=7.6, neck_w=16.,
    neck_low=111.25, neck_bolt_x=5.5, neck_bolt_z=114., hip_bolt_z=80.,
    helmet_half=16.5, chin=121., mask_back=-9., mask_front=-14., helmet_back=12.,
    mask_bolt=12.65, antenna_x=9.5, antenna_y=9., socket=3., foot_key=10.,
    core_z=100., core_r=6.6, core_fit=.22, core_lip=1.6, shield_t=4.,
    grille_z=91., cuff_z=47., claw_low=36., guard_z=29., guard_t=3.6,
    shoulder_span=11., shoulder_cap=13.5, show_blanks=True, body_color='#263445', ivory='#D4DFE3', orange='#FC581F',
    blue='#16ECD6', steel='#50697C', black='#142336')

def block(x0,x1,y0,y1,z0,z1):
    return cq.Workplane('XY', origin=(x0,y0,z0)).box(x1-x0,y1-y0,z1-z0,centered=False)

def face(pts,y0,y1):
    return cq.Workplane('XZ',origin=(0,y1,0)).polyline(pts).close().extrude(y1-y0)

def side(pts,x0,x1):
    return cq.Workplane('YZ',origin=(x0,0,0)).polyline(pts).close().extrude(x1-x0)

def symmetric(half):
    return half+[(-x,z) for x,z in half[::-1] if x]

def ax(x0,x1,y,z,r):
    return cq.Workplane('YZ',origin=(x0,y,z)).circle(r).extrude(x1-x0)

def ay(y0,y1,x,z,r):
    return cq.Workplane('XZ',origin=(x,y1,z)).circle(r).extrude(y1-y0)

def az(z0,z1,x,y,r):
    return cq.Workplane('XY',origin=(x,y,z0)).circle(r).extrude(z1-z0)

def reflected(a):
    return a.mirror('YZ')

def both_cut(a,c):
    return a.cut(c).cut(reflected(c))

def torso(s):
    w,d,h,t=s.chest_half,s.depth,s.hip,s.roof
    f,b=s.post_fit,s.key_half_y
    z=s.shoulder-s.shaft_offset
    l=s.servo_long/2+s.servo_clear
    u=s.servo_width/2+s.servo_clear
    hull=face(symmetric([(w-5,h),(w,h+5),(w,t-4),(w-4,t)]),-d,d).faces('<Y').edges().chamfer(2).faces('>Y').edges().chamfer(.5)
    # Ears register in split side pockets. Lead channels open out of rear wall.
    hull=both_cut(hull,block(s.servo_zero,w+1,-u,u,z-l,z+l))
    hull=both_cut(hull,block(s.ear_in,s.ear_out,-u,u,z-s.ear_span/2,z+s.ear_span/2))
    hull=both_cut(hull,block(1.3,5.5,-2,d+1,h+5.4,z-l+5.4))
    hull=hull.cut(block(-s.neck_w/2-f,s.neck_w/2+f,-b-f,b+f,s.neck_low-f,t+1))
    hull=hull.cut(block(-1.6,1.6,0,d+1,s.neck_low-f,t-1.5))
    x=s.hip_key_x
    hull=both_cut(hull,block(x-s.hip_key_w/2-f,x+s.hip_key_w/2+f,-b-f,b+f,h-1,h+s.hip_rise+f))
    for x,zc in [(s.neck_bolt_x,s.neck_bolt_z),(x,s.hip_bolt_z)]:
        hull=both_cut(hull,ay(-d+2,d+1,x,zc,s.pilot/2))
        hull=both_cut(hull,ay(0,d+1,x,zc,s.through/2))
        hull=both_cut(hull,ay(s.seat_y,d+1,x,zc,s.screw_head/2))
    hull=both_cut(hull,ay(-d-1,-d+5,17,103,s.pilot/2))
    chest=hull.intersect(block(-w,w,-d,0,h,t))
    back=hull.intersect(block(-w,w,0,d,h,t))
    # Flush vent panel on the rear with paired open slats. The middle still
    # captures the two servo cans, including with the cosmetic plugs removed.
    for j in range(4):
        zv=94.5+4.0*j
        back=both_cut(back,face([(4,zv),(13,zv),(15,zv+2),(6,zv+2)],6,d+1))
    for zc in (86,90,94,98,102,106):
        notch=block(20.5,w+1,-d-1,-10,zc,zc+1.7)
        chest=both_cut(chest,notch)
        back=both_cut(back,notch.mirror('XZ'))
    # Stacked breastplate, with exposed dark gills and an inset captive lens.
    q=-d-s.shield_t
    shield=face(symmetric([(0,83),(10,86.5),(21,97.5),(21,109),(17,113),(10,113),(6,110)]),q,-d)
    shield=shield.faces('<Y').edges().chamfer(1.05)
    shield=both_cut(shield,ay(q-1,-d+1,17,103,s.through/2))
    for j in range(3):
        x=9.25+2.85*j
        shield=both_cut(shield,face([(x,105.8),(x+1.45,105.8),(x+3.25,109.6),(x+1.8,109.6)],q-1,-d+1))
    for i in range(2):
        zc=s.grille_z+4*i
        shield=both_cut(shield,face([(9.9,zc+1.0),(12.2+i*2.6,zc+1.95+i),(13.9+i*2.6,zc+4.45+i),(9.9,zc+2.8)],q-1,-d+1))
    shield=shield.cut(block(-4,4,q-1,-d+1,88,89.6))
    def gem(rad,y0,y1):
        k=rad*.45
        return face(symmetric([(k,s.core_z-rad),(rad,s.core_z-k),(rad,s.core_z+k),(k,s.core_z+rad)]),y0,y1)
    r=s.core_r
    shield=shield.cut(gem(r+s.core_fit,q-1,-d+1)).cut(gem(r+s.core_lip+s.core_fit,-d-1.8,-d+1))
    core=gem(r,q-1,-d-.9).faces('<Y').edges().chamfer(.85).union(gem(r+s.core_lip,-d-1.6,-d))
    core=core.cut(face([(-2.9,102.4),(2.9,102.4),(0,97.5)],q-2,-d+1))
    return chest,back,shield,core

def optics(s):
    w,t,mb,mf=s.helmet_half,s.crown,s.mask_back,s.mask_front
    ex,ez=s.eye_pitch/2,s.eye_z
    head=face(symmetric([(11,s.chin),(w,126),(w,136),(w-4,t)]),mb,s.helmet_back).faces('>Y').edges().chamfer(2.2)
    for a in (-1,1):
        pod=ax(15,18.6,1.5,ez,5.65).faces('>X').edges().chamfer(.8)
        pod=pod.cut(ax(17,20,1.5,ez,3.55)).union(ax(16,18.3,1.5,ez,1.85))
        head=head.union(pod if a>0 else reflected(pod))
    for j in (-1,0,1):
        head=head.cut(block(j*4-1,j*4+1,-6,6,t-1.5,t+1))
    for zc in (127,130,133):
        head=head.cut(block(-7,7,s.helmet_back-1.6,s.helmet_back+1,zc,zc+1.4))
    n,b=s.neck_w/2,s.key_half_y
    head=head.union(block(-n,n,-b,b,s.neck_low,s.chin+1))
    head=both_cut(head,ay(-b-1,b+1,s.neck_bolt_x,s.neck_bolt_z,s.through/2))
    head=head.cut(block(-9.6,9.6,mb-1,7,124,136.5))
    head=head.cut(block(-2,2,-2,2,s.neck_low-1,125))
    head=head.cut(block(-2,2,0,b+1,s.neck_low-1,s.roof-1.5))
    head=both_cut(head,ay(mb-1,mb+6,s.mask_bolt,ez,s.pilot/2))
    mask=face(symmetric([(6,122),(15,127),(15,134),(12,137)]),mf,mb).faces('<Y').edges().chamfer(.65)
    brow=face(symmetric([(0,133),(11,134.5),(12.8,135.4),(11.4,136.8),(0,136.8)]),mf-2,mf+1)
    mask=mask.union(brow)
    for sx in (-1,0,1):
        mask=mask.cut(block(2.8*sx-.7,2.8*sx+.7,mf-1,mf+2,123.6,126.2))
    mask=both_cut(mask,ay(mf-1,mb+1,s.mask_bolt,ez,s.through/2))
    mask=both_cut(mask,ay(mf-2,mb+1,ex,ez,s.led_d/2+s.eye_clear))
    x,y=s.antenna_x,s.antenna_y
    a=s.socket/2
    head=head.cut(az(t-3.2,t+1,x,y,a+.10))
    blade=face([(x-2,t),(x+2.4,t),(x+2.4,s.tip),(x+.3,s.tip)],y-1.7,y+1.7)
    blade=blade.union(az(t-3,t+.5,x,y,a))
    lens=ay(mf-1,mb+.2,ex,ez,s.led_d/2-.08).union(ay(mb,mb+1.6,ex,ez,3.05))
    lens=lens.faces('<Y').edges().fillet(1.15)
    return head,mask,blade,lens

def shoulder(s):
    z,x,f,u=s.shoulder,s.arm_x,s.fork_half,s.slot_half
    a=s.pad_x
    b=a+s.plate
    lug=block(a,b,-f,f,z-11,z+11)
    for lo,hi in [(-f,-u),(u,f)]:
        cheek=face([(b-1,z-8),(x,z-5.5),(x,z+5.5),(b-1,z+9)],lo,hi)
        lug=lug.union(cheek.union(ay(lo,hi,x,z,5.5)))
    tip=x+s.shoulder_span
    cap=face([(a+.6,z+7),(x-3,z+6.4),(tip-4,z+6.4),(tip,z+8),(tip,z+10.25),
              (tip-4,z+s.shoulder_cap),(a+4,z+s.shoulder_cap),(a+.6,z+11)],-10.5,10.5)
    cap=cap.faces('|Y').edges().chamfer(.45)
    cap=cap.cut(block(a-1,tip+1,-3,3,z+5,z+10.65))
    for j in range(3):
        xp=x-5.9+j*4.1
        cut=face([(xp,z+8.1),(xp+2.15,z+8.1),(xp+3.8,z+11.7),(xp+1.65,z+11.7)],-12,-7.7)
        cap=cap.cut(cut).cut(cut.mirror('XZ'))
    lug=lug.union(cap)
    lug=lug.cut(ay(-f-1,f+1,x,z,(s.pin+s.bore_extra)/2))
    lug=lug.cut(ax(a-1,b+1,0,z,s.hub_access/2))
    for sign in [-1,1]:
        lug=lug.cut(ax(a-1,b+1,0,z+sign*s.horn_pitch/2,s.horn_hole/2))
    # Captive stand-in for a missing servo. Uses the same two horn screw holes.
    e=s.ear_in+.25
    blank=block(e,s.ear_out-.25,-6,6,z-s.shaft_offset-16,z-s.shaft_offset+16)
    blank=blank.union(block(e,a,-5.8,5.8,z-11,z+5.5))
    blank=blank.union(ax(s.chest_half+.6,a,0,z,11))
    for sign in [-1,1]:
        blank=blank.cut(ax(a-6,a+1,0,z+sign*s.horn_pitch/2,.65))
    return lug,blank

def fork(s,z,top):
    r,u,f=s.pivot_r,s.slot_half,s.fork_half
    body=block(-f,f,-7,7,z+s.root,top).edges('|Z').chamfer(1.75)
    if top-z>25:
        for level in (z+13,z+17,top-5):
            body=body.cut(block(-4.6,4.6,-8,-5.4,level,level+1.7))
        body=body.cut(block(-4,4,5.4,8,z+13,top-4))
        for q in (-1,1):
            body=body.union(az(z+12,top-3,q*2,6.6,1.35))
    else:
        body=body.cut(block(-4.4,4.4,-8,-5.4,z+13,z+15))
    for lo,hi in [(-f,-u),(u,f)]:
        web=block(lo,hi,-r,r,z,z+s.root+1).union(ax(lo,hi,0,z,r))
        body=body.union(web)
    return body.cut(ax(-f-1,f+1,0,z,(s.pin+s.bore_extra)/2))

def tongue(s,z):
    a=s.slot_half-s.fork_gap
    r=s.pivot_r
    tab=block(-a,a,-r,r,z-s.root-1,z).union(ax(-a,a,0,z,r))
    return tab.cut(ax(-a-1,a+1,0,z,(s.pin+s.bore_extra)/2))

def limbs(s):
    h=s.hip
    z=s.shoulder
    a=s.slot_half-s.fork_gap
    r=s.pivot_r
    top=block(-r,r,-a,a,z-12,z).union(ay(-a,a,0,z,r))
    top=top.cut(ay(-a-1,a+1,0,z,(s.pin+s.bore_extra)/2))
    upper=fork(s,s.elbow,z-11.5).union(top)
    z=s.elbow
    cf=s.cuff_z
    arm=face([(-8,cf),(6,cf),(10,cf+5),(10,z-s.root-2),(8,z-s.root),(-8,z-s.root)],-10,10)
    arm=arm.faces('|Y').edges().chamfer(2.1)
    arm=arm.union(tongue(s,z))
    arm=arm.cut(block(-3.3,3.3,-3.3,3.3,cf-1,cf+4.25)).cut(az(cf+4,cf+11,0,0,s.pilot/2))
    for j in range(3):
        x0=-5.6+j*4.0
        arm=arm.cut(face([(x0,54),(x0+2.1,54),(x0+6,61),(x0+3.9,61)],-11,-7.4))
    arm=arm.cut(block(8,11,-5,5,54,61)).union(ax(7.6,9.8,0,57.5,2.8))
    claw=block(-6.8,6.8,-6.8,6.8,s.claw_low,cf).edges('|Z').chamfer(1.5)
    claw=claw.cut(block(-3,3,-8,8,s.claw_low-1,cf-4))
    claw=claw.union(block(-3,3,-3,3,cf-1,cf+4)).cut(az(cf-5,cf+5,0,0,s.through/2))
    for zc in (38.5,41.5):
        claw=claw.cut(block(-8,8,-8,-5.6,zc,zc+1.3))
    x=s.hip_key_x-s.leg_x
    kw=s.hip_key_w/2
    thigh=fork(s,s.knee,h).union(block(x-kw,x+kw,-s.key_half_y,s.key_half_y,h-1,h+s.hip_rise))
    thigh=thigh.cut(ay(-7,7,x,s.hip_bolt_z,s.through/2))
    shin=face([(-8,s.ankle),(8,s.ankle),(10,s.knee-s.root),(-10,s.knee-s.root)],-10,10)
    shin=shin.faces('|Y').edges().chamfer(1.8).union(tongue(s,s.knee))
    shin=shin.cut(ay(-11,-3,0,s.guard_z,s.pilot/2))
    for zc in (18,21):
        shin=shin.cut(block(-5,5,-11,-8,zc,zc+1.6))
    for zc in (19,23,27):
        shin=shin.cut(block(6.9,11,-5,5,zc,zc+2))
    gz=s.guard_z
    guard=face(symmetric([(4,gz-5),(8,gz-1),(8,gz+9),(5,gz+12)]),-10-s.guard_t,-10)
    guard=guard.faces('<Y').edges().chamfer(.85)
    guard=guard.cut(ay(-15,-9,0,gz,s.through/2))
    guard=guard.cut(face(symmetric([(0,gz+4),(5,gz+6),(5,gz+8),(0,gz+6)]),-15,-9))
    k=s.foot_key/2
    shin=shin.union(block(-k,k,-k,k,7,s.ankle+1)).cut(az(6,20,0,0,s.pilot/2))
    boot=side([(-22,0),(12,0),(12,12),(9,s.ankle),(-10,s.ankle),(-22,7)],-s.boot_w/2,s.boot_w/2)
    # Full sole stays flat. Relieved corners, tread band and three toe slots.
    boot=boot.edges('|Z').chamfer(3.2)
    boot=boot.cut(block(-7.5,7.5,-23,-20.5,2.5,4.1))
    for x0 in (-5,0,5):
        boot=boot.cut(side([(-19,6.8),(-13,10.3),(-13,14),(-19,14)],x0-1.1,x0+1.1))
    for q in (-1,1):
        notch=side([(-6,3),(6,3),(7,5),(-5,5)],s.boot_w/2-1.5,s.boot_w/2+1)
        boot=boot.cut(notch if q>0 else reflected(notch))
    k+=s.post_fit
    boot=boot.cut(block(-k,k,-k,k,6.7,s.ankle+1)).cut(az(-1,8,0,0,s.through/2)).cut(az(-1,3,0,0,s.screw_head/2))
    return upper,arm,thigh,shin,boot,claw,guard

def build(p):
    s=SimpleNamespace(**p)
    # Fail early on incompatible hardware overrides.
    assert s.fork_gap > 0 and s.slot_half > s.fork_gap
    assert s.fork_half > s.slot_half and s.pivot_r > (s.pin+s.bore_extra)/2
    assert s.ear_in > s.servo_zero and s.ear_out < s.chest_half
    assert s.leg_x*2 > s.boot_w
    items={}
    def add(name,shape,col,rot=(0,0,0)):
        items[name]=dict(shape=shape,color=col,print_rotate=list(rot))
    def pair(name,shape,col,x,rot=(0,0,0)):
        st=shape.translate((x,0,0))
        add('P_'+name,st,col,rot)
        add('N_'+name,reflected(st),col,(rot[0],-rot[1],rot[2]))
    chest,back,shield,core=torso(s)
    head,mask,blade,lens=optics(s)
    lug,blank=shoulder(s)
    upper,arm,thigh,shin,boot,claw,guard=limbs(s)
    add('chest',chest,s.body_color,(90,0,0))
    add('back',back,s.steel,(-90,0,0))
    add('shield',shield,s.orange,(-90,0,0))
    add('reactor',core,s.blue,(-90,0,0))
    add('helmet',head,s.ivory,(-90,0,0))
    add('mask',mask,s.black,(-90,0,0))
    add('antenna',blade,s.orange,(90,0,0))
    pair('yoke',lug,s.orange,0,(0,-90,0))
    pair('upper',upper,s.steel,s.arm_x,(90,0,0))
    pair('gauntlet',arm,s.ivory,s.arm_x,(-90,0,0))
    pair('thigh',thigh,s.steel,s.leg_x,(90,0,0))
    pair('shin',shin,s.ivory,s.leg_x,(-90,0,0))
    pair('claw',claw,s.black,s.arm_x)
    pair('greave',guard,s.orange,s.leg_x,(-90,0,0))
    pair('boot',boot,s.body_color,s.leg_x)
    if s.show_blanks:
        pair('dummy_drive',blank,s.black,0,(0,-90,0))
        pair('dummy_eye',lens,s.blue,0,(-90,0,0))
    return items
