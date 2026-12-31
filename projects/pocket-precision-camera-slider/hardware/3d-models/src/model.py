"""MacroRail | CG 38, millimetres. MIT 2026 Creative Guild Contributors."""
import cadquery as cq
from math import pi, cos, sin, tan, acos, atan, radians, degrees, sqrt, hypot

PARAMS = dict(length=220., pitches=69, mn=1., pressure=20., teeth=18, lash=.24, face=7.5,
    half=22., rail_h=14., neck=10.5, slope_start=16., slope=5., rail_top=22., gap=.20,
    deck=30.2, sled_w=58., skirt=20., nose=42., dial_r=16., dial_h=8., friction=1.,
    bed_z=42., seat_d=28., plate_w=38., foot_d=34., phone=76., pad=2., ledge=57.,
    back_y=10., spine_h=54., spine_w=38., spine_d=14., cap=9., clamp_d=34.,
    end_offset=14., outrigger=92., foot_y=35., shoe_r=9., stand_h=10., lift=4.,
    shoe_h=6., key_len=24., key_h=4., key_tip=17., key_waist=10., extended=0,
    add=.93, ded=1.30, gear_steps=7, shaft=12., boss=15., boss_h=3., drive=10., tenon=4.8, washer=1.,
    m5_d=5.5, hex5=8.3, hex_h=4.1, pilot4=5.5, depth4=8., pilot5=6.9, depth5=8.,
    screw4=4.6, bolt_y=8., stop=7., stop_bore=2.5, stop_depth=9., bush=8.9, bush_h=10.6,
    slide_floor=0.6, tape_w=6.4, tape_y=9., tape_slot=.1, arm_w=32., tick=.40, mark_depth=.55,
    fixed_x=29., lip=4., heel=1.5, land=13.5, split=1.5, jaw_y=8., jaw_z=6.,
    rod_x=13., rod_d=5., rod_gap=.2, rod_fix=.08, rod_embed=6., rod_l=60., screw_l=65.,
    throat=18.8, opening=12.9, shoe_wall=3., shoe_clear=2.6, shoe_lip=2.4, shoe_stop=1.8,
    knob_r=8., knob_h=7., skirt_lip=1.6, hook=3.6, rim=2., beam_w=24., tap_h=7.,
    dial_grips=40, foot_grips=18, thumb_grips=16, knurl=.86, groove=.42, slot=4.2, slot_h=35.,
    trim=.55, corner=3., fine=.2, land_h=1.65, lip_relief=.30, ledge_h=7.,
    dial_ticks=36, dial_mark=.52, tick_depth=.5, dial_edge=1.6, major=3.5, minor=1.9,
    number_interval=20, number_size=3.55, number_dx=4.6, number_z=12.1, number_depth=.46,
    badge='MR  /  38', badge_size=4.9, badge_depth=.65, indicator=23., stop_edge=.8)
NAVY='#283B50'; ICE='#C0CFD7'; TEAL='#137E86'; ORANGE='#FF712D'; DARK='#152231'

def box(x,y,z,a,b,h,r=0):
    w=cq.Workplane('XY').box(a,b,h,centered=(True,True,False))
    if r: w=w.edges('|Z').fillet(r)
    return w.val().translate((x,y,z))
def cyl(x,y,z,r,h): return cq.Solid.makeCylinder(r,h,(x,y,z))
def prism(points,plane,origin,length): return cq.Workplane(plane,origin=origin).polyline(points).close().extrude(length).val()
def part(s,c,rot=(0,0,0)): return dict(shape=s,color=c,print_rotate=list(rot))
def transmission(p):
    pitch=p['length']/p['pitches']; beta=acos(pi*p['mn']/pitch)
    return pitch,beta,pitch*p['teeth']/(2*pi),atan(tan(radians(p['pressure']))/cos(beta))

def hexagon(x,y,z,af,h):
    return cq.Workplane('XY',origin=(x,y,z)).polygon(6,2*af/sqrt(3)).extrude(h).val()

def along_x(x,y,z,d,l): return cq.Solid.makeCylinder(d/2,l,(x,y,z),(1,0,0))

def bevel(s,selector,r): return cq.Workplane(obj=s).edges(selector).chamfer(r).val()

def label(x,y,z,string,size,depth):
    return cq.Workplane('XZ',origin=(x,y+depth,z)).text(string,size,depth+1,font='DejaVu Sans',kind='bold',combine=False).val()

def grip(p,x,y,z,r,h,n):
    radius=r+p['groove']
    cuts=[cyl(x+radius*cos(i*2*pi/n),y+radius*sin(i*2*pi/n),z-1,p['knurl'],h+2) for i in range(n)]
    return bevel(cyl(x,y,z,r,h),'>Z or <Z',p['trim']).cut(*cuts)

def pinion(p,cy):
    P,B,R,A=transmission(p); n=p['teeth']; m=p['mn']; f=p['face']; base=p['rail_top']+p['gap']; top=p['deck']
    rb=R*cos(A); root=R-p['ded']*m; tip=R+p['add']*m
    # Involute sampled in roll angle. The rack moves in +X with increasing Z.
    phi=(P-p['lash'])/(4*R)+tan(A)-A
    twist=-f*tan(B)/R
    outline=[]
    for i in range(n):
        c=pi/2+2*pi*(i+p['pitches']/2)/n-twist/2
        side=[(root,phi)]
        for j in range(p['gear_steps']+1):
            u=sqrt((tip/rb)**2-1)*j/p['gear_steps']
            side.append((rb*sqrt(1+u*u),phi-u+atan(u)))
        for sign,half in [(-1,side),(1,side[::-1])]:
            outline.extend((r*cos(c+sign*v),r*sin(c+sign*v)) for r,v in half)
    wire=cq.Workplane('XY').polyline(outline).close().val()
    gear=cq.Solid.extrudeLinearWithRotation(wire,[],(0,0,0),(0,0,f),degrees(twist))
    z=base-p['washer']; tenon=top+p['friction']+p['tenon']
    gear=gear.fuse(cyl(0,0,f,p['shaft']/2,top+.4-f),cyl(0,0,z-p['boss_h'],p['boss']/2,p['boss_h']),
                   hexagon(0,0,top,p['drive'],tenon-top)).clean()
    gear=gear.cut(cyl(0,0,-1,p['m5_d']/2,tenon+2)).cut(hexagon(0,0,-1,p['hex5'],1+p['hex_h']))
    return gear.translate((0,cy,0))

def dovekey(p,clear=0):
    # Double-ended dovetail fitted from below, centred at the joint.
    a=p['key_len']; b=p['key_tip']; c=p['key_waist']; k=(b-c)/a
    a+=clear; c+=clear*hypot(1,k); b=c+a*k
    return [(-a,-b),(0,-c),(a,-b),(a,b),(0,c),(-a,b)]

def rail_body(p):
    L=p['length']; H=p['rail_h']; b=p['half']; t=p['rail_top']; a=p['neck']; q=p['slope_start']; d=p['slope']
    P,B,R,A=transmission(p); m=p['mn']; f=p['face']; h=p['key_h']; k=p['end_offset']; gap=p['gap']
    section=[(-b,0),(b,0),(b,H),(a,H),(a,q),(a+d,q+d),(a+d,t),(-a-d,t),(-a-d,q+d),(-a,q),(-a,H),(-b,H)]
    rail=prism(section,'YZ',(-L/2,0,0),L)
    # Cut both ends on the same two planes as the guide, including partial teeth.
    delta=f*tan(B); y=-b-p['ded']*m; z0=(P-p['lash'])/4
    hw=z0+p['ded']*m*tan(A); ht=z0-p['add']*m*tan(A)
    path=[]
    for i in range(-1,p['pitches']+1):
        x=-L/2+(i+.5)*P-delta/2
        path.extend([(x-hw,-b),(x-ht,y-p['add']*m),(x+ht,y-p['add']*m),(x+hw,-b)])
    path.extend([(path[-1][0],-b+1),(path[0][0],-b+1)])
    rack=cq.Solid.extrudeLinear(cq.Workplane('XY').polyline(path).close().val(),[],(delta,0,f))
    rack=rack.intersect(box(0,-b,-1,L,H,f+2)); rail=rail.fuse(rack).clean()
    tools=[cyl(0,0,-1,p['bush']/2,p['bush_h']+1)]
    for s in (-1,1):
        rail=rail.cut(prism(dovekey(p,gap),'XY',(s*L/2,0,-1),h+1))
        tools.append(cyl(s*(L/2-p['stop']),0,t-p['stop_depth'],p['stop_bore']/2,p['stop_depth']+1))
        for j in (-1,1): tools.append(cyl(s*(L/2-k),j*p['bolt_y'],h-1,p['pilot4']/2,1+p['depth4']))
    for i in range(1,int(L)):
        ht=H-f-(.6 if i%10==0 else 3.7 if i%5==0 else 4.7)
        tools.append(box(i-L/2,-b,f+.25,p['tick'],p['mark_depth']*2,ht))
    for i in range(0,int(L)-8,p['number_interval']):
        tools.append(label(i-L/2+p['number_dx'],-b,p['number_z'],str(i),p['number_size'],p['number_depth']))
    return rail.cut(*tools).clean()

def saddle(p,cy):
    w=p['sled_w']; H=p['rail_h']; b=p['skirt']; t=p['rail_top']; a=p['neck']; q=p['slope_start']; d=p['slope']
    g=p['gap']; top=p['deck']; base=t+g; low=H+p['slide_floor']; nose=p['nose']; sd=p['seat_d']; z=p['bed_z']
    # Offset the 45 degree face normally, not horizontally.
    u=a+g; v=q-(sqrt(2)-1)*g
    edge=[(b,low),(u,low),(u,v),(u+d,v+d),(u+d,base)]
    section=edge+[(-y,h) for y,h in reversed(edge)]+[(-b,top),(b,top)]
    sled=prism(section,'YZ',(-w/2,0,0),w)
    sled=cq.Workplane(obj=sled).edges('|Z').filter(lambda e: abs(e.Center().y)>b-.1).fillet(p['corner']).val()
    sled=sled.fuse(box(0,-nose/2,base,p['arm_w'],nose,top-base,p['corner']*2)).clean()
    tools=[cyl(0,cy,base-1,p['shaft']/2+g,top-base+2)]
    for s in (-1,1): tools.append(box(0,s*p['tape_y'],base-1,w+2,p['tape_w'],1+p['tape_slot']))
    for s in (-1,1):
        tools.append(box(s*p['indicator'],-b,low-1,p['tick']*2,p['mark_depth']*2,top-low+2))
    sled=sled.cut(*tools)
    # The fixed jaw and pulling screws share a solid pedestal.
    side=p['plate_w']/2; outside=p['fixed_x']; inner=p['land']; step=z+p['heel']; lip=p['lip']
    corner=side-lip+p['lip_relief']; h0=step+lip-p['lip_relief']; h1=h0+p['land_h']
    fixed=[(-outside,top),(inner,top),(inner,z),(-side,z),(-side,step),(-corner,h0),(-corner,h1),(-outside,h1)]
    move=[(inner+p['split'],top),(outside,top),(outside,h1),(corner,h1),(corner,h0),(side,step),(side,z),(inner+p['split'],z)]
    pedestal=prism(fixed,'XZ',(0,sd/2,0),sd)
    pedestal=cq.Workplane(obj=pedestal).edges('|Z').filter(lambda e:e.Center().x<-outside+.1).fillet(p['corner']).val()
    pedestal=bevel(pedestal,'>Z',p['trim'])
    sled=sled.fuse(pedestal).clean()
    jaw=prism(move,'XZ',(0,sd/2,0),sd)
    jaw=cq.Workplane(obj=jaw).edges('|Z').filter(lambda e:e.Center().x>outside-.1).fillet(p['corner']).val()
    jaw=bevel(jaw,'>Z',p['trim'])
    sled=sled.cut(cyl(0,0,z-p['bush_h'],p['bush']/2,p['bush_h']+1))
    for s in (-1,1):
        y=s*p['jaw_y']; h=top+p['jaw_z']
        jaw=jaw.cut(along_x(inner,y,h,p['screw4'],outside-inner+1))
        sled=sled.cut(along_x(inner-p['depth4'],y,h,p['pilot4'],p['depth4']+1))
    return sled,jaw

def holder(p):
    z=p['bed_z']; level=p['ledge']; ch=level+2*p['pad']+p['phone']; dep=p['clamp_d']; end=dep/2; x=p['spine_w']; rear=p['back_y']; sw=p['spine_d']
    high=level+p['spine_h']; cap=p['cap']; top=ch+cap; cr=p['corner']; side=p['plate_w']/2; lip=p['lip']; step=z+p['heel']; neck=side-lip
    prof=[(-side,z),(side,z),(side,step),(neck,step+lip),(neck,level-p['ledge_h']),(-neck,level-p['ledge_h']),(-neck,step+lip),(-side,step)]
    foot=prism(prof,'XZ',(0,p['foot_d']/2,0),p['foot_d'])
    bottom=box(0,0,level-p['ledge_h'],x,dep,p['ledge_h'],cr)
    bottom=bevel(bottom,'>Z or <Z',p['trim'])
    bottom=bottom.cut(label(0,-end,level-p['ledge_h']/2,p['badge'],p['badge_size'],p['badge_depth']))
    spine=box(0,rear,level,x,sw,p['spine_h'],cr)
    spine=bevel(spine,'>Z',p['trim'])
    cradle=foot.fuse(bottom,spine).clean()
    crown=box(0,0,ch,x,dep,cap,cr)
    crown=bevel(crown,'>Z or <Z',p['trim'])
    for s in (-1,1):
        y=-end+p['rim']/2
        ledge=box(0,y,level if s<0 else ch-p['hook'],x-2*cr,p['rim'],p['hook'])
        if s<0: cradle=cradle.fuse(ledge).clean()
        else: crown=crown.fuse(ledge).clean()
        cx=s*p['rod_x']
        cradle=cradle.cut(cyl(cx,rear,high-p['rod_l'],p['rod_d']/2+p['rod_gap'],p['rod_l']+1))
        crown=crown.cut(cyl(cx,rear,ch-1,p['rod_d']/2+p['rod_fix'],p['rod_embed']+1))
        slot=box(cx/2,rear,level+(p['spine_h']-p['slot_h'])/2,p['slot'],sw+2,p['slot_h'])
        slot=cq.Workplane(obj=slot).edges('|Y').fillet(p['slot']/2-.01).val()
        cradle=cradle.cut(slot)
    cradle=cradle.cut(cyl(0,rear,level,p['m5_d']/2,p['spine_h']+1)).cut(cyl(0,rear,high-p['depth5'],p['pilot5']/2,p['depth5']+1))
    crown=crown.cut(cyl(0,rear,ch-1,p['m5_d']/2,cap+2))
    half=p['throat']/2; outer=half+p['shoe_wall']; throat=p['opening']/2; deck=top+p['shoe_clear']; stop=p['shoe_stop']; back=rear-p['knob_r']-.5
    for s in [-1,1]:
        profile=[(s*outer,top),(s*outer,deck+p['shoe_lip']),(s*throat,deck+p['shoe_lip']),(s*throat,deck),(s*half,deck),(s*half,top)]
        crown=crown.fuse(prism(profile,'XZ',(0,back,0),end+back))
    crown=crown.fuse(box(0,back-stop/2,top,outer*2,stop,p['shoe_lip']+p['shoe_clear'])).clean()
    r=p['knob_r']; h=p['knob_h']; knob=grip(p,0,rear,top,r,h,p['thumb_grips'])
    knob=knob.cut(cyl(0,rear,top-1,p['m5_d']/2,h+2)).cut(hexagon(0,rear,top+h-p['hex_h'],p['hex5'],p['hex_h']+1))
    return cradle,crown,knob

def support(p,x):
    low=-p['stand_h']; fy=p['foot_y']; z=low-p['lift']-p['shoe_h']; h=p['key_h']
    beam=box(x,0,low,p['beam_w'],p['outrigger'],p['stand_h'],p['corner']*3)
    beam=bevel(beam,'>Z or <Z',p['stop_edge'])
    sign=1 if x>0 else -1
    loc=x+sign*p['end_offset']
    tongue=prism(dovekey(p),'XY',(loc,0,0),h-p['gap']).intersect(box(x,0,-1,p['beam_w']-2*p['stop_edge'],p['outrigger'],h+2))
    beam=beam.fuse(tongue).clean()
    for s in (-1,1):
        beam=beam.cut(cyl(x,s*p['bolt_y'],low-1,p['screw4']/2,h+2-low))
        beam=beam.cut(cyl(x,s*fy,low-1,p['m5_d']/2,2-low)).cut(cyl(x,s*fy,-p['depth5'],p['pilot5']/2,p['depth5']+1))
    shoe=grip(p,x,0,z,p['shoe_r'],p['shoe_h'],p['foot_grips'])
    shoe=shoe.cut(cyl(x,0,z-1,p['m5_d']/2,2+p['shoe_h'])).cut(hexagon(x,0,z-1,p['hex5'],p['hex_h']+1))
    return beam,shoe

def build(p):
    L=p['length']; P,B,R,A=transmission(p); cy=-p['half']-p['ded']*p['mn']-R; g=p['gap']
    assert 60<=p['phone']<=92 and 0<=p['extended']<=1 and p['shaft']/2+g < p['boss']/2
    rail=rail_body(p); sled,jaw=saddle(p,cy); cradle,crown,knob=holder(p)
    z=p['deck']+p['friction']; h=p['dial_h']
    wheel=grip(p,0,cy,z,p['dial_r'],h,p['dial_grips']).cut(cyl(0,cy,z-1,p['m5_d']/2,h+2))
    wheel=wheel.cut(hexagon(0,cy,z-1,p['drive']+2*g,p['tenon']+g+1))
    marks=[]
    for i in range(p['dial_ticks']):
        l=p['major'] if i%3==0 else p['minor']
        marks.append(box(0,cy+p['dial_r']-p['dial_edge']-l/2,z+h-p['tick_depth'],p['dial_mark'],l,1).rotate((0,cy,0),(0,cy,1),i*360/p['dial_ticks']))
    wheel=wheel.cut(*marks)
    out={'rail':part(rail,NAVY),'sled':part(sled,TEAL,(0,90,0)),'jaw':part(jaw,TEAL,(90,0,0)),
         'pinion':part(pinion(p,cy),ORANGE),'dial':part(wheel,ORANGE,(180,0,0)),
         'cradle':part(cradle,ICE,(-90,0,0)),'crown':part(crown,ICE,(0,90,0)),'thumb':part(knob,ORANGE)}
    for i,s in enumerate([-1,1]):
        x=s*(L/2-p['end_offset'])+i*p['extended']*L
        beam,shoe=support(p,x); out['beam'+str(i)]=part(beam,NAVY)
        for j,v in enumerate([-1,1]):
            out['foot'+str(2*i+j)]=part(shoe.translate((0,v*p['foot_y'],0)),TEAL,(180,0,0))
    if p['extended']:
        key=prism(dovekey(p),'XY',(L/2,0,0),p['key_h'])
        for s in (-1,1):
            for j in (-1,1): key=key.cut(cyl(L/2+s*p['end_offset'],j*p['bolt_y'],-1,p['screw4']/2,p['key_h']+2))
        out['bridge']=part(key,ORANGE); out['rail_B']=part(rail.translate((L,0,0)),NAVY)
    return out
