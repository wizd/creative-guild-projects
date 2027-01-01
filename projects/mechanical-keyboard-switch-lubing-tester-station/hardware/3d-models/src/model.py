"""SwitchLab 9 | Creative Guild #106 • MIT. Millimetres, front = -Y.
Run with cad run model.py --out build --bed a1 or use build(PARAMS).
"""
from math import sin, cos, pi, radians
import cadquery as cq

PARAMS=dict(
    width=180.,depth=126.,height=24.,corner=8.,skirt=4.,inset=1.,dock_gap=.30,
    grid_x=58.5,grid_y=42.,grid_w=109.,grid_d=74.,plate=1.5,grid_r=4.,
    pitch=17.8,cols=6,rows=4,mx=14.,allowance=.15,relief=15.9,well=12.,
    test_x=146.,test_y=42.,test_w=62.,test_h=15.,test_r=6.,key_pitch=19.05,
    dock=4.,test_well=9.9,test_mag=20.,mag_d=6.3,mag_z=2.15,
    bin_x=31.,bin_y=103.,bin_w=54.,bin_d=39.,bin_h=40.,bin_r=5.,bin_dock=16.,
    bin_wall=2.2,bin_floor=3.8,bin_narrow=13.4,bin_mag=17.,
    pot_x=77.,pot_y=107.4,pot_d=31.6,pot_drop=10.,
    brush_x=69.,brush_step=17.,brush_y=86.8,brush_d=7.,brush_angle=16.,brush_depth=17.,
    wheel_x=110.,wheel_y=103.,wheel_r=14.6,wheel_h=12.5,knurls=32,flute=1.05,
    root_r=11.,rise=.90,teeth=16,gear_h=5.,gear_face=.13,
    axle=4.5,pilot=3.2,pilot_depth=16.,counter=8.6,bearing=4.,
    key=12.6,key_depth=3.5,key_slack=.2,leaf_offset=12.65,leaf_t=1.25,
    leaf_len=16.,leaf_h=4.,leaf_tip=.24,anchor=7.,
    stem_gap=4.4,finger=1.85,finger_w=3.6,finger_h=10.,band_drop=3.4,groove=.35,
    opener_x=138.,opener_pitch=26.,opener_y=100.,head=21.,head_h=4.,
    pin_window=12.5,pin_depth=6.,jaw_in=7.2,jaw_t=1.25,jaw_tip=.43,
    mx_w=2.35,mx_pair=4.15,mx_lift=3.65,box_w=9.,box_lift=3.45,ramp_base=1.15,
    pivot_y=85.,pivot_end=4.,contact=14.,arm_w=19.,arm_d=45.,arm_h=7.,
    window=11.1,rail_d=8.,rail_h=3.,ear=5.,ear_extra=3.5,pin_bore=3.25,
    bush=3.7,stop_y=119.5,stop_d=7.,stop_w=35.,open_mx=0.,open_box=0.,
    register=1.6,reg_gap=.18,reg_inset=1.8,rail_shoulder=1.3,tip_round=.12,
    edge=.85,engrave=.7,brand_size=8.,arm_type=4.4,grip_pitch=2.5,grip_w=1.1,
    grip_len=11.,grip_offset=5.,grip_n=3)

INK='#25384D';BONE='#EFEADE';SEA='#16A9A4';GOLD='#FFAA3D';SLATE='#48647C';MINT='#86DECA'

def box(x,y,z,w,d,h,r=0):
    b=cq.Workplane('XY').box(w,d,h,centered=(True,True,False))
    if r: b=b.edges('|Z').fillet(r)
    return b.translate((x,y,z))

def cyl(x,y,z,r,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)

def item(shape,color,rot=None):
    return dict(shape=shape,color=color,print_rotate=rot)

def grid(p,test=False):
    x,y,n,m,s=(p['test_x'],p['test_y'],3,3,p['key_pitch']) if test else (
        p['grid_x'],p['grid_y'],p['cols'],p['rows'],p['pitch'])
    return [(x+s*(i-(n-1)/2),y+s*(j-(m-1)/2)) for i in range(n) for j in range(m)]

def holes(points,z,size,h):
    return cq.Workplane('XY',origin=(0,0,z)).pushPoints(points).rect(size,size).extrude(h,combine=False)

def magnets(p,x,y,z,offset):
    return [cyl(x+i*offset,y,z,p['mag_d']/2,p['mag_z']+1) for i in (-1,1)]

def station(p):
    W,D,H,S=p['width'],p['depth'],p['height'],p['skirt']
    X,Y=p['test_x'],p['test_y']; a=p['test_w']; z=H-p['dock']; u=z+p['test_h']
    b,c=p['bin_x'],p['bin_y'];w,d=p['bin_w'],p['bin_d']; v=H-p['bin_dock']
    g,k=p['grid_x'],p['grid_y']; gw,gd,t=p['grid_w'],p['grid_d'],p['plate']
    gap=p['dock_gap']*2; i=p['inset']; hole=p['mx']+p['allowance']
    plinth=box(W/2,D/2,0,W-2*i,D-2*i,S,p['corner'])
    deck=box(W/2,D/2,S,W,D,H-S,p['corner'])
    plate=box(g,k,H-t,gw,gd,t,p['grid_r'])
    body=box(X,Y,z,a,a,u-t-z,p['test_r'])
    cap=box(X,Y,u-t,a,a,t,p['test_r'])
    tray=box(b,c,v,w,d,p['bin_h'],p['bin_r'])
    if p['edge']:
        e=p['edge']; deck=deck.edges('>Z').fillet(e).edges('<Z').chamfer(e/2)
        plinth=plinth.edges('<Z').chamfer(e).edges('>Z').chamfer(e/2)
        body=body.edges('<Z').chamfer(e);cap=cap.edges('>Z').fillet(e/2)
        tray=tray.edges('>Z').fillet(e).edges('<Z').chamfer(e/2)
        plate=plate.edges('>Z').chamfer(e/3)
    for x,y,base,lx,ly,r in [(X,Y,z,a,a,p['test_r']),(b,c,v,w,d,p['bin_r']),(g,k,H-t,gw,gd,p['grid_r'])]:
        deck=deck.cut(box(x,y,base,lx+gap,ly+gap,H,r+gap/2))
    plate=plate.cut(holes(grid(p),H-t-1,hole,t+2))
    cap=cap.cut(holes(grid(p,True),u-t-1,hole,t+2))
    deck=deck.cut(holes(grid(p),H-t-p['well'],p['relief'],p['well']+t+1))
    body=body.cut(holes(grid(p,True),u-t-p['test_well'],p['relief'],p['test_well']+1))
    for x,y,base,off in [(X,Y,z,p['test_mag']),(b,c,v,p['bin_mag'])]:
        for tool in magnets(p,x,y,base-p['mag_z'],off): deck=deck.cut(tool)
    for tool in magnets(p,X,Y,z-1,p['test_mag']): body=body.cut(tool)
    for tool in magnets(p,b,c,v-1,p['bin_mag']): tray=tray.cut(tool)
    wall,small=p['bin_wall'],p['bin_narrow']; large=w-3*wall-small
    for x,lx in [(b-w/2+wall+large/2,large),(b+w/2-wall-small/2,small)]:
        cavity=box(x,c,v+p['bin_floor'],lx,d-2*wall,p['bin_h'],p['bin_r']-wall)
        if p['edge']: cavity=cavity.edges('<Z').fillet(wall)
        tray=tray.cut(cavity)
    deck=deck.cut(cyl(p['pot_x'],p['pot_y'],H-p['pot_drop'],p['pot_d']/2,p['pot_drop']+1))
    for side in range(2):
        x=p['brush_x']+side*p['brush_step']; y=p['brush_y']
        tool=cyl(x,y,H-p['brush_depth'],p['brush_d']/2,p['brush_depth']*2)
        deck=deck.cut(tool.rotate((x,y,H),(x,y+1,H),p['brush_angle']))
    deck=deck.cut(cyl(p['wheel_x'],p['wheel_y'],H-p['pilot_depth'],p['pilot']/2,p['pilot_depth']+1))
    for x in (p['opener_x'],p['opener_x']+p['opener_pitch']):
        deck=deck.cut(box(x,p['opener_y'],H-p['pin_depth'],p['pin_window'],p['pin_window'],p['pin_depth']+1))
    if p['edge']:
        lettering=cq.Workplane('XZ',origin=(g,p['engrave'],(H+S)/2)).text('SWITCHLAB  9',p['brand_size'],2*p['engrave'],font='DejaVu Sans',kind='bold',combine=False)
        deck=deck.cut(lettering)
    return dict(plinth=item(plinth,INK),deck=item(deck,BONE),matrix=item(plate,INK),
                tester=item(body,SEA),tester_plate=item(cap,MINT),caddy=item(tray,SLATE))

def indexing(p):
    X,Y,H=p['wheel_x'],p['wheel_y'],p['height']; h=p['wheel_h']; R=p['wheel_r']
    Z=H+h; G=p['gear_h']; A=p['root_r']; B=A+p['rise']; f=p['gear_face']
    teeth=[]
    for j in range(p['teeth']):
        for shift,r in [(0,A),(f,B)]:
            a=pi/2+(j+shift)*2*pi/p['teeth']; teeth.append((r*cos(a),r*sin(a)))
    gear=cq.Workplane('XY',origin=(X,Y,H)).polyline(teeth).close().extrude(G+.1)
    wheel=cyl(X,Y,H+G,R,h-G)
    if p['edge']: wheel=wheel.edges('>Z').fillet(p['edge'])
    rad=R+p['flute']*.35
    pts=[(rad*cos(i*2*pi/p['knurls']),rad*sin(i*2*pi/p['knurls'])) for i in range(p['knurls'])]
    wheel=wheel.cut(cq.Workplane('XY',origin=(X,Y,H+G-1)).pushPoints(pts).circle(p['flute']).extrude(h,combine=False))
    wheel=wheel.union(gear).cut(cyl(X,Y,H-1,p['axle']/2,h+2)).cut(cyl(X,Y,H+p['bearing'],p['counter']/2,h))
    K=p['key']; kd=p['key_depth']; L=K-2*p['key_slack']
    wheel=wheel.cut(box(X,Y,Z-kd,K,K,h,1.3))
    chuck=box(X,Y,Z-kd,L,L,kd,1.4)
    inner=p['stem_gap']/2; thick=p['finger']; top=Z+p['finger_h']; neck=top-p['band_drop']
    for i in range(4):
        finger=box(X+inner+thick/2,Y,Z-.1,thick,p['finger_w'],p['finger_h']+.1,.32)
        finger=finger.edges('>Z').chamfer(.22)
        groove=cq.Workplane('XZ',origin=(X+inner+thick+.65-p['groove'],Y,neck)).circle(.65).extrude(p['finger_w'],both=True)
        finger=finger.cut(groove).rotate((X,Y,0),(X,Y,1),90*i)
        chuck=chuck.union(finger)
    y=p['leaf_offset']; t=p['leaf_t']; l=p['leaf_len']; s=p['anchor']; lift=A+p['leaf_tip']
    path=[(-.7,y+t),(-.7,y),(.1,lift),(.6,lift),(3,y),(l,y),(l,y+t)]
    pawl=cq.Workplane('XY',origin=(X,Y,H)).polyline(path).close().extrude(p['leaf_h'])
    pawl=pawl.union(box(X+l+s/2-.5,Y+y+t/2,H,s,s,p['leaf_h'],1.2))
    return dict(dial=item(wheel,SEA,[180,0,0]),collet=item(chuck,GOLD),pawl=item(pawl,INK))

def press(p):
    H=p['height']; xp=p['opener_x']; step=p['opener_pitch']; mid=xp+step/2
    y=p['opener_y']; py=p['pivot_y']; a=p['arm_h']; z=H+p['contact']; axis=z+a/2
    d=p['rail_d']; th=p['rail_h']; ear=p['ear']; width=step*2+ear
    rail=box(mid,py,H,width,d,th,1.6)
    for x in (mid-step,mid,mid+step):
        cheek=box(x,py,H,ear,d,axis+p['ear_extra']-H,1.2)
        if p['edge']: cheek=cheek.edges('>Z').fillet(p['edge'])
        rail=rail.union(cheek)
    pinplane=cq.Workplane('YZ',origin=(mid-width,py,axis))
    rail=rail.cut(pinplane.circle(p['pin_bore']/2).extrude(width*2))
    stop=box(mid,p['stop_y'],H,p['stop_w'],p['stop_d'],p['contact'],2.)
    out=dict(hinge=item(rail,SLATE,[90,0,0]),stop=item(stop,SLATE))
    for i,mode in enumerate(['mx','box']):
        x=xp+i*step; size=p['head']; ht=p['head_h']; win=p['pin_window']
        die=box(x,y,H,size,size,ht,2.5).cut(box(x,y,H-1,win,win,ht+2))
        ri=p['jaw_in']; ro=ri+p['jaw_t']; rt=ri+p['jaw_tip']; h=p[mode+'_lift']
        profile=[(ri,-.15),(ro,-.15),(ro,p['ramp_base']),(rt,h),(ri,h)]
        for side in [-1,1]:
            for off in ([0] if i else [-p['mx_pair'],p['mx_pair']]):
                tooth=cq.Workplane('XZ',origin=(x,y+off,H+ht)).polyline([(side*r,v) for r,v in profile]).close().extrude(p[mode+'_w']/2,both=True)
                tooth=tooth.edges('>Z').fillet(p['tip_round'])
                die=die.union(tooth)
        length=p['arm_d']; win=p['window']; center=py+length/2-p['pivot_end']
        arm=box(x,center,z,p['arm_w'],length,a,3.5)
        if p['edge']: arm=arm.edges('>Z').fillet(p['edge']).edges('<Z').chamfer(.4)
        arm=arm.cut(cq.Workplane('YZ',origin=(x-step,py,axis)).circle(p['bush']/2).extrude(step*2))
        arm=arm.cut(box(x,y,z-1,win,win,a+2,1.6))
        if p['edge']:
            for j in range(p['grip_n']):
                arm=arm.cut(box(x,center+length/2-p['grip_offset']-j*p['grip_pitch'],z+a-p['engrave'],p['grip_len'],p['grip_w'],2,.5))
            typ=cq.Workplane('XY',origin=(x,y+win,z+a-p['engrave'])).text(mode.upper(),p['arm_type'],2,font='DejaVu Sans',kind='bold',combine=False)
            arm=arm.cut(typ)
        angle=p['open_'+mode]
        out[mode]=item(die,INK)
        out[mode+'_arm']=item(arm.rotate((0,py,axis),(1,py,axis),angle),GOLD if i==0 else MINT,[-angle,0,0])
    return out

def build(p):
    assert p['relief']>p['mx']+p['allowance'] and p['pitch']-p['relief']>=1.2
    assert p['test_h']-p['plate']-p['test_well']-p['mag_z']>=1.2
    assert p['opener_pitch']-p['ear']>p['arm_w']
    parts={**station(p),**indexing(p),**press(p)}
    return register_tools(p,parts)

def register_tools(p,parts):
    # Bottom keys locate the load paths. Only the pawl anchor is bonded.
    H=p['height']; s=p['opener_pitch']; x=p['opener_x']; mid=x+s/2
    h=p['register']; gap=p['reg_gap']; pad=p['anchor']; w=p['head']
    layouts=[('hinge',mid,p['pivot_y'],2*s+p['ear']-2*p['reg_inset'],p['rail_d']-2*p['rail_shoulder'],1.2),
             ('stop',mid,p['stop_y'],p['stop_w'],p['stop_d'],2.),
             ('pawl',p['wheel_x']+p['leaf_len']+pad/2-.5,p['wheel_y']+p['leaf_offset']+p['leaf_t']/2,pad,pad,1.2),
             ('mx',x,p['opener_y'],w,w,2.5),('box',x+s,p['opener_y'],w,w,2.5)]
    for name,x,y,l,d,r in layouts:
        key=box(x,y,H-h,l,d,h+.1,r)
        if name in ('mx','box'):
            opening=p['pin_window']
            key=key.cut(box(x,y,H-h-1,opening,opening,h+2))
        if name=='pawl':parts[name]['print_rotate']=[180,0,0]
        parts[name]['shape']=parts[name]['shape'].union(key)
        socket=box(x,y,H-h,l+2*gap,d+2*gap,h+1,r+gap)
        parts['deck']['shape']=parts['deck']['shape'].cut(socket)
    return parts
