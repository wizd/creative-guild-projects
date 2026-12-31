# SPDX-License-Identifier: MIT
"""Myco / 菌光. CadQuery, millimetres, Z up. Viewer faces -Y."""
from math import radians, sin, cos, tan
import cadquery as cq

PARAMS = dict(
    height=120., base_h=53., base_r=38., belly_r=40., foot_r=41.5,
    foot_h=5., floor=2.6, wall=2., deck_t=2.4,
    pilot_r=34.5, pilot_h=6., pilot_wall=1.8, fit=.30, cuff_t=1.6,
    shade_r=53., crown_r=31.5, skin=.6, slope=46., top_round=1.2,
    rim_round=18., neck_round=4.,
    pm_w=50., pm_d=38., pm_h=20.9, pm_front=-23.5, pm_tape=.6,
    pm_gap=.45, rail_t=1.6, rail_h=5., rail_len=19., stop_w=8., stop_x=17.,
    divider_x=-1., divider_t=1.8, divider_top=36.,
    grille_n=5, slot_w=3.0, pitch=4.6, slot_start=4.4,
    slot_low=7.4, slot_high=34., slot_drop=.48,
    pad_xy=23., pad_d=10.4, pad_recess=.7,
    pcb_w=18., pcb_d=22.5, pcb_t=1.6, pcb_tape=1., pcb_back=34.35,
    usb_drop=1.65, usb_w=15.6, usb_h=8.2, usb_round=1.6,
    screw_x=29.9, boss_w=7.4, boss_depth=12., boss_bite=1.,
    drill_d=2., drill_depth=10., pass_d=3.,
    ring_d=50., ring_gap=.4, fence_t=1.4, fence_h=1.8,
    lead_w=10., lead_len=14., lead_end=1.7, lead_round=2.,
    cut_extra=1., edge=.45, lead_in=.55, sole_bevel=.65, foot_round=1.15,
    mark_z=42.7, mark_depth=.50, mark_t=1.35, mark_r=2.9,
    mark_fork=1.5, mark_length=11., mark_offset=3.2,
    board_margin=.3, trace_w=.85, trace_depth=.25,
)


def turn(points):
    return cq.Workplane('XZ').polyline(points).close().revolve()


def diffuser(p):
    # Meridian defined by tangential lines and arcs. The inner curve is a
    # concentric offset, so thickness on the cone is measured along its normal.
    z=p['height']; seat=p['base_h']+p['deck_t']; t=p['skin']
    ri=p['pilot_r']+p['fit']; ro=ri+p['cuff_t']
    a=p['slope']; s=sin(radians(a)); c=cos(radians(a))
    top=p['top_round']; rim=p['rim_round']; neck=p['neck_round']
    ct=(p['crown_r'],z-top)
    rb=p['shade_r']-rim
    cb=(rb,ct[1]+(top-rim)*c-(rb-ct[0]+(rim-top)*s)*s/c)
    rn=ro+neck
    cn=(rn,cb[1]-(rim+neck)*c-(rb-rn+(rim+neck)*s)*s/c)
    def pt(center,r,theta):
        return (center[0]+r*sin(radians(theta)),center[1]+r*cos(radians(theta)))
    def segment(w,center,r,start,end):
        return w.threePointArc(pt(center,r,(start+end)/2),pt(center,r,end))
    b=180-a
    cuff=seat+p['pilot_h']
    assert t<min(p['cuff_t'],top,rim) and cn[1]>cuff+p['cuff_t']-t, 'Increase height or crown_r for more cuff clearance'
    w=cq.Workplane('XZ').moveTo(0,z).lineTo(ct[0],z)
    w=segment(w,ct,top,0,a).lineTo(*pt(cb,rim,a))
    w=segment(w,cb,rim,a,b).lineTo(*pt(cn,-neck,b))
    w=segment(w,cn,-neck,b,90).lineTo(ro,seat).lineTo(ri,seat)
    w=w.lineTo(ri,cuff).lineTo(ro-t,cuff+p['cuff_t']-t).lineTo(ro-t,cn[1])
    w=segment(w,cn,-neck-t,90,b).lineTo(*pt(cb,rim-t,b))
    w=segment(w,cb,rim-t,b,a).lineTo(*pt(ct,top-t,a))
    return segment(w,ct,top-t,a,0).lineTo(0,z-t).close().revolve()


def block(x,y,z,dx,dy,dz):
    return cq.Workplane('XY',origin=(x,y,z)).box(dx,dy,dz,centered=(True,True,False))


def post(x,y,z,d,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(h)


def case_details(shell,p):
    f=p['floor']; e=p['cut_extra']; h=p['base_h']; r=p['base_r']
    y=p['pm_front']; g=p['pm_gap']; t=p['rail_t']; w=p['pm_w']; d=p['pm_d']
    # Match the plenum walls to the tapered exterior before joining them.
    limit=turn([(0,f),(p['belly_r']-p['wall']/2,f),(p['belly_r']-p['wall']/2,p['foot_h']),
                (r-p['wall']/2,h),(0,h)])
    for side in (-1,1):
        shell=shell.union(block(side*(w/2+g+t/2),y+d/2,f,t,p['rail_len'],p['rail_h']))
        shell=shell.union(block(side*p['stop_x'],y+d+g+t/2,f,p['stop_w'],t,p['rail_h']))
        for back in (-1,1):
            shell=shell.cut(post(side*p['pad_xy'],back*p['pad_xy'],-e,p['pad_d'],p['pad_recess']+e))
    for x,th in ((p['divider_x'],p['divider_t']),(-w/2-g-t/2,t),(w/2+g+t/2,t)):
        l=p['foot_r']+y-g
        vane=block(x,y-g-l/2,f,th,l,p['divider_top']-f).intersect(limit)
        shell=shell.union(vane)
    # Vertical round-ended vents can be bridged over their short dimension.
    for side in (-1,1):
        for i in range(p['grille_n']):
            x=side*(p['slot_start']+i*p['pitch'])
            high=p['slot_high']-p['slot_drop']*i*i
            low=p['slot_low']; width=p['slot_w']
            vent=(cq.Workplane('XZ',origin=(x,y,(low+high)/2))
                  .slot2D(high-low,width,90).extrude(p['foot_r']+y+e))
            shell=shell.cut(vent)
    # The PCB is mounted component side down on the underside of the deck.
    port_z=h-p['pcb_tape']-p['pcb_t']-p['usb_drop']
    low=port_z-p['usb_h']/2
    port=block(0,r,low,p['usb_w'],2*(r-p['pcb_back']+e),h-low+e*2)
    shell=shell.cut(port.edges('|Y').fillet(p['usb_round']))
    # Inclined root under each tapped ear, no floating cylinder.
    b=p['boss_w']; sx=p['screw_x']; outside=r-p['wall']+p['boss_bite']
    x0=sx-b/2; z0=h-p['boss_depth']
    lug=cq.Workplane('XZ',origin=(0,b/2,0)).polyline([
        (x0,h),(outside,h),(outside,z0-(outside-x0)),(x0,z0)]).close().extrude(b)
    for s in (-1,1):
        shell=shell.union(lug if s>0 else lug.mirror('YZ'))
        shell=shell.cut(post(s*sx,0,h-p['drill_depth'],p['drill_d'],p['drill_depth']+e))
    return shell


def deck_details(deck,p):
    h=p['base_h']; z=h+p['deck_t']; e=p['cut_extra']
    rr=p['ring_d']/2+p['ring_gap']
    fence=cq.Workplane('XY',origin=(0,0,z)).circle(rr+p['fence_t']).circle(rr).extrude(p['fence_h'])
    deck=deck.union(fence)
    for s in (-1,1):
        deck=deck.cut(post(s*p['screw_x'],0,h-e,p['pass_d'],p['deck_t']+2*e))
    feed=block(0,-rr+p['lead_end']+p['lead_len']/2,h-e,p['lead_w'],p['lead_len'],p['deck_t']+2*e)
    return deck.cut(feed.edges('|Z').fillet(p['lead_round']))


def breeze(shell,p):
    # Two returning strokes cut to constant radial depth on the conical wall.
    r=p['base_r']; rb=p['belly_r']; h=p['base_h']
    z=p['foot_h']+p['foot_r']-rb; d=p['mark_depth']; e=p['cut_extra']
    band=turn([(rb-d,z),(rb+e,z),(r+e,h),(r-d,h)])
    a=p['mark_r']; b=a-p['mark_t']; fork=p['mark_fork']
    for sign,x in ((1,p['mark_offset']),(-1,0)):
        def pt(radius,angle):
            return (x+radius*cos(radians(angle)),sign*(fork+a+radius*sin(radians(angle))))
        end=x-p['mark_length']
        curve=(cq.Workplane('XZ',origin=(0,0,p['mark_z']))
            .moveTo(end,sign*fork).lineTo(*pt(a,-90))
            .threePointArc(pt(a,0),pt(a,135)).lineTo(*pt(b,135))
            .threePointArc(pt(b,0),pt(b,-90)).lineTo(end,sign*(fork+a-b))
            .threePointArc((end-(a-b)/2,sign*(fork+(a-b)/2)),(end,sign*fork))
            .close().extrude(p['foot_r']+e))
        shell=shell.cut(band.intersect(curve))
    return shell


def guides(deck,p):
    # Narrow recessed registration lines on the bed face. Nothing projects
    # under the plate, and the PCB tape area stays uninterrupted.
    h=p['base_h']; t=p['trace_w']; m=p['board_margin']; e=p['cut_extra']
    y=p['pcb_back']-p['pcb_d']; z=h-e; dz=e+p['trace_depth']
    for s in (-1,1):
        x=s*(p['pcb_w']/2+m+t/2)
        deck=deck.cut(block(x,y+p['pcb_d']/2,z,t,p['pcb_d'],dz))
    return deck.cut(block(0,y-m-t/2,z,p['pcb_w'],t,dz))


def build(p):
    h=p['base_h']; r=p['base_r']; f=p['floor']; w=p['wall']
    rb=p['belly_r']; rf=p['foot_r']; hf=p['foot_h']
    c=p['sole_bevel']; a=p['edge']; k=p['lead_in']
    # Inner checks guard common dimensional edits before running the booleans.
    assert (p['pcb_w']/2)**2+p['pcb_back']**2 < (r-w)**2, 'PCB corners outside the bore'
    assert p['pm_h']+p['pm_tape']+f < p['divider_top'] < h
    assert p['pitch']-p['slot_w'] >= 1.2 and w-p['mark_depth']>=1.2
    assert (p['pm_w']/2+p['pm_gap']) < p['screw_x']-p['boss_w']/2
    assert p['floor']-p['pad_recess'] >= 1.2 and p['drill_depth'] < p['boss_depth']
    base=turn([(0,0),(rf-c,0),(rf,c),(rf,hf),(rb,hf+rf-rb),(r,h),(r-w,h),(rb-w,hf),(rb-w,f),(0,f)])
    outer=base.edges('%CIRCLE').filter(lambda edge: abs(edge.Center().z-hf)<1e-5 and abs(edge.radius()-rf)<1e-5)
    base=outer.fillet(p['foot_round'])
    z=h+p['deck_t']; u=p['pilot_r']; top=z+p['pilot_h']
    deck=turn([(0,h),(r-a,h),(r,h+a),(r,z-a),(r-a,z),(u,z),(u,top-k),
               (u-k,top),(u-p['pilot_wall'],top),(u-p['pilot_wall'],z),(0,z)])
    base=breeze(case_details(base,p),p)
    deck=guides(deck_details(deck,p),p)
    return dict(base=dict(shape=base,color='#21535C'),
                deck=dict(shape=deck,color='#D89B52'),
                shade=dict(shape=diffuser(p),color='#FFE8BD',print_rotate=[180,0,0]))
