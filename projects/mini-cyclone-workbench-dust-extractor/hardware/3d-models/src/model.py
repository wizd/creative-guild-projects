"""CycloneBench • Creative Guild 2026 • MIT. Coordinates in mm, Z up."""
import math as m
import cadquery as cq

PARAMS = dict(base_w=164.,base_d=164.,base_t=9.,deck=241.,head=150.,
              post_x=67.,post_y=21.,post_depth=84.,post_w=12.,
              cup_floor=31.,cap_z=92.,cap_h=19.,cup_r=39.5,drop_r=15.,
              barrel_r=52.,wall=3.,cone_top=188.,cone_land=5.,inlet_z=215.,
              eccentric=37.,bore=28.,pivot_y=-92.,pitch=41.,ball_r=21.5,
              angles=[0,10,23,36,49,62],mouth_angle=74.,mouth_w=80.,mouth_h=32.,mouth_l=61.,
              box_x=61.,box_y=-49.,box_w=40.,box_d=48.,box_h=74.,
              plenum_h=25.,case_h=42.,flange_t=6.,fan_h=25.,fan_w=120.,grille_h=6.)
INK='#233444'; STEEL='#426477'; ORANGE='#FF732F'; FOG='#DAE5E4'; SEA='#82BDCA'

def block(w,d,h,z,x=0,y=0,r=0):
    a=cq.Workplane('XY').box(w,d,h,centered=(True,True,False))
    if r: a=a.edges('|Z').fillet(r)
    return a.translate((x,y,z))

def cyl(r,z,h,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)

def turned(path):
    return cq.Workplane('XZ').polyline(path).close().revolve()

def point(a,xyz):
    t=m.radians(a)
    return (xyz[0],-xyz[1]*m.sin(t)-xyz[2]*m.cos(t),xyz[1]*m.cos(t)-xyz[2]*m.sin(t))

def pose(s,a,here):
    return s.rotate((0,0,0),(1,0,0),90+a).translate(here)

PARAMS.update(neck_r=33.5,thread_h=1.6,thread_pitch=6.,turns=1.5,thread_half=.65,
              thread_origin=3.3,radial_slack=.40,flank_slack=.40,seal=1.,neck_h=15.,
              cup_wall=2.5,cone_foot=24.,vortex_id=36.,vortex_wall=2.5,dip=44.,
              duct_r=16.5,glue=.25,stub_y=-65.,stub_depth=9.,boss_r=20.,boss_stop=-5.,
              socket_clear=.25,lip=8.,socket_od=49.6,band_depth=.75,band_width=5.,slit=1.6,
              slit_depth=20.,ball_trim=13.5,seat_trim=13.5,seat_depth=19.,
              bell_start=18.,bell_wall=2.4,bell_corner=10.,rim_l=5.,rim_extra=2.,
              plate=5.,rim=3.2,post_end=12.,pilot=3.2,drill=18.,through=4.6,counter=9.,sink=4.,
              vent_w=36.,vent_h=145.,vent_tilt=9.,shell=3.,panel=3.,box_floor=12.,
              knob_z=51.,jack_z=21.,pot_d=7.6,jack_d=12.6,wire_d=8.,box_hole_dx=10.,
              rail=3.5,media=120.,media_gap=.55,drawer_side=2.6,drawer_gap=.4,hepa=15.,carbon=10.,
              pad=1.5,slide_seal=.6,face_w=146.,face_t=4.,thumb_x=68.,thumb_clear=3.6,insert3=4.5,
              handle_w=70.,handle_d=13.,handle_h=12.,port=110.,fan_cut=114.,fan_pitch=105.,
              insert4=5.6,guard_t=3.,guard_rib=2.4,guard_step=8.,guard_n=5,hub=16.,
              corner=10.,edge=.8,land=4.,grip_n=20,grip_r=3.,grip_cut=1.,rail_width=4.,rail_gap=.45,
              bezel=5.,finger=3.,index_w=2.,index_count=11,stop_angle=135.,index_radius=15.,
              relief=.6,speed_knob=23.,)

def along_y(r,y0,y1,x,z):
    return pose(cyl(r,0,y1-y0),0,(x,y1,z))

def screwseat(p,x,y):
    return cyl(p['through']/2,-1,p['base_t']+2,x,y).union(cyl(p['counter']/2,-1,p['sink']+1,x,y))

def stand(p,put):
    t,z=p['base_t'],p['deck']; h=z-t; ys=[p['post_y']+sg*(p['post_depth']/2-p['post_end']) for sg in (-1,1)]
    sole=block(p['base_w'],p['base_d'],t,0,r=p['corner']+p['land']).edges('>Z').fillet(2*p['edge']).edges('<Z').chamfer(p['edge'])
    deck=block(p['head'],p['head'],p['plenum_h'],z,r=p['corner'])
    side=p['head']-2*p['rim']; vr=p['vortex_id']/2+p['vortex_wall']
    deck=deck.cut(block(side,side,p['plenum_h'],z+p['plate'],r=p['corner']-p['rim'])).cut(cyl(vr+p['glue'],z-1,p['plate']+2))
    for sign,name in [(-1,'left'),(1,'right')]:
        x=sign*p['post_x']; y=p['post_y']; mid=t+h/2
        post=block(p['post_w'],p['post_depth'],h,t,x,y).edges('|Z').chamfer(p['land']/2)
        slot=cq.Workplane('YZ',origin=(x-p['post_w'],y,mid)).slot2D(p['vent_h'],p['vent_w'],90-p['vent_tilt']).extrude(2*p['post_w'])
        post=post.cut(slot).faces('>X or <X').edges().chamfer(p['edge'])
        for yi in ys:
            sole=sole.cut(screwseat(p,x,yi));deck=deck.cut(cyl(p['through']/2,z-1,p['plate']+2,x,yi))
            for start in [t-1,z-p['drill']]:post=post.cut(cyl(p['pilot']/2,start,p['drill']+1,x,yi))
        put('cheek_'+name,post,STEEL,0,90*sign)
    x,y,w,l,H=p['box_x'],p['box_y'],p['box_w'],p['box_d'],p['box_h']; f=y-l/2; s=p['shell']
    case=block(w,l,H,t,x,y).edges('|Z and >Y').fillet(p['land']).cut(block(w-2*s,l,H-s-p['box_floor'],t+p['box_floor'],x,y-s,1))
    case=case.cut(cq.Workplane('YZ',origin=(x,y+l/4,t+p['knob_z'])).circle(p['wire_d']/2).extrude(w))
    for side in (-1,1):
        xi=x+side*p['box_hole_dx']; sole=sole.cut(screwseat(p,xi,y))
        case=case.cut(cyl(p['pilot']/2,t-1,p['box_floor']+2,xi,y))
    face=block(w,p['panel'],H,t,x,f-p['panel']/2).edges('|Y').fillet(p['land'])
    for height,dia in [(p['knob_z'],p['pot_d']),(p['jack_z'],p['jack_d'])]:face=face.cut(along_y(dia/2,f-p['panel']-1,f+1,x,t+height))
    for i in range(p['index_count']):
        theta=m.radians(p['stop_angle']*(2*i/(p['index_count']-1)-1)); R=p['index_radius']
        q=p['index_w']*(.65 if i in (0,p['index_count']-1) else .42)
        face=face.cut(along_y(q,f-p['panel']-1,f-p['panel']+p['relief'],x+R*m.sin(theta),t+p['knob_z']+R*m.cos(theta)))
    put('sole',sole,INK);put('pod',case,STEEL,-90);put('dash',face,FOG,-90)
    put('plenum',deck,STEEL)
    put('finder',cyl(vr,z-p['dip'],p['dip']+p['plate']).cut(cyl(p['vortex_id']/2,z-p['dip']-1,p['dip']+p['plate']+2)),ORANGE)

def thread(p,female):
    # One start, RH. The tapped path continues below the cap for screw entry.
    lead=p['thread_pitch']; r=p['neck_r']; d=p['thread_h']; h=p['thread_half']; z=p['cap_z']+p['thread_origin']
    height=lead*p['turns']; inset=.25
    if female:
        z-=lead; height+=lead+p['thread_origin']/2; r+=p['radial_slack']; h+=p['flank_slack']
    helix=cq.Wire.makeHelix(lead,height,r)
    path=[(r-inset,-h-d-inset),(r+d,-h),(r+d,h),(r-inset,h+d+inset)]
    return cq.Workplane('XZ').polyline(path).close().sweep(helix,isFrenet=True).translate((0,0,z))

def collector(p,put):
    k=p['cap_z']; e=k+p['cap_h']; r=p['cup_r']; n=p['neck_r']; w=p['cup_wall']; f=p['cup_floor']; g=k-p['seal']; a=p['edge']
    cup=turned([(0,f),(r-a,f),(r,f+a),(r,g-a),(r-a,g),(n,g),(n,k+p['neck_h']),(n-w,k+p['neck_h']),(n-w,g-w),(r-w,g-w-(r-n)),(r-w,f+w),(0,f+w)])
    cap=turned([(n+p['radial_slack'],k),(r-a,k),(r,k+a),(r,e-a),(r-a,e),(p['drop_r'],e),(p['drop_r'],e-p['wall']),(n+p['radial_slack'],e-p['wall'])])
    cup=cup.union(thread(p,False)); cap=cap.cut(thread(p,True))
    flutes=cq.Workplane('XY',origin=(0,0,k-1)).polarArray(r+p['grip_r']-p['grip_cut'],0,360,p['grip_n']).circle(p['grip_r']).extrude(p['cap_h']+2)
    cap=cap.cut(flutes)
    put('cup',cup,SEA);put('collar',cap,ORANGE,180)

def separator(p,put):
    R=p['barrel_r']; w=p['wall']; z=p['deck']; b=p['cone_top']; e=p['cap_z']+p['cap_h']; a=p['drop_r']; L=p['cone_land']; D=R+w
    cone=turned([(a,e),(p['cone_foot'],e),(p['cone_foot'],e+L),(a+w+(D-a-w)*L/(b-e),e+L),(D,b),(D,z-L-p['land']),(D+p['land'],z-L),(D+p['land'],z),(R,z),(R,b),(a,e+L)])
    x=-p['eccentric']; y=p['stub_y']; h=p['inlet_z']; stop=p['boss_stop']; j=p['duct_r']
    boss=along_y(p['boss_r'],y,stop,x,h).cut(cyl(R,b-1,z-b+2))
    cone=cone.union(boss).cut(along_y(p['bore']/2,y-1,stop,x,h)).cut(along_y(j+p['glue'],y-1,y+p['stub_depth'],x,h))
    put('cyclone',cone,FOG,180)

def sphere_r(r,z):return m.sqrt(r*r-z*z)

def male(p):
    r=p['ball_r']; trim=p['ball_trim']; neck=p['duct_r']; end=sphere_r(r,neck)
    return cq.Workplane('XZ').moveTo(0,-trim).lineTo(sphere_r(r,trim),-trim).threePointArc((r,0),(neck,end)).lineTo(neck,p['seat_depth']).lineTo(0,p['seat_depth']).close().revolve()

def socket(p,root=False):
    r=p['ball_r']+p['socket_clear']; t=p['seat_trim']; f=p['lip']; D=p['socket_od']/2; a=p['edge']; b=p['band_width']; neck=p['duct_r']; u=p['seat_depth']
    back=p['pivot_y']-p['stub_y']-p['stub_depth']+p['glue'] if root else -p['pitch']+p['seat_depth']-1
    A=D-p['band_depth']; low=f-a*2-b; high=f-a*2
    profile=[(0,back),(neck,back),(neck,-u),(D,-u+D-neck+.15),(D,low),(A,low),(A,high),(D,high),(D,f-a),(D-a,f),(0,f)]
    base=turned(profile)
    hole=cq.Workplane('XZ').moveTo(0,-u).lineTo(p['bore']/2,-u).lineTo(sphere_r(r,t),-t).threePointArc((r,0),(sphere_r(r,f),f)).lineTo(sphere_r(r,f),f+1).lineTo(0,f+1).close().revolve()
    base=base.cut(hole)
    for ang in (0,90):
        base=base.cut(block(D*3,p['slit'],p['slit_depth']+1,f-p['slit_depth']).rotate((0,0,0),(0,0,1),ang))
    return base

def rectwire(w,h,r,z):
    return block(w,h,1,z,r=r).faces('<Z').wires().val()

def horn(p):
    end=p['mouth_l']; start=p['bell_start']; u=p['rim_l']; w=p['mouth_w']; h=p['mouth_h']; r=p['bell_corner']; q=p['bell_wall']; l=p['rim_extra']
    def loft(inside):
        x=q if inside else 0
        ring=cq.Workplane('XY',origin=(0,0,start)).circle(p['duct_r']-x).val()
        return cq.Workplane(obj=cq.Solid.makeLoft([ring,rectwire(w-2*x,h-2*x,r-x,end-u)],True))
    rim=block(w+2*l,h+2*l,u,end-u,r=r+l).edges('>Z').fillet(p['edge'])
    shell=male(p).union(loft(False)).union(rim)
    return shell.cut(cyl(p['bore']/2,-p['ball_trim']-1,start+p['ball_trim']+1)).cut(loft(True)).cut(block(w-2*q,h-2*q,u+1,end-u,r=r-q))

def arm(p,put):
    root=(-p['eccentric'],p['pivot_y'],p['inlet_z']); here=root; pitch=p['pitch']; t=p['ball_trim']; u=p['seat_depth']
    spigot=socket(p,True).cut(cyl(p['bore']/2,p['pivot_y'],-p['pivot_y']-u))
    put('inlet',pose(spigot,0,root),STEEL,-90)
    link=male(p).union(socket(p).translate((0,0,pitch))).cut(cyl(p['bore']/2,-t-1,pitch-u+t+1))
    for i,a in enumerate(p['angles']):
        put('link_'+str(i+1),pose(link,a,here),INK,-90-a)
        here=tuple(u+v for u,v in zip(here,point(a,(0,0,pitch))))
    put('bell',pose(horn(p),p['mouth_angle'],here),ORANGE,90-p['mouth_angle'])

def filters(p,put):
    v=p['deck']+p['plenum_h']; W=p['head']; z=v+p['case_h']; rail=p['rail']; opening=p['port']; r=p['corner']; F=p['face_t']
    pocket=p['media']+2*p['media_gap']; tray=pocket+2*p['drawer_side']; slot=tray+2*p['drawer_gap']; front=-W/2; mid=v+p['case_h']/2
    case=block(W,W,p['case_h'],v,r=p['bezel']).cut(block(slot,W,p['case_h'],v+rail,y=(slot-W)/2)).cut(block(opening,opening,rail+2,v-1,r=r))
    floor=v+rail+p['slide_seal']; H=rail+p['hepa']+p['carbon']+p['pad']
    box=block(tray,tray,H,floor,r=p['drawer_side']).cut(block(pocket,pocket,H,floor+rail)).cut(block(opening,opening,rail+2,floor-1,r=r))
    rear=front-p['seal']
    face=block(p['face_w'],F,p['case_h']+p['land'],v,y=rear-F/2).edges('|Y').fillet(p['bezel']).edges('<Y').fillet(p['edge'])
    bridge=block(tray-2*p['drawer_side'],abs(rear)-tray/2+1,H,floor,y=(rear-tray/2+1)/2)
    grip=block(p['handle_w'],p['handle_d'],p['handle_h'],mid-p['handle_h']/2,y=rear-F-p['handle_d']/2,r=rail).edges('>Z or <Z').fillet(p['edge'])
    undercut=block(p['handle_w']-2*p['land'],p['finger']*2,p['finger']*2,mid-p['handle_h']/2-p['finger'],y=rear-F-p['handle_d']/2,r=p['finger']-p['edge'])
    box=box.union(bridge)
    for x in (-p['thumb_x'],p['thumb_x']):
        case=case.cut(along_y(p['insert3']/2,front-1,front+p['post_end'],x,mid))
        face=face.cut(along_y(p['thumb_clear']/2,rear-F-1,front+1,x,mid))
    put('sleeve',case,FOG);put('drawer',box,STEEL)
    put('fascia',face,FOG,-90);put('pull',grip.cut(undercut),ORANGE,180)
    thick=p['flange_t']; top=z+thick+p['fan_h']; a=p['fan_w']; gt=p['guard_t']; gh=p['grille_h']; rib=p['guard_rib']; radius=p['fan_cut']/2
    flange=block(W,W,thick,z,r=r).cut(cyl(radius,z-1,thick+2))
    for sign in (-1,1):
        rail_z=floor+H+p['rail_gap']
        flange=flange.union(block(p['rail_width'],tray-2*p['land'],z-rail_z+1,rail_z,x=sign*(tray-p['rail_width'])/2,r=p['edge']))
    flange=flange.edges('>Z').chamfer(p['edge'])
    grid=block(a,a,gt,top+gh-gt,r=p['land']).cut(cyl(radius,top-1,gh+2))
    for i in range(p['guard_n']):
        bar=block(radius+1,rib,gt,top+gh-gt,x=radius/2).rotate((0,0,0),(0,0,1),360*i/p['guard_n'])
        grid=grid.union(bar)
    grid=grid.union(cyl(p['hub'],top+gh-gt,gt)); rr=p['hub']+p['guard_step']
    while rr<radius-rib:
        grid=grid.union(cyl(rr,top+gh-gt,gt).cut(cyl(rr-rib,top-1,gh+2)));rr+=p['guard_step']
    for x in [-p['fan_pitch']/2,p['fan_pitch']/2]:
        for y in [-p['fan_pitch']/2,p['fan_pitch']/2]:
            flange=flange.cut(cyl(p['insert4']/2,z-1,thick+2,x,y))
            grid=grid.union(cyl(p['counter']/2,top,gh,x,y)).cut(cyl(p['through']/2,top-1,gh+2,x,y))
    for i in range(3):
        cut=cq.Workplane('XY',origin=(0,0,top-1)).center(p['hub']/2,0).slot2D(p['hub']*.82,rib*1.35,35).extrude(gh+2)
        grid=grid.cut(cut.rotate((0,0,0),(0,0,1),120*i))
    put('flange',flange,INK,180);put('crown',grid,STEEL,180)

def build(p):
    d={}
    def put(n,s,c,rx=0,ry=0):d[n]=dict(shape=s,color=c,print_rotate=[rx,ry,0])
    for fn in (stand,collector,separator,arm,filters):fn(p,put)
    return d

