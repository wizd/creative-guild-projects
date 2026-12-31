"""PocketBrew | Creative Guild | MIT. Units mm. Z up, front at -Y."""
from math import sin, cos, pi, radians, degrees, atan2, sqrt
import cadquery as cq

PARAMS = dict(folded=False, accessories=True,
    stand_d=118., height=128., pack_d=110., pack_h=20., tray_h=10.8,
    floor=1.8, tray_inner=45., throat=30., band_inner=44., inner_w=7.5,
    ribs=16, sweep=14., rib_angle=7.6, cone_angle=60.,
    leg_r=52.7, leaf=3.8, hinge_gap=.4, lock_pitch=10., end_r=5.,
    row_pitch=13.4, key_r=50.1, head_w=6.4, stem_w=3.4, head_h=2.8, stem_h=3.2,
    fit=.28, turn=16., shoulder=3., pilot=2.5, pivot_bore=3.6, countersink=6.5,
    window_w=4.8, window_l=29., window_z=31.5, foot_inset=6.1,
    magnet_r=49.35, magnet_d=6.35, magnet_depth=2.25,
    folio_r=136., folio_margin=9., case_h=16., case_wall=2., lid_h=3.8,
    ear_r=5.45, ear_shift=3.4, vents=11, vent_span=62., vent_r=98., vent_w=3.2, vent_l=37.,
    case_x=172., case_y=-75., scoop_x=100., scoop_y=-105., scoop_r=17.5,
    scoop_wall=2., scoop_depth=15.79, handle_len=124., handle_w=16., handle_t=4.,
    jaw_gap=.48, jaw_mouth=5., jaw_start=53., jaw_flare=10., lanyard_d=6.,
    edge=.8, bevel=.35, thumb=11., grip_r=1.65, grip_bite=.95, grip_n=7, grip_step=5.,
    brand_size=1., brand_y=47., mark_depth=.55, bowl_fillet=3., cap_round=2.2)
PINE='#174B48'; SAGE='#80B8A2'; CLAY='#EC733F'; OAT='#F1CFA1'
Z=(0,0,1); Y=(0,1,0); X=(1,0,0); O=(0,0,0)

def spin(s,a): return s.rotate(O,Z,a)
def cylinder(r,h,z=0,x=0,y=0): return cq.Solid.makeCylinder(r,h,(x,y,z))
def ring(r,R,z,h): return cylinder(R,h,z).cut(cylinder(r,h+2,z-1))
def block(x0,x1,y0,y1,z0,z1): return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,(x0,y0,z0))
def xy(r,a): return r*cos(radians(a)), r*sin(radians(a))

def sector(r,border):
    a=r/sqrt(2); b=border/sqrt(2)
    return (cq.Workplane('XY').moveTo(-b,-b).threePointArc((0,-border),(b,-b))
      .lineTo(a+b,a-b).threePointArc((a+border,a),(a+b,a+b))
      .threePointArc((0,r+border),(-a-b,a+b)).threePointArc((-a-border,a),(-a-b,a-b)).close())

def arcbox(r0,r1,a,b,z,d):
    def arc(w,r,u,v): return w.threePointArc(xy(r,(u+v)/2),xy(r,v))
    w=cq.Workplane('XY',origin=(0,0,z)).moveTo(*xy(r0,a)).lineTo(*xy(r1,a))
    w=arc(w,r1,a,b).lineTo(*xy(r0,b))
    return arc(w,r0,b,a).close().extrude(d).val()

def track(p):
    # Socket on +Y side of a radial reference, extending from z=0 up into the ring.
    r,c,sw,hw,s,d=[p[k] for k in ('key_r','fit','stem_w','head_w','stem_h','head_h')]
    g=p['hinge_gap']/2; t=p['turn']
    a=degrees(atan2(g-c,r+hw/2)); b=degrees(atan2(g+p['leaf']+c,r-hw/2))
    def channel(w,start,hh,z):
        return arcbox(r-w/2-c,sqrt((r+w/2)**2+(g+p["leaf"])**2)+c,start,b+t,z,hh)
    return channel(hw,t+a,s+d+c+1,-1).fuse(channel(sw,a,s+1,-1),channel(hw,a,d+2*c,s-c)).clean()

def seat(p):
    r=p['throat']; R=p['band_inner']; h=p['pack_h']-p['tray_h']; w=p['inner_w']
    slope=sin(radians(p['cone_angle']/2))/cos(radians(p['cone_angle']/2))
    rim=cylinder(r+w,h).cut(cq.Solid.makeCone(r,r+h*slope,h))
    # Two circular arcs give each rib a gradually increasing lead.
    def point(j,sign):
        rad=r+w-.5+j*(R-r-w+1)
        a=p['sweep']*j*(.78+.22*j)+sign*p['rib_angle']/2
        return xy(rad,a)
    web=(cq.Workplane('XY').moveTo(*point(0,-1)).threePointArc(point(.5,-1),point(1,-1))
         .lineTo(*point(1,1)).threePointArc(point(.5,1),point(0,1)).close().extrude(h).val())
    return rim.fuse(*[spin(web,i*360/p['ribs']) for i in range(p['ribs'])])

def badge(p,z,y=0):
    # Trail mark: twin ridges, a rising sun, and two cuts for water.
    f=p['brand_size']; d=p['mark_depth']+1
    def prism(points):
        return cq.Workplane('XY',origin=(0,y,z)).polyline([(x*f,a*f) for x,a in points]).close().extrude(d).val()
    return [prism([(-17,-4),(-6,9),(1,1),(6,6),(17,-4),(12,-4),(6,1),(1,-4),(-6,4),(-12,-4)]),
            cylinder(2.8*f,d,z,2*f,y+9*f),
            prism([(-12,-6),(12,-6),(9,-8.5),(-9,-8.5)]),
            prism([(-6,-10.5),(6,-10.5),(3,-13),(-3,-13)])]

def soften(s,sel,r):
    return cq.Workplane(obj=s).edges(sel).fillet(r).val()

def rounds(p):
    R=p['pack_d']/2; t=p['tray_h']; h=p['pack_h']-t
    tray=soften(cylinder(R,t),'>Z or <Z',p['edge']).cut(cylinder(p['tray_inner'],t,p['floor']))
    tray=tray.cut(*[q.mirror('XZ') for q in badge(p,-1)])
    crown=ring(p['band_inner'],R,0,h)
    crown=soften(crown,cq.selectors.RadiusNthSelector(-1),p['edge'])
    grip=cylinder(p['grip_r'],max(h,t)+2,-1,R+p['grip_r']-p['grip_bite'])
    flutes=[spin(grip,a+(i-(p['grip_n']-1)/2)*p['grip_step']) for a in range(60,360,120) for i in range(p['grip_n'])]
    key=track(p); magnet=cylinder(p['magnet_d']/2,p['magnet_depth']+1,-1,p['magnet_r'])
    cuts=[spin(key,i) for i in range(0,360,120)]+[spin(magnet,i) for i in range(60,360,120)]
    tray=tray.cut(*flutes,*[c.rotate(O,X,180).translate((0,0,t)) for c in cuts]).clean()
    crown=crown.cut(*cuts,*flutes).fuse(seat(p)).clean()
    return tray,crown

def blade(p,top):
    L=(p['height']-p['pack_h'])/2; g=p['hinge_gap']/2; e=g+p['leaf']
    r=p['leg_r']; lo=r-p['foot_inset']; hi=sqrt((p['stand_d']/2)**2-(e-p['bevel'])**2)
    a=p['lock_pitch'] if top else 0; u=p['end_r']; k=p['key_r']; t=p['leaf']
    def rod(x,z,rad): return cq.Solid.makeCylinder(rad,t+2,(x,g-1,z),Y)
    # Work in XZ so both halves print flat on their inner face.
    b=p['shoulder']; w=p['stem_w']/2; v=p['head_w']/2; l=L+p['stem_h']
    path=(cq.Workplane('XZ',origin=(0,e,0)).moveTo(r-u,-a).threePointArc((r,-a-u),(r+u,-a))
          .lineTo(r+u,L-2*b).lineTo(hi,L-b).lineTo(hi,L).lineTo(k+w,L).lineTo(k+w,l)
          .lineTo(k+v,l).lineTo(k+v,l+p['head_h']).lineTo(k-v,l+p['head_h']).lineTo(k-v,l)
          .lineTo(k-w,l).lineTo(k-w,L).lineTo(lo,L).lineTo(lo,L-b).lineTo(r-u,L-2*b).close())
    s=path.extrude(t).val()
    s=cq.Workplane(obj=s).faces('>Y').edges().chamfer(p['bevel']).val()
    holes=[]
    if top:
        d=(p['countersink']-p['pivot_bore'])/2
        for j in [-1,0,1]:
            z=j*a
            holes.extend([rod(r,z,p['pivot_bore']/2),cq.Solid.makeCone(p['pivot_bore']/2,p['countersink']/2+.1,d+.1,(r,e-d,z),Y)])
    else:
        holes=[rod(r,z,p['pilot']/2) for z in (0,p['lock_pitch'])]
    window=(cq.Workplane('XZ',origin=(r,e+1,p['window_z'])).slot2D(p['window_l'],p['window_w'],90).extrude(t+2).val())
    s=s.cut(*holes,window).clean()
    return s if top else s.rotate(O,X,180)


def extras(p):
    r,b,w,H,h=[p[k] for k in ('folio_r','folio_margin','case_wall','case_h','lid_h')]
    base=soften(sector(r,b).extrude(H).val(),'<Z',p['edge']).cut(sector(r,b-w).extrude(H).val().translate((0,0,w)))
    lid=soften(sector(r,b).extrude(h).val(),'>Z',p['edge']).translate((0,0,H))
    notch=cq.Solid.makeCylinder(p['thumb'],b*2,(0,r-b,H),Y)
    base=base.cut(notch)
    lid=lid.cut(*badge(p,H+h-p['mark_depth'],p['brand_y']))
    m=p['magnet_depth']; sites=[(0,-p['ear_shift'])]+[xy(r+p['ear_shift'],a) for a in (45,135)]
    for x,y in sites:
        base=base.fuse(cylinder(p['ear_r'],H,x=x,y=y)).clean()
        base=base.cut(cylinder(p['magnet_d']/2,m+1,H-m,x,y))
        lid=lid.cut(cylinder(p['magnet_d']/2,m+1,H-1,x,y))
    vents=[]
    for j in range(p['vents']):
        f=j/(p['vents']-1)-.5
        length=p['vent_l']*(1-f*f)
        slot=cq.Workplane('XY',origin=(0,p['vent_r'],H-1)).slot2D(length,p['vent_w'],90).extrude(h+2).val()
        vents.append(spin(slot,f*p['vent_span']))
    lid=lid.cut(*vents)
    R=p['scoop_r']+p['scoop_wall']; W=p['handle_w']/2; L=p['handle_len']; t=p['handle_t']
    cup=soften(cylinder(R,p['scoop_depth']+p['scoop_wall']),'<Z',p['bowl_fillet'])
    handle=soften(block(R-W,L,-W,W,0,t),'|Z',p['cap_round'])
    spoon=cup.fuse(handle).clean().cut(soften(cylinder(p['scoop_r'],p['scoop_depth']+1,p['scoop_wall']),'<Z',p['bowl_fillet']))
    a=p['jaw_gap']/2; b=p['jaw_mouth']/2; x=p['jaw_start']; l=L-p['jaw_flare']
    slit=(cq.Workplane('XY',origin=(0,0,-1)).polyline([(x,-a),(l,-a),(L+1,-b),(L+1,b),(l,a),(x,a)]).close().extrude(t+2).val())
    spoon=spoon.cut(slit,cylinder(p['lanyard_d']/2,t+2,-1,x)).clean()
    spoon=cq.Workplane(obj=spoon).faces('>Z').edges().fillet(p['edge']).val()
    pos=(p['case_x'],p['case_y'],0)
    return {'folio':dict(shape=base.translate(pos),color=PINE),
            'fan_lid':dict(shape=lid.translate(pos),color=SAGE,print_rotate=[180,0,0]),
            'dose_clip':dict(shape=spoon.translate((p['scoop_x'],p['scoop_y'],0)),color=CLAY)}

def build(p):
    assert p['tray_h']-p['floor'] >= 2*p['leaf']+p['hinge_gap']+2*p['fit'], 'Increase tray depth'
    assert p['pack_h']-p['tray_h'] >= p['head_h']+p['stem_h']+p['fit']+1.2, 'Thin track roof'
    assert p['key_r']-p['head_w']/2-p['fit'] >= p['tray_inner']+1.2, 'Thin inside wall'
    folded=p['folded']; tray,crown=rounds(p); H=p['height']; T=p['tray_h']; h=p['pack_h']-T
    if folded:
        crown=crown.rotate(O,X,180).translate((0,0,h))
        tray=tray.rotate(O,X,180).translate((0,0,p['pack_h']))
    else: crown=crown.translate((0,0,H-h))
    pieces={'basin':dict(shape=tray,color=PINE,print_rotate=[180 if folded else 0,0,0]),
            'crown':dict(shape=crown,color=PINE,print_rotate=[0 if folded else 180,0,0])}
    r=p['leg_r']; z=T+(H-p['pack_h'])/2; axis=(r,0,0)
    for top in [True,False]:
        s=blade(p,top)
        for i,a in enumerate(range(0,360,120)):
            if folded:
                q=s if top else s.rotate(axis,(r,1,0),180)
                dx=((H-p['pack_h'])/2+p['stem_h']+p['head_h']-p['lock_pitch']-p['end_r'])/2
                q=spin(q.translate((-r,0,0)).rotate(O,X,90),90)
                q=q.translate((-dx,(i-1)*p['row_pitch'],(h+p['pack_h']-p['floor'])/2))
                rot=[0 if top else 180,0,0]
            else:
                q=spin(s.translate((0,0,z)),a)
                rot=cq_rotation(a,top)
            pieces[('upper' if top else 'lower')+str(i+1)]=dict(shape=q,color=SAGE if top else CLAY,print_rotate=rot)
    if p['accessories']: pieces.update(extras(p))
    return pieces

def cq_rotation(azimuth,top):
    from scipy.spatial.transform import Rotation
    return (Rotation.from_euler('x',90 if top else -90,degrees=True)*Rotation.from_euler('z',-azimuth,degrees=True)).as_euler('xyz',degrees=True).tolist()
