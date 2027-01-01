"""DualCharge Rig | Creative Guild #97 | MIT | millimetres, Z up, front -Y."""
import cadquery as cq
from math import sqrt

PARAMS = dict(
    width=184., depth=202., rim=30., floor=3., wall=3., corner=23., deck=5.,
    drawer_w=126., drawer_d=51., drawer_clear=.40, bin_wall=2.4, grip=43.,
    ballast_depth=38., socket=6., foot=4., latch_w=14., latch_t=2.4, latch_bite=1.25,
    latch_drop=19., latch_y=57., exit_w=14., exit_pitch=108.,
    mast_w=54., mast_d=36., mast_y=28., mast_r=5., tube=4., split=165., top=300.,
    tenon=31., tongue_wall=3., port_w=19., port_h=24., tunnel_w=32.,
    low=98., pitch=111., collar=7., fit=.32, sleeve_bottom=-18., sleeve_top=13.,
    pin_d=11., pin_h=8., pin_flex=26., pin_t=2.6, pin_bite=1.35, pin_fit=.24, pin_y=6.,
    arm_pitch=98., arm_w=24., nose=-119., bridge_y=-20., bridge_z=-18., shelf=-3.,
    lip_z=-20., valley_z=-37., valley_y=-94., heel_y=-9., heel_z=-6., lip_r=6.,
    guide_y=-10., peg_w=16., peg_d=8., head_d=10., nose_d=7.4, head_fit=.22,
    head_z=25., head_angle=24., head_shift=0., upper_dz=0., upper_dy=0., upper_da=0., head_len=14., head_wall=3.88,
    saddle_r=45., saddle_span=80., saddle_front=55., saddle_depth=54., crown=329.,
    saddle_skin=10., cap_bottom=274., cap_roof=303., neck_w=32., neck_d=32.,
    vent_pitch=8., vent_count=8, vent_len=24., vent_w=3.6, arm_round=2.0, bevel=1.2,
    rib_end=24., bridge_back=1., grip_h=8., grip_projection=10.,
    tie_w=4., tie_h=3., tie_drop=13., guide_lip=2., peg_hook=1.1, peg_arm=2.5,
    port_sill=6., exit_h=13., collar_base=9., pillar_flute=11., arm_skin=11.,
    rib_root=26., rib_tip=34., rib_y=5., rib_margin=1., bridge_r=6.,
    strap_throat=.89, lock_head=4., lock_shoulder=3., lock_tip=5.,
    latch_hook_h=4., drawer_mark_pitch=6., drawer_mark_angle=26., vent_angle=22.,
    cap_slot_pitch=8., cap_slot_angle=25., cap_slot_h=14., cap_slot_w=4.,
    dark='#253042', white='#E1E6E8', accent='#FF602D', slate='#485970')


def box(w,d,z0,z1,x=0,y=0,r=0):
    s=cq.Workplane('XY').box(w,d,z1-z0,centered=(True,True,False))
    if r: s=s.edges('|Z').fillet(r)
    return s.translate((x,y,z0))


def mast(p,a,b,offset=0):
    return box(p['mast_w']+2*offset,p['mast_d']+2*offset,a,b,0,p['mast_y'],max(1,p['mast_r']+offset))


def base(p):
    w,d,h,b,r,s,c=p['width'],p['depth'],p['rim'],p['floor'],p['corner'],p['wall'],p['fit']
    case=box(w,d,0,h,r=r).edges('<Z').chamfer(1.6).edges('>Z').chamfer(.65).cut(box(w-2*s,d-2*s,b,h+1,r=r-s))
    lid=box(w,d,h,h+p['deck'],r=r).edges('>Z').chamfer(1.6).edges('<Z').chamfer(.65).cut(mast(p,h-1,h+p['deck']+1,c))
    # Mast foot is captured under the lid. Cable gate faces the distribution bay.
    ring=mast(p,b,h-p['foot'],p['socket']).cut(mast(p,b-1,h,c))
    gate=box(p['tunnel_w'],p['mast_d'],b-1,h-p['foot']-2,0,p['mast_y']+p['mast_d']/2+1)
    case=case.union(ring.cut(gate))
    # Four side hooks. Vertical insertion flexes them toward the centre.
    x=w/2-s-c; z=h-p['latch_drop']; t=p['latch_t']; l=p['latch_w']; bite=p['latch_bite']
    tab=(cq.Workplane('XZ').polyline([(x-t,h+1),(x,h+1),(x,z),(x+bite+c,z),
        (x+bite+c,z-1),(x,z-p['latch_hook_h']),(x-t,z-p['latch_hook_h'])]).close().extrude(l/2,both=True))
    for side in (-1,1):
        for y in (-p['latch_y'],p['latch_y']):
            case=case.cut(box(3*s,l+2*c,z-p['latch_hook_h']-c,z+c,side*(w-s)/2,y))
            lid=lid.union((tab if side>0 else tab.mirror('YZ')).translate((0,y,0)))
        case=case.cut(box(p['exit_w'],3*s,h-p['exit_h'],h+1,side*p['exit_pitch']/2,d/2))
    # Mirrored staggered ventilation slots above the low-voltage compartment.
    for side in (-1,1):
        for i in range(p['vent_count']):
            slot=box(p['vent_w'],p['vent_len']-i,h-1,h+p['deck']+1,r=p['vent_w']/2-.05)
            lid=lid.cut(slot.rotate((0,0,0),(0,0,1),side*p['vent_angle']).translate((side*(10+i*p['vent_pitch']),d/2-25,0)))
    # Drawer runs directly on the floor. A full-height separator isolates the ballast.
    dw,dd,g=p['drawer_w'],p['drawer_d'],p['drawer_clear']; y0=-d/2; y1=y0+dd+g
    case=case.cut(box(dw+2*g,3*s,b,h+1,0,y0))
    for side in (-1,1):
        case=case.union(box(s,dd+s,b,h,side*(dw/2+g+s/2),y0+(dd+s)/2))
    length=p['ballast_depth']; span=dw+2*(s+g)
    for y in (y1+s/2,y1+1.5*s+length): case=case.union(box(span,s,b,h,0,y))
    for x in (0,-(span-s)/2,(span-s)/2): case=case.union(box(s,length,b,h,x,y1+s+length/2))
    k=p['bin_wall']; tray=box(dw,dd,b,h-g,0,y0+dd/2,2).edges('>Z or <Z').chamfer(.65)
    pitch=(dw-k)/4
    for i in range(4): tray=tray.cut(box(pitch-k,dd-2*k,b+k,h, (i-1.5)*pitch,y0+dd/2,3))
    reach=p['grip_projection']; top=b+reach+p['grip_h']
    handle=box(p['grip'],reach+2,b+1,top,0,y0-reach/2+1,3).edges('>Z').fillet(1)
    wedge=(cq.Workplane('YZ').polyline([(y0,b),(y0-reach-1,b+reach+1),(y0-reach-1,b-1),(y0,b-1)])
           .close().extrude(dw,both=True))
    handle=handle.cut(wedge)
    for side in (-1,1):
        for i in range(3):
            detail=box(3,2,-6,6).rotate((0,0,0),(0,1,0),side*p['drawer_mark_angle']).translate((side*(dw/2-23+p['drawer_mark_pitch']*i),y0-.3,b+13))
            tray=tray.cut(detail)
    return case,lid,tray.union(handle)


def key(p,width):
    # Flat split cotter. The far barb springs behind the mating wall.
    d,h,c=p['pin_d'],p['pin_h'],p['pin_fit']; x=width/2+c; a=d/2
    u=x-p['pin_flex']; v=a+p['pin_bite']+c; t=p['pin_t']
    head,shoulder,tip=p['lock_head'],p['lock_shoulder'],p['lock_tip']
    line=[(-x-head,-a-shoulder),(-x,-a-shoulder),(-x,-a),(x+tip-1,-a),(x+tip,-a+1),
          (x+tip,-a+t),(u,-a+t),(u,a-t),(x+tip,a-t),(x+tip,a),(x+1,v),
          (x,v),(x,a),(-x,a),(-x,a+shoulder),(-x-head,a+shoulder)]
    return cq.Workplane('XY').polyline(line).close().extrude(h/2,both=True).edges('|Z').fillet(.55)


def through(p):
    c=p['pin_fit']; h=p['pin_h']/2+c
    return box(p['width'],p['pin_d']+2*c,-h,h,0,p['mast_y']+p['pin_y'])


def columns(p):
    a,b,c=p['floor'],p['split'],p['fit']; r=p['rim']; w=p['tube']; u=p['tenon']
    base=mast(p,a,b).union(mast(p,r-p['foot'],r,p['socket'])).cut(mast(p,a-1,b+1,-w))
    base=base.cut(box(p['tunnel_w'],p['mast_d'],a-1,r-p['foot']-2,0,p['mast_y']+p['mast_d']/2+1))
    ext=mast(p,b,p['top']).cut(mast(p,b-1,p['top']+1,-w))
    spigot=mast(p,b-u,b+p['tongue_wall'],-w-c).cut(mast(p,b-u-1,b+p['tongue_wall']+1,-w-c-p['tongue_wall']))
    flange=mast(p,b,b+p['tongue_wall']).cut(mast(p,b-1,b+p['tongue_wall']+1,-w-c-p['tongue_wall']))
    ext=ext.union(flange).union(spigot)
    pin=through(p); join=pin.translate((0,0,b-u/2))
    def drill(part,z):
        port=box(p['port_w'],3*w,z+p['port_sill'],z+p['port_sill']+p['port_h'],0,p['mast_y']-p['mast_d']/2)
        return part.cut(pin.translate((0,0,z))).cut(port)
    base=drill(base.cut(join),p['low'])
    ext=drill(ext.cut(join),p['low']+p['pitch']).cut(pin.translate((0,0,(p['cap_bottom']+p['top'])/2)))
    # Shallow flutes leave a continuous wall behind them.
    for side in (-1,1):
        for obj,z1,z2 in [('lower',r+p['deck']+6,p['low']+p['sleeve_bottom']-6),
                          ('upper',p['low']+p['pitch']+p['sleeve_top']+6,p['cap_bottom']-6)]:
            relief=box(2.4,p['pillar_flute'],z1,z2,side*p['mast_w']/2,p['mast_y']).edges('|X').fillet(5)
            if obj=='lower': base=base.cut(relief)
            else: ext=ext.cut(relief)
    return base,ext


def arm(p):
    f,v,y,h,z,e,r=p['nose'],p['valley_z'],p['valley_y'],p['heel_y'],p['lip_z'],p['heel_z'],p['lip_r']
    skin=p['arm_skin']
    return (cq.Workplane('YZ').moveTo(f,z).threePointArc((f+r,z+r),(f+2*r,z))
        .bezier([(f+2*r,v+6),(y-7,v),(y,v)],includeCurrent=True)
        .bezier([(y+32,v),(h-29,e-16),(h,e)],includeCurrent=True)
        .lineTo(h+4,e-skin).bezier([(h-26,e-16-skin),(y+33,v-skin),(y,v-skin)],includeCurrent=True)
        .bezier([(f+9,v-skin),(f,v+1),(f,z)],includeCurrent=True).close()
        .extrude(p['arm_w']/2,both=True).faces('|X').edges().fillet(p['arm_round']))


def fork(p):
    boss=mast(p,p['sleeve_bottom'],p['sleeve_top'],p['collar']).edges('>Z or <Z').chamfer(p['bevel'])
    yf=p['bridge_y']; z=p['bridge_z']; c=p['fit']; back=p['mast_y']-p['mast_d']/2+p['bridge_back']
    bar=box(p['arm_pitch']+p['arm_w'],back-yf,z,p['shelf'],0,(yf+back)/2,p['bridge_r']).edges('>Z or <Z').chamfer(p['bevel'])
    fork=boss.union(bar); blade=arm(p)
    for sign in [-1,1]:
        root,ry=p['rib_root'],p['rib_y']; outer=(p['arm_pitch']+p['arm_w'])/2-p['rib_margin']
        gusset=(cq.Workplane('XY').polyline([(root,ry),(outer,ry),(p['rib_tip'],p['rib_end']),(root,p['rib_end'])]).close()
            .extrude(p['shelf']-z).translate((0,0,z)))
        fork=fork.union(blade.translate((sign*p['arm_pitch']/2,0,0))).union(gusset if sign>0 else gusset.mirror('YZ'))
    socket=box(p['peg_w']+2*c,p['peg_d']+2*c,z-1,p['shelf']+1,0,p['guide_y'])
    notch=box(p['port_w'],p['mast_d'],p['port_sill'],p['sleeve_top']+1,0,0)
    return fork.cut(mast(p,z-1,p['sleeve_top']+1,c)).cut(through(p)).cut(socket).cut(notch)


def guide(p):
    # Tilting barrel saddle with a smaller bore at the mating face.
    x=p['peg_w']/2; d=p['peg_d']; y=p['guide_y']; z=p['bridge_z']-p['fit']
    seat=p['shelf']; H=p['head_z']; r=p['head_d']/2+p['head_fit']; L=p['head_len']/2
    hook=p['peg_hook']
    pawl=(cq.Workplane('XZ').polyline([(-x,seat+1),(x,seat+1),(x,z),(x+hook,z),(x+hook,z-1),
          (x,z-3.5),(-x,z-3.5),(-x-hook,z-1),(-x-hook,z),(-x,z)]).close().extrude(d/2,both=True))
    prong=pawl.cut(box(p['peg_w']-2*p['peg_arm'],d+2,z-4,seat-1)).translate((0,y,0))
    stem=box(2*(x+hook),d+3,seat,H-4,0,y,2)
    def tilt(obj): return obj.rotate((0,0,0),(1,0,0),p['head_angle']).translate((0,y+p['head_shift'],H))
    shell=box(2*(r+p['head_wall']),2*L,-r-p['head_wall'],r*.57,r=1.5)
    bore=cq.Workplane('XZ',origin=(0,-L+p['guide_lip'],0)).circle(r).extrude(-3*L)
    mouth=cq.Workplane('XZ',origin=(0,-2*L,0)).circle(p['nose_d']/2+p['head_fit']).extrude(-4*L)
    slit=box(2*p['strap_throat']*r,4*L,0,2*r)
    tie=box(4*x,p['tie_w'],H-p['tie_drop']-p['tie_h']/2,H-p['tie_drop']+p['tie_h']/2,0,y).edges('|X').fillet(.9)
    return stem.cut(tie).union(prong).union(tilt(shell)).cut(tilt(bore)).cut(tilt(mouth)).cut(tilt(slit))


def crown(p):
    r,x,z,t=p['saddle_r'],p['saddle_span']/2,p['crown'],p['saddle_skin']
    y=p['saddle_front']; a=x/r; b=sqrt(1-a*a); q=r-t/2
    end=z-r+r*b; tip=z-r+q*b-a*t/2
    curve=(cq.Workplane('XZ',origin=(0,y,0)).moveTo(-x,end).threePointArc((0,z),(x,end))
        .threePointArc((q*a+b*t/2,tip),((r-t)*a,z-r+(r-t)*b))
        .threePointArc((0,z-t),(-(r-t)*a,z-r+(r-t)*b))
        .threePointArc((-q*a-b*t/2,tip),(-x,end)).close().extrude(-p['saddle_depth']).faces('|Y').edges().fillet(1.6))
    lo=p['cap_bottom']; roof=p['cap_roof']; mid=(lo+p['top'])/2
    collar=mast(p,lo,roof,p['collar']).edges('>Z or <Z').chamfer(p['bevel']).cut(mast(p,lo-1,p['top'],p['fit']))
    rear=p['mast_y']+p['mast_d']/2+p['collar']; d=p['neck_d']
    neck=box(p['neck_w'],d,lo+p['collar_base'],z-t+1,0,rear-5+d/2,4)
    for n in range(-1,2):
        ht=p['cap_slot_h']/2
        vent=box(p['cap_slot_w'],16,-ht,ht).edges('|Y').fillet(1.9).rotate((0,0,0),(0,1,0),p['cap_slot_angle'])
        collar=collar.cut(vent.translate((p['cap_slot_pitch']*n,p['mast_y']-p['mast_d']/2,mid)))
    return collar.union(neck).union(curve).cut(through(p).translate((0,0,mid)))


def build(p):
    parts={}
    def add(name,s,c,rot=(0,0,0)):
        parts[name]=dict(shape=s,color=p[c],print_rotate=list(rot))
    assert p['saddle_span']<2*p['saddle_r'] and p['saddle_skin']<p['saddle_r']
    assert p['split']-p['tenon']>p['low']+p['port_h']+p['port_sill']
    assert p['low']+p['pitch']+p['port_h']+p['port_sill']<p['cap_bottom']
    assert p['drawer_d']+p['ballast_depth']+2*p['wall']+p['drawer_clear']<p['depth']/2
    case,lid,tray=base(p)
    add('chassis',case,'dark'); add('deck',lid,'white',(180,0,0)); add('drawer',tray,'accent')
    lower,upper=columns(p)
    add('column_A',lower,'dark'); add('column_B',upper,'dark',(180,0,0))
    pair=fork(p)
    upper_guide=dict(p,head_z=p['head_z']+p['upper_dz'],head_shift=p['head_shift']+p['upper_dy'],
                     head_angle=p['head_angle']+p['upper_da'])
    rear_down=(-90,0,0); wide=p['mast_w']+2*p['collar']; cotter=key(p,wide)
    def lock(label,z,narrow=False):
        shape=key(p,p['mast_w']) if narrow else cotter
        add('lock_'+label,shape.translate((0,p['mast_y']+p['pin_y'],z)),'accent')
    for name,t in [('A',p['low']),('B',p['low']+p['pitch'])]:
        add('cradle_'+name,pair.translate((0,0,t)),'white',rear_down)
        holder=guide(p if name=='A' else upper_guide)
        add('guide_'+name,holder.translate((0,0,t)),'accent',(0,90,0))
        lock(name,t)
    add('arch',crown(p),'white',rear_down)
    lock('joint',p['split']-p['tenon']/2,True)
    lock('cap',(p['cap_bottom']+p['top'])/2)
    return parts
