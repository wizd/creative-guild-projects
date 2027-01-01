# SPDX-License-Identifier: MIT
"""StreamKey LCD / Creative Guild #81. Assembly datum = centre of desk footprint."""
import cadquery as cq
from math import sin, cos, radians

PARAMS = dict(width=132., depth=92., height=48., tilt=40., run=53.6, toe=-26.,
              corner=8., wall=2.4, sole=0.6, seam=4.6, foot_x=44., foot_y=35.,
              foot_d=12., foot_t=1.6, foot_play=.3, mask_w=94., mask_h=49.6,
              mask_r=5., mask_t=1.4, tape=.18, key=22., key_r=3.5,
              pitch_x=25., pitch_s=24.8, cap_gap=.25, rise=2.55, relief=.25,
              page_x=24., page_y=-36., page_w=24., page_h=9., page_r=4.4,
              page_gap=.25, page_t=1.8, page_sink=.9,
              pcb_w=114., pcb_h=74., pcb_t=1.2, pcb_y=5., mount_dx=106., mount_dy=66.,
              seat=6.8, pcb_hole=2.9, boss_d=8., melt=3.5, melt_depth=4.1,
              rail_x=61.65, rail_y=30., rail_d=8.1, lid_hole=2.9, head=5.8, counter=1.8,
              ballast_w=80., ballast_h=38., ballast_t=2., ballast_gap=.4, pocket=2.3,
              usb_z=10., port_w=16.4, port_h=7., port_r=1.65, recess=1.1,
              flare=.65, vent_count=15, vent_pitch=5.5, vent_width=2.6,
              vent_y=30., vent_max=16., vent_min=9., vent_r=1.25,
              screen_w=86., screen_h=55., screen_t=3.2, bond=.3, service=.4,
              module_w=22., module_h=23., module_t=3.2, edge=.8, soft=1.5, fold=3.0,
              arrow_stroke=1.3, arrow_depth=.45, arrow_span=2.3, status_d=2.3,
              status_depth=.55, status_pitch=5., rim=.35)


def rounded(x,y,a,b,z,h,r):
    return (cq.Workplane('XY').box(a,b,h,centered=(True,True,False))
            .edges('|Z').fillet(r).translate((x,y,z)))


def cylinder(x,y,z,d,h):
    return cq.Workplane('XY').center(x,y).circle(d/2).extrude(h).translate((0,0,z))


def frame(p):
    t=radians(p['tilt'])
    return p['toe'], p['height']-p['run']*sin(t), cos(t), sin(t)


def slope(q,p):
    y,z,_,_=frame(p)
    return q.rotate((0,0,0),(1,0,0),p['tilt']).translate((0,y,z))


def wedge(p,inset=0):
    y,z,c,s=frame(p)
    a,b,h=p['width'],p['depth'],p['height']
    d=b/2-inset
    start=y+inset*s/(1+c)
    low=p['seam']-inset
    section=[(-d,low),(-d,z-inset),(start,z-inset),(start+p['run']*c,h-inset),(d,h-inset),(d,low)]
    blank=cq.Workplane('YZ').polyline(section).close().extrude(a/2-inset,both=True)
    return blank.edges('|Z').fillet(p['corner']-inset)


def part(q,color,rx=0):
    return dict(shape=q,color=color,print_rotate=[rx,0,0])


def pcb_centres(p):
    return [(i*p['mount_dx']/2,p['pcb_y']+j*p['mount_dy']/2) for i in (-1,1) for j in (-1,1)]


def locks(p):
    return [(i*p['rail_x'],j*p['rail_y']) for i in (-1,1) for j in (-1,1)]


def usb_tool(p,extra,depth):
    return (rounded(0,p['usb_z'],p['port_w']+2*extra,p['port_h']+2*extra,-1,depth+1,p['port_r']+extra)
            .rotate((0,0,0),(1,0,0),90).translate((0,p['depth']/2,0)))


def supports(p,base,body):
    level=p['seam']
    seat=p['seat']
    for x,y in pcb_centres(p):
        base=base.union(cylinder(x,y,level-.5,p['boss_d'],seat-level+.5))
        base=base.cut(cylinder(x,y,seat-p['melt_depth'],p['melt'],p['melt_depth']+1))
    gap=p['ballast_gap']
    base=base.cut(rounded(0,0,p['ballast_w']+2*gap,p['ballast_h']+2*gap,
                          level-p['pocket'],p['pocket']+1,1.))
    limit=wedge(p).translate((0,0,-p['wall']*.75))
    for x,y in locks(p):
        column=cylinder(x,y,level,p['rail_d'],p['height']).intersect(limit)
        body=body.union(column).cut(cylinder(x,y,level-1,p['melt'],p['melt_depth']+1))
        base=base.cut(cylinder(x,y,0,p['lid_hole'],level+1))
        base=base.cut(cylinder(x,y,0,p['head'],p['counter']+p['sole']))
    return base,body


def features(p,body):
    w=p['wall']
    body=body.cut(wedge(p,w))
    # Provide underside room for the inactive lips at both folds of the tilted panel.
    g=p['service']
    relief=rounded(0,p['run']/2,p['screen_w']+2*g,p['screen_h']+1.5*g,
                   -w-p['screen_t']-1,p['screen_t']+1-.05,.25)
    body=body.cut(slope(relief,p))
    body=body.cut(usb_tool(p,0,w+1)).cut(usb_tool(p,p['flare'],p['recess']))
    n=p['vent_count']//2
    for i in range(-n,n+1):
        length=p['vent_max']-(p['vent_max']-p['vent_min'])*(i/n)**2
        body=body.cut(rounded(i*p['vent_pitch'],p['vent_y'],p['vent_width'],length,
                              p['height']-w-1,w+2,p['vent_r']))
    return body


def shell(p):
    block=wedge(p)
    folds=[e for e in block.edges('|X').vals() if e.Length()>p['width']-.1]
    block=block.newObject(folds).fillet(p['fold'])
    block=block.faces('>Z').edges('>Y').fillet(p['soft'])
    block=block.edges('<Z').chamfer(p['rim'])
    _,z,_,_=frame(p)
    for i in (-1,0,1):
        block=block.cut(cylinder(i*p['status_pitch'],p['page_y'],z-p['status_depth'],p['status_d'],1))
    return features(p,block)


def page_key(p,i,x,z):
    y=p['page_y']
    page=rounded(x,y,p['page_w'],p['page_h'],z-p['page_sink'],p['page_t'],p['page_r'])
    page=page.edges('>Z').fillet(p['edge'])
    a=p['arrow_span']
    d=p['arrow_stroke']
    pts=[(-a/2,-a),(a/2,0),(-a/2,a),(-a/2-d,a),(a/2-d,0),(-a/2-d,-a)]
    cut=(cq.Workplane('XY').polyline([(i*(u+d/2),v) for u,v in pts]).close().extrude(1)
         .translate((x,y,z-p['page_sink']+p['page_t']-p['arrow_depth'])))
    return page.cut(cut)


def build(p):
    a,b,h=p['width'],p['depth'],p['height']
    y,z,c,s=frame(p)
    assert p['run']/2*s + p['mask_h']/2*s + (p['tape']+p['mask_t'])*c <= h-z+1e-6
    assert (p['run']+p['pitch_s']+p['key'])/2*s + p['rise']*c <= h-z+1e-6
    assert min(p['pitch_x'],p['pitch_s'])-p['key']-2*p['relief']>=1.2
    assert p['mask_h']-p['pitch_s']-p['key']>=2.4-1e-6
    assert p['rail_x']-p['rail_d']/2-p['pcb_w']/2>=.2
    base=rounded(0,0,a,b,p['sole'],p['seam']-p['sole'],p['corner'])
    base=base.edges('>Z').chamfer(p['rim']).edges('<Z').chamfer(p['edge'])
    body=shell(p)
    base,body=supports(p,base,body)
    mask=rounded(0,p['run']/2,p['mask_w'],p['mask_h'],p['tape'],p['mask_t'],p['mask_r'])
    mask=mask.edges('>Z').fillet(p['edge'])
    parts={}
    black='#202937'
    for row in (0,1):
        for col in (-1,0,1):
            x,v=col*p['pitch_x'], p['run']/2+(.5-row)*p['pitch_s']
            k,r,g=p['key'],p['key_r'],p['cap_gap']
            mask=mask.cut(rounded(x,v,k,k,0,p['mask_t']+p['tape']+1,r))
            cap=rounded(x,v,k-2*g,k-2*g,-p['wall'],p['wall']+p['rise'],r-g)
            cap=cap.edges('>Z').fillet(p['edge']).edges('<Z').chamfer(.2)
            parts['lens_'+str(3*row+col+2)]=part(slope(cap,p),'#44798C',-p['tilt'])
            e=p['relief']
            body=body.cut(slope(rounded(x,v,k+2*e,k+2*e,-p['wall']-1,p['wall']+2,r+e),p))
    for i in (-1,1):
        x=i*p['page_x']
        page=page_key(p,i,x,z)
        parts['page_'+('L' if i<0 else 'R')]=part(page,'#E7683D')
        g=p['page_gap']
        body=body.cut(rounded(x,p['page_y'],p['page_w']+2*g,p['page_h']+2*g,z-p['page_sink'],p['page_t'],p['page_r']+g))
        for j in (-1,1):
            pad=cylinder(i*p['foot_x'],j*p['foot_y'],0,p['foot_d'],p['foot_t'])
            parts['foot_'+str(2*(i+1)//2+(j+1)//2+1)]=part(pad,black)
            base=base.cut(cylinder(i*p['foot_x'],j*p['foot_y'],0,p['foot_d']+2*p['foot_play'],p['foot_t']))
    return dict(hood=part(body,'#DFDDD2',-90),tray=part(base,black),
                bezel=part(slope(mask,p),black,-p['tilt']),**parts)
