"""BoomArm Studio #105 · MIT · coordinates in mm · XY desk, Z up."""
from types import SimpleNamespace
from math import pi,cos,sin,sqrt
import cadquery as cq

PARAMS = dict(reach=540., desk=32., arm_z=26., step_z=47., H=32., W=44., end=66., seam=.4,
    lid_inset=46., lid_w=34., lid_t=2.8, hub_r=22., land=13.,
    back=69., throat=45., front=38., clamp_w=66., top_z=24., pad=2.,
    gap=80., jaw=22., cup_r=23., cup_h=14., cup_bore=9.2, cup_depth=9., stud_l=130., stud_set=10.,
    wheel_r=28., wheel_h=18., wheel_lip=3., lug_r=20., split=1.4,
    disc_y=-15., rim=22., head_r=23., grip=17., shelf=43., shelf_r=18., shelf_t=8.,
    shaft_r=4.25, m8_pocket=11., m8_depth=9., m12_hole=6.6, m12_hex=19.5, m12_depth=10.,
    m6_hole=3.3, m6_hex=10.4, m6_depth=6., m6_washer=2., camera_r=3.45,
    seat_r=11.1, seat_h=7., inner_r=7.4, bar_start=26., bar_y=14.5, bar_t=5., bar_h=20.,
    bar_z=3., bar_fit=.2, pin_a=36.,pin_b=56., pin_z=12., channel=20.,floor=19.5,exit=23.,
    clip_len=12., clip_wall=1.8, clip_play=.25, clip_drop=8.75, detent=.4, clip_x=83.,
    bays=7,window_h=14., web=5., relief=14., bridge=3., teeth=18,tooth_root=5.55,tooth_tip=3.65,
    tooth_min=11.5, tooth_max=18.6, tooth_depth=2.6, neck_x=-15., neck_w=8., fork_gap=24.,
    flutes=12, scallop_r=5., bite=2.4, edge=.9, crown=4., jaw_fillet=7., notch=1.2, stripe_pitch=6., stripe_len=13., stripe_depth=.7, stripe_w=2.4)
INK='#253544'; SLATE='#415B6A'; LIGHT='#D7E1E1'; ORANGE='#FB7838'

def box(a,b,c,d,e,f):
    return cq.Workplane('XY').box(b-a,d-c,f-e).translate(((a+b)/2,(c+d)/2,(e+f)/2))
def cyl(r,a,b,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,a)).circle(r).extrude(b-a)
def yc(r,a,b,x=0,z=0):
    return cq.Workplane('XZ',origin=(x,b,z)).circle(r).extrude(b-a)
def hexagon(af,a,b):
    return cq.Workplane('XY',origin=(0,0,a)).polygon(6,2*af/sqrt(3)).extrude(b-a)
def yhex(af,a,b):
    return hexagon(af,-b,-a).rotate((0,0,0),(1,0,0),90)
def ring_knob(p,r,h):
    s=cyl(r,0,h)
    for i in range(p.flutes):
        a=i*2*pi/p.flutes; d=r+p.scallop_r-p.bite
        s=s.cut(cyl(p.scallop_r,-1,h+1,d*cos(a),d*sin(a)))
    return s.edges('|Z').fillet(p.edge).edges('>Z or <Z').chamfer(p.edge/2)

def clamp(p,add):
    w=p.clamp_w/2; lo=-p.gap-p.jaw
    s=box(-p.back,p.front,-w,w,lo,p.top_z).cut(box(-p.throat,p.front+1,-w-1,w+1,-p.gap,p.pad))
    s=s.edges('|Y').fillet(p.jaw_fillet).edges('>Y or <Y').chamfer(p.edge)
    for z in (-p.gap/2-p.stripe_pitch,-p.gap/2,-p.gap/2+p.stripe_pitch):
        groove=cq.Workplane('YZ',origin=(-p.back-1,0,z)).slot2D(p.clamp_w/2,p.stripe_w).extrude(1+p.notch)
        s=s.cut(groove)
    s=s.cut(cyl(p.shaft_r,0,p.top_z+1)).cut(cyl(p.m8_pocket,0,p.pad+p.m8_depth))
    s=s.cut(cyl(p.m12_hole,lo-1,-p.gap+1)).cut(hexagon(p.m12_hex,-p.gap-p.m12_depth,-p.gap+1))
    add('C_frame',s,INK,(90,0,0))
    bottom=-p.desk-p.pad-p.cup_h
    cup=cyl(p.cup_r,0,p.cup_h).edges('<Z').fillet(p.crown).edges('>Z').chamfer(p.edge).cut(cyl(p.cup_bore,-1,p.cup_depth))
    add('C_shoe',cup.translate((0,0,bottom)),SLATE,(180,0,0))
    t=-p.desk-p.stud_set-p.stud_l+p.wheel_lip
    wheel=ring_knob(p,p.wheel_r,p.wheel_h).cut(cyl(p.m12_hole,-1,p.wheel_h+1)).cut(hexagon(p.m12_hex,-1,p.m12_depth))
    add('C_wheel',wheel.translate((0,0,t)),ORANGE,(180,0,0))

def teeth(p,sign,z):
    # Complementary trapezoidal dogs. Positive side starts on +Y, half pitch offset on mating side.
    result=[]
    for i in range(p.teeth):
        a=2*pi*(i+(0 if sign==1 else .5))/p.teeth
        def wire(y,angle):
            b=angle*pi/180
            pts=[(r*cos(t),z+r*sin(t)) for r,t in [(p.tooth_min,a-b),(p.tooth_max,a-b),(p.tooth_max,a+b),(p.tooth_min,a+b)]]
            return cq.Workplane('XZ',origin=(0,y,0)).polyline(pts).close().val()
        result.append(cq.Solid.makeLoft([wire(sign*p.split,p.tooth_root),wire(sign*(p.split-p.tooth_depth),p.tooth_tip)],True))
    return cq.Compound.makeCompound(result)

def sockets(s,p,a,b):
    for y in [-p.bar_y,p.bar_y]:
        t=p.bar_t/2+p.bar_fit
        s=s.cut(box(a,b,y-t,y+t,p.bar_z-p.bar_fit,p.bar_z+p.bar_h+p.bar_fit))
    return s

def ferrule(p,kind):
    h=p.H; w=p.W/2; e=p.end
    if kind=='nose':
        s=box(-e,-p.fork_gap,-w,w,0,h).union(box(-e,0,p.split,p.rim,0,h)).edges('|X').chamfer(p.edge).union(yc(p.lug_r,p.split,p.rim,0,h/2))
        s=s.union(teeth(p,1,h/2)).cut(yc(p.m6_hole,0,p.rim+1,0,h/2))
    else:
        s=box(-e,0,-w,w,0,h).union(cyl(p.hub_r,0,h)).edges('|X').chamfer(p.edge)
        if kind=='elbow': s=s.union(cyl(p.hub_r-p.edge,h-1,h+p.land).edges('>Z').chamfer(p.edge))
        if kind=='bearing':
            s=s.cut(cyl(p.inner_r,-1,h+1)).cut(cyl(p.seat_r,-1,p.seat_h)).cut(cyl(p.seat_r,h-p.seat_h,h+1))
        else:
            s=s.cut(cyl(p.shaft_r,-1,h+p.land+1)).cut(cyl(p.m8_pocket,-1,p.m8_depth))
    s=sockets(s,p,-e-1,-p.bar_start+p.bar_fit)
    for x in (p.pin_a,p.pin_b):
        s=s.cut(yc(p.m6_hole,-w-1,w+1,-x,p.pin_z))
    s=s.cut(box(-e-1,-(p.fork_gap if kind=='nose' else p.exit),-p.channel/2,p.channel/2,p.floor,h+1))
    if kind=='bearing': s=s.rotate((0,0,0),(0,0,1),180)
    return s

def span(p,L):
    w=p.W/2; e=p.end+p.seam; u=p.channel/2; h=p.H
    s=box(e,L-e,-w,w,0,h).edges('|X').chamfer(p.edge)
    s=sockets(s,p,e-1,L-e+1).cut(box(e-1,L-e+1,-u,u,p.floor,h+1))
    s=s.cut(box(e-1,L-e+1,-p.relief/2,p.relief/2,-1,p.floor-p.bridge))
    # Alternating diagonal webs expose the metallic spars behind the windows.
    step=(L-2*e-p.web)/(p.bays+1); a=p.bar_z+(p.bar_h-p.window_h)/2; b=a+p.window_h
    for i in range(p.bays):
        x=e+p.web/2+(i+1)*step
        pts=[(x-step+p.web/2,a),(x+step-p.web/2,a),(x,b)]
        if i%2: pts=[(xx,a+b-zz) for xx,zz in pts]
        for side in [-1,1]:
            v=side*(w+1); cut=cq.Workplane('XZ',origin=(0,v,0)).polyline(pts).close().extrude(side*(w-p.bar_y+1))
            s=s.cut(cut.edges('|Y').fillet(p.notch))
    lid=box(p.lid_inset,L-p.lid_inset,-p.lid_w/2,p.lid_w/2,h,h+p.lid_t)
    lid=lid.edges('|Z').fillet(p.crown).edges('>Z').chamfer(p.edge)
    for j in (-1,0,1):
        mark=cq.Workplane('XY',origin=(L/2+p.stripe_pitch*j,0,h+p.lid_t-p.stripe_depth)).slot2D(p.stripe_len,p.stripe_w,62).extrude(p.lid_t)
        lid=lid.cut(mark)
    for x in (p.clip_x,L/2,L-p.clip_x):
        for sign in (-1,1):
            z=h-p.clip_drop; y=u-p.clip_play; d=p.detent
            pts=[(y-p.clip_wall,h),(y-p.clip_wall,z),(y,z),(u+d,z+1.2),(u+d,z+2),(y,z+2.8),(y,h)]
            leg=cq.Workplane('YZ',origin=(x-p.clip_len/2,0,0)).polyline([(sign*j,k) for j,k in pts]).close().extrude(p.clip_len)
            lid=lid.union(leg)
            s=s.cut(box(x-p.clip_len/2-.5,x+p.clip_len/2+.5,-u-d-.3,u+d+.3,z+.18,z+3.2))
    return s,lid

def head(p,add):
    base=(p.reach,0,p.arm_z+p.step_z+p.H/2)
    y=(p.disc_y-p.split)/2; top=p.shelf+p.shelf_t
    fork=yc(p.lug_r,p.disc_y,-p.split).edges('<Y').chamfer(p.edge).union(box(p.neck_x,p.neck_x+p.neck_w,p.disc_y,-p.split,0,p.shelf+1)).union(cyl(p.shelf_r,p.shelf,top,0,y).edges().chamfer(p.edge))
    fork=fork.union(teeth(p,-1,0)).cut(yc(p.m6_hole,p.disc_y-1,0)).cut(cyl(p.camera_r,p.shelf-1,top+1,0,y))
    add('H_cradle',fork.translate(base),SLATE,(180,0,0))
    face=p.disc_y-p.m6_washer
    knob=ring_knob(p,p.head_r,p.grip).cut(cyl(p.m6_hole,-1,p.grip+1)).cut(hexagon(p.m6_hex,p.grip-p.m6_depth,p.grip+1))
    add('H_knob',knob.rotate((0,0,0),(1,0,0),90).translate((0,face,0)).translate(base),ORANGE,(-90,0,0))

def build(p):
    p=SimpleNamespace(**p); result={}
    def add(k,s,c,rot=(0,0,0)):
        result[k]=dict(shape=s,color=c,print_rotate=rot)
    L=p.reach/2
    assert 15<=p.desk<=55 and p.end+p.seam+p.clip_len/2<p.clip_x<L/2-p.clip_len
    clamp(p,add)
    root=ferrule(p,'bearing'); mid,lid=span(p,L)
    for name,x,z in [('A',0,p.arm_z),('B',L,p.arm_z+p.step_z)]:
        tip=ferrule(p,'elbow' if name=='A' else 'nose')
        add(name+'_root',root.translate((x,0,z)),INK)
        add(name+'_truss',mid.translate((x,0,z)),SLATE)
        add(name+'_end',tip.translate((x+L,0,z)),INK,(-90,0,0) if name=='B' else (0,0,0))
        add(name+'_lid',lid.translate((x,0,z)),LIGHT,(180,0,0))
    head(p,add)
    return result
