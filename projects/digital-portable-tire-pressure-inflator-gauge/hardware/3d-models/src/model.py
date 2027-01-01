"""AirGauge Tire 88 | Creative Guild | MIT | mm. Local (u,v,d) -> CAD (u,-d,v)."""
import cadquery as cq
from math import radians, tan, sin, cos

PARAMS = dict(height=136., width=78., depth=46., pad=2.4, corner=11., wall=2.4,
    split=27.8, face=37.9, deck=2.2, plate=2., plate_w=67.6, plate_h=130.,
    grip_h=95., grip_z=13.8, grip_w=19., grip_r=5.,
    tilt=12., screen_y=22., bezel_w=56., bezel_h=43., bezel_r=7., bumper_start=49., bumper_angle=44., bumper_depth=[2.6,26.],
    key_x=14.3, key_rows=[-11.6,-32.2], key_w=23.8, key_h=16.8, key_r=6., key_d=40.6,
    clip_y=54.5, clip_w=37., clip_h=13.4, clip_base=34.,
    tag_y=-53.5, tag_w=43., tag_h=10., tag_t=1.5, tag_r=3.,
    pcb_w=52., pcb_h=78., pcb_y=-10., pcb_t=1.6, pcb_pitch_x=44., pcb_pitch_y=70.,
    pcb_post=7., post_h=2.4, pcb_pilot=2., pilot_depth=4.8, pcb_clear=2.9,
    case_x=27., case_y=58., boss=9., bore=3.5, cbore=6.6, counter=2.7, pilot=2.4, thread_depth=7.6,
    cable_w=12., cable_h=6., cable_x=13., cable_y=49., seat=34.25, support=1.7,
    opening=32.6, opening_h=34.6, opening_r=1.1, lens_w=37., lens_h=38.5, lens_t=1.5, lens_seat=1.65, lens_r=3.8,
    key_lip=1.4, key_step=1.3, slide=.30, gap=.25, key_travel=.5,
    grip_web=1.45, bars=12, bar_pitch=7.4, bar_w=4.4, grip_adh=.15,
    clip_d=40., clip_r=4.2, clip_mouth=6.8, clip_rim=.8,
    port_x=-13., port_d=14., port_dia=10.6, port_flat=20., port_thick=4.4,
    lamp_x=12., lamp_d=14., lamp_w=21., lamp_h=9., lamp_r=3.6, lamp_t=1.8, lamp_lip=1.8,
    vent_w=3.2, vent_h=15., vent_pitch=5.6, vents=9, intake_y=29., vent_r=1.5,
    battery=[66.8,58.,20.], battery_y=-16., battery_d=3.5, pump=[60.,22.,22.], pump_y=29., pump_d=3.1,
    fences=[-47.,15.4], fence_w=60., fence_t=1.8, fence_h=16.,
    slack=.2, over=1., plate_corner=9., turn=90., icon_size=9., icon_line=1.6, engrave=.55,
    letter_depth=.30, letter_pitch=4.65, letter_width=.65, letter_size=.56,
    lamp_seat=3.6, rim=1.55, rear_edge=1.35, seam=.4, groove_w=3.4, groove_h=1.5,
    stripe_x=23., stripe_count=5, stripe_step=4.2, stripe_angle=28., stripe_depth=.75,
    lcd=[31.4,33.4,2.2], lcd_bond=.2, pcb_head=4.4, pcb_head_h=1.55)
C = dict(tray='#303D4B', cover='#FFA619', grip='#18212D', bezel='#192431',
         glass='#0D1D2A', key='#253447', power='#F34B20', divider='#657788', light='#E5F6FF')


def box(w,h,z0,z1,r=0,x=0,y=0):
    a=cq.Workplane('XY').box(w,h,z1-z0,centered=(True,True,False))
    if r: a=a.edges('|Z').fillet(r)
    return a.translate((x,y,z0))


def tilt(a,p):
    return a.rotate((0,0,0),(1,0,0),p['tilt']).translate((0,p['screen_y'],p['depth']-p['bezel_h']/2*tan(radians(p['tilt']))))


def part(a,c,rx=-90):
    return dict(shape=a.rotate((0,0,0),(1,0,0),90),color=C[c],print_rotate=[rx,0,0])


def cyl(d,z0,z1,x=0,y=0):
    return cq.Workplane('XY').center(x,y).circle(d/2).extrude(z1-z0).translate((0,0,z0))


def end(a,v,d):
    # Extrude in +v, with the local sketch's vertical axis pointing toward the back.
    return a.rotate((0,0,0),(1,0,0),-90).translate((0,v,d))


def pattern(dx,dy,y0=0):
    return [(i*dx,y0+j*dy) for i in [-1,1] for j in [-1,1]]


def keys(p):
    for i,name in enumerate(['minus','plus','mode','power']):
        yield name,(2*(i%2)-1)*p['key_x'],p['key_rows'][i//2]


def grille(p):
    q=cq.Workplane('XY')
    for j in range(p['vents']):
        u=(j-(p['vents']-1)/2)*p['vent_pitch']
        q=q.add(box(p['vent_w'],p['vent_h'],-p['over'],p['wall']+p['over'],p['vent_r'],u))
    return q


def chassis(p):
    w,h,r=p['width']-2*p['pad'],p['height'],p['corner']
    t,s,f,e=p['wall'],p['split'],p['face'],p['over']
    top=h/2
    level=s-p['plate']
    rear=box(w,h,0,s,r).edges('<Z').chamfer(p['rear_edge']).edges('>Z').chamfer(p['seam']).cut(box(w-2*t,h-2*t,t,s+e,r-t))
    rear=rear.cut(end(grille(p),-top,p['port_d'])).cut(grille(p).translate((0,p['intake_y'],0)))
    for y in p['fences']:
        rear=rear.union(box(p['fence_w'],p['fence_t'],t-e,p['fence_h'],y=y))
    px,pz=p['port_x'],p['port_d']
    rear=rear.union(end(cyl(p['port_flat'],-p['port_thick'],-t+e,px),top,pz))
    rear=rear.cut(end(cyl(p['port_dia'],-p['port_thick']-e,e,px),top,pz))
    lx,lz=p['lamp_x'],p['lamp_d']
    aw,ah,ar=p['lamp_w'],p['lamp_h'],p['lamp_r']
    lip,g=p['lamp_lip'],p['gap']
    rear=rear.union(end(box(aw+2*lip,ah+2*lip,-p['lamp_seat'],-t+e,ar+lip,lx),top,lz))
    rear=rear.cut(end(box(aw-2*lip,ah-2*lip,-p['lamp_seat']-e,e,ar-lip,lx),top,lz))
    rear=rear.cut(end(box(aw+2*g,ah+2*g,-p['lamp_t'],e,ar+g,lx),top,lz))
    lamp=end(box(aw,ah,-p['lamp_t'],0,ar,lx),top,lz)
    div=box(p['plate_w'],p['plate_h'],level,s,p['plate_corner'])
    div=div.cut(box(p['cable_w'],p['cable_h'],level-e,s+e,e,p['cable_x'],p['cable_y']))
    for x,y in pattern(p['pcb_pitch_x']/2,p['pcb_pitch_y']/2,p['pcb_y']):
        z=s+p['post_h']
        div=div.union(cyl(p['pcb_post'],s-e,z,x,y)).cut(cyl(p['pcb_pilot'],z-p['pilot_depth'],z+e,x,y))
    lid=box(w,h,s,f,r).edges('>Z').fillet(p['rim']).edges('<Z').chamfer(p['seam']).cut(box(w-2*t,h-2*t,s-e,f-p['deck'],r-t))
    for x,y in pattern(p['case_x'],p['case_y']):
        rear=rear.union(cyl(p['boss'],t-e,level,x,y)).cut(cyl(p['bore'],-e,s+e,x,y)).cut(cyl(p['cbore'],-e,p['counter'],x,y))
        div=div.cut(cyl(p['bore'],level-e,s+e,x,y))
        lid=lid.union(cyl(p['boss'],s,f-e,x,y)).cut(cyl(p['pilot'],s-e,s+p['thread_depth'],x,y))
    return rear,div,lid,lamp


def display(p,lid):
    a,b,r,y=p['bezel_w'],p['bezel_h'],p['bezel_r'],p['screen_y']
    g,seat,sup=p['gap'],p['seat'],p['support']
    f,D=p['face'],p['depth']
    lid=lid.union(box(a+2*sup,b+2*sup,seat-sup,f,r+sup,y=y))
    lid=lid.cut(box(a+2*g,b+2*g,seat,D,r+g,y=y))
    lid=lid.cut(box(a-4*sup,b-3*sup,p['split'],D,r-sup,y=y))
    frame=box(a,b,seat,D+p['over'],r,y=y).cut(tilt(box(2*a,2*b,0,b),p))
    m,l,lr=p['lens_w'],p['lens_h'],p['lens_r']
    q,z=p['opening'],p['lens_seat']
    frame=frame.faces('>Z').edges().chamfer(.7)
    for sign in [-1,1]:
        for i in range(p['stripe_count']):
            v=(i-(p['stripe_count']-1)/2)*p['stripe_step']
            notch=box(p['groove_w'],p['groove_h'],-p['stripe_depth'],p['over'],.55)
            notch=notch.rotate((0,0,0),(0,0,1),sign*p['stripe_angle']).translate((sign*p['stripe_x'],v,0))
            frame=frame.cut(tilt(notch,p))
    frame=frame.cut(tilt(box(m+2*g,l+2*g,-z,b,lr+g),p))
    frame=frame.cut(tilt(box(q,p['opening_h'],-b,b,p['opening_r']),p))
    window=tilt(box(m,l,-z,-z+p['lens_t'],lr),p)
    return lid,frame,window


def controls(p,lid,parts):
    f=p['face']
    deck=f-p['deck']
    for name,x,y in keys(p):
        a,b,r=p['key_w'],p['key_h'],p['key_r']
        g,k=p['slide'],p['key_step']
        lid=lid.cut(box(a+2*g,b+2*g,p['split'],p['depth'],r+g,x,y))
        key=box(a,b,deck-p['over'],p['key_d'],r,x,y).edges('>Z').fillet(p['rim'])
        key=key.cut(symbol(p,name).translate((x,y,p['key_d'])))
        key=key.union(box(a+2*k,b+2*k,deck-p['key_lip'],deck,r+k,x,y))
        parts[name]=part(key,'power' if name=='power' else 'key')
    g=p['gap']
    a,b,r,y=p['tag_w'],p['tag_h'],p['tag_r'],p['tag_y']
    base=f-p['tag_t']+p['slack']
    lid=lid.union(box(a+2*p['support'],b+2*p['support'],base-p['support'],f,r+p['support'],y=y))
    lid=lid.cut(box(a+2*g,b+2*g,base,p['depth'],r+g,y=y))
    tag=box(a,b,base,base+p['tag_t'],r,y=y).edges('>Z').chamfer(.3)
    parts['badge']=part(tag.cut(wordmark(p).translate((0,y,base+p['tag_t']))),'bezel')
    return lid


def holder(p,lid):
    a,b,y=p['clip_w'],p['clip_h'],p['clip_y']
    d,r,g=p['clip_d'],p['clip_rim'],p['gap']
    f,D,B=p['face'],p['depth'],p['clip_base']
    t=p['support']
    lid=lid.union(box(a+2*t,b+2*t,B-t,f,r+t,y=y)).cut(box(a+2*g,b+2*g,B,D,r+g,y=y))
    clip=box(a,b,B,D,r,y=y).edges('>Z').fillet(.65)
    bore=cyl(2*p['clip_r'],-a,a).rotate((0,0,0),(0,1,0),90).translate((0,y,d))
    clip=clip.cut(bore).cut(box(2*a,p['clip_mouth'],d,D+t,y=y))
    return lid,clip


def grip(p,sign):
    face=p['width']/2
    web=face-p['pad']+p['grip_web']
    w,h=p['grip_w'],p['grip_h']
    base=box(w,h,face-p['pad']+p['grip_adh'],web,p['grip_r'])
    for j in range(p['bars']):
        y=(j-(p['bars']-1)/2)*p['bar_pitch']
        bar=box(w-2*p['over'],p['bar_w'],web-p['slack'],face,p['bar_w']/2-p['slack'],y=y)
        base=base.union(bar.edges('>Z').fillet(.65))
    return base.rotate((0,0,0),(0,1,0),sign*p['turn']).translate((0,0,p['grip_z']))


def symbol(p,name):
    s,t=p['icon_size'],p['icon_line']
    d=p['engrave']
    def bar(a,b,y=0): return box(a,b,-d,d,t*.38,y=y)
    if name=='minus': return bar(s,t)
    if name=='plus': return bar(s,t).union(bar(t,s))
    if name=='mode':
        points=[(-.5,-.42),(-.5,.42),(-.30,.42),(0,.035),(.30,.42),(.5,.42),(.5,-.42),(.31,-.42),(.31,.14),(0,-.25),(-.31,.14),(-.31,-.42)]
        return cq.Workplane('XY').polyline([(s*x,s*y) for x,y in points]).close().extrude(d,both=True)
    ring=cyl(s,-d,d).cut(cyl(s-2*t,-2*d,2*d)).cut(box(2.5*t,s,-2*d,2*d,y=s/2))
    return ring.union(bar(t,s*.54,s*.29))


def corner_pad(p,i,j):
    w,h,r=p['width']-2*p['pad'],p['height'],p['corner']
    t,g=p['pad'],p['grip_adh']
    start=p['bumper_start']
    a,b=p['bumper_depth']
    outer=box(w+2*t,h+2*t,a,b,r+t).edges('not |Z').chamfer(.65)
    inner=box(w+2*g,h+2*g,0,p['face'],r+g)
    u,v=w/2-r,h/2-r
    edge=v+(w-u)*tan(radians(p['bumper_angle']))
    crop=cq.Workplane('XY').polyline([(i*x,j*y) for x,y in [(u,start),(w,start),(w,edge),(u,v)]]).close().extrude(p['face'])
    return outer.cut(inner).intersect(crop)


def wordmark(p):
    # Original single-stroke lettering, drawn in a five by seven grid.
    strokes={'A':['000617475650','0353'], 'I':['0050','0757','2720'],
             'R':['00074756544303','3350'], 'G':['56471706011040515333'],
             'U':['070110405157'], 'E':['57070050','0343']}
    z=p['letter_depth']
    label=cq.Workplane('XY')
    seen=set()
    for i,ch in enumerate('AIRGAUGE'):
        for code in strokes[ch]:
            pts=[(float(a),float(b)) for a,b in zip(code[::2],code[1::2])]
            for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
                dx,dy=x1-x0,y1-y0
                length=(dx*dx+dy*dy)**.5
                half=p['letter_width']/2
                scale=p['letter_size']
                xp=(i-3.5)*p['letter_pitch']
                quad=[(xp+scale*(x-2.5)+sign*dy*half/length,scale*(y-3.5)-sign*dx*half/length) for x,y,sign in [(x0,y0,-1),(x0,y0,1),(x1,y1,1),(x1,y1,-1)]]
                label=label.add(cq.Workplane('XY').polyline(quad).close().extrude(z,both=True))
                for x,y in [(x0,y0),(x1,y1)]:
                    if (i,x,y) in seen: continue
                    seen.add((i,x,y))
                    label=label.add(cyl(2*half,-z,z,xp+scale*(x-2.5),scale*(y-3.5)))
    return label.combine()


def build(p):
    rear,div,lid,lamp=chassis(p)
    lid,frame,window=display(p,lid)
    lid,clip=holder(p,lid)
    out={}
    lid=controls(p,lid,out)
    parts={'tray':part(rear,'tray'),'cover':part(lid,'cover',p['turn']),'divider':part(div,'divider'),
           'bezel':part(frame,'bezel'),'glass':part(window,'glass',-p['turn']-p['tilt']),
           'lamp':part(lamp,'light',0),'keeper':part(clip,'grip')}
    for sign,name in [(-1,'left'),(1,'right')]:
        parts['grip_'+name]=part(grip(p,sign),'grip')
        parts['grip_'+name]['print_rotate']=[-p['turn'],-sign*p['turn'],0]
        for j,pos in [(-1,'low'),(1,'high')]:
            parts['guard_'+name+'_'+pos]=part(corner_pad(p,sign,j),'grip',p['turn']*(j-1))
    parts['keeper']['print_rotate']=[-p['turn'],p['turn'],0]
    parts.update(out)
    return parts
