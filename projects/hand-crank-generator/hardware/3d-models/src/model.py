"""Creative Guild 06 • Dynamo | MIT.  X right, -Y operator, Z up. All lengths mm.
Use cad run model.py --out build. The hardware preview is kept separate from the print set.
"""
import cadquery as cq
import math as m
PARAMS = dict(module=1.5, driven=12, driver=72, pressure=25., backlash=.25, tip=1.32, dedendum=1.8,
    height=75., width=220., depth=84., base_h=6., base_x=-16., side_t=5.6, inside=18., seat=1.4,
    top=142., xmin=-121., xmax=88., face=6.6, layer=4.5, reach=57., hinge=31., lock=12.,
    console=55., deck_w=58., deck_d=36., deck_h=4., crank_t=9.8, crank_face=-25.6, lever_t=8.,
    grip_r=8., grip_len=30., motor_d=24.4, motor_y=11., cage_len=8., pinion_id=1.95,
    flat_motor_d=20.4, flat_motor_h=15.4, fit=.2, slide=.22, pilot=2.5, thru=3.4, cb=6.6, cb_h=2.6,
    shaft=11., flat=4., journal=8., head=8., shaft_gap=.55, hub=6.95, pin_end=-8.35,
    feet=[-90,-35,25,74], ties=[[-91,135],[16,135]], led=5.3, terminal=15., deck_fix=23.,
    cage_r=16., ear=18.5, screw_r=4.6, roller_axle=4., roller_head=6.6, flange=2.8,
    arm_r=9.5, lever_r=8.8, post_r=5.4, seat_gap=.2, shaft_cap=3., pin_cap=2.6,
    spoke_count=6, web_angle=22., rim=6.4, boss=14., spoke_fillet=3., corner=9.,
    nose=9., nose_flat=3., idler_depth=3.25, idler_recess=5.4, tooth_samples=9, window=5., angle=125., relief=1.5, head_depth=3.1,
    edge=.55, inscribe=True, legend_size=6.2, legend_depth=.65, flutes=10, groove=.85, vent_width=10., vent_length=42., vent_step=50.,
    bore_depth=14., roller_round=1.1, axle_recess=6.4, slot_corner=.45, top_round=4.,
    ball=1.4, pilot_depth=10., legend_y=-29., cup_bore=7., deck_mark=10.,
    labels=[[-58,'CREATIVE GUILD'],[6,'06'],[65,'36x  DYNAMO']], dividers=[-14,26],
    window_pts=[[[-113,16],[-89,16],[-74,75],[-86,132],[-99,132],[-113,117]],
        [[-78,16],[9,16],[-11,75],[3,132],[-76,132],[-52,75]],
        [[20,16],[78,16],[78,51],[48,51],[39,75],[48,99],[78,99],[78,132],[15,132],[11,75]]],
    corner_clip=24., relief_w=2., relief_len=11., relief_angle=-25.)
INK='#20374C'; SEA='#09ADA4'; SUN='#FFB227'; SKY='#9BD9E6'; RED='#FA563B'; IVORY='#FFE7B3'
XY=cq.Workplane

def box(x,y,z,w,d,h,r=0,axis='Z'):
    s=XY('XY').box(w,d,h)
    if r: s=s.edges('|'+axis).fillet(r)
    return s.translate((x,y,z))

def cy(x,z,y0,y1,r): return XY('XZ',origin=(x,y1,z)).circle(r).extrude(y1-y0)
def cz(x,y,z0,z1,r): return XY('XY',origin=(x,y,z0)).circle(r).extrude(z1-z0)
def cx(y,z,x0,x1,r): return XY('YZ',origin=(x0,y,z)).circle(r).extrude(x1-x0)
def pack(s,c,rx=0): return dict(shape=s,color=c,print_rotate=[rx,0,0])

def teeth(p,n,phase):
    """Circular tooth thickness at pitch is pi*m/2 - total backlash/2.
    Involute roll parameter t=tan(alpha); short radial relief below base circle.
    """
    pitch=n*p['module']/2; root=pitch-p['dedendum']; tip=pitch+p['tip']
    alpha=m.radians(p['pressure']); base=pitch*m.cos(alpha)
    inv=m.tan(alpha)-alpha; half=(m.pi*p['module']-p['backlash'])/(4*pitch)
    t0=m.sqrt(max(0,(root/base)**2-1)); t1=m.sqrt((tip/base)**2-1)
    flank=[]; count=p['tooth_samples']
    for i in range(count+1):
        t=t0+(t1-t0)*i/count
        flank.append((base*m.hypot(1,t),half+inv-t+m.atan(t)))
    if root<base: flank.insert(0,(root,flank[0][1]))
    pts=[]
    for j in range(n):
        th=(j+phase)*2*m.pi/n
        seq=[(r,-w) for r,w in flank]+[(tip,0)]+flank[::-1]+[(root,m.pi/n)]
        pts.extend((r*m.cos(th+a),r*m.sin(th+a)) for r,a in seq)
    return pts

def Dshaft(p,x,h,y0,y1,clear=0,nose=False):
    r=p['nose' if nose else 'shaft']/2+clear; z=p['nose_flat' if nose else 'flat']+clear; w=m.sqrt(r*r-z*z)
    return XY('XZ',origin=(x,y1,h)).moveTo(-w,z).threePointArc((0,-r),(w,z)).close().extrude(y1-y0)

def gear(p,n,phase,x,h,y0,y1,hole=None,windows=False):
    outer=XY('XZ',origin=(x,y1,h)).polyline(teeth(p,n,phase)).close().val(); inn=[]
    if hole is not None: inn.append(XY('XZ',origin=(x,y1,h)).circle(hole).val())
    if windows:
        ro=n*p['module']/2-p['dedendum']-p['rim']; ri=p['boss']; a=m.radians(p['web_angle']); s=m.sin(a); c=m.cos(a)
        cut=XY('XZ',origin=(x,y1,h)).moveTo(ri*c,-ri*s).lineTo(ro*c,-ro*s).threePointArc((ro,0),(ro*c,ro*s)).lineTo(ri*c,ri*s).threePointArc((ri,0),(ri*c,-ri*s)).close().val()
        cut=cut.fillet2D(p['spoke_fillet'],cut.Vertices()); N=p['spoke_count']
        for i in range(N): inn.append(cut.rotate((x,0,h),(x,1,h),(i+.5)*360/N))
    return XY('XY').newObject([cq.Solid.extrudeLinear(outer,inn,(0,y0-y1,0))])

def transmission(p,D,L,h,a,b):
    k=p['layer']; f=p['face']/2; B=p['driver']; S=p['driven']; R=p['journal']/2; clr=p['slide']; tap=p['pilot']/2
    w=gear(p,B,0,-L,h,-k-f,-k+f,windows=True)
    w=w.union(cy(-L,h,-k,a-p['shaft_gap'],p['hub'])).cut(Dshaft(p,-L,h,-a-1,a+1,p['fit']))
    D['wheel']=pack(w,SUN,90)
    c=gear(p,B,0,0,h,k-f,k+f,R+clr,True).union(gear(p,S,.5,0,h,p['pin_end'],k-f,R+clr))
    D['cluster']=pack(c,SEA,-90)
    D['pinion']=pack(gear(p,S,.5,L,h,k-f,k+f,p['pinion_id']/2),RED,90)
    y=p['crank_face']+p['head_depth']+.4
    u=p['crank_face']+p['crank_t']
    s=Dshaft(p,-L,h,y,u+.5,nose=True).union(Dshaft(p,-L,h,u,b+p['shaft_gap']+.5)).union(cy(-L,h,b+p['shaft_gap'],b+p['shaft_gap']+p['shaft_cap'],p['head']))
    D['drive_D']=pack(s,INK,-90) # rear cap on bed
    D['drive_D']['shape']=s.cut(cy(-L,h,y-1,y+p['bore_depth'],tap))
    end=-b+p['idler_depth']+.25
    s=cy(0,h,end,b+.5,R).union(cy(0,h,b,b+p['pin_cap'],p['head'])).cut(cy(0,h,end-1,end+p['bore_depth'],tap))
    D['idler_pin']=pack(s,INK,-90)
    for i,(x,z) in enumerate(p['ties']):
        D['tie_'+str(i+1)]=pack(cy(x,z,-a,a,p['post_r']).cut(cy(x,z,-a-1,a+1,tap)),INK,90)

def label(x,y,z,txt,size,p):
    return XY('XY',origin=(x,y,z-p['legend_depth'])).text(txt,size,p['legend_depth']+1,font='DejaVu Sans',kind='bold',combine=False)

def frame(p,D,L,h,a,b):
    t=p['side_t']; bh=p['base_h']; z0=bh-p['seat']; top=p['top']; gap=p['seat_gap']; X=p['base_x']; l=p['xmin']; r=p['xmax']; e=p['console']; tap=p['pilot']/2; thru=p['thru']/2
    deck=box(e,0,top+p['deck_h']/2,p['deck_w'],p['deck_d'],p['deck_h'],p['top_round']).faces('>Z').edges().chamfer(p['edge'])
    base=box(X,0,bh/2,p['width'],p['depth'],bh,p['corner']).faces('>Z').edges().chamfer(p['edge']*2)
    for i in [-1,1]:
        y=i*(a+t/2); front=i<0
        base=base.cut(box((l+r)/2,y,bh,r-l+gap*2,t+gap*2,p['seat']*2,p['slot_corner']))
        # Sides are identical blank profiles, with different bearings and motor openings.
        poly=[(l,z0),(r,z0),(r,top),(l+p['corner_clip'],top),(l,top-p['corner_clip'])]
        s=XY('XZ',origin=(0,y+t/2,0)).polyline(poly).close().extrude(t).edges('|Y and >Z').fillet(p['top_round'])
        windows=p['window_pts']
        for points in windows:
            cut=XY('XZ',origin=(0,b+2,0)).polyline(points).close().extrude(2*b+4).edges('|Y').fillet(p['window'])
            s=s.cut(cut)
        for x in p['feet']:
            base=base.cut(cz(x,y,-1,bh+1,thru)).cut(cz(x,y,-1,p['cb_h'],p['cb']/2))
            s=s.cut(cz(x,y,z0-1,z0+p['pilot_depth'],tap))
        for x in (e-p['deck_fix'],e+p['deck_fix']):
            deck=deck.cut(cz(x,y,top-1,top+p['deck_h']+1,thru)); s=s.cut(cz(x,y,top-p['pilot_depth'],top+1,tap))
        for x,z,rad in [(-L,h,p['shaft']/2+p['slide']),(0,h,p['journal']/2+p['fit']),*[(x,z,thru) for x,z in p['ties']]]:
            s=s.cut(cy(x,z,-b-1,b+1,rad))
        if front:
            s=s.cut(cy(0,h,-b-1,-b+p['idler_depth'],p['idler_recess']))
            s=s.cut(cy(L,h,-b-1,-a+1,p['cage_r']))
        else:
            s=s.cut(cy(L,h,a-1,b+1,p['cup_bore'])).cut(cy(L,h,p['motor_y'],b+1,p['motor_d']/2+p['fit']))
            for z in (h-p['ear'],h+p['ear']): s=s.cut(cy(L,z,a-1,b+1,tap))
        D['front' if front else 'rear']=pack(s,SKY,90*i)
    for x,rad in [(e,p['led']/2),(e-p['terminal'],thru),(e+p['terminal'],thru)]: deck=deck.cut(cz(x,0,top-1,top+p['deck_h']+1,rad))
    if p['inscribe']:
        for x,txt in [(e-p['terminal'],'+'),(e+p['terminal'],'-')]:
            deck=deck.cut(label(x,-p['deck_mark'],top+p['deck_h'],txt,p['legend_size']*1.4,p))
        for dx,txt in p['labels']:
            base=base.cut(label(X+dx,p['legend_y'],bh,txt,p['legend_size'],p))
        for dx in p['dividers']:
            x=X+dx
            base=base.cut(box(x,p['legend_y'],bh,p['relief_w'],p['relief_len'],2*p['legend_depth'],.8).rotate((x,p['legend_y'],0),(x,p['legend_y'],1),p['relief_angle']))
    for i in range(4):
        x=X+(i-1.5)*p['vent_step']; base=base.cut(box(x,-p['legend_y'],bh/2,p['vent_length'],p['vent_width'],bh+2,p['vent_width']/2-.05))
    D['deck']=pack(deck,INK); D['plinth']=pack(base,INK)

def motor(p,D,L,h,b):
    r=p['motor_d']/2; end=b+p['cage_len']; z1=h+p['ear']; z2=h-p['ear']; fit=p['fit']; R=p['cage_r']
    s=cy(L,h,b,end,R).cut(cy(L,h,b-1,end+1,r+fit))
    for z in (z1,z2):
        s=s.union(cy(L,z,b,end,p['screw_r'])).cut(cy(L,z,b-1,end+1,p['thru']/2))
    s=s.cut(cx((b+end)/2,h,L+r-1,L+R+1,p['pilot']/2))
    D['socket']=pack(s,INK,90)
    # Split reducer for the double-flat can. The open seam faces away from the set screw.
    inset=cy(L,h,p['motor_y']+.15,end-.1,r-.05)
    flat=cy(L,h,0,end+1,p['flat_motor_d']/2+fit).intersect(box(L,end/2,h,2*R,end+2,p['flat_motor_h']+2*fit))
    D['liner_130']=pack(inset.cut(flat).cut(box(L-r,end/2,h,r,end+2,p['relief'])),SUN,90)

def handle(p,D,L,h):
    j=-L+p['hinge']; g=-L+p['reach']; y=p['crank_face']; z=y-p['lever_t']; u=y+p['crank_t']; r=p['arm_r']; R=p['lever_r']; tap=p['pilot']/2; thru=p['thru']/2
    inner=box((j+p['lock']-L)/2,(u+y)/2,h,j+p['lock']+L+2*r,u-y,2*r,r-.1,'Y').faces('<Y').edges().chamfer(p['edge'])
    inner=inner.cut(Dshaft(p,-L,h,y-1,u+1,p['fit'],True)).cut(cy(-L,h,y-1,y+p['head_depth'],p['axle_recess']))
    outer=box((g+j)/2,(y+z)/2,h,g-j+2*R,y-z,2*R,R-.1,'Y').faces('<Y').edges().chamfer(p['edge'])
    for x in (j,j+p['lock'],j-p['lock']): inner=inner.cut(cy(x,h,y-1,u+1,tap))
    for x in (j,j+p['lock']): outer=outer.cut(cy(x,h,z-1,y+1,thru))
    outer=outer.cut(cy(g,h,z-1,y+1,tap)); D['crank']=pack(inner,INK,-90); D['lever']=pack(outer,RED,90)
    a=z-p['grip_len']-2*p['shaft_gap']; axle=p['roller_axle']; cap=a-p['flange']
    pin=cy(g,h,a-.5,z,axle).union(cy(g,h,cap,a,p['roller_head'])).cut(cy(g,h,cap-1,z+1,thru))
    D['grip_pin']=pack(pin,INK,90)
    radius=p['grip_r']; count=p['flutes']
    roller=cy(g,h,a+p['shaft_gap'],z-p['shaft_gap'],radius).edges().fillet(p['roller_round'])
    for n in range(count):
        ang=2*m.pi*n/count; rr=radius+p['groove']
        roller=roller.cut(cy(g+rr*m.cos(ang),h+rr*m.sin(ang),a-1,z+1,p['ball']))
    D['roller']=pack(roller.cut(cy(g,h,a-1,z+1,axle+p['slide'])),SUN,90)

def build(p):
    h=p['height']; a=p['inside']/2; b=a+p['side_t']; L=(p['driver']+p['driven'])*p['module']/2; D={}
    transmission(p,D,L,h,a,b); frame(p,D,L,h,a,b); motor(p,D,L,h,b); handle(p,D,L,h)
    # A whole number of input tooth pitches preserves both mesh phases.
    angle=round(p['angle']*p['driver']/360)*360/p['driver']
    for name in ['wheel','drive_D','crank','lever','grip_pin','roller']:
        part=D[name]; part['shape']=part['shape'].rotate((-L,0,h),(-L,1,h),angle)
        part['print_rotate'][2]=-angle*part['print_rotate'][0]/90
    return D
