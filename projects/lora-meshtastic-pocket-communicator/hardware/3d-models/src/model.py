# SPDX-License-Identifier: MIT
"""MeshDeck / MD-55. All geometry in mm, rear centre datum, keyboard toward +Z."""
import cadquery as cq

PARAMS = dict(width=68.,length=118.,height=23.,radius=7.,floor=3.6,
    bay_w=58.,bay_l=104.,bay_r=2.,board_gap=.30,board_z=19.9,board_t=.8,
    pitch_x=50.,pitch_y=96.,boss_d=7.8,insert_d=3.7,insert_depth=5.8,
    cap_rise=.3,window_w=58.,window_h=29.,window_y=26.,window_r=2.,
    door_w=26.,door_l=85.,door_t=1.25,door_gap=.3,door_r=2.,cell_x=-6.,
    cell_d=18.2,cell_l=65.2,cell_z=10.6,rail_gap=19.4,rail_t=2.2,rail_h=15.,
    stop_gap=69.,stop_t=2.4,contact_slot=6.4,contact_sill=7.1,ledge_z=1.55,
    tab_w=6.,tab_offset=6.,tab_l=2.25,tab_t=1.6,tab_z=1.85,
    hook_w=10.,beam_t=1.25,hook_bite=.6,hook_z=9.3,ramp_h=2.2,release_w=4.6,
    screw_d=2.9,head_d=5.7,head_sink=.65,cord_x=-23.,cord_y=-55.3,cord_d=3.8,
    lens_lip=1.4,lens_depth=.3,lens_t=.5,lens_gap=.2,panel_relief=1.1,panel_margin=1.1,
    led_x=-24.,led_y=6.,led_d=3.2,
    key_start=-4.,key_dy=11.25,key_h=7.9,key_r=1.35,key_gap=.25,
    key_span=55.8,key_space=1.7,key_deck_w=58.6,key_deck_h=44.8,
    web_t=.45,web_depth=.75,web_gap=.25,
    sma_x=-13.,sma_z=11.,sma_d=6.5,guard_d=14.,guard_depth=4.7,
    gps_x=10.,gps_z=11.5,gps_w=16.,gps_h=13.,gps_lip=1.2,gps_depth=1.55,
    usb_y=-18.,usb_z=11.5,usb_w=12.4,usb_h=6.6,usb_lip=2.,usb_depth=1.8,
    power_y=13.,power_z=11.5,power_w=10.,power_h=4.2,
    sos_y=32.,sos_z=11.5,sos_d=8.,sos_seat=11.4,sos_depth=1.8,
    port_gap=.25,plug_depth=2.3,port_inset=.25,pipe_gap=.15,port_r=1.8,slot_r=.9,led_flange=4.6,
    rim_t=1.55,tab_root=1.85,hook_land=3.5,hook_back=1.7,tab_roof=1.6,tab_slide=2.65,tab_lift=.2,
    gps_thickness=1.3,plug_r=2.5,plug_pull=4.,port_step=.5,boot_stroke=.4,
    pad_r=2.,key_fillet=.6,edge_bevel=.55,base_round=2.,face_round=.85,
    grip_pitch=4.,grip_cut=.75,grip_d=1.35,grip_low=4.,grip_high=17.,grip_run=6.,
    belt_z=18.5,belt_h=1.,belt_cut=.6,mark_depth=.45,mark_len=10.,mark_pitch=3.,
    seal_bead=.50,seal_offset=.85,sos_flange=9.8,sos_flange_t=1.25,
    grill_span=29.,grill_depth=.55,grill_pitch=3.4,grill_w=1.6,grill_y=-50.5,
    label_x=18.,label_w=16.,label_l=48.,label_depth=.5,grip_count=21,
    strap_bevel=.45,rail_bridge=2.5,cap_chamfer=.22,usb_rim=.45,
    hatch_flute=.28,lens_bevel=.12,pipe_seat=1.2,
    saddle_length=4.,saddle_positions=[-29.,-12.,6.,26.],saddle_edge=.05,
    board_r=2.,npth=2.9,display_w=59.2,display_h=29.2,display_t=1.,
    cell_clear=.10,screen_r=1.4,hinge_deg=8.6,slide_start=2.4,tab_bias=.28,
    flex_x=13.,flex_y=9.1,flex_w=14.,flex_h=1.8,flex_r=.75,
    relief_w=15.6,relief_h=4.,relief_t=.85,relief_y=9.85)


def slab(w,l,z,Z,x=0,y=0,r=0):
    s=cq.Workplane('XY').box(w,l,Z-z,centered=(True,True,False))
    if r: s=s.edges('|Z').fillet(r)
    return s.translate((x,y,z))


def bore(d,z,Z,x=0,y=0):
    return cq.Workplane('XY').circle(d/2).extrude(Z-z).translate((x,y,z))


def part(s,c,rot=None):
    return dict(shape=s,color=c,print_rotate=rot)



def bosses(p):
    return [(i*p['pitch_x']/2,j*p['pitch_y']/2) for j in (1,-1) for i in (-1,1)]


def keys(p):
    rows=[list('QWERTYUIOP'),list('ASDFGHJKL'),['SH']+list('ZXCVBNM')+['DEL'],
          ['FN','123',',','SPACE','.','ALT','OK']]
    for i,row in enumerate(rows):
        factors=[1.]*len(row)
        if i==2: factors[0]=factors[-1]=1.22
        if i==3: factors=[1.15,1.15,.73,2.9,.73,1.05,1.4]
        unit=(p['key_span']-p['key_space']*(len(row)-1))/sum(factors)
        x=-p['key_span']/2
        for j,(text,f) in enumerate(zip(row,factors)):
            width=unit*f
            yield i,j,text,x+width/2,p['key_start']-p['key_dy']*i,width
            x+=width+p['key_space']


def compound(items):
    return cq.Compound.makeCompound([s.val() for s in items])


def battery(p,body):
    x=p['cell_x']; w=p['door_w']; h=p['door_l']/2; g=p['door_gap'];d=p['door_t']
    a=p['rail_gap']; t=p['rail_t']; b=p['stop_gap']/2; end=p['stop_t']; m=p['ledge_z']
    body=body.cut(slab(w+2*g,2*(h+g),-1,m,x,r=p['door_r']+g))
    body=body.cut(slab(a,2*b,-1,p['floor']+1,x))
    hatch=slab(w,2*h,0,d,x,r=p['door_r'])
    hatch=hatch.edges('<Z').chamfer(p['strap_bevel'])
    for sign in (-1,1):
        sx=x+sign*(a+t)/2
        body=body.union(slab(t,2*(b+end),m,p['rail_h'],sx))
        for sy in p['saddle_positions']:
            body=body.union(slab(t,p['saddle_length'],p['rail_h']-.2,p['board_z']-p['saddle_edge'],sx,sy))
        y=sign*(b+end/2)
        stop=slab(a+.5,end,m,p['rail_h'],x,y)
        stop=stop.cut(slab(p['contact_slot'],end+1,p['contact_sill'],p['rail_h']+1,x,y))
        body=body.union(stop)
        tx=x+sign*p['tab_offset']; lo=p['tab_z']; hi=lo+p['tab_t']
        root=p['tab_root']; tl=p['tab_l']; tw=p['tab_w']
        hatch=hatch.union(slab(tw,root,d/2,hi,tx,h-root/2))
        hatch=hatch.union(slab(tw,tl+root,lo,hi,tx,h+(tl-root)/2))
        body=body.union(slab(tw+2*t,tl+root+2*t,p['floor']-.2,hi+g+p['tab_roof'],tx,h+(tl-root)/2))
        slide=p['tab_slide']
    # Backed contact seats at each end. Route insulated leads over the rail.
    for sign in (-1,1):
        body=body.union(slab(p['contact_slot']+2*t,p['rim_t'],m,p['rail_h'],x,sign*(b+end+p['rim_t']/2)))
    for sign in (-1,1):
        tx=x+sign*p['tab_offset']
        body=body.cut(slab(tw+2*g,tl+root+2*g+slide,m-.1,hi+g+p['tab_lift'],tx,h+(tl-root-slide)/2))
    # Negative end: access through the centre splits the catch into two bearing pads.
    hw=p['hook_w']; hz=p['hook_z']; bt=p['beam_t']; land=p['hook_land']; relief=p['hook_back']
    tip=-h-g-p['hook_bite']; tangent=-h+bt
    body=body.union(slab(hw+2*t,land,m,hz-g,x,-h-g-land/2))
    body=body.cut(slab(hw+2*g,relief+bt+g,m-.1,hz+p['ramp_h'],x,-h+(relief+bt-g)/2))
    body=body.cut(slab(p['release_w'],land+2*g,-1,hz+.1,x,-h-g-land/2))
    profile=[(-h,d/2),(tangent,d/2),(tangent,hz+p['ramp_h']),(-h,hz+p['ramp_h']),
             (tip,hz+.35),(tip,hz),(-h,hz)]
    beam=cq.Workplane('YZ',origin=(x-hw/2,0,0)).polyline(profile).close().extrude(hw)
    hatch=hatch.union(beam)
    # Keep the latch visible and the cell-facing skin free of raised features.
    for i in range(3):
        hatch=hatch.cut(slab(p['mark_len']+i*p['mark_pitch'],p['grill_w'],-1,p['hatch_flute'],x,-h+(i+2)*p['mark_pitch'],.7))
    return body,hatch


def keypad(p,cover,top):
    mid=p['key_start']-1.5*p['key_dy']; k=p['key_gap']; r=p['key_r']; g=p['web_gap']
    w=p['key_deck_w'];h=p['key_deck_h'];z=top+p['web_depth']
    cover=cover.cut(slab(w+2*g,h+2*g,top-1,z,0,mid,p['pad_r']+g))
    pad=slab(w,h,z-p['web_t'],z,0,mid,p['pad_r'])
    holes=[];caps=[]
    for i,j,text,x,y,dx in keys(p):
        holes.append(slab(dx+2*k,p['key_h']+2*k,top-1,p['height']+1,x,y,r+k))
        cap=slab(dx,p['key_h'],z-.1,p['height'],x,y,r)
        caps.append(cap.edges('>Z').fillet(p['key_fillet']))
    return cover.cut(compound(holes)),pad.union(compound(caps))


def right(s):
    # local (u,v,w) = (Y,Z,X)
    return s.rotate((0,0,0),(1,1,1),120)


def north(s):
    # local (u,v,w) = (X,-Z,Y)
    return s.rotate((0,0,0),(1,0,0),-90)


def ports(p,case):
    W=p['width']/2; L=p['length']/2; start=p['bay_w']/2-1; start_y=p['bay_l']/2-1
    g=p['port_gap']; r=p['port_r']; e=p['port_inset']; f=p['port_step']
    u=p['sma_x']; v=-p['sma_z']
    case=case.cut(north(bore(p['sma_d'],start_y,L+1,u,v)))
    case=case.cut(north(bore(p['guard_d'],L-p['guard_depth'],L+1,u,v)))
    u=p['gps_x'];v=-p['gps_z'];w=p['gps_w'];h=p['gps_h'];a=p['gps_lip'];q=L-p['gps_depth']
    case=case.cut(north(slab(w,h,start_y,L+1,u,v,r)))
    case=case.cut(north(slab(w+2*a,h+2*a,q,L+1,u,v,r+a)))
    gps=slab(w+2*(a-g),h+2*(a-g),q,q+p['gps_thickness'],u,v,r+a-g)
    u=p['usb_y'];v=p['usb_z'];w=p['usb_w'];h=p['usb_h'];a=p['usb_lip'];q=W-p['usb_depth'];ur=p['plug_r']
    case=case.cut(right(slab(w,h,start,W+1,u,v,ur)))
    case=case.cut(right(slab(w+2*a,h+2*a,q,W+1,u,v,ur+a)))
    case=case.cut(right(bore(p['plug_pull'],q,W+1,u-(w/2+a),v)))
    plug=slab(w+2*(a-g),h+2*(a-g),q,W-e,u,v,ur+a-g)
    plug=plug.union(slab(w-2*g,h-2*g,q-p['plug_depth'],q+.1,u,v,ur-g))
    plug=plug.edges('>Z').fillet(p['usb_rim'])
    # A compressible peripheral bead meets the throat at nominal size.
    plug=plug.union(slab(w,h,q-p['seal_offset']-p['seal_bead'],q-p['seal_offset'],u,v,ur))
    u=p['power_y'];v=p['power_z']
    case=case.cut(right(slab(p['power_w'],p['power_h'],start,W+1,u,v,p['slot_r'])))
    u=p['sos_y'];v=p['sos_z'];q=W-p['sos_depth'];d=p['sos_d']
    case=case.cut(right(bore(d,start,W+1,u,v))).cut(right(bore(p['sos_seat'],q,W+1,u,v)))
    button=bore(p['sos_seat']-2*g,q+p['boot_stroke'],W,u,v).union(bore(d-2*g,p['bay_w']/2-f,q+p['boot_stroke']+.1,u,v))
    button=button.edges('>Z').fillet(p['key_fillet'])
    button=button.union(bore(p['sos_flange'],p['bay_w']/2-f-p['sos_flange_t'],p['bay_w']/2-f+.1,u,v))
    return case,north(gps),right(plug),right(button)


def texture(p,s):
    # Recessed crossing diamonds: cut each family separately to avoid overlapping tools.
    w,l,r=p['width'],p['length'],p['radius']; z=p['belt_z']; t=p['belt_cut']
    ring=slab(w+2,l+2,z,z+p['belt_h']).cut(slab(w-2*t,l-2*t,z-1,z+p['belt_h']+1,r=r-t))
    s=s.cut(ring)
    mid=(p['grip_low']+p['grip_high'])/2; rise=(p['grip_high']-p['grip_low'])/2
    half=p['grip_d']/2; count=p['grip_count']
    for j in (-1,1):
        tools=[]
        for i in range(count):
            y=(i-(count-1)/2)*p['grip_pitch']; inc=j*p['grip_run']/2
            for sign in (-1,1):
                if sign==1 and not (y<=-36 or -4<=y<=0):continue
                # Flat-bottomed groove.
                x=w/2-p['grip_cut'] if sign==1 else -w/2-1
                path=[(y-inc-half,mid-rise),(y-inc+half,mid-rise),(y+inc+half,mid+rise),(y+inc-half,mid+rise)]
                tools.append(cq.Workplane('YZ',origin=(x,0,0)).polyline(path).close().extrude(1+p['grip_cut']))
        s=s.cut(compound(tools))
    s=s.cut(slab(p['label_w'],p['label_l'],-1,p['label_depth'],p['label_x'],0,p['pad_r']))
    return s


def details(p,lid,face):
    # Index marks and three recessed grip slots below the key field.
    cuts=[]
    for j in range(3):
        y=p['grill_y']+j*p['grill_pitch']-p['grill_pitch']
        cuts.append(slab(p['grill_span']-abs(j-1)*p['mark_pitch'],p['grill_w'],face-p['grill_depth'],face+1,0,y,.7))
    for j in range(5):
        x=p['width']/2-p['radius']-j*p['mark_pitch']
        cut=slab(p['grill_w'],p['mark_pitch']+.5,face-p['mark_depth'],face+1,r=.5)
        cuts.append(cut.rotate((0,0,0),(0,0,1),-25).translate((x,p['led_y'],0)))
    return lid.cut(compound(cuts))


def build(p):
    assert p['door_t']+p['cell_clear']<=p['cell_z']-p['cell_d']/2
    assert p['board_z']-p['cell_z']-p['cell_d']/2>=p['cell_clear']
    assert p['cell_l']<p['stop_gap'] and p['rail_gap']>p['cell_d']
    assert p['web_depth']>p['web_t'] and p['key_space']-2*p['key_gap']>=1.19
    w,l,r=p['width'],p['length'],p['radius']
    top=p['board_z']+p['board_t']; face=p['height']-p['cap_rise']
    base=slab(w,l,0,top,r=r).edges('<Z').fillet(p['base_round']).edges('>Z').chamfer(p['edge_bevel']).cut(slab(p['bay_w'],p['bay_l'],p['floor'],top+1,r=p['bay_r']))
    lid=slab(w,l,top,face,r=r).edges('>Z').fillet(p['face_round']).edges('<Z').chamfer(p['cap_chamfer'])
    base,hatch=battery(p,base)
    for x,y in bosses(p):
        base=base.union(bore(p['boss_d'],p['floor']-.1,p['board_z'],x,y))
        foot=p['rail_bridge']
        base=base.union(slab(p['bay_w']/2-abs(x)+.3,foot,p['floor']-.2,p['board_z'],(x+(1 if x>0 else -1)*(p['bay_w']/2+.3))/2,y))
        base=base.cut(bore(p['insert_d'],p['board_z']-p['insert_depth'],top+1,x,y))
        lid=lid.cut(bore(p['screw_d'],top-1,face+1,x,y)).cut(bore(p['head_d'],face-p['head_sink'],face+1,x,y))
    hole=bore(p['cord_d'],-1,face+1,p['cord_x'],p['cord_y'])
    base=base.cut(hole);lid=lid.cut(hole)
    cb=p['strap_bevel'];rr=p['cord_d']/2
    lid=lid.cut(cq.Solid.makeCone(rr,rr+cb,cb,(p['cord_x'],p['cord_y'],face-cb)))
    u,v=p['window_w'],p['window_h'];cy=p['window_y'];cr=p['window_r']
    lid=lid.cut(slab(u,v,top-1,face+1,0,cy,cr))
    for margin,z,Z in [(p['panel_margin'],top-1,top+p['panel_relief']),(p['lens_lip'],face-p['lens_depth'],face+1)]:
        lid=lid.cut(slab(u+2*margin,v+2*margin,z,Z,0,cy,cr+margin))
    lid=lid.cut(slab(p['relief_w'],p['relief_h'],top-1,top+p['relief_t'],p['flex_x'],p['relief_y'],p['flex_r']))
    a=p['lens_lip']-p['lens_gap'];z=face-p['lens_depth']
    lens=slab(u+2*a,v+2*a,z,z+p['lens_t'],0,cy,cr+a)
    lens=lens.edges('>Z').chamfer(p['lens_bevel'])
    x,y=p['led_x'],p['led_y'];d=p['led_d'];g=p['pipe_gap']
    lid=lid.cut(bore(d,top-1,face+1,x,y)).cut(bore(p['led_flange'],top-1,top+p['pipe_seat'],x,y))
    pipe=bore(d-2*g,top+p['pipe_seat']-.1,face,x,y).union(bore(p['led_flange']-2*g,top,top+p['pipe_seat'],x,y))
    lid,pad=keypad(p,lid,top)
    base,gps,plug,button=ports(p,base)
    base=texture(p,base); lid=details(p,lid,face)
    return dict(chassis=part(base,'#25343e'),fascia=part(lid,'#336067',[180,0,0]),
                hatch=part(hatch,'#354a55'),keymat=part(pad,'#243039'),
                lens=part(lens,'#dfe5d6'),lightpipe=part(pipe,'#cef450'),
                gps_radome=part(gps,'#1d2b35',[90,0,0]),usb_boot=part(plug,'#f0ac32',[0,90,0]),
                sos=part(button,'#f5552e',[0,90,0]))
