"""Creative Guild #107. Local Z along input shaft. All lengths in mm."""
import cadquery as cq
from math import *

PARAMS=dict(
    lens=72., spares=[67.,77.], bore_relief=.18, rim=3., mod=.8, pressure=20.,
    sun=20, planet=20, nplanet=4, drive=100, thin=.085, mesh_extra=.10, samples=8,
    arm=100., rail_x=30., rail_drop=85., rail=15., rail_slack=.10, split=1.6,
    arm_w=22., arm_h=9., case_r=32., case_h=9.7, bolt_circle=27.85, arm_window=22.,window_offset=9.5,
    ball_r=11.07, shaft_r=4.10, flat=3.42, pin_r=2.02, planet_bore=2.065,
    carrier_z=-19., carrier_h=9., ports=6,port_r=5.4,port_circle=30.,
    gear_z=-9., gear_h=8., lens_width=9.,
    wheel=35., wheel_z=10., wheel_h=9., scallop=1.05, lobes=40, track=25.,
    channel_half=5., channel_depth=4., gap_half=2.5, cap_h=3., dial_hole=6.5,
    marks=60, minor=1.5, major=3.1, etch=.48, line=.55, pad_h=4., pad_angle=12.,
    pad_half=5.8, shoe_half=4.55, shoe_h=3.7, finger_angle=7., finger_inner=16.,
    stop_a=-203.,stop_b=23.,post_y=-41., post_w=12., post_l=10., bridge_h=5.,
    bridge_gap=1.1, post_pitch=6.4, pin_hole=1.7, m3tap=1.28, head=3., head_h=3.5,
    pivot_r=10., pivot_slack=.20, shim=1., journal_h=8.65, clamp_r=24., clamp_h=14.,
    jaw_x=12., jaw_y=-16., clamp_flat=10.65, m4hole=2.25,m4tap=1.68,
    sector=48, adjust=18, pivot_mod=1., pivot_gap=.14, slot_r=16.7, sweep=8.,
    knob_h=6., knob_r=8.6, grip_h=2.6, adjust_h=9.4, finish=True, thumb_r=8., thumb_h=8., hex_af=7.22, hex_h=3.35,
    edge=.55, knurl=.65, thumb_lobes=16, post_round=1.25, point=3., washer=0.6, rim_chamfer=.36)

INK='#202C3C'; BODY='#42576A'; BLUE='#148F9B'; ORANGE='#FF6A27'; ICE='#F5F5ED'; DARK='#131D29'; METAL='#95A6B3'
Z=(0,0,1); O=(0,0,0)
def pol(r,a): return (r*cos(radians(a)),r*sin(radians(a)))
def rot(s,a):return s.rotate(O,Z,a)
def mv(s,x=0,y=0,z=0):return s.translate((x,y,z))
def cyl(r,z,h,x=0,y=0,b=0):
    w=cq.Workplane('XY',origin=(x,y,z)).circle(r)
    return (w.circle(b) if b else w).extrude(h)
def block(w,d,z,h,x=0,y=0):return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False))
def arc(r1,r2,a,z,h):
    return (cq.Workplane('XY',origin=(0,0,z)).moveTo(*pol(r1,-a)).lineTo(*pol(r2,-a))
            .threePointArc((r2,0),pol(r2,a)).lineTo(*pol(r1,a)).threePointArc((r1,0),pol(r1,-a)).close().extrude(h))
def bore(s,p,z,h):
    d=cyl(p['shaft_r'],z-1,h+2).cut(block(2*p['shaft_r'],3*p['shaft_r'],z-2,h+4,p['flat']+p['shaft_r']))
    return s.cut(d)
def teeth(p,d):return ceil((d+2*p['rim'])/p['mod'])
def geometry(p,d):
    L=p['arm']; X=p['rail_x']; Y=p['rail_drop']; D=hypot(X,Y)
    dist=(p['drive']+teeth(p,d))*p['mod']/2+p['mesh_extra']
    tilt=degrees(acos((L*L+D*D-dist*dist)/(2*L*D))-atan2(X,Y))
    u,v=pol(L,90-tilt); bearing=degrees(atan2(Y-v,-X-u))+tilt
    return tilt,dist,bearing

def outline(p,n,phase=0,inside=False,module=None):
    # Flanks sampled uniformly in involute roll angle. Internal profile describes the void.
    m=module or p['mod']; R=m*n/2; rb=R*cos(radians(p['pressure'])); N=p['samples']
    low=R-m*(1 if inside else 1.25); high=R+m*(1.25 if inside else 1)
    def roll(r):return sqrt(max(0,(r/rb)**2-1))
    def inv(t):return t-atan(t)
    base=pi/(2*n)+(1 if inside else -1)*p['thin']/(2*R)+inv(roll(R))
    a=roll(low); b=roll(high); flank=[]
    if low<rb:flank.append((low,base))
    for k in range(N+1):
        t=a+(b-a)*k/N;flank.append((rb*hypot(1,t),base-inv(t)))
    assert 0<flank[-1][1]<flank[0][1]<pi/n
    points=[]
    for i in range(n):
        mid=radians(phase)+2*pi*i/n
        for side,f in [(-1,flank),(1,reversed(flank))]:
            for r,q in f: points.append((r*cos(mid+side*q),r*sin(mid+side*q)))
        points.append((low*cos(mid+pi/n),low*sin(mid+pi/n)))
    return points

def gear(p,n,z,h,phase=0,hole=0,rim=0,module=None,drills=()):
    path=cq.Wire.makePolygon([(x,y,z) for x,y in outline(p,n,phase,bool(rim),module)],close=True)
    def ring(r,x=0,y=0):return cq.Wire.makeCircle(r,(x,y,z),Z)
    holes=[ring(r,x,y) for r,x,y in drills]
    if hole:holes.append(ring(hole))
    if rim:holes.append(path);path=ring(rim)
    s=cq.Solid.extrudeLinear(path,holes,(0,0,h))
    return cq.Workplane(obj=s)

def setup(p):
    m=p['mod']; L=p['arm']; A=p['arm_h']; rail=(p['rail']/2+p['rail_slack']); n=p['nplanet']
    S=p['sun']; P=p['planet']; R=S+2*P; pc=(S+P)*m/2
    assert (S+R)%n==0 and S%2==0 and P%2==0 and p['drive']%2==0
    t,D,ang=geometry(p,p['lens']); cr=p['case_r']; H=p['case_h']; B=p['bolt_circle']
    positions=[360*i/n for i in range(n)]; fixed=[pol(B,a+180/n) for a in positions]
    pins=[pol(pc,a) for a in positions]; W=p['wheel']; w0=p['wheel_z']; w1=w0+p['wheel_h']; w2=w1+p['cap_h']
    tr=p['track']; ch=p['channel_half']; slot=p['gap_half']; G=p['gear_z']; gh=p['gear_h']; out={}
    def put(name,s,color,flip=False):
        out[name]=dict(shape=s,color=color,print_rotate=[90 if flip else -90,0,t if not flip else -t])
    # The reference tooth points along the mesh line. The opposite gear presents a space.
    drills=[(p['pin_r'],*xy) for xy in pins]+[(p['port_r'],*pol(p['port_circle'],360*(i+.5)/p['ports'])) for i in range(p['ports'])]
    put('carrier100',gear(p,p['drive'],p['carrier_z'],p['carrier_h'],ang,p['ball_r'],drills=drills),BODY)
    for j,d in enumerate([p['lens']]+[x for x in p['spares'] if x!=p['lens']]):
        count=teeth(p,d); q=gear(p,count,p['carrier_z'],p['lens_width'],ang+180+180/count,d/2-p['bore_relief']/2)
        xy=pol(D,ang) if j==0 else pol((L+W)*(1 if j==1 else 1.78),t)
        put('tpu_%g'%d,mv(q,*xy),INK)
    put('stator60',gear(p,R,-H,H,180/R,rim=cr,drills=[(p['m3tap'],*xy) for xy in fixed]),ORANGE)
    put('sun20',bore(gear(p,S,G,gh),p,G,gh),ORANGE)
    for i,(a,xy) in enumerate(zip(positions,pins)):
        put('planet_%d'%(i+1),mv(gear(p,P,G,gh,a+180/P+S*a/P,p['planet_bore']),*xy),BLUE)
    # Bearing plate and sector share a single arm blank.
    sec=p['sector']; adj=p['adjust']; pm=p['pivot_mod']; cdist=pm*(sec+adj)/2+p['pivot_gap']
    arm=block(p['arm_w'],L,0,A,0,-L/2).union(cyl(cr,0,A))
    if p['finish']:
        arm=arm.edges('|Z').fillet(p['post_round']*2).faces('>Z').edges().chamfer(p['edge'])
    arm=arm.union(mv(gear(p,sec,0,A,module=pm),0,-L))
    arm=arm.cut(cyl(p['ball_r'],-1,A+2)).cut(cyl(p['pivot_r']+p['pivot_slack'],-1,A+2,0,-L))
    sr=p['slot_r']; sw=p['sweep']; u=p['m4hole']
    path=rot(arc(sr-u,sr+u,sw,-1,A+2),90)
    for a in [90-sw,90+sw]:path=path.union(cyl(u,-1,A+2,*pol(sr,a)))
    arm=arm.cut(mv(path,0,-L)); win=p['arm_window']
    arm=arm.cut(cq.Workplane('XY',origin=(0,-L/2-p['window_offset'],-1)).slot2D(win,p['arm_w']*.42,90).extrude(A+2))
    for x,y in fixed:
        arm=arm.cut(cyl(p['pin_hole'],-1,A+2,x,y)).cut(cyl(p['head'],A-p['head_h'],p['head_h']+1,x,y))
    y0=p['post_y']; pitch=p['post_pitch']; post=block(p['post_w'],p['post_l'],A,w2+p['bridge_gap']+p['bridge_h']-A,0,y0)
    for x in [-pitch/2,pitch/2]:
        arm=arm.cut(cyl(p['pin_hole'],-1,A+2,x,y0))
        arm=arm.cut(cyl(p['head'],-1,p['head_h']+1,x,y0))
        post=post.cut(cyl(p['m3tap'],A-1,p['clamp_h'],x,y0))
    bridge=rot(arc(p['finger_inner'],-y0,p['finger_angle'],w2+p['bridge_gap'],p['bridge_h']),-90)
    if p['finish']:
        post=post.edges('|Z').fillet(p['post_round'])
        tip=p['finger_inner']; span=tip*tan(radians(p['finger_angle']))
        point=cq.Workplane('XY',origin=(0,0,w2+p['bridge_gap'])).polyline([(-span,-tip),(0,p['point']-tip),(span,-tip),(0,-tip-p['point'])]).close().extrude(p['bridge_h'])
        bridge=bridge.union(point)
    put('index',post.union(bridge),ORANGE,True);put('arm',arm,BODY)
    # Split quick clamp. Machined flats for an M4 lever and hex nut.
    base=-p['shim']-p['clamp_h']; J=p['jaw_x']; r=p['clamp_r']; yy=p['jaw_y']; f=p['clamp_flat']
    clamp=cyl(r,base,p['clamp_h']).union(block(cdist,r*.85,base,p['clamp_h'],cdist/2)).union(cyl(r*.425,base,p['clamp_h'],cdist))
    for side in [-1,1]:clamp=clamp.cut(block(2*r,2*r,base-1,p['clamp_h']+2,(J+r)*side,-r-f))
    # Keep the split clamp datum flat along both jaw reliefs.
    clamp=clamp.union(cyl(p['pivot_r'],-p['shim'],p['journal_h']+p['shim']))
    clamp=clamp.cut(cyl(rail,base-1,A-base+2)).cut(block(p['split'],2*r,base-1,A-base+2,0,-r))
    clamp=clamp.cut(cq.Workplane('YZ',origin=(-r,yy,base+p['clamp_h']/2)).circle(u).extrude(2*r))
    for x,y in [(0,sr),(cdist,0)]:clamp=clamp.cut(cyl(p['m4tap'],base-1,p['clamp_h']+2,x,y))
    put('rail_clamp',mv(clamp,0,-L),BODY)
    cog=gear(p,adj,0,p['adjust_h'],180/adj,u,module=pm)
    def thumb(r,z,h):
        count=p['thumb_lobes']
        path=[pol(r-p['knurl']*(1-cos(i*pi/4))/2,360*i/(8*count)) for i in range(8*count)]
        return cq.Workplane('XY',origin=(0,0,z)).polyline(path).close().circle(u).extrude(h)
    cog=cog.union(thumb(p['knob_r'],p['adjust_h'],p['knob_h']))
    ztop=A+p['washer']+p['thumb_h']
    lock=thumb(p['thumb_r'],A+p['washer'],p['thumb_h']).cut(cq.Workplane('XY',origin=(0,0,ztop-p['hex_h'])).polygon(6,p['hex_af']/cos(pi/6)).extrude(p['hex_h']+1))
    put('lock',mv(lock,0,sr-L),ORANGE)
    put('trim',mv(cog,cdist,-L),BLUE)
    # The two glued lips close the shoe race without a break in the track.
    def grip(z,h,b=0):
        wave=[pol(W-p['scallop']*(1-cos(i*pi/4))/2,360*i/(8*p['lobes'])) for i in range(8*p['lobes'])]
        s=cq.Workplane('XY',origin=(0,0,z)).polyline(wave).close()
        return (s.circle(b) if b else s).extrude(h)
    wh=bore(grip(w0,p['wheel_h']),p,w0,p['wheel_h'])
    wh=wh.cut(cyl(tr+ch,w1-p['channel_depth'],p['channel_depth']+1,b=tr-ch))
    lip=grip(w1,p['cap_h'],tr+slot)
    if p['finish']:
        lip=lip.faces('>Z').edges().chamfer(p['rim_chamfer'])
        wh=wh.faces('<Z').edges().chamfer(p['rim_chamfer'])
    put('wheel',wh,DARK);put('bezel',lip,INK)
    dial=cyl(tr-slot,w1,p['cap_h'],b=p['dial_hole']);lines=[]
    for k in range(p['marks']):
        length=p['minor'] if k%5 else p['major']
        lines.append(rot(block(length,p['line'],w2-p['etch'],p['etch']+1,tr-slot-length/2-.65),360*k/p['marks']).val())
    dial=dial.cut(cq.Compound.makeCompound(lines)); put('dial',dial,ICE)
    for key,a,c in [('A',p['stop_a'],ORANGE),('B',p['stop_b'],BLUE)]:
        sh=arc(tr-p['shoe_half'],tr+p['shoe_half'],p['pad_angle'],w1-p['shoe_h'],p['shoe_h']).cut(cyl(p['m3tap'],w1-p['shoe_h']-1,p['shoe_h']+2,tr))
        pad=arc(tr-p['pad_half'],tr+p['pad_half'],p['pad_angle'],w2,p['pad_h']).cut(cyl(p['pin_hole'],w2-1,p['pad_h']+2,tr))
        if p['finish']:pad=pad.edges('|Z').fillet(p['post_round']).faces('>Z').edges().chamfer(p['edge'])
        put('shoe_'+key,rot(sh,a),INK);put('stop_'+key,rot(pad,a),c)
    return out

def world(s,t):return rot(s,-t).rotate(O,(1,0,0),90)
def build(p):
    out=setup(p); t=geometry(p,p['lens'])[0]
    for value in out.values():value['shape']=world(value['shape'],t)
    return out
