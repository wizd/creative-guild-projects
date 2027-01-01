"""EarPod Valet / Creative Guild #100. Units mm. MIT.
The fixed frame uses X across the pins, +Y aft, Z up. Model the leaves flat,
then rotate them as rigid bodies. The watch is defined face up at its pivot.
"""
from math import radians, degrees, sin, cos, hypot, atan2, tan
import cadquery as cq

PARAMS = dict(folded=False, width=72., depth=96., height=22., deck_t=9.8,
    face_t=6., stay_t=5.4, running=.4, front_y=4., rear_inset=4.,
    tilt=65., lock_s=76., watch_s=41., arm_in=31.25, arm_out=35.8,
    lug_in=15., lug_out=22.3, boss_end=14.4, panel_start=12.,
    lock_in=26.2, lock_out=30.65, pin_d=1.75, pin_gap=.4,
    stop_len=4.6, wing_r=18.4, wing_reach=24.,
    corner=6., flank_r=2., wing_shoulder=9., wing_half=30.65,
    phone_d=56., watch_d=28., buds_d=40., fit=.3, phone_s=55.,
    phone_depth=4.6, watch_depth=4.05, buds_depth=4.25, relief=4.8,
    sleeve_wall=1.4, rim=1.85, rim_t=1.35, glue=.25, glue_z=.15,
    tray_y=59.6, tray_w=63., tray_d=46.8, tray_r=10., tray_drop=1.05,
    buds_y=59.6, spool_y=61.8, spool_od=57., spool_id=43.5,
    spool_depth=3.1, spool_exit=4., spool_x=10.,
    slot_y=9.6, slot_depth=22.4, slot_left=-31.8, floor=1.3, roof=1.45,
    ledge=1.75, play=.30, end_gap=.15, drawer_floor=1.25,
    adapter_end=-5.5, divider=1.35, tf_depth=11.6, tf_width=16.,
    slot_corner=1.05, tray_wall=1.3, pull_length=4.5, grip_r=4.45,
    grip_cut=.8, grip_count=7, grip_pitch=2.4, grip_offset=.4,
    mark_y=20., mark_width=2.4, mark_pitch=5., mark_len=7., mark_tilt=-24.,
    bevel=.55, rounding=.85, edge=.3, shell_radius=.45,
    vent_count=5, vent_step=6., vent_w=3.2, vent_l=31., vent_delta=4.,
    wing_hole=11., base_hole=13., pin_inset=.4, pin_seat=2.25, integral=False,
    deck_color='#174355', face_color='#ABCBC5', accent='#F57942',
    brace_color='#286579', cover_color='#316479', overcut=1.)


def rect(x0,x1,y0,y1,z0,z1,r=0):
    v=cq.Workplane('XY').box(x1-x0,y1-y0,z1-z0).translate(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))
    return v.edges('|Z').fillet(r) if r else v


def disc(r,y,z0,z1,x=0):
    return cq.Workplane('XY',origin=(x,y,z0)).circle(r).extrude(z1-z0)


def axle(x0,x1,y,z,r):
    return cq.Workplane('YZ',origin=(x0,y,z)).circle(r).extrude(x1-x0)


def turn(obj,y,z,a):
    return obj.rotate((0,y,z),(1,y,z),a) if a else obj


def layout(p):
    b=p['deck_t']; h=p['height']; fy=p['front_y']; ry=p['depth']-p['rear_inset']
    fr=p['face_t']/2; sr=p['stay_t']/2; fz=h-fr; rz=b+p['running']+sr
    assert fz-fr-rz-sr >= p['running']-1e-6, 'Leaves exceed stack height'
    a=radians(p['tilt']); s=p['lock_s']; off=fz-rz
    ly=fy+s*cos(a)+off*sin(a); lz=fz+s*sin(a)-off*cos(a)
    length=hypot(ry-ly,lz-rz); beta=atan2(lz-rz,ry-ly)
    return fy,fz,ry,rz,fr,sr,length,degrees(beta)


def leaves(p):
    fy,fz,ry,rz,fr,sr,length,beta=layout(p)
    w=p['width']/2; d=p['depth']; b=p['deck_t']; h=p['height']; fl=fz-fr
    ai=p['arm_in']; ao=p['arm_out']; li=p['lug_in']; lo=p['lug_out']; be=p['boss_end']
    ly=fy+p['lock_s']; wy=ry-p['watch_s']; tip=ry-length; wh=p['wing_half']
    stop=wy+sr/tan(radians(beta)/2); wr=p['wing_r']; reach=p['wing_reach']
    deck=rect(-w,w,0,d,0,b,p['corner']).edges('<Z').chamfer(p['bevel']).edges('>Z').fillet(p['rounding'])
    face=rect(-w,w,p['panel_start'],d,fl,h,p['corner']).edges('>Z').chamfer(p['bevel']).edges('<Z').fillet(p['rounding'])
    face=face.union(rect(-be,be,fy,p['panel_start']+fr,fl,h)).union(axle(-be,be,fy,fz,fr))
    stay=rect(-ao,ao,stop,stop+p['stop_len'],rz-sr,rz+sr)
    neck=rect(-wh,wh,0,p['wing_shoulder'],-sr,sr).edges('|Z and >Y').fillet(p['flank_r'])
    wing=disc(wr,reach,-sr,sr).union(neck).union(axle(-wh,wh,0,0,sr))
    wing=wing.edges('|Z').fillet(p['flank_r']).edges('>Z').fillet(p['shell_radius'])
    for side in (-1,1):
        x0,x1=sorted((side*li,side*lo)); u,v=sorted((side*ai,side*ao))
        for y,z,r in [(fy,fz,fr),(ry,rz,sr)]:
            if y==ry: x0,x1=sorted((side*li,side*p['lock_out']))
            deck=deck.union(rect(x0,x1,y-r,y+r,b-r,z)).union(axle(x0,x1,y,z,r))
        j,k=sorted((side*p['lock_in'],side*p['lock_out']))
        face=face.union(rect(j,k,ly-sr,ly+sr,rz,fl+p['running'])).union(axle(j,k,ly,rz,sr))
        rail=rect(u,v,tip,ry,rz-sr,rz+sr)
        for y in (tip,ry): rail=rail.union(axle(u,v,y,rz,sr))
        stay=stay.union(rail.edges('|Y').chamfer(p['edge']))
    e=w+p['overcut']; rad=p['pin_d']/2; bore=rad+p['pin_gap']
    assert p['phone_depth'] <= h-fl-1.2 and p['watch_depth'] <= sr*2-1.2
    assert p['slot_y']+p['slot_depth']+p['ledge']+1.2 <= p['tray_y']-p['tray_d']/2
    assert fy+p['phone_s']+p['phone_d']/2+p['fit']+p['sleeve_wall']+p['rim']+p['glue']+1.2 <= d
    assert sr-bore >= 1.2 and tip >= sr and wh+p['running'] <= ai
    # At the front, the fixed ears own the axle. At the back and at the
    # watch, the outer rails own it. The top lock is always removable.
    for y,z in [(fy,fz),(ry,rz)]: deck=deck.cut(axle(-e,e,y,z,bore))
    for y,z in [(fy,fz),(ly,rz)]: face=face.cut(axle(-e,e,y,z,bore))
    for y in (tip,ry,wy): stay=stay.cut(axle(-e,e,y,rz,bore))
    wing=wing.cut(axle(-e,e,0,0,bore))
    if p['integral']:
        for sign in (-1,1):
            for y,z,x1,x2 in [(fy,fz,li,lo),(ry,rz,ai,ao),(wy,rz,ai,ao)]:
                a,t=sorted((sign*x1,sign*x2))
                plug=axle(a,t,y,z,p['pin_seat'])
                if y==fy: deck=deck.union(plug)
                else: stay=stay.union(plug)
        deck=deck.union(axle(-lo,lo,fy,fz,rad))
        for y in (ry,wy): stay=stay.union(axle(-ao,ao,y,rz,rad))

    # Fit a flanged reducer into the face from behind, so the cosmetic side
    # can print flat. The full-width side break accepts a captive cable.
    y=fy+p['phone_s']; ri=p['phone_d']/2+p['fit']; ro=ri+p['sleeve_wall']
    g=p['glue']; gz=p['glue_z']; rim=ro+p['rim']; zf=fl+p['rim_t']
    cut=p['relief']/2; extra=p['overcut']
    face=face.cut(disc(ro+g,y,fl-extra,h+extra)).cut(disc(rim+g,y,fl-extra,zf+gz))
    slot=rect(0,e,y-cut,y+cut,h-p['phone_depth'],h+extra)
    face=face.cut(slot)
    for i in (-1,0,1):
        vent=(cq.Workplane('XY',origin=(i*p['mark_pitch'],p['mark_y'],fl-extra))
              .slot2D(p['mark_len'],p['mark_width'],90+p['mark_tilt']).extrude(h-fl+2*extra))
        face=face.cut(vent)
    halo=disc(rim,y,fl,zf).union(disc(ro,y,fl,h))
    halo=halo.cut(disc(ri,y,h-p['phone_depth'],h+extra)).edges('>Z').fillet(p['edge']).cut(slot)
    for i in range(p['vent_count']):
        x=(i-(p['vent_count']-1)/2)*p['vent_step']; dx=p['vent_w']/2
        dy=(p['vent_l']-abs(i-(p['vent_count']-1)/2)*p['vent_delta'])/2
        halo=halo.cut(rect(x-dx,x+dx,y-dy,y+dy,fl-extra,h+extra,dx-.02))
    wing=wing.cut(disc(p['watch_d']/2+p['fit'],reach,sr-p['watch_depth'],sr+extra))
    wing=wing.cut(rect(-cut,cut,reach,reach+wr+extra,sr-p['watch_depth'],sr+extra))
    wing=wing.cut(disc(p['wing_hole']/2,reach,-sr-extra,sr+extra))

    # Shallow nest for the case, with a second, deeper recess for a wired pad.
    ty=p['tray_y']; tw=p['tray_w']/2; td=p['tray_d']/2; by=p['buds_y']
    bt=b-p['tray_drop']; bz=bt-p['buds_depth']
    deck=deck.cut(rect(-tw,tw,ty-td,ty+td,bt,b+extra,p['tray_r']))
    deck=deck.cut(disc(p['buds_d']/2+p['fit'],by,bz,b+extra))
    deck=deck.cut(rect(-cut,cut,by,d+extra,bz,b+extra))
    deck=deck.cut(disc(p['base_hole']/2,by,-extra,b+extra))
    sy=p['spool_y']; st=p['spool_depth']; gap=p['spool_exit']/2
    groove=disc(p['spool_od']/2,sy,-extra,st).cut(disc(p['spool_id']/2,sy,-extra*2,st+extra))
    for x in (-p['spool_x'],p['spool_x']):
        groove=groove.union(rect(x-gap,x+gap,sy+p['spool_id']/2,d+extra,-extra,st))
    deck=deck.cut(groove)

    # The drawer slides on the deck floor. A separate bonded bridge means
    # the cavity never has to be printed as a long unsupported tunnel.
    y0=p['slot_y']; y1=y0+p['slot_depth']; left=p['slot_left']; z0=p['floor']
    z1=b-p['roof']-gz; led=p['ledge']; play=p['play']; mid=(y0+y1)/2
    deck=deck.cut(rect(left,e,y0,y1,z0,b+extra))
    deck=deck.cut(rect(left-led,e,y0-led,y1+led,z1,b+extra))
    bridge=rect(left-led+g,w,y0-led+g,y1+led-g,z1+gz,b)
    thumb=disc(p['grip_r'],mid,-extra,b+extra,w)
    deck=deck.cut(thumb); bridge=bridge.cut(thumb)
    x0=left+play; x1=w-p['end_gap']; ya=y0+play; yb=y1-play
    f=z0+play; t=z1-play; wall=p['tray_wall']; q=p['slot_corner']
    drawer=rect(x0,x1,ya,yb,f,t,q).edges('<Z').chamfer(p['edge'])
    for i in range(p['grip_count']):
        yc=mid+(i-(p['grip_count']-1)/2)*p['grip_pitch']
        drawer=drawer.cut(disc(p['grip_cut'],yc,f-extra,t+extra,x1+p['grip_offset']))
    low=f+p['drawer_floor']; high=t+extra; ya+=wall; yb-=wall
    divider=p['divider']; xt=p['adapter_end']; row=ya+p['tf_depth']
    drawer=drawer.cut(rect(x0+wall,xt,ya,yb,low,high,q))
    for n in range(2):
        a=xt+divider+n*(p['tf_width']+divider)
        drawer=drawer.cut(rect(a,a+p['tf_width'],ya,row,low,high,q))
    drawer=drawer.cut(rect(xt+divider,x1-p['pull_length'],row+divider,yb,low,high,q))
    return dict(deck=deck,bridge=bridge,drawer=drawer,face=face,halo=halo,stay=stay,wing=wing)


def pose(p,raw,front,back,watch,slide=0):
    fy,fz,ry,rz,fr,sr,length,beta=layout(p)
    wy=ry-p['watch_s']*cos(radians(back)); wz=rz+p['watch_s']*sin(radians(back))
    parts={}
    for name,obj in raw.items():
        color=p['deck_color']; rot=0
        if name in ('face','halo'):
            obj=turn(obj,fy,fz,front); rot=(180 if name=='face' else 0)-front
            color=p['face_color'] if name=='face' else p['accent']
        elif name=='stay':
            obj=turn(obj,ry,rz,-back); rot=back; color=p['brace_color']
        elif name=='wing':
            obj=turn(obj,0,0,watch).translate((0,wy,wz)); rot=-watch; color=p['accent']
        elif name=='drawer':
            obj=obj.translate((slide,0,0)); color=p['accent']
        elif name=='bridge': color=p['cover_color']
        parts[name]=dict(shape=obj,color=color,print_rotate=[rot,0,0])
    return parts


def build(p):
    angles=(0,0,180) if p['folded'] else (p['tilt'],layout(p)[-1],0)
    return pose(p,leaves(p),*angles)
