"""SmartPlug Meter | Phase 1 | mm | MIT, Creative Guild Contributors 2026.
X right, Y rear, origin on underside. Local UI coordinates are in the inclined face.
"""
import math
import cadquery as cq

PARAMS = dict(width=156., depth=58., height=32., angle=4., corner=7., split=23.6,
    wall=2.6, floor=3., skin=3.1, extra=1.,rim=1.1,sole=.72,seam=.32,
    cap_round=.55,halo_round=.22,guide_break=.35,mark_depth=.3,mark_size=3.65,mark_y=-16.4,
    mark_font='DejaVu Sans',brand_size=4.,brand_z=12.,port_mark_z=4.55,
    power_d=7.,power_stroke=.85,power_gap=3.4,power_h=4.,power_cut=.26,
    pcb_w=144.,pcb_d=46.,pcb_t=1.6,board_z=9.,bolt_x=136.,bolt_y=38.,
    boss=8.6,clear_bore=3.5,head_d=6.6,head_h=2.25,insert_d=4.5,insert_depth=9.,
    rail_l=24.,rail_t=1.6,rail_gap=.28,rail_drop=1.8,rail_x=45.,
    foot_x=54.,foot_y=19.,foot_d=10.4,foot_sink=.8,
    hang_x=43.,entry_d=8.6,neck=4.4,travel=9.,hood_w=13.,hood_d=22.,
    hood_r=4.,head_space=3.,shield=1.5,
    first=-25.5,pitch=27.,usb_z=12.4,usb_w=14.,usb_h=7.6,usb_r=3.5,
    usb_lip_w=16.8,usb_lip_h=10.4,usb_lip_r=4.9,recess=.72,
    jack_z=15.6,jack_hole=11.4,in_hole=11.4,jack_lip=13.6,dc_y=-8.2,pd_y=8.2,
    vent_pitch=5.6,vent_z=6.6,vent_n=3,vent_h=2.45,vent_angle=51.,vent_len=16.,vent_step=20.,vent_flat=.83,
    screen_x=-54.5,lens_w=32.,lens_h=22.,lens_r=3.,lens_t=1.5,seat=1.7,lens_gap=.25,
    window_w=23.6,window_h=13.4,window_r=1.4,
    button_d=18.,button_gap=.3,flange_d=21.6,flange_t=1.6,switch_h=14.0,
    guide_top=-.45,key_d=15.,key_t=1.5,
    shell_color='#263647',deck_color='#E1E7E6',key_color='#263A4B',glass_color='#102230',
    lit_a='#29D4BD',lit_b='#FFAA41')


def block(w,d,z0,z1,r=0,x=0,y=0):
    obj=cq.Workplane('XY').box(w,d,z1-z0,centered=(True,True,False))
    if r:
        obj=obj.edges('|Z').fillet(r)
    return obj.translate((x,y,z0))


def pin(x,y,diam,z0,z1):
    return cq.Workplane('XY').circle(diam/2).extrude(z1-z0).translate((x,y,z0))


def slope(shape,p,z):
    return shape.rotate((0,0,0),(1,0,0),p['angle']).translate((0,0,z))


def top_z(p):
    a=math.radians(p['angle'])
    # The tangent point at the rear rim sits below the extrapolated plane.
    return p['height']-p['depth']/2*math.tan(a)+p['rim']*(math.tan(a)+1/math.cos(a)-1)


def stations(p):
    return [p['first']+i*p['pitch'] for i in range(4)]


def bolt_points(p):
    return [(a*p['bolt_x']/2,c*p['bolt_y']/2) for a in (-1,1) for c in (-1,1)]


def plunge(p):
    # Plane passes through the top of the tactile switch at world Y=0.
    return (p['board_z']+p['pcb_t']+p['switch_h']-top_z(p))*math.cos(math.radians(p['angle']))


def ports(p):
    # In the local sketch +Z points outwards. The shallow external pocket admits the plug boot.
    t,b=p['wall'],p['extra']
    def tunnel(kind):
        if kind=='C':
            bore=block(p['usb_w'],p['usb_h'],-t-b,b,p['usb_r'])
            lip=block(p['usb_lip_w'],p['usb_lip_h'],-p['recess'],b,p['usb_lip_r'])
        else:
            bore=pin(0,0,p['jack_hole' if kind=='D' else 'in_hole'],-t-b,b)
            lip=pin(0,0,p['jack_lip'],-p['recess'],b)
        return bore.union(lip).rotate((0,0,0),(1,0,0),90)
    for x,kind in zip(stations(p),'CCDD'):
        yield tunnel(kind).translate((x,-p['depth']/2,p['usb_z' if kind=='C' else 'jack_z']))
    for y,kind in ((p['dc_y'],'I'),(p['pd_y'],'C')):
        yield tunnel(kind).rotate((0,0,0),(0,0,1),90).translate((p['width']/2,y,p['usb_z' if kind=='C' else 'jack_z']))


def vents(p):
    # Through cuts rising inward. Local +Y faces the rear, or the left after rotation.
    a=math.radians(p['vent_angle'])
    half=p['wall']/2-p['vent_flat']
    rise=half*math.tan(a)
    g=p['vent_h']/2
    end=p['wall']/2+p['extra']
    line=[(-end,rise),(-half,rise),(half,-rise),(end,-rise)]
    poly=[(y,z-g) for y,z in line]+[(y,z+g) for y,z in line[::-1]]
    v=cq.Workplane('YZ').polyline(poly).close().extrude(p['vent_len']/2,both=True)
    for j in range(p['vent_n']):
        z=p['vent_z']+p['vent_pitch']*j
        for i in range(6):
            yield v.translate(((i-2.5)*p['vent_step'],(p['depth']-p['wall'])/2,z))
        for sign in (-1,1):
            yield v.rotate((0,0,0),(0,0,1),90).translate((-(p['width']-p['wall'])/2,sign*p['vent_step']/2,z))


def hangers(tray,p):
    f,b=p['floor'],p['extra']
    for sign in (-1,1):
        x=sign*p['hang_x']
        v=p['travel']/2
        hood=block(p['hood_w'],p['hood_d'],f-b,f+p['head_space']+p['shield'],p['hood_r'],x)
        hollow=block(p['hood_w']-2*p['shield'],p['hood_d']-2*p['shield'],f,f+p['head_space'],p['hood_r']-p['shield'],x)
        keyhole=pin(x,-v,p['entry_d'],-b,f+b).union(pin(x,v,p['neck'],-b,f+b)).union(block(p['neck'],2*v,-b,f+b,x=x))
        tray=tray.union(hood).cut(hollow).cut(keyhole)
        for sy in (-1,1):
            tray=tray.cut(pin(sign*p['foot_x'],sy*p['foot_y'],p['foot_d'],-b,p['foot_sink']))
    return tray


def label(p,text,size):
    return cq.Workplane('XY').text(text,size,p['mark_depth']+p['extra'],font=p['mark_font'],kind='bold',combine=False).translate((0,0,-p['mark_depth']))


def icon(p,x):
    # Original recessed open ring and stem, suitable for paint fill.
    g=p['power_gap']
    h=p['power_d']
    t=p['power_stroke']
    stem=block(t,p['power_h'],-p['power_cut'],p['extra'],x=x,y=p['power_h']/2)
    ring=pin(x,0,h,-p['power_cut'],p['extra']).cut(pin(x,0,h-2*t,-p['extra'],2*p['extra']))
    return ring.cut(block(g,h,-p['extra'],2*p['extra'],x=x,y=h/2)).union(stem)


def build(p):
    w,d,h,s,r,t,f,k,b = (p[i] for i in ('width','depth','height','split','corner','wall','floor','skin','extra'))
    z=top_z(p)
    above=lambda a: slope(block(w*2,d*2,a,h),p,z)
    skin_limit=above(-k)
    tray=block(w,d,0,s,r).edges('<Z').chamfer(p['sole']).edges('>Z').chamfer(p['seam'])
    tray=tray.cut(block(w-2*t,d-2*t,f,s+b,r-t))
    deck=block(w,d,s,h+b,r).edges('<Z').chamfer(p['seam']).cut(above(0))
    deck=deck.faces('>Z').edges().fillet(p['rim'])
    deck=deck.cut(block(w-2*t,d-2*t,s-b,h+b,r-t).cut(skin_limit))
    seat=p['board_z']
    up=seat+p['pcb_t']
    for x,y in bolt_points(p):
        tray=tray.union(pin(x,y,p['boss'],f-b,seat)).cut(pin(x,y,p['clear_bore'],-b,seat+b)).cut(pin(x,y,p['head_d'],-b,p['head_h']))
        post=pin(x,y,p['boss'],up,h).cut(above(-k+b))
        deck=deck.union(post.cut(pin(x,y,p['insert_d'],up-b,up+p['insert_depth'])))
    for side in (-1,1):
        for x in (-p['rail_x'],0,p['rail_x']):
            y=side*(d/2-t-p['rail_gap']-p['rail_t']/2)
            deck=deck.union(block(p['rail_l'],p['rail_t'],s-p['rail_drop'],h,x=x,y=y).cut(above(-k+b)))
    tray=hangers(tray,p)
    tray=tray.cut(cq.Compound.makeCompound([obj.val() for obj in [*ports(p),*vents(p)]]))
    xc=p['screen_x']
    tray=tray.cut(label(p,'METER  /  04',p['brand_size']).rotate((0,0,0),(1,0,0),90).translate((xc,-d/2,p['brand_z'])))
    tray=tray.cut(label(p,'DC   IN   PD',p['mark_size']).rotate((0,0,0),(1,0,0),90).rotate((0,0,0),(0,0,1),90).translate((w/2,0,p['port_mark_z'])))
    gap=p['lens_gap']
    face=lambda item: slope(item,p,z)
    pocket=block(p['lens_w']+2*gap,p['lens_h']+2*gap,-p['seat'],b,p['lens_r']+gap,xc)
    window=block(p['window_w'],p['window_h'],-k-b,b,p['window_r'],xc)
    deck=deck.cut(face(pocket.union(window)))
    glass=block(p['lens_w'],p['lens_h'],-p['lens_t'],0,p['lens_r'],xc)
    out=dict(tray=dict(shape=tray,color=p['shell_color']),
             lens=dict(shape=face(glass),color=p['glass_color'],print_rotate=[-p['angle'],0,0]))
    for x,text in zip([xc]+stations(p),['TOTAL','PD  01','PD  02','DC  03','DC  04']):
        deck=deck.cut(face(label(p,text,p['mark_size']).translate((x,p['mark_y'],0))))
    start=plunge(p)
    assert start+p['flange_t']<=-k, 'Switch is too high for the flange'
    for i,x in enumerate(stations(p),1):
        deck=deck.cut(face(pin(x,0,p['button_d']+2*p['button_gap'],-k-b,b)))
        guide=pin(x,0,p['flange_d'],start,start+p['flange_t']).union(pin(x,0,p['button_d'],start,p['guide_top']))
        guide=guide.edges('>Z').fillet(p['halo_round']).edges('<Z').chamfer(p['guide_break'])
        key=pin(x,0,p['key_d'],p['guide_top'],p['guide_top']+p['key_t']).edges('>Z').fillet(p['cap_round'])
        key=key.cut(icon(p,x).translate((0,0,p['guide_top']+p['key_t'])))
        out[f'guide_{i}']=dict(shape=face(guide),color=p['lit_b' if i==3 else 'lit_a'],print_rotate=[-p['angle'],0,0])
        out[f'key_{i}']=dict(shape=face(key),color=p['key_color'],print_rotate=[-p['angle'],0,0])
    out['deck']=dict(shape=deck,color=p['deck_color'],print_rotate=[180-p['angle'],0,0])
    return out
