# SPDX-License-Identifier: MIT
"""Guild feeder · nominal dimensions in mm. Front points towards -Y."""
import cadquery as cq
import math

PARAMS = dict(width=100., depth=84., cy=2., corner=18., wall=2.,
    plate=3., bowl_y=-64.5, seat_r=50., bowl_fit=91.5, rim=2.6, ring_h=6.,
    foot_front=-15., bend=44., deck=84., roof=3.2, slot=43., slot_back=8.5,
    chute_w=40., spout=-44., inlet=7., drop_z=48., rise_z=80., rail_top=92.,
    rail_knee=-27., rail_tip=59., slide=3., tab_x=26., tab_y=-10., tab_d=12.,
    tab_t=3., tab_end=31., pivot=18.5, outlet=-9., throat=25., throat_r=9.,
    gate_r=17.5, gate_arm=14., gate_h=4., gate_base=95.6, air=0.6, open_deg=80.,
    neck=2., taper=48., register=6., body_h=53., fit=.4, cap=2.6, lip=4.,
    lip_t=1.8, flare=4.2, foot_x=44., foot_y1=4., foot_y2=27., foot_r=4.6,
    lid_grip=1.8, edge=.65, seam=.45, mark_depth=.65, mark_h=1.6,
    paw=1., tick_short=7., tick_long=14., tick_x=21., tick_ml=(300,400,500),
    shroud_x=40., shroud_front=-22., shroud_back=26., pad_r=4.2,
    boss_h=10., pilot=2.4, clear=3.4, head=6.6, lug=3., lug_w=14.,
    servo_x=5.6, servo_w=23.8, servo_d=13.4, ear_pitch=28., ear_pilot=1.6,
    ear_r=3.5, horn_hub=8., horn_w=5.6, horn_len=17., horn_cut=1.8, axial=2.5,
    usb_w=14., usb_h=8., usb_z=39., usb_pitch=20., usb_hole=2.5,
    pcb_w=52., pcb_d=29., pcb_y=26.2, pcb_pad=6., pcb_lift=2., pcb_span=38.,
    key_w=13., key_h=4., key_tab=2.0, key_x=20.)


def wire(w,d,r,y,z,x=0):
    face=cq.Face.makeFromWires(cq.Workplane('XY',origin=(x,y,z)).rect(w,d).val())
    return face.fillet2D(r, face.Vertices()).outerWire()


def loft(*sections):
    return cq.Workplane(obj=cq.Solid.makeLoft(list(sections), ruled=True))


def rr(w,d,r,y,z,h,x=0):
    return cq.Workplane(obj=cq.Solid.extrudeLinear(wire(w,d,r,y,z,x),[],cq.Vector(0,0,h)))


def block(w,y0,y1,z0,z1,x=0):
    return cq.Workplane('XY').box(w,y1-y0,z1-z0).translate((x,(y0+y1)/2,(z0+z1)/2))


def disk(r,y,z,h,x=0):
    return cq.Workplane('XY',origin=(x,y,z)).circle(r).extrude(h)


def side(w,pts,x=0):
    return cq.Workplane('YZ',origin=(x-w/2,0,0)).polyline(pts).close().extrude(w)


def reservoir(p):
    """Positive mould of the food volume, from the outlet plane to the rim."""
    w,d,r,c,t=[p[k] for k in ('width','depth','corner','cy','wall')]
    nz=p['gate_base']+p['gate_h']+p['air']
    tz=nz+p['neck']+p['taper']
    sz=tz+p['register']
    top=tz+p['body_h']
    q=t+p['fit']
    edge=lambda i,z:wire(w-2*i,d-2*i,r-i,c,z)
    neck=lambda z:wire(p['throat'],p['throat'],p['throat_r'],p['outlet'],z)
    mold=loft(neck(nz),neck(nz+p['neck']),edge(q+t,tz),edge(q+t,sz),edge(q,sz+p['flare']),edge(q,top))
    area=(w-2*q)*(d-2*q)-(4-math.pi)*(r-q)**2
    return mold,top,area


def emblem(p,front,zc):
    """Shallow paw engraving. All points are in units of the paw scale."""
    scale=p['paw']
    def xy(x,y):
        return (scale*x,scale*y)
    def start():
        return cq.Workplane('XZ',origin=(0,front+p['mark_depth'],zc))
    h=p['mark_depth']+1
    pad=(start().moveTo(*xy(0,2)).threePointArc(xy(3,1),xy(5,-2))
        .lineTo(*xy(8,-5)).threePointArc(xy(8,-10),xy(4,-11))
        .threePointArc(xy(0,-10.2),xy(-4,-11)).threePointArc(xy(-8,-10),xy(-8,-5))
        .lineTo(*xy(-5,-2)).threePointArc(xy(-3,1),xy(0,2)).close().extrude(h))
    for sign in (-1,1):
        for x,z,rx,rz,angle in [(4.1,7.7,3,4.4,12),(10.9,2.5,2.7,3.9,30)]:
            pad=pad.union(start().center(*xy(sign*x,z)).ellipse(*xy(rx,rz),rotation_angle=-angle*sign).extrude(h))
    return pad


def build(p):
    w,d,r,c,t=[p[k] for k in ('width','depth','corner','cy','wall')]
    rear=c+d/2
    floor,deck,front=p['plate'],p['deck'],p['foot_front']
    y,b=p['bowl_y'],p['seat_r']
    e=p['edge']
    plate=(cq.Workplane('XY').moveTo(-b,y).threePointArc((0,y-b),(b,y)).lineTo(b,rear-r)
        .radiusArc((b-r,rear),-r).lineTo(-b+r,rear).radiusArc((-b,rear-r),-r).close().extrude(floor))
    plate=plate.faces('<Z').edges().chamfer(p['seam']).faces('>Z').edges().fillet(e)
    ring=disk(p['bowl_fit']/2+p['rim'],y,floor,p['ring_h']).cut(disk(p['bowl_fit']/2,y,floor,p['ring_h']))
    plate=plate.union(ring.faces('>Z').edges().fillet(e))
    # Two insulated adhesive rails for a pinless module. The board lifts out with the sole.
    for sign in (-1,1):
        plate=plate.union(block(p['pcb_pad'],p['pcb_y']-p['pcb_d']/2,p['pcb_y']+p['pcb_d']/2,
                                floor,floor+p['pcb_lift'],sign*p['pcb_span']/2))
    def tower(i,z0,z1):
        outline=lambda f,z: wire(w-2*i,rear-f-2*i,r-i,(rear+f)/2,z)
        return loft(outline(front,z0),outline(front,p['bend']),outline(c-d/2,z1))
    # A second U inside the shell forms a continuous partition along the slide.
    void=tower(t,floor-1,deck).cut(block(p['slot']+2*t,-d,p['slot_back']+t,0,deck+1))
    void=void.intersect(block(w,-d,d,0,deck-p['roof']))
    base=tower(0,floor,deck).cut(block(p['slot'],-d,p['slot_back'],0,deck+1)).cut(void)
    for sign in (-1,1):
        for fy in (p['foot_y1'],p['foot_y2']):
            fx=sign*p['foot_x']
            base=base.union(disk(p['foot_r'],fy,floor,deck-floor,fx))
            base=base.cut(disk(p['pilot']/2,fy,0,floor+p['boss_h'],fx))
            plate=plate.cut(disk(p['clear']/2,fy,-1,floor+2,fx))
            cs=cq.Solid.makeCone(p['head']/2,p['clear']/2,(p['head']-p['clear'])/2,(fx,fy,0))
            plate=plate.cut(cs)
    # Rear two-hole USB-C pigtail flange. The port is above the ESP32 board.
    port=rr(p['usb_w'],p['usb_h'],t,p['usb_z'],-rear-1,t+2)
    for sign in (-1,1):
        port=port.union(disk(p['usb_hole']/2,p['usb_z'],-rear-1,t+2,sign*p['usb_pitch']/2))
    base=base.cut(port.rotate((0,0,0),(1,0,0),90))
    def tap(body,x,y,rad,hole):
        z=deck-p['boss_h']
        return body.union(disk(rad,y,z,deck-z,x)).cut(disk(hole/2,y,z-1,deck-z+2,x))
    oy,py,gz=p['outlet'],p['pivot'],p['gate_base']
    for sign in (-1,1):
        base=tap(base,p['servo_x']+sign*p['ear_pitch']/2,py,p['ear_r'],p['ear_pilot'])
    base=base.cut(block(p['servo_w'],py-p['servo_d']/2,py+p['servo_d']/2,floor,deck+1,p['servo_x']))
    a,h,j,k=p['spout'],p['drop_z'],p['inlet'],p['rise_z']
    sw,s=p['chute_w'],p['slide']
    slope=(k-h)/(j-a)
    # Square off the discharge edge normal to the bed to avoid a feather edge.
    toe=s/(1+slope*slope)
    chute=side(sw,[(a+slope*toe,h-toe),(j,k-s),(j,p['rail_top']),(p['rail_knee'],p['rail_top']),(a,p['rail_tip']),(a,h)])
    def line(v):
        return h+(v-a)*slope
    chute=chute.cut(side(sw-2*t,[(a-1,line(a-1)),(j-t,line(j-t)),(j-t,gz),(a-1,gz)]))
    corners=chute.edges().filter(lambda edge: abs(edge.Length()-math.hypot(j-t-a,k-slope*t-h))<.01)
    chute=corners.fillet(t)
    for sign in (-1,1):
        tx,ty=sign*p['tab_x'],p['tab_y']
        tabw=p['tab_end']-sw/2+t
        tab=rr(tabw,p['tab_d'],p['tab_t'],ty,deck,p['tab_t'],sign*(p['tab_end']-tabw/2))
        chute=chute.union(tab).cut(disk(p['clear']/2,ty,deck-1,p['tab_t']+2,tx))
        base=tap(base,tx,ty,p['pad_r'],p['pilot'])
    gh,u=p['gate_h'],p['gate_arm']
    gate=disk(p['gate_r'],oy,gz,gh).union(block(u,oy,py,gz,gz+gh)).union(disk(u/2,py,gz,gh))
    # The stock nylon single arm transmits torque. Only its central screw passes through.
    recess=disk(p['horn_hub']/2,py,gz-1,p['horn_cut']+1)
    recess=recess.union(block(p['horn_w'],py-p['horn_len'],py,gz-1,gz+p['horn_cut']))
    gate=gate.cut(recess).cut(disk(p['axial']/2,py,gz-1,gh+2))
    nz=gz+gh+p['air']
    tz=nz+p['neck']+p['taper']
    shoulder=tz+p['register']
    top=tz+p['body_h']
    gap=p['fit']
    outer=lambda i,z:wire(w-2*i,d-2*i,r-i,c,z)
    mouth=lambda i,z:wire(p['throat']+2*i,p['throat']+2*i,p['throat_r']+i,oy,z)
    collar=rr(w,d,r,c,deck,shoulder-deck).faces('<Z').edges().chamfer(p['seam']).faces('>Z').edges().fillet(e)
    collar=collar.cut(rr(w-2*t,d-2*t,r-t,c,deck-1,shoulder-deck+2))
    collar=collar.cut(emblem(p,c-d/2,(shoulder+deck)/2))
    blank=collar.union(rr(w-2*t,d-2*t,r-t,c,deck,p['lug']))
    for sign in (-1,1):
        for fy in (p['shroud_front'],p['shroud_back']):
            fx=sign*p['shroud_x']
            pad=disk(p['lug_w']/2,fy,deck,p['lug'],fx)
            pad=pad.union(block(w/2-abs(fx),fy-p['lug_w']/2,fy+p['lug_w']/2,deck,deck+p['lug'],(fx+sign*w/2)/2))
            collar=collar.union(blank.intersect(pad)).cut(disk(p['clear']/2,fy,deck-1,p['lug']+2,fx))
            base=tap(base,fx,fy,p['pad_r'],p['pilot'])
    it=t+gap
    body=rr(w,d,r,c,shoulder,top-shoulder).faces('<Z').edges().fillet(e).faces('>Z').edges().chamfer(p['seam'])
    hopper=loft(mouth(t,nz),mouth(t,nz+p['neck']),outer(it,tz),outer(it,shoulder)).union(body)
    cavity,zt,area=reservoir(p)
    hopper=hopper.cut(cavity)
    volume=cavity.val().Volume()
    for ml in p['tick_ml']:
        z=zt-(volume-ml*1000)/area
        if z<=shoulder+p['flare'] or z>=top-p['mark_h']:
            continue
        length=p['tick_long'] if ml==max(p['tick_ml']) else p['tick_short']
        mark=rr(length,p['mark_h'],p['mark_h']/2-.01,z,d/2-c-p['mark_depth'],t,p['tick_x']-length/2)
        hopper=hopper.cut(mark.rotate((0,0,0),(1,0,0),90))
    # Rear indexing tooth prevents a reversed installation of the offset outlet.
    collar=collar.cut(block(p['key_w']+2*gap,rear-it-1,rear+1,shoulder-p['key_h']-gap,shoulder+1,p['key_x']))
    hopper=hopper.union(block(p['key_w'],rear-it-gap,rear-it+p['key_tab'],shoulder-p['key_h'],shoulder,p['key_x']))
    grip=p['lid_grip']
    lid=rr(w+2*grip,d+2*grip,r+grip,c,top,p['cap']).faces('<Z').edges().fillet(e).faces('>Z').edges().chamfer(p['seam'])
    lip=it+t+gap
    lid=lid.union(loft(outer(lip,top-p['lip']),outer(lip,top)).cut(loft(outer(lip+p['lip_t'],top-p['lip']-1),outer(lip+p['lip_t'],top+1))))
    def part(shape,color,flip=False):
        return dict(shape=shape,color=color,print_rotate=[180 if flip else 0,0,0])
    return dict(bowl_seat=part(plate,'#236469'),base=part(base,'#E4ECE4',True),
                chute=dict(shape=chute,color='#EAA151',print_rotate=[-math.degrees(math.atan(slope)),0,0]),
                servo_gate=part(gate,'#E99441',True),
                collar=part(collar,'#286970'),hopper=part(hopper,'#F4E7CE',True),lid=part(lid,'#286970',True))


def export_local():
    """Standalone CadQuery entry point. No service, account or cad CLI needed."""
    import argparse
    import json
    from pathlib import Path
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',default='feeder_build')
    ap.add_argument('--set',action='append',default=[],metavar='KEY=VALUE')
    args=ap.parse_args()
    p=PARAMS.copy()
    for arg in args.set:
        key,raw=arg.split('=',1)
        if key not in p:
            ap.error('unknown dimension '+key)
        p[key]=json.loads(raw)
    out=Path(args.out)
    out.mkdir(exist_ok=True,parents=True)
    assembly=cq.Assembly(name='GuildFeeder')
    for name,spec in build(p).items():
        shape=spec['shape'].val()
        if not shape.isValid() or len(shape.Solids())!=1:
            raise ValueError(name+' is not a single valid solid')
        assembly.add(shape,name=name,color=cq.Color(spec['color']))
        cq.exporters.export(shape,str(out/(name+'.step')))
        for angle,axis in zip(spec['print_rotate'],[(1,0,0),(0,1,0),(0,0,1)]):
            if angle:
                shape=shape.rotate((0,0,0),axis,angle)
        box=shape.BoundingBox()
        shape=shape.translate((-box.center.x,-box.center.y,-box.zmin))
        for ext in ['stl','3mf']:
            cq.exporters.export(shape,str(out/(name+'.'+ext)),tolerance=.03,angularTolerance=.08)
    assembly.export(str(out/'assembly.step'))
    (out/'params.json').write_text(json.dumps(p,indent=2),encoding='utf-8')
    mold,rim,section=reservoir(p)
    print('Rim capacity (mL):',round(mold.val().Volume()/1000,2))
    print('500 mL below rim (mm, upper straight section):',round((mold.val().Volume()-500000)/section,2))


if __name__=='__main__':
    export_local()
