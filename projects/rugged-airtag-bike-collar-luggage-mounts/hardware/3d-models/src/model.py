"""TagArmor Pack • Creative Guild #98 • MIT. All linear dimensions in mm."""
from math import hypot, pi
import cadquery as cq

PARAMS = dict(
    tag_d=32.0, tag_h=8.0, radial_gap=0.30, axial_gap=0.40,
    floor=1.60, lid=3.00, pilot_d=2.0, pilot_depth=6.4, pass_d=2.9,
    sink_d=5.5, edge=0.8, sole=0.45, seam=0.38, lip_lead=0.2,
    cage_pitch=64., sleeve_d=8.4, bike_w=44., bike_end=9., bike_tip=9.,
    bike_shoulder=18., bike_r=4., bike_x=15., bike_y=16.7,
    lip_land=1.65, lip_w=1.4, lip_h=1.2, groove_gap=0.30,
    collar_w=43., collar_r=10., ear_w=66., ear_l=38., ear_h=5.2, ear_r=8.,
    slot_x=26.5, slot_w=5.4, slot_l=27., slot_r=1.9, collar_xy=14.5,
    bag_w=46., bag_tail=23., bag_top=46., bag_neck=23., bag_tip=14., bag_r=5.,
    bag_xy=15., loop_y=35., loop_l=17., loop_w=6., loop_r=2.6,
    mask_w=40., mask_l=32., mask_y=4., mask_r=4.6, mask_h=2.6,
    card_w=32., card_l=18., card_r=1.6, card_y=1., card_depth=1.,
    box_w=56., box_r=9., box_pitch=23.4, mag_xy=19.4, mag_d=10.4, mag_floor=1.2,
    crown=1.45, slot_edge=0.85, flute=1.65, flute_step=4.6, flute_inset=0.8,
    etch=0.64, stripe_w=1.65, stripe_pitch=3.5, stripe_r=0.75,
    track_r=13., track_w=1.25, toe_rx=1.80, toe_ry=2.55,
    pad_w=5.7, pad_l=4.1, pad_y=-3.7, paw_toes=[(2.6,6.0,10.),(7.1,2.5,30.)],
    bag_icon_w=16., bag_icon_h=10., bag_icon_r=2.2, bag_icon_y=1., icon_w=1.5,
    handle_w=7., handle_h=6., handle_r=1.9, suitcase_strap=3.,
    field_w=36., field_r=11., field_drop=0.46, magnet_ro=8., magnet_ri=4.5,
    pole_y=-1., pole_h=6., pole_gap=1.3, tread_at=20., tread_len=5.8,
    tread_pitch=3.2, tread_tilt=-45., mask_grip=13.8, grip_len=7.,
    sleeve_od=8., sleeve_id=5.5, web_t=2.5, mag_nom_d=10., mag_nom_h=3.,
    card_stock_w=31.,card_stock_l=17.,card_stack=0.6,card_corner=1.6,
    ring_id=36., ring_cs=2., gland_w=2.65, gland_depth=1.55,
    min_wall=1.2, web_width=25., spread_x=36., front=-36., rear=43., eps=0.05)

NAMES = ['A_bike','B_collar','C_luggage','D_magnetic']
COLORS = ['#3A4856','#20A397','#637890','#536C7E']

def slab(w,l,r,z,h,x=0,y=0):
    a=cq.Workplane('XY',origin=(x,y,z)).rect(w,l).extrude(h)
    return a.edges('|Z').fillet(r) if r else a

def outline(k,p,z,h):
    if k==0:
        w=p['bike_w']/2; end=p['cage_pitch']/2+p['bike_end']
        t=p['bike_tip']; s=p['bike_shoulder']; r=p['bike_r']
        pts=[(w,s),(t,end),(-t,end),(-w,s),(-w,-s),(-t,-end),(t,-end),(w,-s)]
    elif k==1:
        return slab(p['collar_w'],p['collar_w'],p['collar_r'],z,h)
    elif k==2:
        w=p['bag_w']/2; t=p['bag_tip']; end=p['bag_top']; s=p['bag_neck']; r=p['bag_r']
        pts=[(w,s),(t,end),(-t,end),(-w,s),(-w,-p['bag_tail']),(w,-p['bag_tail'])]
    else:
        return slab(p['box_w'],p['box_w'],p['box_r'],z,h)
    return cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().extrude(h).edges('|Z').fillet(r)

def disk(d,z,h,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(h)

def annulus(inner,width,z,h):
    return cq.Workplane('XY',origin=(0,0,z)).circle(inner+width).circle(inner).extrude(h)

def corners(x,y):
    return [(i*x,j*y) for i in (-1,1) for j in (-1,1)]

def bolts(k,p):
    if k==0: return corners(p['bike_x'],p['bike_y'])
    if k==3:
        r=p['box_pitch']; return [(r,0),(-r,0),(0,r),(0,-r)]
    r=p['collar_xy'] if k==1 else p['bag_xy']
    return corners(r,r)

def close_case(k,p,h,base,lid,mask):
    e=p['eps']; d=p['pass_d']; t=p['pilot_depth']; sink=(p['sink_d']-d)/2
    for x,y in bolts(k,p):
        base=base.cut(disk(p['pilot_d'],h-t,t+e,x,y))
        through_mask=(k==2 and y>0)
        face=h+p['lid']+(p['mask_h'] if through_mask else 0)
        bore=disk(d,h-e,face-h+2*e,x,y)
        lid=lid.cut(bore)
        taper=cq.Solid.makeCone(d/2,p['sink_d']/2+e,sink+e,(x,y,face-sink))
        if through_mask: mask=mask.cut(bore).cut(taper)
        else: lid=lid.cut(taper)
    return base,lid,mask

def interfaces(k,p,base,lid,h,top,r):
    e=p['eps']; mask=None
    if k==0:
        for sign in (-1,1):
            sleeve=disk(p['sleeve_d'],-e,top+2*e,0,sign*p['cage_pitch']/2)
            base=base.cut(sleeve); lid=lid.cut(sleeve)
        ri=r+p['lip_land']; g=p['groove_gap']; w=p['lip_w']; a=p['lip_h']
        lip=annulus(ri,w,h-a,a+e).edges('<Z').chamfer(p['lip_lead'])
        lid=lid.union(lip)
        base=base.cut(annulus(ri-g,w+2*g,h-a-g,a+g+e))
    elif k==1:
        ears=slab(p['ear_w'],p['ear_l'],p['ear_r'],0,p['ear_h'])
        for sign in (-1,1):
            slot=slab(p['slot_w'],p['slot_l'],p['slot_r'],-e,p['ear_h']+2*e,sign*p['slot_x'])
            ears=ears.cut(slot)
        ears=ears.edges('>Z').fillet(p['slot_edge']).edges('<Z').chamfer(p['sole'])
        base=base.union(ears)
    elif k==2:
        cable=slab(p['loop_l'],p['loop_w'],p['loop_r'],-e,top+2*e,y=p['loop_y'])
        base=base.cut(cable); lid=lid.cut(cable)
        lid=lid.cut(slab(p['card_w'],p['card_l'],p['card_r'],top-p['card_depth'],p['card_depth']+e,y=p['card_y']))
        mask=slab(p['mask_w'],p['mask_l'],p['mask_r'],top,p['mask_h'],y=p['mask_y'])
        mask=mask.edges('>Z').fillet(p['edge']).edges('<Z').chamfer(p['seam'])
    else:
        for x,y in corners(p['mag_xy'],p['mag_xy']):
            base=base.cut(disk(p['mag_d'],p['mag_floor'],h,x,y))
        ri=(p['ring_id']+p['ring_cs']-p['gland_w'])/2
        assert ri-r>=1.2, 'Increase O-ring ID or reduce the tag diameter'
        base=base.cut(annulus(ri,p['gland_w'],h-p['gland_depth'],p['gland_depth']+e))
    # Clear the pocket after all unions, including the full-width strap bridge.
    base=base.cut(disk(2*r,p['floor'],h))
    return close_case(k,p,h,base,lid,mask)

def spin(obj,angle):
    return obj.rotate((0,0,0),(0,0,1),angle)

def finish(k,p,base,lid,mask,top):
    # Recessed, closed-bottom markings. No penetrations into the tracker pocket.
    e=p['eps']; cut=p['etch']; deep=cut+e; z=top-cut
    def dash(x,y,length,angle,start=z):
        stroke=slab(p['stripe_w'],length,p['stripe_r'],start,deep)
        return spin(stroke,angle).translate((x,y,0))
    if k in (0,3):
        w=p['bike_w'] if k==0 else p['box_w']
        for side in (-1,1):
            for i in ((-4,-3,-2,2,3,4) if k==3 else range(-2,3)):
                x=side*(w/2+p['flute']-p['flute_inset']); y=i*p['flute_step']
                tool=disk(2*p['flute'],-e,top+2*e,x,y)
                base=base.cut(tool); lid=lid.cut(tool)
    if k==1:
        lid=lid.cut(annulus(p['track_r'],p['track_w'],z,deep))
        pad=cq.Workplane('XY',origin=(0,p['pad_y'],z)).ellipse(p['pad_w'],p['pad_l']).extrude(deep)
        lid=lid.cut(pad)
        for x,y,a in p['paw_toes']:
            for s in (-1,1):
                toe=cq.Workplane('XY',origin=(0,0,z)).ellipse(p['toe_rx'],p['toe_ry']).extrude(deep)
                lid=lid.cut(spin(toe,-s*a).translate((s*x,y,0)))
    if k==2:
        z+=p['mask_h']; w=p['bag_icon_w']; l=p['bag_icon_h']; r=p['bag_icon_r']
        b=p['icon_w']; y=p['bag_icon_y']; u=p['handle_w']; v=p['handle_h']; t=p['handle_r']
        frame=slab(w,l,r,z,deep,y=y).union(slab(u,v,t,z,deep,y=y+l/2))
        frame=frame.cut(slab(u-2*b,v-2*b,t-b,z-e,deep+2*e,y=y+l/2))
        frame=frame.union(slab(w,l,r,z,deep,y=y)).cut(slab(w-2*b,l-2*b,r-b,z-e,deep+2*e,y=y))
        for s in (-1,1):
            frame=frame.union(slab(b,l,0,z,deep,x=s*p['suitcase_strap'],y=y))
            for j in (-1,0,1):
                mask=mask.cut(dash(s*p['mask_grip'],y+j*p['stripe_pitch'],p['grip_len'],90,z))
        mask=mask.cut(frame)
    if k==3:
        w=p['field_w']; z-=p['field_drop']
        field=slab(w,w,p['field_r'],z+cut,p['field_drop']+e)
        lid=lid.cut(field)
        a=p['magnet_ro']; b=p['magnet_ri']; y=p['pole_y']; l=p['pole_h']; g=p['pole_gap']
        arc=annulus(b,a-b,z,deep).translate((0,y,0)).cut(slab(3*a,2*a,0,z-e,deep+2*e,y=y+a))
        for s in (-1,1):
            x=s*(a+b)/2
            arc=arc.union(slab(a-b,l+e,0,z,deep,x,y+(l-e)/2))
            lid=lid.cut(slab(a-b,a-b,0,z,deep,x,y+l+g+(a-b)/2))
        lid=lid.cut(arc)
        for n in range(4):
            for j in (-1,0,1):
                u=p['tread_at']+j*p['tread_pitch']/2**0.5
                lid=lid.cut(spin(dash(u,u,p['tread_len'], -p['tread_tilt'],top-cut),90*n))
    return base,lid,mask

def validate(p):
    r=p['tag_d']/2+p['radial_gap']; inner=(p['ring_id']+p['ring_cs']-p['gland_w'])/2
    lip=r+p['lip_land']+p['lip_w']+p['groove_gap']
    wall=p['min_wall']
    assert p['floor']>=wall and p['tag_h']+p['axial_gap']>=p['pilot_depth']
    assert min(p['radial_gap'],p['axial_gap'],p['groove_gap'])>0
    assert p['bike_w']/2-p['flute_inset']-lip>=wall
    assert hypot(p['bike_x'],p['bike_y'])-p['pilot_d']/2-lip>=wall
    assert p['cage_pitch']/2-p['sleeve_d']/2-lip>=wall
    assert p['sleeve_d']>p['sleeve_od']>p['sleeve_id']
    assert p['slot_x']-p['slot_w']/2>p['collar_w']/2
    assert p['slot_l']-2*p['slot_r']>=p['web_width'] or (p['slot_l']>=p['web_width']+p['slot_r'] and p['web_t']<=p['slot_w']-p['slot_r'])
    assert p['mag_floor']>=wall and p['mag_nom_d']<p['mag_d']
    assert hypot(p['mag_xy'],p['mag_xy'])-p['mag_d']/2-inner-p['gland_w']>=wall
    assert p['box_pitch']-p['pilot_d']/2-inner-p['gland_w']>=wall
    assert p['gland_depth']<p['ring_cs'] and pi*p['ring_cs']**2/4<p['gland_w']*p['gland_depth']
    assert p['lid']-max(p['field_drop']+p['etch'],p['card_depth'])>=wall
    assert p['mask_h']-p['etch']>=wall

def build(p):
    validate(p)
    h=p['floor']+p['tag_h']+p['axial_gap']; top=h+p['lid']
    x=p['spread_x']; y=p['rear']; f=p['front']
    parts={}
    for k,(dx,dy) in enumerate([(-x,y),( -x,f),(x,f),(x,y)]):
        def add(role,solid,color):
            parts[NAMES[k]+'_'+role]=dict(shape=solid.translate((dx,dy,0)),color=color)
        base=outline(k,p,0,h); lid=outline(k,p,h,p['lid'])
        base=base.edges('<Z').chamfer(p['sole']).edges('>Z').chamfer(p['seam'])
        lid=lid.edges('<Z').chamfer(p['seam'])
        lid=lid.edges('>Z').chamfer(p['sole']) if k==0 else lid.edges('>Z').fillet(p['crown'])
        base,lid,mask=interfaces(k,p,base,lid,h,top,p['tag_d']/2+p['radial_gap'])
        base,lid,mask=finish(k,p,base,lid,mask,top)
        add('base',base,'#222F3E'); add('lid',lid,COLORS[k])
        if k==0: parts[NAMES[k]+'_lid']['print_rotate']=[180,0,0]
        if k==2: add('shield',mask,'#F6A83E')
    return parts
