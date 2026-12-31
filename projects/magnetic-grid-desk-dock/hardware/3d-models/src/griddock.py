"""GridDock | Creative Guild Contributors, 2026 | MIT. Units mm, front -Y."""
import math
import cadquery as cq

PARAMS = dict(
    rail_length=240., rail_depth=95., rail_height=22., lanes=5, lane_y=-5.,
    mag_d=6., mag_h=2., mag_play=.20, mag_sink=.15, clearance=.25,
    slide_length=76., shoe_width=34., groove_depth=9., land=2.8, taper_h=3.6,
    taper=.8, deck=3.6, fence_height=2.8, module_length=68.,
    latch_y=18., travel=15., snap_x=7.6, snap_y=24.,
    foot_d=8., foot_depth=1.2, foot_x=10., foot_y=11., wire_w=8., wire_h=7.,
    comb_w=6., comb_depth=11., rail_r=6., accessory_r=5.,
    phone_width=44., phone_height=23., angle=60., panel_t=10.,
    panel_w=68., panel_shift=-9., tenon_w=34., tenon_y=-18.5, seat_depth=16.,
    puck_d=56., puck_depth=4.4, puck_u=108., crown=34., slot_w=15.,
    hub_gap=18., hub_wall=5.4, hub_h=39., hub_floor=7., fin_count=6,
    base_t=8., spindle_d=8., tower_d=61., tower_h=33.,
    sd_len=25., sd_w=2.9, sd_depth=16., sd_y=10.1, sd_pitch=5.95,
    tf_len=12., tf_w=1.8, tf_depth=8., tf_x=8., tf_pitch=4.85,
    usb_len=13.4, usb_w=5.5, usb_depth=11., usb_y=23.15,
    tray_w=42., tray_shift=6., tray_h=18., tray_wall=3.25, watch_d=28.,
    watch_depth=4.6, watch_y=9., cord_w=6., note_w=46., note_shift=6.5,
    note_h=14., note_size=40., note_y=-11., pen_y=22., pen_h=58., pen_d=14.,
    shell='#23384C', slider='#ED7846', ivory='#F2E9D6', teal='#468582',
    highlight='#F49353', edge=.55, bed_edge=.28,
    wall=2.4, grip_w=26., neck_u=21., panel_blend=58., panel_r=24.,
    port_h=22., port_drop=26., window_w=19., window_u=48., window_h=32.,
    well_w=33., well_d=29., well_y=14., well_floor=7.,
    fin_w=5., fin_margin=6.4, pedestal_w=35., spindle_h=12.,
    tray_floor=10.2, pen_pitch=21., tube_d=21., finger_w=20.,
    flutes=32, flute_r=2.1, flute_depth=.65, shoulder_r=14., tip_r=.4,
    comb_count=9, draft=.84, socket_r=1., corner=3.)


def rect(w,d,h,x=0,y=0,z=0,r=0):
    a=cq.Workplane('XY').box(w,d,h,centered=(True,True,False))
    if r: a=a.edges('|Z').fillet(r)
    return a.translate((x,y,z))


def disc(d,h,x=0,y=0,z=0):
    return cq.Workplane('XY').circle(d/2).extrude(h).translate((x,y,z))


def build(p):
    out={}
    L,W,Z=p['rail_length'],p['rail_depth'],p['rail_height']
    step=L/p['lanes']; Y=p['lane_y']; c=p['clearance']; wall=p['wall']
    d=p['module_length']; S=p['slide_length']; H=p['groove_depth']; base=p['base_t']
    m=p['mag_d']+p['mag_play']; mh=p['mag_h']+p['mag_sink']
    a=p['snap_x']; b=p['snap_y']; r=p['accessory_r']; k=p['corner']
    z=Z+p['deck']; A=p['shoe_width']/2; h=p['land']; t=p['taper_h']; q=p['taper']
    B=A-t*q; dc=c*math.sqrt(1+q*q); dz=(dc-c)/q
    positions=range(-(p['lanes']//2),p['lanes']//2+1)
    assert p['lanes']>=5 and p['lanes']%2==1 and step>=48
    assert S-d-2*c>=2*wall and H-h-t>=wall and A-B>=wall and h>=wall
    assert B-c-a-m/2>=wall and Z-H-p['wire_h']>=wall
    assert p['hub_gap']/2+p['hub_wall']+p['tower_d']/2+c<step
    assert p['tray_floor']-p['watch_depth']-mh>=wall
    assert Z-H-mh-p['wire_h']>=wall and W/2+Y-p['latch_y']-p['travel']-m/2>=wall
    assert m+wall<=p['travel']<=2*p['latch_y']-m-wall
    assert W/2-p['comb_depth']-(Y+S/2+c)>=wall
    assert p['hub_gap']/2+p['hub_wall']-a-m/2>=wall
    assert p['tray_shift']+step-p['tray_w']/2>p['tower_d']/2+c
    assert p['panel_w']/2-p['puck_d']/2-c>=wall and p['panel_t']-p['puck_depth']>=wall
    assert p['sd_pitch']-p['sd_w']>=wall and p['tf_pitch']-p['tf_w']>=wall
    edge=p['edge']; bed=p['bed_edge']
    def soften(s,top=edge,bottom=bed):
        if bottom: s=s.faces('<Z').edges().chamfer(bottom)
        if top: s=s.faces('>Z').edges().fillet(top)
        return s
    def put(name,shape,i,color,rot=0):
        out[name]=dict(shape=shape.translate((step*i,Y,z)),color=p[color],print_rotate=[rot,0,0])
    def magnets(s,level=0,up=False):
        start=level-mh if up else level-1
        return s.cut(cq.Workplane('XY',origin=(0,0,start)).pushPoints(
            [(x,y) for x in (-a,a) for y in (-b,b)]).circle(m/2).extrude(mh+1))
    def section(half,back,depth):
        path=half+[(-x,u) for x,u in reversed(half)]
        return cq.Workplane('XZ',origin=(0,back,0)).polyline(path).close().extrude(depth)
    # One blind-ended groove per lane. Offset the bevel normally, not horizontally.
    groove=section([(A,0),(A,h),(B,h+t),(B,H+1)],S/2+c,W/2+S/2+Y+c+1)
    rail=soften(rect(L,W,Z,r=p['rail_r']),edge*2)
    for i in positions:
        rail=rail.cut(groove.translate((i*step,Y,Z-H)))
        for u in (-p['latch_y'],p['latch_y']):
            for travel in (0,p['travel']):
                rail=rail.cut(disc(m,mh+1,i*step,Y+u-travel,Z-H-mh))
    # A pitched roof preserves a rectangular passage at desk level.
    w=p['wire_w']/2; wh=p['wire_h']; slope=p['draft']
    def channel(span):
        return section([(w,-1),(w,wh-w/slope),(0.05,wh-.05/slope)],span/2,span)
    rail=rail.cut(channel(L+2).rotate((0,0,0),(0,0,1),90))
    for side in (-1,1):
        rail=rail.cut(channel(W/2+2).translate((side*step*1.5,W/4,0)))
        for other in (-1,1):
            rail=rail.cut(disc(p['foot_d']+2*c,p['foot_depth']+1,side*(L/2-p['foot_x']),other*(W/2-p['foot_y']),-1))
    comb=p['comb_w']; length=p['comb_depth']
    for j in range(p['comb_count']):
        x=(j-(p['comb_count']-1)/2)*step/2
        rail=rail.cut(rect(comb,2*length,Z+2,x,W/2,-1,comb/2-.05))
    out['A_rail']=dict(shape=rail,color=p['shell'])
    slide=section([(A-c,0),(A-c,h-dz),(B-c,h+t-dz),(B-c,H+p['deck'])],S/2,S)
    slide=slide.translate((0,0,-H-p['deck']))
    for sign in (-1,1):
        f=(S-d)/2-c
        slide=slide.union(rect(p['grip_w'],f,p['fence_height'],0,sign*(S-f)/2,0,p['socket_r']))
        slide=slide.cut(disc(m,mh+1,0,sign*p['latch_y'],-H-p['deck']-1))
    slide=magnets(soften(slide,edge/2),up=True)
    for i in positions: put(f'B{i+p["lanes"]//2+1}_slide',slide,i,'slider')

    # The tongue, its matching socket and the puck are defined in panel coordinates.
    angle=p['angle']
    ph=p['phone_height']; pt=p['panel_t']; j=p['tenon_w']; off=p['panel_shift']
    def lean(s):
        return s.rotate((0,0,0),(1,0,0),angle).translate((0,p['tenon_y'],ph-p['seat_depth']))
    socket=lean(rect(j+2*c,d,pt+2*c,0,d/2,-c))
    cradle=rect(p['phone_width'],d,ph,r=r).cut(socket)
    cradle=cradle.cut(rect(p['well_w'],p['well_d'],ph,0,p['well_y'],p['well_floor'],r))
    put('C_cradle',magnets(soften(cradle)),-2,'ivory')
    u=p['puck_u']; top=u+p['crown']; hd=p['panel_w']/2; pr=p['panel_r']
    n=p['neck_u']; flare=p['panel_blend']; pd=p['puck_d']+2*c
    panel=(cq.Workplane('XY').moveTo(-j/2,0).lineTo(j/2,0).lineTo(j/2,n)
           .lineTo(off+hd,flare).lineTo(off+hd,top-pr).radiusArc((off+hd-pr,top),-pr)
           .lineTo(off-hd+pr,top).radiusArc((off-hd,top-pr),-pr)
           .lineTo(off-hd,flare).lineTo(-j/2,n).close().extrude(pt))
    corners=panel.edges('|Z').filter(lambda e: min(abs(e.Center().y-i) for i in (n,flare))<.01)
    panel=soften(corners.fillet(p['shoulder_r']),edge*2)
    panel=panel.cut(disc(pd,p['puck_depth']+1,off,u,pt-p['puck_depth']))
    panel=panel.cut(rect(p['slot_w'],p['port_h'],pt+2,off,u-p['port_drop'],-1,p['slot_w']/2-.1))
    panel=panel.cut(rect(p['window_w'],p['window_h'],pt+2,off/2,p['window_u'],-1,p['window_w']/2-.1))
    panel=panel.faces('>Z').edges().chamfer(edge)
    put('D_panel',lean(panel),-2,'teal',-angle)

    gap=p['hub_gap']; fin=p['fin_w']; hw=gap+2*p['hub_wall']; hh=p['hub_h']
    hub=rect(hw,d,hh,r=k/2).cut(rect(gap,d+2,hh,z=p['hub_floor']))
    pitch=(d-2*p['fin_margin']-fin)/(p['fin_count']-1)
    for v in range(p['fin_count']):
        y=(v-(p['fin_count']-1)/2)*pitch
        hub=hub.cut(rect(hw+2,fin,hh,0,y,p['hub_floor']+k))
    put('E_hub',magnets(soften(hub.edges('|Z').fillet(edge*1.5),edge)),-1,'ivory')

    axis=p['spindle_d']; ah=p['spindle_h']; th=p['tower_h']
    stand=soften(rect(p['pedestal_w'],d,base,r=r)).union(soften(disc(axis,ah,z=base),edge,0))
    put('F_turntable',magnets(stand),0,'teal')
    bore=axis/2+c
    cap=cq.Solid.makeCone(bore,p['tip_r'],(bore-p['tip_r'])/slope,cq.Vector(0,0,ah+c))
    rotor=disc(p['tower_d'],th).cut(disc(2*bore,ah+c+1,z=-1)).cut(cap)
    radius=p['tower_d']/2+p['flute_r']-p['flute_depth']
    rotor=rotor.cut(cq.Workplane('XY',origin=(0,0,-1)).polarArray(radius,0,360,p['flutes'])
                    .circle(p['flute_r']).extrude(th+2))
    rotor=soften(rotor,edge,bed)
    def slot(s,x,y,prefix):
        depth=p[prefix+'_depth']; width=p[prefix+'_w']
        return s.cut(rect(p[prefix+'_len'],width,depth+1,x,y,th-depth,min(p['socket_r'],width/3)))
    for sign in (-1,1):
        for row in range(2): rotor=slot(rotor,0,sign*(p['sd_y']+row*p['sd_pitch']),'sd')
        for row in range(-1,2): rotor=slot(rotor,sign*p['tf_x'],row*p['tf_pitch'],'tf')
        rotor=slot(rotor,0,sign*p['usb_y'],'usb')
    rotor=rotor.faces('>Z').edges().filter(lambda e: e.Center().Length<math.hypot(th,p['tower_d']/2-p['flute_r'])).chamfer(edge/3)
    put('G_rotor',rotor.translate((0,0,base)),0,'highlight')

    tw=p['tray_w']; tx=p['tray_shift']; tt=p['tray_wall']; tf=p['tray_floor']
    tray=rect(tw,d,p['tray_h'],tx,r=r+1).cut(rect(tw-2*tt,d-2*tt,p['tray_h'],tx,0,tf,r))
    tray=tray.cut(disc(p['watch_d']+2*c,p['tray_h'],tx,p['watch_y'],tf-p['watch_depth']))
    tray=tray.cut(rect(p['cord_w'],d/2,p['tray_h'],tx,d/2,tf-p['watch_depth']))
    put('H_charge',magnets(soften(tray,edge/2)),1,'ivory')
    nx=p['note_shift']; ny=p['note_y']; ns=p['note_size']; nh=p['note_h']; py=p['pen_y']
    notes=rect(p['note_w'],d,nh,nx,r=r-1).cut(rect(ns,ns,nh,nx,ny,base,p['socket_r']))
    notes=notes.cut(rect(p['finger_w'],d/2,nh,nx,-d/2,base))
    tube=p['tube_d']; sep=p['pen_pitch']
    notes=soften(notes,edge/2)
    notes=notes.union(rect(tube+sep,tube,p['pen_h']-nh,nx,py,nh,tube/2-.05))
    for sign in (-1,1): notes=notes.cut(disc(p['pen_d'],p['pen_h'],nx+sign*sep/2,py,base))
    put('I_notes',magnets(soften(notes,edge*1.5,0)),2,'teal')
    return out
