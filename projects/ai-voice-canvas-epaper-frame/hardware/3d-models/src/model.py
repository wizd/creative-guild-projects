"""VoiceCanvas enclosure. MIT, Copyright 2026 Creative Guild Contributors.
Sketch convention is front elevation (x, h, -depth). Export axes are (x, depth, h).
"""
from math import sin, cos, radians
import cadquery as cq

PARAMS = dict(width=212., height=154., depth=18., cover=3., inset=0.9,
              rim=10.8, wall=2.8, lip=2., glue=.2, mat_edge=5., mat_t=2.4,
              active_w=160., active_h=96., aperture_gap=.2, bevel=2.2,
              screen_w=170.2, screen_h=111.2, screen_t=2.2,
              corner=4.5, lip_corner=1.8, mat_corner=2.5)


def plate(w,h,a,b,x=0,y=0,r=0):
    q=cq.Workplane('XY').box(w,h,b-a).translate((x,y,-(a+b)/2))
    return q.edges('|Z').fillet(r) if r else q


def part(q,color,front_down=True,rotate=None):
    return dict(shape=q.rotate((0,0,0),(1,0,0),90),color=color,
                print_rotate=rotate or [90 if front_down else -90,0,0])



PARAMS.update(
    arris=.8, land=.50, scoop_depth=2.6, lid_bevel=.45, key_round=.4, leg_bevel=.35,
    post_x=100., post_h=68.5, post_inner=62., post_top=71.8, post_od=7.2,
    post_gap=.4, pilot=2., bore_depth=8.5, through=2.9, head=5.7, sink=1.55,
    pcb_w=85., pcb_h=60., pcb_x=58.5, pcb_z=0., pcb_offset=4., pcb_t=1.6,
    pcb_seat=12.6, pcb_boss=6.4, pcb_drill=4.0, pcb_clear=.7, rib=1.6,
    bat_w=52., bat_h=82., bat_t=6., bat_x=-54., bat_z=0., bat_clear=1.,
    tray_depth=4., cable=15.,
    key_x=-87., key_z=55., key_head=8.4, key_neck=4.4, key_run=9.,
    usb_z=0., usb_d=9.5, usb_w=10.4, usb_h=4.2, plug_w=15., plug_h=7.2, relief=1.45,
    mic_x=-32., mic_n=5, mic_pitch=3., mic_dia=1.6,
    btn_x=32., io_d=9.8, cap_w=13., cap_h=4., key_gap=.3, well=.95,
    flange_w=16., flange_h=6., flange_t=1.6, cap_recess=.25, travel=.25,
    sw_face=5., sw_body=6., sw_nose=1.5, sw_gap=.15, sw_pad=.2, sw_rib=2., sw_fit=.2,
    leg_w=20., pivot=20., leg_l=91.5, tang=6., angle=40., axial=.5,
    pin=2., pin_fit=.25, pin_length=26., groove_clear=.15, axle_inset=2.6,
    spine_w=29., spine_start=9.2, spine_end=-73.5, spine_top=33.,
    magnet_d=6.3, magnet_depth=1.15, magnet_z=-61., scoop=5.,
    leg_corner=1.8, bottom_gap=.65, top_gap=.6, stop_margin=4.,
    shield=1.8, cutout_w=15., cutout_h=58., cutout_z=-21.,
)


def disk(x,h,a,b,d):
    return cq.Workplane('XY',origin=(x,h,-b)).circle(d/2).extrude(b-a)


def cross_pin(z,d,length,diam):
    return cq.Workplane('YZ',origin=(-length/2,z,-d)).circle(diam/2).extrude(length)


def bottom(x,d,lo,hi,w,h,r=0):
    q=cq.Workplane('XY').box(w,hi-lo,h).translate((x,(lo+hi)/2,-d))
    return q.edges('|Y').fillet(r) if r else q


def centres(p):
    return [(s*x,t*h) for s in (-1,1) for t in (-1,1) for x,h in
            [(p['post_x'],p['post_h']),(p['post_inner'],p['post_top'])]]


def mounts(p):
    return [(p['pcb_x']+s*(p['pcb_w']/2-p['pcb_offset']),
             p['pcb_z']+t*(p['pcb_h']/2-p['pcb_offset'])) for s in (-1,1) for t in (-1,1)]


def fasteners(p,case,mat,back):
    D=p['depth']; C=D-p['cover']
    for x,y in centres(p):
        case=case.union(disk(x,y,p['lip']-.1,C,p['post_od']))
        case=case.cut(disk(x,y,C-p['bore_depth'],C+1,p['pilot']))
        mat=mat.cut(disk(x,y,0,C,p['post_od']+2*p['post_gap']))
        if abs(x)==p['post_x']:
            # Open the corner completely, avoiding a feather edge beyond the post.
            d=p['post_od']+2*p['post_gap']
            mat=mat.cut(plate(d,d,0,C,x,y))
        back=back.cut(disk(x,y,C-1,D+1,p['through'])).cut(disk(x,y,D-p['sink'],D+1,p['head']))
    for x,y in mounts(p):
        back=back.union(disk(x,y,p['pcb_seat'],C+.1,p['pcb_boss']))
        back=back.cut(disk(x,y,p['pcb_seat']-1,p['pcb_seat']+p['pcb_drill'],p['pilot']))
    return case,mat,back


def storage(p,back):
    D=p['depth']; C=D-p['cover']; r=p['rib']
    for typ,a in [('bat',C-p['tray_depth']),('pcb',p['pcb_seat']-p['pcb_t'])]:
        x=p[typ+'_x']; y=p[typ+'_z']; g=p[typ+'_clear']
        w=p[typ+'_w']+2*g; h=p[typ+'_h']+2*g
        tray=plate(w+2*r,h+2*r,a,C+.1,x,y,r).cut(plate(w,h,a-1,C+1,x,y))
        if typ=='bat':
            tray=tray.cut(plate(p['cable'],r*4,a-1,C+1,x,y+h/2))
        else:
            # Retain only the end rails. Both sides remain accessible for wiring.
            tray=tray.cut(plate(w+4*r,h,a-1,C+1,x,y))
            tray=tray.cut(plate(w-p['cable']*2,h+4*r,a-1,C+1,x,y))
            tray=tray.intersect(plate(w,h+4*r,a-1,C+1,x,y))
        back=back.union(tray)
    for x,y,s,t in [(0,p['key_z'],0,1),(p['key_x'],0,-1,0)]:
        u=p['key_run']; n=p['key_neck']
        back=back.cut(disk(x,y,C-1,D+1,p['key_head']))
        back=back.cut(plate(u if s else n,u if t else n,C-1,D+1,x+s*u/2,y+t*u/2))
        back=back.cut(disk(x+s*u,y+t*u,C-1,D+1,n))
    return back


def io(p,case):
    X=p['width']/2; Y=-p['height']/2; F=Y+p['wall']; x=p['btn_x']; d=p['io_d']
    for w,h,start in [(p['usb_w'],p['usb_h'],X-p['wall']-1),
                      (p['plug_w'],p['plug_h'],X-p['relief'])]:
        tool=cq.Workplane('XY').box(X+1-start,w,h).edges('|X').fillet(h/2-.05)
        case=case.cut(tool.translate(((start+X+1)/2,p['usb_z'],-p['usb_d'])))
    for i in range(p['mic_n']):
        u=p['mic_x']+(i-(p['mic_n']-1)/2)*p['mic_pitch']
        case=case.cut(cq.Workplane('XZ',origin=(u,F+1,-d)).circle(p['mic_dia']/2).extrude(p['wall']+2))
    g=p['key_gap']; w=p['cap_w']; h=p['cap_h']; q=p['flange_h']
    case=case.cut(bottom(x,d,Y-1,Y+p['well'],w+2*q,q+p['well'],q/2))
    case=case.cut(bottom(x,d,Y-1,F+1,w+2*g,h+2*g,h/2+g-.05))
    cap=bottom(x,d,Y+p['cap_recess'],F+p['travel']+.1,w,h,h/2-.05)
    cap=cap.faces('<Y').edges().fillet(p['key_round'])
    end=F+p['travel']+p['flange_t']
    cap=cap.union(bottom(x,d,F+p['travel'],end,p['flange_w'],q,.8))
    # A U-shaped adhesive saddle on the rear of the mat locates a wired tactile switch.
    a=p['lip']+p['glue']+p['mat_t']+p['sw_pad']; b=d+p['sw_body']/2
    s=p['sw_body']; k=p['sw_rib']; m=p['sw_fit']; top=end+p['sw_gap']+p['sw_face']
    low=top-p['sw_face']+p['sw_nose']; width=s+2*(k+m)
    seat=plate(width,top+k-low,a,b,x,(low+top+k)/2)
    seat=seat.cut(plate(s+2*m,top-low+1,d-s/2,b+1,x,(top+low-1)/2))
    return case,cap,seat


def hinge(p,back):
    D=p['depth']; C=D-p['cover']; R=p['axle_inset']; A=D-R; H=p['pivot']
    w=p['leg_w']; g=p['axial']; t=p['tang']; bot=H-p['leg_l']; end=H+t
    # The top rear corner sweeps a circular arc, beyond the height of the stowed ear.
    upper=H+(t*t+R*R)**.5+p['top_gap']; lower=bot-p['bottom_gap']
    back=back.cut(plate(w+2*g,upper-lower,C-1,D+1,0,(upper+lower)/2))
    back=back.cut(disk(w/2,p['magnet_z'],C-1,D+1,2*p['scoop']))
    shaft=p['pin_length']+2*p['groove_clear']; slot=p['pin']+2*p['groove_clear']
    back=back.cut(cross_pin(H,A,shaft,slot)).cut(plate(shaft,slot,C-1,A,0,H))
    leg=plate(w,end-bot,A,D,0,(end+bot)/2)
    leg=leg.edges('|Z and <Y').fillet(p['leg_corner'])
    leg=leg.faces('<Z').edges().chamfer(p['leg_bevel'])
    leg=leg.union(cross_pin(H,A,w,2*R)).cut(cross_pin(H,A,w+2,p['pin']+2*p['pin_fit']))
    # The stationary bridge traps the pin. Its floor is also a positive angular stop.
    v=p['spine_end']; u=p['spine_top']; a=p['spine_start']; b=C-p['glue']
    spine=plate(p['spine_w'],u-v,a,b,0,(u+v)/2,p['leg_corner'])
    floor=A-t*sin(radians(p['angle']))
    cut=H-p['stop_margin']
    spine=spine.cut(plate(w+2*g,upper-cut,floor,D,0,(upper+cut)/2))
    spine=spine.cut(cross_pin(H,A,shaft,slot))
    spine=spine.cut(plate(p['cutout_w'],p['cutout_h'],a+p['shield'],D,0,p['cutout_z'],p['leg_corner']))
    m=p['magnet_z']; dep=p['magnet_depth']; dia=p['magnet_d']
    spine=spine.cut(disk(0,m,b-dep,D,dia)); leg=leg.cut(disk(0,m,A-1,A+dep,dia))
    spine=spine.cut(disk(w/2,m,b-p['scoop_depth'],D,2*p['scoop']))
    spine=spine.cut(plate(w/2,2*p['scoop'],b-p['scoop_depth'],D,w*.75,m))
    return back,leg,spine


def build(p):
    W,H,D=p['width'],p['height'],p['depth']
    assert p['mat_t']>=p['bevel'] and p['wall']-p['relief']>=1.2
    assert p['screen_w']>p['active_w']+2*p['aperture_gap']
    assert p['screen_h']>p['active_h']+2*p['aperture_gap']
    assert p['pcb_x']-p['pcb_w']/2 > p['spine_w']/2
    assert p['pcb_x']+p['pcb_w']/2 < W/2-p['wall']
    glass_back=p['lip']+2*p['glue']+p['mat_t']+p['screen_t']
    assert D-p['cover']-p['glue']-p['bat_t']-glass_back >= 1
    assert D-p['axle_inset']-p['tang']*sin(radians(p['angle']))-p['spine_start']>=2
    C=D-p['cover']; R=p['corner']; e=p['inset']; L=p['lip']
    case=plate(W,H,0,C,r=R).cut(plate(W-2*p['rim'],H-2*p['rim'],-1,C+1,r=p['lip_corner']))
    case=case.cut(plate(W-2*p['wall'],H-2*p['wall'],L,C+1,r=R-p['wall']))
    case=case.faces('>Z').edges().chamfer(p['arris'],p['land'])
    a=L+p['glue']; b=a+p['mat_t']; B=p['bevel']; g=p['aperture_gap']
    w=p['active_w']+2*g; h=p['active_h']+2*g
    mat=plate(W-2*p['mat_edge'],H-2*p['mat_edge'],a,b,r=p['mat_corner'])
    mouth=(cq.Workplane('XY').workplane(offset=-a+1).rect(w+2*(B+1),h+2*(B+1))
           .workplane(offset=-B-1).rect(w,h).loft(ruled=True))
    mat=mat.cut(mouth).cut(plate(w,h,a+B-.05,b+1))
    back=plate(W-2*e,H-2*e,C,D,r=R-e).faces('<Z').edges().chamfer(p['lid_bevel'])
    case,mat,back=fasteners(p,case,mat,back)
    back=storage(p,back)
    case,cap,seat=io(p,case)
    back,leg,spine=hinge(p,back)
    return {'Gallery':part(case,'#835336'), 'Passepartout':part(mat,'#f4ecd8',False),
            'Back':part(back,'#39434a',False), 'Easel':part(leg,'#b08552',False),
            'Bridge':part(spine,'#39434a'), 'Talk':part(cap,'#c5985c',rotate=[180,0,0]),
            'SwitchSeat':part(seat,'#515c62')}
