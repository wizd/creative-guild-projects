"""CampMast | Creative Guild #37 | MIT | Z up, millimetres.
Each leg/leaf is made in its own hinge frame. Hardware is purchased separately.
Use build(dict(PARAMS, open_fraction=0, tilt=0)) for the travel pose.
"""
from math import cos, sin, radians, sqrt, pi
import warnings
import cadquery as cq
from scipy.spatial.transform import Rotation

PARAMS = dict(
    body_d=62., hub_h=13., body_top=143., leg_r=26.48, leg_z=8.8,
    leg_half=4.52, leg_w=17., leg_reach=103.5, spread=143.,
    neck=10., fork_gap=.45, leg_step=15., relief=.5, stop_lip=-.85, stop_h=3.5,
    detent_x=2.15, detent_z=-5.05, detent_d=2.45, pin_d=3.8, ear_d=3.35, counter_d=6.9, ear_span=20., bolt_r=25., pilot=2.45,
    pilot_depth=12., cap_bore=3.5, cap_seat=6.5, cap_depth=3.4,
    nut_af=11.55, nut_depth=6., camera_d=7., magnet=10.4, mag_depth=3.35, mag_r=15.,
    holder=[39.,20.,76.], holder_gap=.45, cell_fillet=1.4,
    pcb=[24.,16.,6.], pcb_z=94., pcb_gap=.5, panel_depth=3.6, panel_w=22.,
    panel_h=10., port=[11.6,5.], port_offset=0., switch_z=119., switch_d=12.4,
    switch_back=12.4, switch_depth=15., lead_r=3., lead_offset=17.8,
    tube_r=[12.6,9.2,5.8], tube_top=[171.,187.,194.], tube_base=99.6,
    seat_top=155., collar_h=12., collars=[18.6,15.7,12.3], slide=.35,
    travel=[42.,58.,74.], wire_r=2.6, key_w=4.8, key_depth=1.5,
    insert_bore=5.5, lock_len=10., lock_r=5.55, lock_t=5.5, cap_head=7.25,
    cap_head_h=4.25, key_angles=[60,180,300],
    crown_z=198., crown_base=190., pivot_r=23.7, blade_w=25.6, blade_t=8.8,
    blade_l=48., blade_shoulder=10., blade_corner=9., pivot_half=4.15,
    ear_round=4.5, core_r=17., socket_gap=.25, top_z=210.,
    cob_d=20., cob_gap=.3, cob_depth=5.9, window_w=21.6, window_l=32.5, lens_t=1.5,
    lens_clear=.22, tail_hole=3., torch_d=16.6, torch_depth=10.6, bezel_r=14.6, bezel_t=2., pupil=14.4,
    rib_n=5, rib_pitch=3.5, rib_len=20., rib_w=1.65, rib_depth=.75,
    loop_r=22., loop_w=7., loop_outer=6., loop_hole=6.4, loop_z=200.,
    leg_slot=7., slot_from=32., slot_to=110., edge=.65, flute_count=12,
    grip_r=1.05, groove_depth=.9, band_levels=[19.,23.,135.,139.],
    grip_count=7, grip_bottom=34., grip_top=80., grip_pitch=7.,
    open_fraction=1., tilt=90.)
X=(1,0,0); Y=(0,1,0); Z=(0,0,1); O=(0,0,0)
PINE='#205051'; DARK='#23343D'; MIST='#B1C4C1'; FIRE='#F77F32'; SNOW='#FFF2C2'

def box(x,y,z,a,b,c):
    return cq.Workplane('XY').box(a,b,c).translate((x,y,z))

def disk(r,a,b,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,a)).circle(r).extrude(b-a)

def along(axis,r,a,b,pt):
    return cq.Workplane(obj=cq.Solid.makeCylinder(r,b-a,tuple(v+a*d for v,d in zip(pt,axis)),axis))

def spin(s,deg):
    return s.rotate(O,Z,deg)

def orient(angle,pitch=0,roll=0):
    # Invert the two assembly rotations before applying the bed rotation.
    rot=Rotation.from_euler('ZYX',[angle,pitch,0],degrees=True).inv()
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='Gimbal lock detected.*')
        return (Rotation.from_euler('x',roll,degrees=True)*rot).as_euler('xyz',degrees=True).tolist()

def radial_hole(r,x1,x2,z,y=0):
    return along(X,r,x1,x2,(0,y,z))

def shoe(p):
    R=p['body_d']/2; a=p['leg_half']; w=p['leg_w']; q=p['leg_reach']
    n=p['neck']; step=p['leg_step']; r=p['leg_r']; end=q/(-cos(radians(p['spread'])))+2*a
    leg=box(0,0,(step+end)/2,2*a,w,end-step).intersect(disk(R,0,end+1,-r))
    leg=leg.edges('|Z').fillet(p['edge'])
    leg=leg.union(box(0,0,step/2,2*a,n,step)).union(along(Y,a,-n/2,n/2,O))
    leg=leg.intersect(disk(R,-w,end+1,-r))
    lock_pin=along(Y,p['detent_d']/2,-w,w,(p['detent_x'],0,p['detent_z'])).rotate(O,Y,-p['spread'])
    L=p['slot_to']-p['slot_from']; sw=p['leg_slot']
    handle=box(0,0,p['slot_from']+L/2,4*a,sw,L).edges('|X').fillet(sw/2-.05)
    leg=leg.cut(lock_pin).cut(handle)
    heel=box(0,0,-q-R,2*end,4*R,2*R).rotate(O,Y,-p['spread'])
    return leg.cut(heel).cut(along(Y,p['pin_d']/2,-w,w,O))

def base(p):
    R=p['body_d']/2; z=p['leg_z']; r=p['leg_r']; h=p['hub_h']; a=p['leg_half']
    span=p['ear_span']; clear=p['relief']; gap=p['neck']+2*p['fork_gap']
    hub=disk(R,0,h).edges('<Z').chamfer(p['edge']).cut(disk(p['camera_d']/2,-1,h+1))
    nut=cq.Workplane('XY').workplane(offset=h-p['nut_depth']).polygon(6,2*p['nut_af']/sqrt(3)).extrude(h)
    hub=hub.cut(nut)
    # Machine a bearing ramp at the very bottom of the clevis. The heel of the
    # arm lands against this face on opening; the friction bolt is not the stop.
    start=r-a-clear; lip=r+p['stop_lip']; limit=p['stop_h']
    pocket=box(start+R,0,limit+h,2*R,gap,2*h)
    pocket=pocket.union(box(lip+R,0,0,2*R,gap,4*h))
    ramp=box(a-R,0,0,2*R,gap,4*R).rotate(O,Y,p['spread']).translate((r,0,z))
    pocket=pocket.union(ramp.intersect(box(start+R,0,0,2*R,gap,4*h)))
    pin=along(Y,p['ear_d']/2,-R,R,(r,0,z))
    pin=pin.union(along(Y,p['detent_d']/2,-R,R,(r+p['detent_x'],0,z+p['detent_z'])))
    for s in [-1,1]:
        pin=pin.union(along(Y,p['counter_d']/2,span/2,R,(r,0,z)) if s>0 else along(Y,p['counter_d']/2,-R,-span/2,(r,0,z)))
    bolt=disk(p['cap_bore']/2,-1,h+1,p['bolt_r']).union(disk(p['cap_seat']/2,-1,p['cap_depth'],p['bolt_r']))
    mag=disk(p['magnet']/2,-1,p['mag_depth'],p['mag_r'])
    for phi in range(0,360,120):
        hub=hub.cut(spin(pocket,phi)).cut(spin(pin,phi)).cut(spin(bolt,phi+60)).cut(spin(mag,phi))
    return hub

def body(p):
    R=p['body_d']/2; h=p['hub_h']; t=p['body_top']; z=p['leg_z']; s=p['leg_r']-p['leg_half']-p['relief']
    m=p['holder_gap']; w,d,l=p['holder']; H=p['pcb_z']; b=p['seat_top']; c=p['collars'][0]
    case=disk(R,h,t).edges('>Z').chamfer(2*p['edge']).union(disk(c,t,b).edges('>Z').chamfer(p['edge']))
    for level in p['band_levels']:
        ring=cq.Workplane('XZ').polyline([(R+1,level-1.5),(R-p['groove_depth'],level-.4),(R-p['groove_depth'],level+.4),(R+1,level+1.5)]).close().revolve()
        case=case.cut(ring)
    grips=[]
    for i in range(p['grip_count']):
        angle=(i-p['grip_count']//2)*p['grip_pitch']
        rib=disk(p['grip_r'],p['grip_bottom']+abs(angle)/4,p['grip_top']-abs(angle)/4,R+.2)
        grips.extend(spin(rib,angle+phi).val() for phi in [60,180,300])
    case=case.cut(cq.Compound.makeCompound(grips))
    bay=box(0,0,h+l/2+m-1,w+2*m,d+2*m,l+2).edges('|Z').fillet(p['cell_fillet'])
    case=case.cut(bay)
    slot=box(s+R,0,t/2,2*R,p['leg_w']+2*p['relief'],t+2)
    bolt=disk(p['pilot']/2,h-1,h+p['pilot_depth'],p['bolt_r'])
    for phi in range(0,360,120):
        case=case.cut(spin(slot,phi)).cut(spin(bolt,phi+60))
    # Slide-in PCB cassette, cable well, and a round panel-switch bore.
    g=p['pcb_gap']; a,y,k=p['pcb']; F=p['panel_depth']; sw=p['switch_z']
    slot=box(-R+F+a/2-g,0,H,a+4*g,y+2*g,k+2*g)
    pane=box(-R,0,H,2*F,p['panel_w']+2*g,p['panel_h']+2*g)
    trim=box(-R+F/2,0,H,F,p['panel_w'],p['panel_h']).intersect(disk(R,0,t))
    trim=trim.cut(box(-R,0,H+p['port_offset'],4*F,*p['port']).edges('|X').fillet(1.5))
    case=case.cut(slot).cut(pane).cut(radial_hole(p['switch_d']/2,-R-1,-R+p['switch_depth'],sw))
    case=case.cut(radial_hole(p['switch_back']/2,-R+p['switch_depth']-F,-R+p['switch_depth'],sw))
    case=case.cut(disk(p['lead_r'],h+l-p['lead_r'],sw,-p['lead_offset']))
    case=case.cut(disk(p['lead_r'],H,t)).cut(box(-R/4,0,H,R/2,2*p['lead_r'],k))
    case=case.cut(disk(p['tube_r'][0]+p['slide'],p['tube_base']-p['slide'],b+1))
    return case,trim

def shaft(p,i):
    r=p['tube_r'][i]; top=p['tube_top'][i]; z=p['tube_base']; h=p['collar_h']
    part=disk(r,z,top)
    if i<2:
        ring=p['collars'][i+1]; slope=ring-r
        shoulder=cq.Workplane('XY').workplane(offset=top-h-slope).circle(r).workplane(offset=slope).circle(ring).loft()
        part=part.union(shoulder).union(disk(ring,top-h,top).edges('>Z').chamfer(p['edge'])); bore=p['tube_r'][i+1]+p['slide']
    else: bore=p['wire_r']
    part=part.cut(disk(bore,z-1,top+1))
    high=([p['seat_top']]+p['tube_top'])[i]-h/2; low=high-p['travel'][i]
    width=p['key_w']; x=r-p['key_depth']
    key=box(x+r,0,(high+low)/2,2*r,width,high-low+width).edges('|X').fillet(width/2-.01)
    return part.cut(spin(key,p['key_angles'][i]))

def lock(p,i,host):
    a=p['key_angles'][i]; x=p['tube_r'][i]-p['key_depth']+p['lock_len']
    z=([p['seat_top']]+p['tube_top'])[i]-p['collar_h']/2
    host=host.cut(spin(radial_hole(p['insert_bore']/2,p['tube_r'][i],x,z),a))
    knob=radial_hole(p['lock_r'],x,x+p['lock_t'],z).cut(radial_hole(p['cap_head']/2,x-1,x+p['cap_head_h'],z))
    knob=knob.edges('>X').fillet(p['edge'])
    notches=[radial_hole(p['grip_r'],x-1,x+p['lock_t']+1,z,p['lock_r']+.5).rotate((0,0,z),(1,0,z),i*360/p['flute_count']).val() for i in range(p['flute_count'])]
    return host,knob.cut(cq.Compound.makeCompound(notches))

def crown(p):
    A=p['pivot_r']; H=p['crown_z']; R=p['core_r']; B=p['crown_base']; top=p['top_z']
    head=disk(R,B,top).edges('>Z').fillet(p['edge']*2).cut(disk(p['tube_r'][-1]+p['socket_gap'],B-1,p['tube_top'][-1]+p['socket_gap']))
    head=head.cut(disk(p['wire_r'],B-1,top+1)).cut(disk(p['torch_d']/2,top-p['torch_depth'],top+1))
    e=p['ear_round']; span=p['ear_span']; n=p['neck']+2*p['fork_gap']; root=R-e
    fork=box((A+root)/2,0,H,A-root,span,2*e).union(along(Y,e,-span/2,span/2,(A,0,H)))
    fork=fork.cut(box(A,0,H,2*A,n,4*e)).cut(along(Y,p['ear_d']/2,-span,span,(A,0,H)))
    for phi in range(0,360,120):
        head=head.union(spin(fork,phi))
        head=head.cut(spin(disk(p['tail_hole']/2,B-1,top+1,R-e),phi))
    x=p['loop_r']; w=p['loop_w']; z=p['loop_z']; r=p['loop_outer']
    eye=box((x+root)/2,0,z,x-root,w,2*r).union(along(Y,r,-w/2,w/2,(x,0,z)))
    eye=eye.cut(along(Y,p['loop_hole']/2,-w,w,(x,0,z)))
    head=head.union(spin(eye,60))
    # Feed all four lights from a common cavity behind the axial module.
    for phi in range(0,360,120):
        tunnel=radial_hole(p['tail_hole']/2,0,R-e,top-p['torch_depth'])
        head=head.cut(spin(tunnel,phi))
    lip=top-p['bezel_t']; radius=p['bezel_r']
    head=head.cut(disk(radius+p['lens_clear'],lip,top+1))
    bezel=disk(radius,lip,top).cut(disk(p['pupil']/2,lip-1,top+1)).edges('>Z').chamfer(.45)
    return head,bezel

def petal(p):
    n=p['neck']; a=p['pivot_half']; l=p['blade_l']; d=p['blade_shoulder']; w=p['blade_w']; t=p['blade_t']
    center=-(l+d)/2; r=p['cob_d']/2+p['cob_gap']; g=p['lens_clear']; j=p['lens_t']
    blade=box(0,0,center,t,w,l-d).edges('|X').fillet(p['blade_corner']).edges('>X').fillet(1.1)
    stem=box(0,0,-d,2*a,n,2*d).union(along(Y,a,-n/2,n/2,O))
    blade=blade.union(stem).cut(along(Y,p['pin_d']/2,-w,w,O))
    blade=blade.cut(radial_hole(r,-t,-t/2+p['cob_depth'],center))
    # Side breakout exposes the flex leads before the hinge, away from the pin.
    route=p['tail_hole']; wire_x=-t/2+j+route/2+.45
    lead=disk(route/2,center,-d*.7,wire_x,n/2-route/2-.55)
    blade=blade.cut(lead.union(along(Y,route/2,n/2-route,w,(wire_x,0,-d*.75))))
    L=p['window_l']; W=p['window_w']
    lens=box(-t/2+j/2,0,center,j,W,L).edges('|X').fillet(W/2-.1)
    step=box(-t/2,0,center,2*j,W+2*g,L+2*g).edges('|X').fillet(W/2+g-.1)
    for i in range(p['rib_n']):
        y=(i-(p['rib_n']-1)/2)*p['rib_pitch']
        flute=box(t/2,y,center,p['rib_depth']*2,p['rib_w'],p['rib_len']-abs(y)).edges('|X').fillet(p['rib_w']/2-.05)
        blade=blade.cut(flute)
    return blade.cut(step),lens

def build(p):
    out={}; u=p['open_fraction']; f=p['tilt']; a=p['spread']*u
    assert 0<=u<=1 and 0<=f<=180
    assert p['leg_r']-p['leg_half']-p['relief']-p['holder'][0]/2-p['holder_gap']>=1.2, 'battery side wall'
    assert p['blade_w']-p['window_w']-2*p['lens_clear']>=2.4, 'lens retaining wall'
    for i,rad in enumerate(p['tube_r']):
        inside=p['tube_r'][i+1]+p['slide'] if i<2 else p['wire_r']
        assert rad-inside-p['key_depth']>=1.2, 'keyway floor'
        assert ([p['seat_top']]+p['tube_top'])[i]-p['travel'][i]-p['tube_base']>=12, 'guide engagement' 
    az=p['leg_z']; ar=p['leg_r']; dh=p['leg_reach']-az if u==1 else 0
    H=p['crown_z']; A=p['pivot_r']; D=p['travel']; up=u*sum(D)
    def add(name,s,col,lift=0,angle=0,rot=None):
        out[name]=dict(shape=spin(s,angle).translate((0,0,dh+lift)),color=col,print_rotate=rot or [0,0,-angle])
    hub=base(p); leg=shoe(p); case,trim=body(p); leaf,lens=petal(p)
    add('hub',hub,DARK); add('usb_frame',trim,FIRE,rot=[0,90,0])
    for i,ang in enumerate(p['key_angles']):
        host=case if not i else shaft(p,i-1)
        host,knob=lock(p,i,host); offset=u*sum(D[:i]); num=str(i+1); phi=120*i
        add('mast_'+str(i) if i else 'case',host,MIST if i else PINE,offset)
        add('dial_'+num,knob,FIRE,offset,ang,orient(ang,-90))
        add('leg_'+num,leg.rotate(O,Y,a).translate((ar,0,az)),FIRE,0,phi,orient(phi,a+90))
        for name,part,col in [('leaf_',leaf,PINE),('lens_',lens,SNOW)]:
            add(name+num,part.rotate(O,Y,-f).translate((A,0,H)),col,up,phi,orient(phi,-90-f))
    head,bezel=crown(p)
    add('mast_3',shaft(p,2),DARK,up); add('crown',head,DARK,up)
    add('bezel',bezel,FIRE,up)
    return out
