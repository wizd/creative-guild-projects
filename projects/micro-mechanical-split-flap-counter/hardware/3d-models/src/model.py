"""SplitFlap Counter | Creative Guild #50 | MIT. Coordinates in millimetres."""
import cadquery as cq
from math import sin,cos,pi,radians as rad,degrees as deg,atan,atan2,acos,tan,sqrt,hypot
PARAMS=dict(width=165.,depth=78.,height=92.,side=3.,right=5.7,back=3.,base=4.,roof=3.,
            first=29.,pitch=50.,axis_y=30.,axis_z=46.,front=3.6,window=36.6,win_h=54.,
            mask_end=159.,edge=4.5,face_r=3.25,slot=6.,slot_h=19.,neck=16.,
            pin_circle=11.2,leaf_w=35.,reach=25.,tail=2.8,leaf_t=1.8,readout=328)
SAND='#E2D7BE'; DARK='#172A30'; BODY='#265559'; INK='#142026'; ORANGE='#F25E2C'; GOLD='#E7A64B'; STEEL='#789591'
XPOS=[0,90,0]; XNEG=[0,-90,0]; FACE=[90,0,0]
def box(x,y,z,a,b,c): return cq.Workplane().box(a,b,c).translate((x,y,z))
def slab(x1,x2,y1,y2,z1,z2):return box((x1+x2)/2,(y1+y2)/2,(z1+z2)/2,x2-x1,y2-y1,z2-z1)
def rod(a,b,y,z,r):return cq.Workplane('YZ',origin=(a,y,z)).circle(r).extrude(b-a)
def prism(a,b,pts):return cq.Workplane('YZ',origin=(a,0,0)).polyline(pts).close().extrude(b-a)
def turn(s,ang):return s.rotate((0,0,0),(1,0,0),ang)
def part(s,col,pr=None):return dict(shape=s,color=col,print_rotate=pr or [0,0,0])
def polar(r,angle):return (r*cos(rad(angle)),r*sin(rad(angle)))
import manifold3d as mf
CS=mf.CrossSection
PARAMS.update(shaft=6.4,bore=7.,endplay=.4,flange=3.,card_pin=1.8,ear=2.45,pivot_hole=2.56,
  peg_r=10.67,peg_angle=16.,peg_d=2.,peg_len=2.25,hub=6.,key_flat=4.8,socket=7.65,key_slack=.17,key_len=6.,
  tip_r=28.15,detent_r=25.45,drive_r=23.8,drive_d=2.1,throw=3.75,carry_dist=32.,gear_teeth=16,
  lash=.23,star_r=10.55,mouth=2.7,slot_bottom=6.35,spindle=4.,gear_end=24.4,cam_end=28.7,
  ratchet_root=18.,ratchet_peak=20.,ratchet_end=23.6,rocker_x=153.,grip_w=13.3,grip_depth=6.,grip_h=8.,
  arc_r=13.,stop_d=3.,stroke=37.5,flex_t=1.55,catch_t=1.65,print_depth=.30,lean=11.,tip_y=13.4,grip_tongue=2.27,grip_slack=.16,peg_slack=.10,stop_protrude=3.6,letter_seam=1.18,
  motor_spacing=35.,motor_hole=3.5,motor_x=123.,motor_y=49.,motor_offset=8.,motor_port=11.,
  numeral_scale=1.,accent=1.2,paint=.36,bevel=.7,mark_h=4.,vent_count=7,vent_pitch=5.,vent_w=2.35,vent_len=20.,shoe=2.5,shaft_flat=.5,click_slack=.12,cap_gap=.28,step=36.,post_width=2.8,tab_d=3.2)

def rect(a,b,c,d):return CS.square((b-a,d-c)).translate((a,c))
def rr(a,b,c,d,r):return rect(a+r,b-r,c+r,d-r).offset(r,circular_segments=24)
def poly(pts):return CS([pts],mf.FillRule.EvenOdd)
def number(n):
    # Original broad, flat-ended figures; no font dependency.
    outer=rr(-12,12,-22,22,10); inner=rr(-5.8,5.8,-16.5,16.5,4.9)
    if n==0:return outer-inner
    if n==1:return poly([(-9,16),(0,22),(4,22),(4,-16.5),(11,-16.5),(11,-22),(-10,-22),(-10,-16.5),(-2.5,-16.5),(-2.5,14),(-9,10)])
    if n==2:
        cap=(outer-inner)^rect(-14,14,10,24)
        return cap+poly([(-12,-22),(12,-22),(12,-16.4),(-5,-16.4),(-5,-15),(9,1),(11,4),(12,8),(12,10),(5.8,10),(5.8,8),(4,4),(-10,-12),(-12,-15)])
    if n in (3,8):
        a=rr(-11.6,11.6,-2.5,22,9)-rr(-5.5,5.5,2.8,16.6,4.6)
        b=rr(-12,12,-22,2.8,9)-rr(-5.8,5.8,-16.6,-2.5,4.7)
        if n==3:return (a+b)-rect(-14,-3.5,-11,11)
        return a+b
    if n==4:return poly([(-13,-13),(3,-13),(3,-22),(9,-22),(9,-13),(13,-13),(13,-7.5),(9,-7.5),(9,22),(1,22),(-13,-6)])-poly([(-7,-7.5),(3,-7.5),(3,13)])
    if n==5:
        bowl=rr(-12,12,-22,5,9)-rr(-5.8,5.8,-16.5,-.5,4.7)
        return (bowl-rect(-14,-4,-10,3))+poly([(-11,22),(10.8,22),(10.8,16.4),(-5.3,16.4),(-5.8,4.2),(-3,4.2),(-3,-.5),(-6,-2),(-11.8,-2)])
    if n in (6,9):
        bowl=rr(-12,12,-22,5.2,10)-rr(-5.8,5.8,-16.6,-.3,5.)
        s=bowl+((outer-inner)^rect(-14,14,-9,24)-rect(-2,14,-10,11))
        return s if n==6 else s.rotate(180)
    return poly([(-12,22),(12,22),(12,17),(-2,-22),(-9,-22),(5,16.3),(-12,16.3)])
def glyph_cut(s,face,offset,p):
    t=p['leaf_t']/2; u=p['print_depth']; tail=p['tail']
    S=s.scale((p['numeral_scale'],p['numeral_scale']))
    S=S^rect(-15,15,p['letter_seam'],24) if face==1 else S^rect(-15,15,-24,-p['letter_seam'])
    tools=[]
    for section in S.decompose():
        wires=[]
        for line in section.to_polygons():
            pts=[(float(x),float(z)*face-offset) for x,z in line]
            wires.append(cq.Workplane('XZ',origin=(0,-face*(t-u),0)).polyline(pts).close().val())
        tools.append(cq.Solid.extrudeLinear(wires[0],wires[1:],(0,-face*(u+.2),0)))
    return cq.Compound.makeCompound(tools)
def blanks(p):
    a=p['leaf_w']/2;t=p['leaf_t'];b=p['tail'];c=p['reach'];r=p['card_pin']/2
    half=a-p['peg_len']-.3
    edge=[(-half,-b),(half,-b),(half,-r),(a,-r),(a,c-1),(a-1,c),(-a+1,c),(-a,c-1),(-a,-r),(-half,-r)]
    s=cq.Workplane('XZ',origin=(0,t/2,0)).polyline(edge).close().extrude(t)
    pin=box(0,0,0,2*(a+p['ear']),r*2,r*2).edges('|X').chamfer(.52)
    s=s.union(pin);dz=p['pin_circle']*sin(rad(p['step']/2))
    return [s.cut(glyph_cut(number(i),1,dz,p)).cut(glyph_cut(number((i+1)%10),-1,dz,p)) for i in range(10)]

def gear(p,a,b,N,phase):
    # Standard 20 degree involute flanks sampled at six radii, trimmed for FDM backlash.
    m=p['carry_dist']*2/(3*p['gear_teeth']); R=N*m/2; rb=R*cos(rad(20)); root=R-1.25*m; top=R+m
    def inv(r):
        t=acos(min(1,rb/r));return tan(t)-t
    pts=[]; rs=[root]+[max(root,rb)+(top-max(root,rb))*i/5 for i in range(6)]
    if rs[0]==rs[1]:rs=rs[1:]
    for j in range(N):
        c=phase+j*360/N
        for side in (-1,1):
            for r in (rs if side<0 else rs[::-1]):
                pts.append(polar(r,c+side*deg(pi/(2*N)-p['lash']/(2*R)+inv(R)-inv(r))))
    return prism(a,b,pts)
def dshaft(p,a,b,g=0):
    r=p['hub']+g
    return rod(a,b,0,0,r).cut(slab(a-1,b+1,p['key_flat']+g,r+1,-r-1,r+1))
def wheel(p,side,kind,display):
    a=p['leaf_w']/2+p['endplay'];b=a+p['flange'];t=p['step']; h=p['pin_circle'];end=p['gear_end']
    if side<0:
        points=[]
        for j in range(10):
            for da,r in [(0,p['detent_r']),(t*.44,p['tip_r']),(t*.56,p['tip_r'])]:points.append(polar(r,j*t+da))
        s=prism(-b,-a,points).union(dshaft(p,-a-.1,a-.28))
        if kind!='H':
            u,v=polar(p['drive_r'],t*(display+.5))
            s=s.cut(rod(-b-.2,-a+.2,u,v,p['drive_d']/2+.10))
    else:
        if kind=='U':
            path=[];end=p['ratchet_end']
            for j in range(10):
                for ang in range(0,37,6):path.append(polar(p['ratchet_peak']-(p['ratchet_peak']-p['ratchet_root'])*ang/t,90+j*t+ang))
            s=prism(a,end,path)
        else:s=gear(p,a,end,2*p['gear_teeth'],0)
        s=s.union(rod(a-p['key_len'],a+.2,0,0,p['socket'])).cut(dshaft(p,a-p['key_len']-1,a+.15,p['key_slack']))
        for j in range(10):
            u,v=polar(p['peg_r'],180+t*(j+.5)-p['peg_angle']);s=s.union(rod(a-p['peg_len'],a+.1,u,v,p['peg_d']/2))
    for j in range(10):
        u,v=polar(h,180+t*(j+.5));s=s.cut(rod(side*a-4,side*a+4,u,v,p['pivot_hole']/2))
    return s.cut(rod(-p['pitch'],p['pitch'],0,0,p['bore']/2))
def counter(p):
    y=p['axis_y'];z=p['axis_z'];w=p['width'];t=p['step'];out={}; cards=blanks(p)
    shaft=rod(.3,w-.3,y,z,p['shaft']/2).cut(slab(-1,w+1,y-6,y+6,z-6,z-p['shaft']/2+p['shaft_flat']))
    out['spine']=part(shaft,STEEL)
    for j,k in enumerate('HTU'):
        x=p['first']+j*p['pitch'];n=int(('%03d'%int(p['readout']))[j]);loc=(x,y,z)
        out[k+'_index']=part(wheel(p,-1,k,n).translate(loc),DARK,XNEG)
        edge=x-p['leaf_w']/2-p['endplay']-p['flange']
        start=p['side']+.30 if j==0 else x-p['pitch']+p['gear_end']+.20
        spacer=rod(start,edge-.2,y,z,p['hub']).cut(rod(start-.2,edge,y,z,p['bore']/2))
        out[k+'_collar']=part(spacer,STEEL,XPOS)
        if j:
            u,v=polar(p['drive_r'],t*(n+.5))
            out[k+'_stud']=part(rod(edge-p['throw'],edge+p['flange']-.15,y+u,z+v,p['drive_d']/2),GOLD,XNEG)
        out[k+'_wheel']=part(wheel(p,1,k,n).translate(loc),ORANGE if j==2 else STEEL,XPOS)
        for i in range(10):
            angle=90+p['lean']
            # Rear stops set the lower angular bound. Front bottom cards fall vertically.
            phi=-t*(i+.5);u,v=polar(p['pin_circle'],180+phi)
            if 1<=i<=5:angle=180+phi-66.5
            elif i>=6:angle=-90
            d=(n+i)%10; a=angle-90
            out[k+'_leaf_'+str(d)]=part(turn(cards[d],a).translate((x,y+u,z+v)),INK,[90-a,0,0])
    return out

def bridge(p):
    out={};y=p['axis_y']+p['carry_dist'];z=p['axis_z'];a=p['leaf_w']/2+p['endplay'];b=a+p['post_width'];e=p['cam_end'];t=p['step'];q=p['spindle']/2
    pinion=gear(p,b+.36,p['gear_end']+.4,p['gear_teeth'],180/p['gear_teeth'])
    cam=rod(p['gear_end']+.4,e,0,0,p['star_r'])
    for j in range(5):cam=cam.cut(turn(slab(a-1,e+1,p['slot_bottom'],p['star_r']+1,-p['mouth']/2,p['mouth']/2),144+j*2*t))
    train=pinion.union(cam).cut(rod(a,e+1,0,0,q+.26))
    post=prism(a,b,[(-6,p['base']-z),(10,p['base']-z),(10,p['base']-z+5),(5,-6),(5,3),(2,6),(-3,6),(-6,3)])
    post=post.union(slab(a,b,-3,7,p['base']-z-p['shoe'],p['base']-z+.5))
    post=post.union(rod(b-.3,e-.1,0,0,q))
    for j in range(2):
        loc=(p['first']+j*p['pitch'],y,z);out['transfer_'+str(j)]=part(train.translate(loc),ORANGE,XNEG)
        out['tower_'+str(j)]=part(post.translate(loc),DARK,XNEG)
    return out

def catches(p):
    out={};w=p['flange']-.25;g=p['flex_t'];r=p['tip_r']+1.;v=p['detent_r']+p['click_slack']
    end=p['depth']-p['back']-p['axis_y']; arm=prism(-w/2,w/2,[(v,0),(r,-3.8),(r+g,-3.8),(r+g,26),(end,26),(end,33),(r,33),(r,3.8)])
    arm=arm.union(slab(-w/2,w/2,end-.2,end+1.6,27.3,31.7))
    for j,k in enumerate('HTU'):
        x=p['first']+j*p['pitch']-p['leaf_w']/2-p['endplay']-p['flange']/2
        out[k+'_click']=part(arm.translate((x,p['axis_y'],p['axis_z'])),ORANGE,XPOS)
    return out

def lever(p):
    # Arm lies outside the ratchet plane. A tangential leaf spring rides back up the ramp.
    x=p['rocker_x'];e=p['width']-p['right']-.35;a=x-3.45;z=p['axis_z'];y=p['axis_y'];r=p['arc_r']
    s=rod(x,e,0,0,7.5).union(prism(x,e,[(1,-4),(6,-4),(24,18),(24,22),(20,22),(-3,4)]))
    tongue=p['grip_tongue'];q=p['grip_slack'];r1=p['stop_d']/2
    front=slab(x,e,-22.85,0,-3,3).union(slab(x,e,-27.45,-22.6,-tongue,tongue))
    s=s.union(turn(front,-18)).cut(rod(x-1,e+1,0,0,p['bore']/2))
    peg=rod(x+.25,e+p['stop_protrude'],r,0,r1)
    # Connect stop boss to hub along the zero line.
    s=s.union(slab(x,e,4,r+2.5,-2.6,2.6))
    s=s.cut(rod(x-.5,e+.5,r,0,r1+p['peg_slack']))
    finger=prism(a,x-.2,[(.22,18.45),(1.45,18.45),(4,20.7),(24,20.7),(24,20.7+p['catch_t']),(.22,20.7+p['catch_t'])])
    s=s.union(finger).union(slab(a,e,20,24,20.4,20.7+p['catch_t']))
    block=box(p['width']-p['grip_w']/2-.15,-26,0,p['grip_w'],p['grip_depth'],p['grip_h']).edges('|X').fillet(1.25)
    for i in (-1,0,1):block=block.cut(box(p['width']-p['grip_w']/2,-29,i*1.85,8,1.2,.86).edges('|Y').fillet(.32))
    block=block.cut(slab(x-q,e+q,-27.45-q,-22,-tongue-q,tongue+q))
    return {'paddle':part(s.translate((0,y,z)),ORANGE,XPOS),
            'pushcap':part(turn(block,-18).translate((0,y,z)),ORANGE,[108,0,0]),
            'stop_pin':part(peg.translate((0,y,z)),GOLD,XNEG)}

def legends(face,p):
    # A compact squared monoline alphabet, drawn here to keep builds font-free.
    paths={'S':[(3,4),(0,4),(0,2),(3,2),(3,0),(0,0)],'P':[(0,0),(0,4),(3,4),(3,2),(0,2)],
           'L':[(0,4),(0,0),(3,0)],'I':[(1.5,0),(1.5,4)],'T':[(0,4),(3,4),(1.5,4),(1.5,0)],
           '/':[(0,0),(2,4)],'0':[(0,0),(0,4),(3,4),(3,0),(0,0)],'3':[(0,4),(3,4),(3,2),(0,2),(3,2),(3,0),(0,0)]}
    for i,key in enumerate('SPLIT/03'):
        outline=CS();pts=paths[key]
        for (x1,z1),(x2,z2) in zip(pts,pts[1:]):
            dx=x2-x1;dz=z2-z1;l=hypot(dx,dz);c=.42/l;u=dx*c;v=dz*c
            outline+=poly([(x1-u-v,z1-v+u),(x1-u+v,z1-v-u),(x2+u+v,z2+v-u),(x2+u-v,z2+v+u)])
        wires=[]
        for contour in outline.simplify(.01).to_polygons():
            x=p['first']+p['pitch']-21+i*5.65
            wires.append(cq.Workplane('XZ',origin=(x,p['paint'],p['base']+5.5)).polyline([(float(a),float(b)) for a,b in contour]).close().val())
        face=face.cut(cq.Solid.extrudeLinear(wires[0],wires[1:],(0,-p['paint']-.2,0)))
    return face

def housing(p):
    w,d,h,b,l,r,t,k=[p[v] for v in ('width','depth','height','base','side','right','roof','back')]
    z,y=p['axis_z'],p['axis_y'];m=p['mask_end'];f=p['front'];out={};g=p['cap_gap']
    hood=slab(0,w,0,d,b,h).edges('|Y and >Z').fillet(p['edge']).faces('>Y or <Y').edges().chamfer(p['bevel'])
    hood=hood.cut(slab(l,w-r,-1,d-k,b-1,h-t).edges('|Y and >Z').fillet(1.5))
    for j in range(p['vent_count']):
        slot=box(w-r/2,d-19,z+(j-(p['vent_count']-1)/2)*p['vent_pitch'],r+2,p['vent_len'],p['vent_w']).edges('|X').fillet(1.1)
        hood=hood.cut(slot)
    hood=hood.cut(slab(w-r-1,w+1,-1,16,z-18,z+18)).cut(rod(-1,w+1,y,z,p['shaft']/2+.1))
    radius=p['arc_r'];sr=p['stop_d']/2+.19
    angles=[p['stroke']*i/18 for i in range(19)]
    groove=prism(w-r-1,w+1,[polar(radius+sr,a) for a in angles]+[polar(radius-sr,a) for a in angles[::-1]])
    for a in [0,p['stroke']]:
        u,v=polar(radius,a);groove=groove.union(rod(w-r-1,w+1,u,v,sr))
    hood=hood.cut(groove.translate((0,y,z)))
    tray=slab(0,w,0,d,0,b).edges('|Z').chamfer(.8).faces('<Z').edges().chamfer(1.).faces('>Z').edges().chamfer(.4)
    for shift in [-1,0,1]:
        hole=cq.Workplane().center(p['motor_x']+shift*p['motor_spacing']/2,p['motor_y']+(0 if shift else p['motor_offset'])).circle((p['motor_hole'] if shift else p['motor_port'])/2).extrude(b+1)
        tray=tray.cut(hole)
    face=slab(l+g,m,0,f,b+g,h-t-g).edges('|Y and >Z').fillet(1.6)
    face=face.cut(slab(m-8.,w+1,-1,f+1,z-18,z+18).edges('|Y').fillet(2.2))
    face=face.faces('<Y').edges().chamfer(.65)
    for j in range(3):
        x=p['first']+j*p['pitch'];k1=x-p['leaf_w']/2-p['endplay']-p['flange']/2
        if j<2:
            u=x+p['leaf_w']/2+p['endplay'];v=y+p['carry_dist']
            tray=tray.cut(slab(u-.18,u+p['post_width']+.18,v-3.18,v+7.18,b-p['shoe']-.2,b+.1))
        hood=hood.cut(box(k1,d-k+.8,z+29.5,p['flange']+.14,2.2,4.8))
        face=face.cut(box(x,f/2,z,p['window'],f+2,p['win_h']).edges('|Y').fillet(p['face_r']))
        face=face.cut(box(k1,f/2,z,p['slot'],f+2,p['slot_h']).edges('|Y').fillet(2))
        face=face.cut(box(k1,f,z,p['flange']+1,2*(f-1.25),32))
        face=face.union(slab(x-16,x+16,f-.3,p['tip_y'],z+p['win_h']/2,z+p['win_h']/2+4.5))
        # High contrast triangular index and recessed window rules, paint after printing.
        h0=z+p['win_h']/2+6
        tri=cq.Workplane('XZ',origin=(x,p['paint'],h0)).polyline([(-2.5,1.7),(2.5,1.7),(0,-1.5)]).close().extrude(p['paint']+.1)
        face=face.cut(tri)
        for side in (-1,1):
            face=face.cut(box(x+side*11,0,h0+.55,13,p['paint']*2,p['accent']))
        if j!=1:
            face=face.cut(box(x+4,0,b+7.5,35,p['paint']*2,p['accent']))
    face=legends(face,p)
    for j in (-1,1):
        x=p['first']+p['pitch']+j*60
        tray=tray.cut(box(x,f/2,b,7.4,2.44,5.4))
        face=face.union(box(x,f/2,b-.75,7,2,3.3))
    out['hood']=part(hood,SAND,[180,0,0]);out['floor']=part(tray,DARK);out['fascia']=part(face,BODY,FACE)
    return out

def build(p):
    assert 0 <= p['readout'] <= 999 and p['step']==36
    assert p['leaf_t']-2*p['print_depth']>=1.19, 'Double-sided engraving leaves too little web'
    assert p['gear_teeth']>=16
    return {**housing(p),**counter(p),**bridge(p),**catches(p),**lever(p)}
