"""BrickTidy Dock | Creative Guild #99 | MIT. All lengths in mm."""
from types import SimpleNamespace
from math import radians,tan,sqrt,sin,cos,pi
import cadquery as cq

PARAMS=dict(length=340., depth=98., front=14., floor_z=-192., wall=4., base=6., height=44.,
    desk=30., datum=30., post=142., clamp_width=38., spine=20., setback=2., reach=60., top=14., lining=2.,
    throat=58., jaw=22., arm=16., axis=33., pad_d=36., pad_h=8., top_pad_l=50., top_pad_w=34.,
    major=20., pitch=5., tooth=2.2, crest=1.9, flank=15., radial=0.35, axial=0.32,
    shaft=72., spigot=11.5, tip_h=4., socket=0.25, wheel=48., grip_h=14.,
    bridge=58., bridge_depth=84., bridge_t=6., bolt_x=20., bolt_y=26.,
    hole=5.6, head=10.8, thread_end=2., scallops=10, flute=9., flute_offset=2.,
    slot_start=39., slots=6, slot_pitch=14., slot_len=64., slot_width=8., vent_len=27., vent_width=8., vent_angle=63.,
    vent_start=18., vent_step=15., vents=10, exit_width=40., exit_height=12., frame_slot=68., frame_open=14.,
    rail_step=15., rail_vents=9, rail_hole=9., rail_len=48., tab_half=17., tab_pos=45., belt_len=15., belt_gap=4.,
    magnet=12., magnet_fit=0.2, magnet_depth=3.15, magnet_pitch=50., tie_offset=52., tie_slot=7., tie_width=3.5, tie_inset=9.,
    root_r=6., corner=3., rim=0.85, relief=0.35, lead=1., snap_inset=6., nose=0.85,
    fit=0.25, tongue=11., neck=13., flare=4., spread=28.,
    rack=148., rack_depth=81., rack_base=4., fence=15., hook=4., hook_drop=14., slide=0.35, rack_x=82.,
    comb_w=16., comb_depth=12., comb_pitch=8.8, ports=5, cable=6., mouth=3.6, comb_x=83.,
    channel_x=226., channel_back=36., channel_w=36., channel_d=28., channel_h=190., channel_z=-134., back=6., lip=3., entry=4.,
    feed=18., feed_len=42., feed_pitch=61., round_over=1.6, extension=0., wheel_r=1.6)

INK='#203E4D'; MILK='#E5E8DE'; SAGE='#3C8986'; HEAT='#FF8044'; RUBBER='#354F5A'

def block(x0,x1,y0,y1,z0,z1):
    return cq.Workplane('XY',origin=(x0,y0,z0)).box(x1-x0,y1-y0,z1-z0,centered=False)

def cyl(x,y,z0,z1,d):
    return cq.Workplane('XY',origin=(x,y,z0)).circle(d/2).extrude(z1-z0)

def slot(plane,origin,length,width,depth,angle=0):
    return cq.Workplane(plane,origin=origin).slot2D(length,width,angle).extrude(depth)

def threaded(p,z0,z1,nut=False):
    # Both helices share an absolute phase in the assembled coordinate system.
    pitch=p.pitch; R=p.major/2; r=R-p.tooth; m=tan(radians(p.flank))
    r0=r+(p.radial if nut else 0); r1=R+(p.radial if nut else 0)
    low=r0-p.relief; half=lambda radius:p.crest/2+(R-radius)*m+(p.axial if nut else 0)
    assert half(low)*2<pitch and r0<r1 and p.axial>p.radial*m
    start=(-p.datum-p.pad_h-p.shaft)-pitch-p.thread_end
    if nut: start+=int((z0-start)/pitch-1)*pitch
    path=cq.Wire.makeHelix(pitch,z1-start+pitch,r,center=(0,0,start))
    pts=[(low,start-half(low)),(r1,start-half(r1)),(r1,start+half(r1)),(low,start+half(low))]
    rib=cq.Workplane('XZ').polyline(pts).close().sweep(path,isFrenet=True)
    core=cyl(0,0,z0-pitch,z1+pitch,2*r0)
    if nut:
        # Trim the cutter beyond both faces to avoid open end caps in the nut.
        return (core,rib)
    crop=cyl(0,0,z0,z1,2*R+2)
    return core.intersect(crop).union(rib.intersect(crop))

def bolt(p,x,y,z0,z1,flat=False):
    hole=cyl(x,y,z0-1,z1+1,p.hole)
    if flat:
        d=(p.head-p.hole)/2
        cone=cq.Solid.makeCone(p.hole/2,p.head/2+1,d+1,(x,y,z1-d))
        hole=hole.union(cone)
    return hole

def bracket(p):
    w=p.clamp_width/2; a=-p.setback-p.spine; b=-p.setback; t=p.lining; j=-p.throat; z=p.floor_z
    profile=[(a,t+p.top),(p.reach,t+p.top),(p.reach,t),(b,t),(b,j),(p.reach,j),(p.reach,j-p.jaw),(b,j-p.jaw),(b,z),(p.front+p.depth,z),(p.front+p.depth,z-p.arm),(a,z-p.arm)]
    body=cq.Workplane('YZ',origin=(-w,0,0)).polyline(profile).close().extrude(2*w)
    body=body.edges('|X').fillet(p.root_r).faces('>X or <X').edges().fillet(p.round_over)
    bore, groove=threaded(p,j-p.jaw,j,True)
    body=body.cut(bore.union(groove).translate((0,p.axis,0)))
    for sign in (-1,1):
        body=body.cut(bolt(p,0,p.front+p.depth/2+sign*p.bolt_y,z-p.arm,z))
    window=slot('XZ',(0,b+1,(z+j-p.jaw)/2),p.frame_slot,p.frame_open,p.spine+2,90)
    return body.cut(window)

def drive(p):
    z=-p.datum-p.pad_h; b=z-p.shaft
    wheel=cyl(0,0,b-p.grip_h,b,p.wheel)
    for n in range(p.scallops):
        a=2*pi*n/p.scallops; d=p.wheel/2+p.flute_offset
        wheel=wheel.cut(cyl(d*cos(a),d*sin(a),b-p.grip_h-1,b+1,p.flute))
    wheel=wheel.edges('|Z').fillet(p.wheel_r).faces('>Z or <Z').edges().fillet(p.rim)
    shaft=threaded(p,b,z)
    # Conical lead at the entry avoids a full-height first tooth.
    lead=cq.Solid.makeCone(p.major/2-p.tooth,p.major/2+p.relief,p.tooth+p.relief,(0,0,z),(0,0,-1))
    shaft=shaft.intersect(cyl(0,0,b-1,z-p.tooth-p.relief,p.major+2).union(lead))
    # Vary desk thickness by physically screwing the same spindle into the same jaw.
    travel=p.datum-p.desk
    screw=wheel.union(shaft).union(cyl(0,0,z,z+p.tip_h,p.spigot))
    screw=screw.rotate((0,0,0),(0,0,1),360*travel/p.pitch).translate((0,p.axis,travel))
    z+=travel
    shoe=cyl(0,p.axis,z,-p.desk,p.pad_d).edges().fillet(p.round_over).cut(cyl(0,p.axis,z-1,z+p.tip_h+p.socket,p.spigot+2*p.socket))
    pad=block(-p.top_pad_w/2,p.top_pad_w/2,p.axis-p.top_pad_l/2,p.axis+p.top_pad_l/2,0,p.lining)
    return screw,shoe,pad.edges('|Z').fillet(p.root_r)

def tray(p,left):
    L=p.length/2; y=p.front; Y=y+p.depth; u=(y+Y)/2; w=p.wall; z=p.floor_z; h=z+p.height; f=p.fit/2
    body=block(f,L,y,Y,z,h).cut(block(f-1,L-w,y+w,Y-w,z+p.base,h+1))
    body=body.edges('|Z and >X').fillet(p.root_r).edges('|Z').filter(lambda e:abs(e.Center().x-(L-w))<0.01).fillet(p.root_r-w)
    for x in (p.bolt_x,p.post):
        for s in (-1,1): body=body.cut(bolt(p,x,u+s*p.bolt_y,z,z+p.base,True))
    for n in range(p.slots):
        x=p.slot_start+n*p.slot_pitch
        body=body.cut(slot('XY',(x,u,z-1),p.slot_len,p.slot_width,p.base+2,90))
    for n in range(p.vents):
        x=p.vent_start+n*p.vent_step
        body=body.cut(slot('XZ',(x,Y+1,(z+p.base+h)/2),p.vent_len,p.vent_width,p.depth+2,p.vent_angle))
    body=body.cut(block(L-w-1,L+1,u-p.exit_width/2,u+p.exit_width/2,z+p.exit_height,h+1))
    body=body.edges('|X').filter(lambda e:abs(abs(e.Center().y-u)-p.exit_width/2)<0.01).fillet(p.root_r)
    body=body.faces('>Z').edges().filter(lambda e:e.Center().x>f+0.01).fillet(p.rim)
    for s in (-1,1):
        body=body.cut(slot('YZ',(L-w-1,u+s*(p.exit_width+p.depth)/4,(z+p.base+h)/2),p.vent_len,p.vent_width,w+2,90))
    if left: body=body.mirror('YZ')
    return tail(p,body,left)

def tail(p,body,left):
    f=p.fit/2; u=p.front+p.depth/2; z=p.floor_z
    # Offset the sloping faces normally, rather than widening the socket along Y.
    k=p.flare/p.tongue; gap=0 if left else p.fit; t=p.tongue+gap; start=-f-1
    def span(x): return p.neck/2+k*x+gap*sqrt(1+k*k)
    for n in (-1,0,1):
        pts=[(start,-span(start)),(t,-span(t)),(t,span(t)),(start,span(start))]
        key=cq.Workplane('XY',origin=(0,u+n*p.spread,z if left else z-1)).polyline(pts).close().extrude(p.base if left else p.base+2)
        body=body.union(key) if left else body.cut(key)
    return body

def splice(p):
    u=p.front+p.depth/2; z=p.floor_z
    plate=block(-p.bridge/2,p.bridge/2,u-p.bridge_depth/2,u+p.bridge_depth/2,z-p.bridge_t,z)
    for i in (-1,1):
        for j in (-1,1): plate=plate.cut(bolt(p,i*p.bolt_x,u+j*p.bolt_y,z-p.bridge_t,z))
    return plate.edges('|Z').fillet(p.root_r)

def shelf(p):
    l=p.rack/2; a=p.front+p.depth+p.slide; b=a+p.rack_depth; z=p.floor_z; h=z+p.height; w=p.hook; i=a-2*p.slide-p.wall-w
    s=block(-l,l,a,b,z,z+p.rack_base).union(block(-l,l,b-w,b,z,z+p.fence))
    s=s.union(block(-l,l,a,a+w,z,h))
    for side in (-1,1):
        x=side*p.tab_pos; r=p.tab_half
        s=s.union(block(x-r,x+r,i,a+w,h,h+w)).union(block(x-r,x+r,i,i+w,h-p.hook_drop,h+w))
        for y in (a+w*2,b-w*2): s=s.cut(slot('XY',(x,y,z-1),p.belt_len,p.belt_gap,p.rack_base+2))
    for n in range(p.rail_vents):
        x=(n-(p.rail_vents-1)/2)*p.rail_step
        s=s.cut(slot('XY',(x,(a+b)/2,z-1),p.rail_len,p.rail_hole,p.rack_base+2,90))
        s=s.cut(slot('XZ',(x,a+w+1,z+p.height/2),p.vent_len,p.vent_width,w+2,90))
    s=s.edges('|Y').filter(lambda e:abs(e.Center().z-(z+p.fence))<0.01).fillet(p.root_r)
    return s.edges('|X').filter(lambda e:e.Center().z>h+p.hook-0.01 or abs(e.Center().z-h+p.hook_drop)<0.01).fillet(p.round_over)

def comb(p):
    a=p.front-p.slide; b=a+p.wall+2*p.slide; w=p.hook; h=p.floor_z+p.height; l=p.comb_w/2
    front=a-p.comb_depth
    s=block(-l,l,front,a,h-p.ports*p.comb_pitch-p.lead,h+w).union(block(-l,l,a,b+w,h,h+w)).union(block(-l,l,b,b+w,h-p.hook_drop,h+w))
    for n in range(p.ports):
        z=h-(n+0.5)*p.comb_pitch
        hole=cq.Workplane('YZ',origin=(-l-1,front+p.snap_inset,z)).circle(p.cable/2).extrude(2*l+2)
        s=s.cut(hole).cut(block(-l-1,l+1,front-1,front+p.snap_inset,z-p.mouth/2,z+p.mouth/2))
    s=s.edges('|X').filter(lambda e:abs(e.Center().y-front)<0.01).fillet(p.nose)
    return s.edges('|X').filter(lambda e:e.Center().y>b-0.01).fillet(p.nose)

def channel(p):
    l=p.channel_w/2; b=p.channel_back; a=b-p.channel_d; w=p.lip; z=p.channel_z-p.channel_h/2; h=z+p.channel_h
    s=block(-l,l,a,b,z,h).cut(block(-l+w,l-w,a+w,b-p.back,z-1,h+1)).cut(block(-p.entry/2,p.entry/2,a-1,a+w+1,z-1,h+1))
    s=s.edges('|Z').filter(lambda e:abs(e.Center().x)>l-0.01).fillet(p.corner)
    s=s.edges('|Z').fillet(p.rim)
    for step in (-1,0,1):
        s=s.cut(slot('XZ',(0,a+w+1,p.channel_z+step*p.feed_pitch),p.feed_len,p.feed,w+2,90))
    for k in (-1.5,-0.5,0.5,1.5):
        s=s.cut(cq.Workplane('XZ',origin=(0,b+1,p.channel_z+k*p.magnet_pitch)).circle(p.magnet/2+p.magnet_fit).extrude(1+p.magnet_depth))
    for k in (-1,1):
        for j in (-1,1):
            s=s.cut(slot('XZ',(j*p.tie_inset,b+1,p.channel_z+k*p.tie_offset),p.tie_slot,p.tie_width,p.back+2,90))
    return s

def insert(p):
    # Optional through module. Local datums are the centres of both seams.
    d=p.extension; f=p.fit/2; y=p.front; Y=y+p.depth; u=(y+Y)/2; z=p.floor_z; h=z+p.height
    assert d>=2*p.slot_start and d+p.tongue<250
    part=block(f,d-f,y,Y,z,h).cut(block(-1,d+1,y+p.wall,Y-p.wall,z+p.base,h+1))
    part=part.faces('>Z').edges('|X').fillet(p.rim)
    for x in (p.bolt_x,d-p.bolt_x):
        for sign in (-1,1): part=part.cut(bolt(p,x,u+sign*p.bolt_y,z,z+p.base,True))
    for x0,step,floor in [(p.slot_start,p.slot_pitch,True),(p.vent_start,p.vent_step,False)]:
        n=int((d-2*x0)/step)+1
        for j in range(n):
            x=d/2+(j-(n-1)/2)*step
            bit=slot('XY',(x,u,z-1),p.slot_len,p.slot_width,p.base+2,90) if floor else slot('XZ',(x,Y+1,(z+p.base+h)/2),p.vent_len,p.vent_width,p.depth+2,p.vent_angle)
            part=part.cut(bit)
    return tail(p,tail(p,part,False).translate((-d,0,0)),True).translate((d/2,0,0))

def build(p):
    p=SimpleNamespace(**p); parts={}; delta=p.extension/2
    assert 15<=p.desk<=48 and p.depth>p.slot_len+2*p.wall
    assert p.throat>p.desk+p.pad_h and p.desk+p.pad_h+p.shaft>p.throat+p.jaw
    assert p.desk+p.pad_h+p.shaft+p.grip_h<-p.floor_z-p.height
    def add(name,shape,color,x=0,rot=(0,0,0)):
        parts[name]=dict(shape=shape.translate((x,0,0)),color=color,print_rotate=list(rot))
    frame=bracket(p); screw,shoe,pad=drive(p); carrier=shelf(p); clip=comb(p)
    for side,sign in [('L',-1),('R',1)]:
        x=sign*(p.post+delta)
        add('frame_'+side,frame,INK,x,(0,90,0))
        add('screw_'+side,screw,HEAT,x)
        add('shoe_'+side,shoe,RUBBER,x,(180,0,0))
        add('liner_'+side,pad,RUBBER,x)
        add('basket_'+side,tray(p,sign<0),MILK,sign*delta)
        add('carrier_'+side,carrier,SAGE,sign*(p.rack_x+delta))
        add('comb_'+side,clip,HEAT,sign*(p.comb_x+delta),(0,90,0))
    add('comb_C',clip,HEAT,rot=(0,90,0))
    add('splice',splice(p),INK,-delta)
    if delta:
        add('extension',insert(p),MILK)
        add('splice_extra',splice(p),INK,delta)
    add('leg_duct',channel(p),INK,p.channel_x+delta)
    for name,entry in parts.items():
        shape=entry['shape'].val()
        if not shape.isValid() or len(shape.Solids())!=1: raise ValueError(name+' is not a valid single solid')
    return parts
