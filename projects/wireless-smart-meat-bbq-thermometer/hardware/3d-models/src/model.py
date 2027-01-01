"""RoastProbe BLE | Creative Guild 2026 | MIT. Millimetres.
Local (u,v,d) = right, top edge, toward viewer from back. CAD (X,Y,Z)=(u,-d,v).
"""
import cadquery as cq
from math import radians, sin, cos

PARAMS = dict(width=118., height=64., depth=26., corner=11., seam=16.25,
    bond=.30, rise=1.6, bevel=3.1, reel=3., reel_start=5.9, reel_span=4.7,
    cavity_w=104., cavity_h=52., cavity_r=4.0, floor=7.8, roof=3.9,
    pitch_x=96., pitch_y=44., seat=12., boss_od=7.4, pilot=3.5, pilot_depth=4.2,
    mag_x=41., mag_y=12.5, magnet_pocket=10.5, magnet_depth=3.55,
    store_y=21.4, store_pitch=5., store_z=2.95, store_d=3.5,
    lens_u=-20., lens_w=63., lens_h=42., lens_r=6.8, lens_t=2.2,
    lens_step=1.2, window_w=51., window_h=26., window_r=2., fit=.25,
    key_u=33.5, key_v=10.6, key_pitch=20., key_size=16.5, key_r=7.,
    preset_w=36.5, preset_h=15., preset_v=-10.4, skirt_step=.85, travel=.5, neck=2.6,
    flex=1.65, pad_w=39., pad_h=42., pad_r=6., pad_t=1.2, pad_bed=.65,
    bump_d=4., bump_z=16.3, symbol_w=7.6, symbol_t=1.45, mark=.48,
    port_pitch=50., jack_hole=5.6, jack_w=15., jack_h=8.2, usb_w=18., usb_h=8.4,
    usb_slot_w=12.4, usb_slot_h=6.4, usb_r=2.3, cap_r=3., cap_step=1.8,
    cap_t=1.6, plug_length=1.65, plug_slack=.12, pull=2.3,
    pivot_v=10.5, pivot_d=3.2, arm_t=5.5, arm_w=30., rocker=6.4, arm_end=-27.0,
    angle=45., pin_bore=2.5, ear_bore=2.4, ear_w=6., ear_h=8., ear_gap=.5,
    ear_bottom=.35, well=6.4, swing_gap=.6, stop_margin=1.6,
    arm_cut_w=20., arm_cut_h=23., arm_cut_r=4., arm_cut_v=-11., arm_r=4., face_round=.85, shell_round=.75, glass_round=.55,
    stand_round=.45, port_round=.45, grip_pitch=2.5, grip_w=10., grip_t=1.2, grip_depth=.5)
INK='#18353A'
BONE='#F3E9D7'
SPICE='#E66431'
SAGE='#74BDAA'
AX=(1,0,0)
O=(0,0,0)

def rr(w,h,r,z,t,x=0,y=0):
    q=cq.Workplane('XY').box(w,h,t,centered=(True,True,False))
    if r: q=q.edges('|Z').fillet(r)
    return q.translate((x,y,z))

def cyl(d,z,t,x,y):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(t)

def cross(d,x,length,y,z):
    return cq.Workplane('YZ',origin=(x,y,z)).circle(d/2).extrude(length)

def world(q,color,a=-90):
    return dict(shape=q.rotate(O,AX,90),color=color,print_rotate=a if isinstance(a,list) else [a,0,0])

def keys(p):
    for s,name in ((-1,'minus'),(1,'plus')):
        yield name,p['key_u']+s*p['key_pitch']/2,p['key_v'],p['key_size'],p['key_size'],p['key_r']
    yield 'preset',p['key_u'],p['preset_v'],p['preset_w'],p['preset_h'],p['key_r']

def stop_depth(p):
    a=radians(p['angle'])
    return p['pivot_d']+p['rocker']*sin(a)+p['arm_t']/2*cos(a)

def make_stand(p,base,out):
    v,z,w,t=(p[k] for k in ('pivot_v','pivot_d','arm_w','arm_t'))
    j,k,s=p['swing_gap'],p['well'],p['stop_margin']
    end=p['arm_end']; top=v+p['rocker']; stop=stop_depth(p)
    # The upper edge traces a circular path until it hits the flat stop.
    ymax=v+(p['rocker']**2+(t/2)**2)**.5+j
    ymin=v-t/2-j
    roof=rr(w+2*j+2*s,ymax-ymin+2*s,s,p['floor']-1,stop+s-p['floor']+1,0,(ymax+ymin)/2)
    pocket=rr(w+2*j,ymax-end+j,0,-1,k+1,0,(ymax+end-j)/2)
    deep=rr(w+2*j,ymax-ymin,0,-1,stop+1,0,(ymax+ymin)/2)
    ew,eh,eg=p['ear_w'],p['ear_h'],p['ear_gap']
    side=w/2+eg+ew/2
    recess=rr(2*side+ew+2*p['fit'],eh+2*p['fit'],0,-1,k+1,0,v)
    base=base.union(roof).cut(pocket).cut(deep).cut(recess)
    arm=rr(w,top-end,0,z-t/2,t,0,(top+end)/2).edges('|Z and <Y').fillet(p['arm_r'])
    arm=arm.cut(rr(p['arm_cut_w'],p['arm_cut_h'],p['arm_cut_r'],-1,k+2,0,p['arm_cut_v']))
    arm=arm.edges('<Z').fillet(p['stand_round'])
    for i in (-.5,.5):
        arm=arm.cut(rr(p['grip_w'],p['grip_t'],.5,z-t/2-1,1+p['grip_depth'],0,v+p['rocker']/2+i*p['grip_pitch']))
    arm=arm.cut(cross(p['pin_bore'],-w,w*2,v,z))
    out['rocker']=world(arm,'#44716B')
    for sign,label in ((-1,'L'),(1,'R')):
        ear=rr(ew,eh,.6,p['ear_bottom'],k-p['fit']-p['ear_bottom'],side*sign,v)
        ear=ear.cut(cross(p['ear_bore'],side*sign-ew,ew*2,v,z))
        out['bearing_'+label]=world(ear,INK)
    return base

def port(p,usb,x):
    # Local connector axes: normal is +Z, transverse is X. Rotate to the case edge.
    w,h=(p['usb_w'],p['usb_h']) if usb else (p['jack_w'],p['jack_h'])
    z=(p['width'] if usb else p['height'])/2-p['cap_step']
    c=p['fit']; r=p['cap_r']; e=p['plug_slack']; t=p['cap_t']; l=p['plug_length']
    pocket=rr(w+2*c,h+2*c,r+c,z,t+1)
    cap=rr(w,h,r,z+p['cap_step']-t,t)
    cap=cap.edges('>Z').fillet(p['port_round'])
    def plug(feel,z0,height):
        if usb: return rr(p['usb_slot_w']-2*feel,p['usb_slot_h']-2*feel,p['usb_r']-feel,z0,height)
        return cyl(p['jack_hole']-2*feel,z0,height,0,0)
    tool=pocket.union(plug(0,z-h,h+t))
    cap=cap.union(plug(e,z-l,l+p['cap_step']-t+.2).edges('<Z').chamfer(.28))
    # Small notch for a fingernail on the long end of each cap.
    cap=cap.cut(cyl(p['pull']*2,z-.2,t+1,w/2+p['pull']/2,0))
    def place(q):
        q=q.rotate(O,AX,-90)
        if usb: q=q.rotate(O,(0,0,1),-90)
        return q.translate((x,0,p['seam']))
    return place(tool),place(cap)

def button_mark(p,name,x,y):
    w,t,z=p['symbol_w'],p['symbol_t'],p['depth']-p['mark']
    def bar(a,b,u,v): return rr(a,b,min(a,b)*.45,z,p['mark']+1,u,v)
    if name=='minus': return bar(w,t,x,y)
    if name=='plus': return bar(w,t,x,y).union(bar(t,w,x,y))
    return [bar(t,w if not i else w*.72,x+i*t*2.3,y).rotate((x,y,0),(x,y,1),-18) for i in (-1,0,1)]

def build(p):
    w,h,d,r=(p[k] for k in ('width','height','depth','corner'))
    m=p['seam']; a=m-p['bond']/2; b=m+p['bond']/2; f=d-p['rise']; c=p['fit']
    out={}
    base=rr(w,h,r,0,a).edges('<Z').chamfer(1.0)
    g,z,l=p['reel'],p['reel_start'],p['reel_span']
    core=rr(w-2*g,h-2*g,r-g,z-1,l+2)
    groove=rr(w+2,h+2,r,z,l).cut(core)
    base=base.cut(groove).edges('>Z').fillet(.4)
    lid=rr(w,h,r,b,f-b).edges('>Z').chamfer(p['bevel']).edges('>Z').fillet(p['shell_round']).edges('<Z').fillet(.4)
    recess=rr(p['cavity_w'],p['cavity_h'],p['cavity_r'],p['floor'],f-p['roof']-p['floor'])
    base=base.cut(recess); lid=lid.cut(recess)
    for i in (-1,1):
        for j in (-1,1):
            x,y=i*p['pitch_x']/2,j*p['pitch_y']/2
            base=base.union(cyl(p['boss_od'],p['floor']-1,p['seat']-p['floor']+1,x,y))
            base=base.cut(cyl(p['pilot'],p['seat']-p['pilot_depth'],p['pilot_depth']+1,x,y))
            base=base.cut(cyl(p['magnet_pocket'],-1,p['magnet_depth']+1,i*p['mag_x'],j*p['mag_y']))
    for y in (p['store_y'],p['store_y']+p['store_pitch']):
        base=base.cut(cross(p['store_d'],-w/2-1,w+2,y,p['store_z']))
    base=make_stand(p,base,out)
    for i,name,color in ((-1,'cap_A',SPICE),(1,'cap_B',SAGE),(0,'cap_USB',INK)):
        tool,cap=port(p,i==0,i*p['port_pitch']/2)
        base=base.cut(tool); lid=lid.cut(tool)
        out[name]=world(cap,color,[0,90,0] if i==0 else 180)
    x=p['lens_u']; z=f-p['lens_step']
    lid=lid.cut(rr(p['window_w'],p['window_h'],p['window_r'],b-1,d-b+2,x))
    lid=lid.cut(rr(p['lens_w']+2*c,p['lens_h']+2*c,p['lens_r']+c,z,d-z+1,x))
    glass=rr(p['lens_w'],p['lens_h'],p['lens_r'],z+c,p['lens_t'],x).edges('>Z').fillet(p['glass_round'])
    # A single soft keypad bonds to the inside around the outside perimeter only.
    bed=f-p['roof']+p['pad_bed']; lower=bed-c-p['pad_t']
    lid=lid.cut(rr(p['pad_w']+2*c,p['pad_h']+2*c,p['pad_r']+c,b-1,bed-b+1,p['key_u']))
    pad=rr(p['pad_w'],p['pad_h'],p['pad_r'],lower,p['pad_t'],p['key_u'])
    for name,x,y,kw,kh,kr in keys(p):
        top=f-p['skirt_step']; n=p['neck']; q=n-p['flex']
        lid=lid.cut(rr(kw+2*c,kh+2*c,kr+c,top,d-top+1,x,y))
        lid=lid.cut(rr(kw-2*q,kh-2*q,kr-q,b-1,d-b+2,x,y))
        stem=rr(kw-2*n,kh-2*n,kr-n,lower+.2,top+p['travel']-lower,x,y)
        face=rr(kw,kh,kr,top+p['travel'],d-top-p['travel'],x,y)
        face=face.edges('>Z').fillet(p['face_round'])
        for mark in ([button_mark(p,name,x,y)] if name!='preset' else button_mark(p,name,x,y)):
            face=face.cut(mark)
        bump=cyl(p['bump_d'],p['bump_z'],lower-p['bump_z']+.2,x,y)
        pad=pad.union(stem).union(face).union(bump)
    out['tray']=world(base,INK)
    out['fascia']=world(lid,BONE,90)
    out['glass']=world(glass,'#0B2228')
    out['keymat']=world(pad,INK,90)
    return {k:out[k] for k in ('tray','fascia','glass','keymat','rocker','bearing_L','bearing_R','cap_A','cap_B','cap_USB')}
