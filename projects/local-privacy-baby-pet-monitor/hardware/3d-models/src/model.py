"""NurseryGuard Local | Creative Guild #93 | MIT. mm; front -Y, table Z=0."""
import math as m
import cadquery as cq

PARAMS = dict(diameter=76., height=104., ball_r=33., flat=30., face_at=20.8,
    foot=1.6, foot_od=68., foot_id=51., cup_top=22.5, glow_top=26., lid_top=29.6,
    deck_z=30., deck_t=4., deck_r=37.5, arm_gap=.45, arm_x=35.85, arm_root=10.8,
    arm_r=9., face_r=25.5, back_t=1.8, mask_t=3.4, floor=2.5, cup_wall=2.6,
    bottom_round=4., lamp_wall=1.8, nut_af=11.55, nut_depth=5.8, nut_post=9.2,
    tripod_clear=7.2, seat=0.2, pcb_d=62., pcb_t=1.6, pcb_z=11.5, pcb_pcd=53.,
    post_od=7.2, pilot=2., pilot_depth=6.3, usb_w=14., usb_h=6.8, usb_z=15.15,
    usb_rad=2.6, chamber_w=16., chamber_y=25., chamber_top=9.1, partition=1.6,
    probe_lid=1.5, vent_d=2.5, vent_pitch=4.2, vent_z=7., cable_notch=3.6,
    pan=120., tilt=35., axle_od=16., axle_id=10., axle_z=23.6, collar_od=23.,
    collar_top=25.6, journal_gap=.4, glue_gap=.2, stop_gap=.4, pan_path=29.,
    pan_pin=1.9, pan_reach=2.55, tilt_path=8., tilt_pin=1.45, tilt_reach=2.6,
    tenon_w=2.65, tenon_d=13., tenon_h=3.5, tenon_x=32.9, tenon_r=.8,
    shell=2.4, cheek=6., mic_d=1.7, mic_pitch=3.1, mic_y=5.,
    wire_w=7., wire_half=29., tap_d=4.1, tap_l=4.7, pivot_clear=3.5, screw_head=6.6,
    counter=2.35, bearing_r=4.3, shaft_r=4., flange_r=6.1, flange_at=34.3,
    flange_tip=37.4, key=5.8, key_l=4., key_r=.9, hex_af=4.3, hex_l=3.3,
    aperture=13.2, mouth=15.8, lens_d=12.7, ir_x=11., ir_z=16.6, ir_d=5.4,
    blade_w=15.4, blade_h=20., blade_z=-1.75, blade_r=4.8, blade_t=1.5, slide=14.65,
    running=.22, knob_w=4.4, knob_h=2.35, knob_x=-3.05, knob_z=-9.95, knob_out=1.8,
    open_fraction=1., pan_pose=0., tilt_pose=0., front_round=1.45, arm_round=1.2,
    lip_round=.65, wheel_round=1.35, edge_round=.4, cam_seat=8., cam_boss=3.2,
    cam_pilot=1.6, cam_depth=7., cam_drill=5., wire_span=12.)
IVORY='#FFF3DF'; SAGE='#8DC4B9'; PINE='#397873'; INK='#20384A'; PEACH='#FF9367'; GLOW='#FFE0A3'

def zc(r,a,b,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,a)).circle(r).extrude(b-a)

def yc(r,a,b,x,z):
    return cq.Workplane('XZ',origin=(x,b,z)).circle(r).extrude(b-a)

def xc(r,a,b,y,z):
    return cq.Workplane('YZ',origin=(a,y,z)).circle(r).extrude(b-a)

def box(w,d,h,x,y,z):
    return cq.Workplane('XY').box(w,d,h).translate((x,y,z))

def ring(ro,ri,a,b):
    return cq.Workplane('XY',origin=(0,0,a)).circle(ro).circle(ri).extrude(b-a)

def arc_path(plane,origin,rad,half_width,angle,depth):
    # Start at the negative local vertical. Flat stops tangent to the pin at each limit.
    t=m.radians(angle); u=rad+half_width; v=rad-half_width
    def pt(r,sign): return (sign*r*m.sin(t),-r*m.cos(t))
    return (cq.Workplane(plane,origin=origin).moveTo(*pt(u,-1)).threePointArc((0,-u),pt(u,1))
            .lineTo(*pt(v,1)).threePointArc((0,-v),pt(v,-1)).close().extrude(depth))

def part(s,c,rot=(0,0,0)):
    return dict(shape=s,color=c,print_rotate=list(rot))

def base_group(p):
    R=p['diameter']/2; ri=R-p['cup_wall']; floor=p['foot']+p['floor']; top=p['cup_top']
    pcb=p['pcb_z']; cap=p['lid_top']; gl=p['glow_top']; rp=p['pan_path']; pin=p['pan_pin']
    assert p['pcb_d']/2 < ri and p['pcb_pcd']+p['pivot_clear'] < p['pcb_d']
    foot=ring(p['foot_od']/2,p['foot_id']/2,0,p['foot'])
    cup=zc(R,p['foot'],top).edges('<Z').fillet(p['bottom_round']).edges('>Z').fillet(p['edge_round'])
    cup=cup.cut(zc(ri,floor,top+1))
    seat=floor+p['seat']; nt=seat+p['nut_depth']
    nut=cq.Workplane('XY',origin=(0,0,seat)).polygon(6,p['nut_af'],circumscribed=True).extrude(nt)
    cup=cup.union(zc(p['nut_post'],floor-1,nt)).cut(nut).cut(zc(p['tripod_clear']/2,0,nt))
    post=p['pcb_pcd']/m.sqrt(8)
    for u in (-post,post):
        for v in (-post,post):
            cup=cup.union(zc(p['post_od']/2,floor-1,pcb,u,v)).cut(zc(p['pilot']/2,pcb-p['pilot_depth'],pcb+1,u,v))
    w=p['chamber_w']; y=p['chamber_y']; b=p['chamber_top']; t=p['partition']; k=p['probe_lid']
    def bay(width,start,z1,z2):
        return box(width,R-start,z2-z1,0,(R+start)/2,(z1+z2)/2)
    walls=bay(w,y,floor-1,b).intersect(zc(ri+1,0,b+1)).cut(bay(w-2*t,y+t,0,b+1))
    walls=walls.cut(bay(p['cable_notch'],y-1,b-p['cable_notch']/2,b+1))
    cup=cup.union(walls)
    cover=bay(w,y,b,b+k).intersect(zc(ri-p['glue_gap'],0,b+k+1))
    for u in (-p['vent_pitch'],0,p['vent_pitch']): cup=cup.cut(yc(p['vent_d']/2,ri-1,R+1,u,p['vent_z']))
    usb=box(p['usb_w'],R,p['usb_h'],0,R,p['usb_z']).edges('|Y').fillet(p['usb_rad'])
    cup=cup.cut(usb)
    halo=ring(R,R-p['lamp_wall'],top,gl)
    lid=zc(R,gl,cap).edges('>Z').fillet(p['wheel_round']).edges('<Z').fillet(p['edge_round'])
    lid=lid.cut(zc(p['axle_od']/2+p['journal_gap'],gl-1,cap+1))
    lid=lid.cut(arc_path('XY',(0,0,gl-1),rp,pin+p['stop_gap'],p['pan']+m.degrees(m.asin(pin/rp)),cap-gl+2))
    return dict(grip=part(foot,PINE),base=part(cup,IVORY),probe_roof=part(cover,SAGE),
                halo=part(halo,GLOW),cap=part(lid,IVORY))

def motion_group(p):
    a=p['flat']; x=a+p['arm_gap']; h=p['height']-p['ball_r']; e=p['arm_x']
    z=p['deck_z']; q=z+p['deck_t']; root=p['arm_root']; tip=p['arm_r']; g=p['glue_gap']
    ro=p['axle_od']/2; ri=p['axle_id']/2; base=p['axle_z']; pin=p['pan_pin']
    deck=zc(p['deck_r'],z,q).edges('>Z').fillet(p['lip_round']).edges('<Z').fillet(p['lip_round']).union(zc(ro,base,q)).cut(zc(ri,base-1,q+1))
    deck=deck.union(zc(pin,z-p['pan_reach'],z+1,0,-p['pan_path']))
    keeper=ring(p['collar_od']/2,ro+g,base,p['collar_top'])
    arm=(cq.Workplane('YZ',origin=(x,0,0)).moveTo(-root,q).lineTo(root,q)
        .lineTo(tip,h).threePointArc((0,h+tip),(-tip,h)).close().extrude(e-x))
    arm=arm.edges(cq.selectors.BoxSelector((x-.1,-root-1,q+.1),(e+.1,root+1,h+tip+1))).fillet(p['arm_round'])
    def tenon(side,extra):
        return box(p['tenon_w']+2*extra,p['tenon_d']+2*extra,p['tenon_h']+2,
                   side*p['tenon_x'],0,q+1-p['tenon_h']/2).edges('|Z').fillet(p['tenon_r']+extra)
    for side in (-1,1): deck=deck.cut(tenon(side,g))
    arm=arm.union(tenon(1,0))
    left=arm.mirror('YZ').cut(xc(p['pivot_clear']/2,-e-1,0,0,h))
    left=left.cut(xc(p['screw_head']/2,-e-1,-e+p['counter'],0,h))
    left=left.union(xc(p['tilt_pin'],-x-1,-x+p['tilt_reach'],0,h-p['tilt_path']))
    lip=p['flange_at']; end=p['flange_tip']; rf=p['flange_r']
    right=arm.cut(xc(p['bearing_r'],0,e+1,0,h)).cut(xc(rf+g,lip,e+1,0,h))
    return dict(turntable=part(deck,SAGE,(180,0,0)),collar=part(keeper,PINE),
                right=part(right,SAGE,(0,-90,0)),left=part(left,SAGE,(0,-90,0)))

def drive_key(p,g):
    a=p['flat']; w=p['key']+2*g; l=p['key_l']; h=p['height']-p['ball_r']
    return box(l+1+g,w,w,a+(1-l-g)/2,0,h).edges('|X').fillet(p['key_r']+g)

def head_group(p):
    r=p['ball_r']; h=p['height']-r; f=p['face_at']; a=p['flat']; g=p['glue_gap']; span=4*r
    def ball(radius,width):
        return (cq.Workplane('YZ',origin=(0,0,h)).sphere(radius).intersect(box(2*width,span,span,0,span/2-f,h)))
    shell=ball(r,a).edges('>X or <X').fillet(p['lip_round']).cut(ball(r-p['shell'],a-p['cheek']))
    shell=shell.cut(xc(p['tap_d']/2,-r,-a+p['tap_l'],0,h)).cut(drive_key(p,g))
    path=p['tilt_path']; peg=p['tilt_pin']; stop=p['tilt']+m.degrees(m.asin(peg/path))
    shell=shell.cut(arc_path('YZ',(-a-1,0,h),path,peg+p['stop_gap'],stop,p['tilt_reach']+1))
    shell=shell.cut(arc_path('YZ',(-p['wire_w']/2,0,h),r,2*p['shell'],p['wire_half'],p['wire_w']))
    for sign in (-1,1):
        reach=p['wire_span']/2
        tool=zc(p['wire_w']/2,h-r-reach,h-r+reach).rotate((0,0,h),(1,0,h),sign*p['wire_half'])
        shell=shell.cut(tool)
    pitch=p['mic_pitch']
    for u,v in [(0,0),(pitch,0),(-pitch,0),(0,pitch),(0,-pitch)]:
        shell=shell.cut(zc(p['mic_d']/2,h,h+r+1,u,v+p['mic_y']))
    lip=p['flange_at']; end=p['flange_tip']; rf=p['flange_r']
    shaft=xc(p['shaft_r'],a+g,lip+1,0,h).union(xc(rf,lip+g,end,0,h).edges('>X').fillet(p['lip_round'])).union(drive_key(p,0))
    socket=cq.Workplane('YZ',origin=(end-p['hex_l'],0,h)).polygon(6,p['hex_af'],circumscribed=True).extrude(p['hex_l']+1)
    shaft=shaft.cut(socket)
    return dict(pebble=part(shell,IVORY,(90,0,0)),trunnion=part(shaft,PEACH,(0,90,0)))

def face_group(p):
    h=p['height']-p['ball_r']; r=p['face_r']; f=-p['face_at']; b=f-p['back_t']; front=b-p['mask_t']
    s=p['slide']; w=p['blade_w']; ht=p['blade_h']; dz=p['blade_z']; t=p['blade_t']; g=p['running']
    pos=s*p['open_fraction']; deep=b-t-2*g; assert w>p['aperture'] and s-w/2>p['aperture']/2
    rear=yc(r,b,f,0,h).cut(yc(p['lens_d']/2,front,f+1,0,h))
    for u in (-p['cam_seat'],p['cam_seat']):
        for v in (-p['cam_seat'],p['cam_seat']):
            seat=f+p['cam_depth']
            rear=rear.union(yc(p['cam_boss'],f-1,seat,u,h+v)).cut(yc(p['cam_pilot']/2,seat-p['cam_drill'],seat+1,u,h+v))
    mask=yc(r,front,b,0,h).edges('<Y').fillet(p['front_round'])
    for u in (-p['ir_x'],p['ir_x']):
        for v in (-p['ir_z'],p['ir_z']):
            bore=yc(p['ir_d']/2,front-1,f+1,u,h+v)
            rear=rear.cut(bore); mask=mask.cut(bore)
    mask=mask.cut(box(w+s+2*g,2*(b-deep),ht+2*g,s/2,b,h+dz).edges('|Y').fillet(p['blade_r']+g))
    cone=cq.Solid.makeCone(p['mouth']/2,p['aperture']/2,deep-front,(0,front,h),(0,1,0))
    mask=mask.cut(cone)
    blade=box(w,t,ht,pos,b-g-t/2,h+dz).edges('|Y').fillet(p['blade_r'])
    kw=p['knob_w']; kh=p['knob_h']; kx=p['knob_x']; kz=h+p['knob_z']; nose=front-p['knob_out']
    travel=box(kw+s+2*g,2*(b-nose),kh+2*g,kx+s/2,front,kz).edges('|Y').fillet(kh/2+g-.05)
    mask=mask.cut(travel)
    stem=box(kw,b-g-t/2-nose,kh,kx+pos,(nose+b-g-t/2)/2,kz).edges('|Y').fillet(kh/2-.05)
    blade=blade.union(stem.edges('<Y').fillet(p['edge_round']))
    return dict(carrier=part(rear,INK,(90,0,0)),mask=part(mask,INK,(90,0,0)),shutter=part(blade,PEACH,(-90,0,0)))

def build(p):
    assert abs(p['pan_pose'])<=p['pan'] and abs(p['tilt_pose'])<=p['tilt'] and 0<=p['open_fraction']<=1
    out=base_group(p); stage=motion_group(p); head=head_group(p); head.update(face_group(p))
    h=p['height']-p['ball_r']
    for obj in head.values(): obj['shape']=obj['shape'].rotate((0,0,h),(1,0,h),p['tilt_pose'])
    stage.update(head)
    for obj in stage.values(): obj['shape']=obj['shape'].rotate((0,0,0),(0,0,1),p['pan_pose'])
    out.update(stage)
    return out
