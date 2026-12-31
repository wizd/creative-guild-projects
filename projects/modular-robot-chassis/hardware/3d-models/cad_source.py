# SPDX-License-Identifier: MIT
"""R150 | Maker Guild differential drive. Units mm, +Z up, -Y front."""
from math import cos, sin, pi, hypot
from types import SimpleNamespace
import cadquery as cq

PARAMS = dict(diameter=150., plate=4.2, gap=40., grid=10., grid_r=68., m3=3.4,
    posts=[[30.,-50.],[40.,50.]], loom_x=50., loom_y=30., loom_len=26., loom_w=6.,
    box_x=77., box_y=41., box_cy=14., fence=2.4, rise=12., lead=12.,
    strap_x=25., strap_len=6.5, strap_w=2.4, strap_gap=2.,
    motor_face=74., axle_y=-10., motor_len=25., motor_w=12., motor_h=10.,
    motor_side=.2, motor_pad=.3, shoe_t=2.8, shoe_w=29., shoe_end=2.5,
    shoe_stop=2.6, shoe_bolts=[53.,67.], shoe_offset=10.5,
    tire_od=65., tire_w=16., hub_x=78., flange=29., flange_t=5.4, grub=2.4, terminal=7.2, back_lip=3., tap_face=1.,
    pilot=8., pilot_h=4., shaft=3., shaft_flat=2.5, shaft_slack=.10, shaft_l=10., pcd=20.,
    caster_y=54., caster_h=20., caster_pitch=24., caster_w=36., caster_d=21.,
    line_y=-57., line_pitch=32., line_d=9., line_drop=5., line_gap=5.,
    radius_face=68.5, fascia_t=6.6, sensor_tip=2.4, sensor_depth=10.,
    sonar_w=52., sonar_h=39., sonar_pitch=26., sonar_d=16.9, sonar_z=20.,
    sonar_clamp=5., sonar_slot_z=[6.,34.], sonar_fix=9.,
    ir_w=28., ir_h=32., ir_angle=53.13010235, ir_fix=8., ir_open=19., ir_open_h=12.,
    shelf=28.5, shelf_w=23., shelf_z=14., shelf_t=2.6, ir_strap=9., ir_tie_y=18.,
    corner=2., face_r=3., bevel=.4, lip=.8, arrow=61., arrow_w=8., front_mark=-45., web=2.,
    front_wire=-31., rear_wire=67., wire_len=22., caster_core=13.)


def box(w,d,h,x=0,y=0,z=0):
    return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False))


def cyl(d,h,x=0,y=0,z=0):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(h)


def swivel(s,angle):
    return s.rotate((0,0,0),(0,0,1),angle)


def outward(s,side,x,y,z):
    return s.rotate((0,0,0),(0,1,0),side*90).translate((side*x,y,z))


def frame(p):
    p=SimpleNamespace(**p)
    p.drop=(p.motor_h+p.motor_pad)/2
    p.floor=p.tire_od/2+p.drop
    p.top=p.plate+p.gap
    p.cast=p.floor-p.caster_h
    p.leg=p.floor-p.line_gap-p.line_drop
    p.fix=[(s*x,y) for x,y in p.posts for s in (-1,1)]
    p.width=p.motor_w+2*p.motor_side
    p.start=p.motor_face-p.motor_len
    p.end=p.motor_face-p.shoe_end
    return p


def bolt_cut(s,pts,d,h,z):
    return s.cut(cq.Workplane('XY',origin=(0,0,z-.5)).pushPoints(pts).circle(d/2).extrude(h+1))


def slots(s,pts,l,w,h,z,angle=0):
    return s.cut(cq.Workplane('XY',origin=(0,0,z-.5)).pushPoints(pts).slot2D(l,w,angle).extrude(h+1))


def grid_points(p):
    r=int(p.grid_r//p.grid)
    occupied=p.fix+[(0,-p.arrow)]
    looms=[(i*p.loom_x,j*p.loom_y) for i in (-1,1) for j in (-1,1)]
    for i in range(-r,r+1):
        for j in range(-r,r+1):
            x,y=i*p.grid,j*p.grid
            if hypot(x,y)>p.grid_r: continue
            if any(hypot(x-u,y-v)<p.m3+p.web for u,v in occupied): continue
            if any(hypot(x-u,max(0,abs(y-v)-(p.loom_len-p.loom_w)/2))<(p.m3+p.loom_w)/2+p.web for u,v in looms): continue
            yield x,y


def arrow_cut(s,p,z,y):
    w=p.arrow_w/2
    return s.cut(cq.Workplane('XY',origin=(0,y,z-.5)).polyline([(-w,w/2),(0,-w),(w,w/2)]).close().extrude(p.plate+1))


def fixings(p):
    for side in (-1,1):
        yield (side*p.sonar_fix,-p.radius_face+p.fascia_t/2)
        a=side*p.ir_angle*pi/180
        r=p.radius_face-p.fascia_t/2
        for d in (-p.ir_fix,p.ir_fix):
            yield (d*cos(a)+r*sin(a),d*sin(a)-r*cos(a))


def decks(p):
    lo=cyl(p.diameter,p.plate).edges().chamfer(p.bevel)
    hi=cyl(p.diameter,p.plate,z=p.top).edges().chamfer(p.bevel)
    rim=box(p.box_x+2*p.fence,p.box_y+2*p.fence,p.rise,0,p.box_cy,p.plate)
    inner=box(p.box_x,p.box_y,p.rise+1,0,p.box_cy,p.plate-.5)
    mouth=box(p.fence*2,p.lead,p.rise+1,p.box_x/2+p.fence/2,p.box_cy,p.plate-.5)
    rim=rim.edges("|Z").fillet(p.corner).cut(inner).cut(mouth).faces(">Z").edges().chamfer(p.bevel)
    points=p.fix+list(fixings(p))
    for i in (-1,1):
        points.extend([(i*p.caster_pitch/2,p.caster_y),(i*p.line_pitch/2,p.line_y)])
        points.extend([(i*x,p.axle_y+j*p.shoe_offset) for x in p.shoe_bolts for j in (-1,1)])
    lo=bolt_cut(lo,points,p.m3,p.plate,0)
    ties=[(i*p.strap_x,p.box_cy+j*(p.box_y/2+p.fence+p.strap_gap+p.strap_w/2)) for i in (-1,1) for j in (-1,1)]
    lo=slots(lo,ties,p.strap_len,p.strap_w,p.plate,0)
    lo=slots(lo,[(0,p.front_wire),(0,p.rear_wire)],p.wire_len,p.loom_w,p.plate,0)
    lo=arrow_cut(lo,p,0,p.front_mark)
    hi=bolt_cut(hi,p.fix+list(grid_points(p)),p.m3,p.plate,p.top)
    hi=slots(hi,[(i*p.loom_x,j*p.loom_y) for i in (-1,1) for j in (-1,1)],p.loom_len,p.loom_w,p.plate,p.top,90)
    hi=arrow_cut(hi,p,p.top,-p.arrow)
    return lo.union(rim),hi


def drive(p):
    base=p.start-p.shoe_stop
    h=p.drop*2+p.shoe_t
    shoe=box(p.end-base,p.shoe_w,h,(p.end+base)/2,p.axle_y,-h)
    shoe=shoe.edges("|Z").fillet(p.corner).faces("<Z").edges().chamfer(p.bevel)
    shoe=shoe.cut(box(p.motor_len,p.width,h,p.start+p.motor_len/2,p.axle_y,-2*p.drop))
    shoe=shoe.cut(box(p.shoe_stop*2,p.terminal,h,p.start,p.axle_y,-2*p.drop))
    shoe=shoe.cut(box(p.shoe_stop*2,p.width,h,p.start,p.axle_y,-2*p.drop+p.back_lip))
    shoe=bolt_cut(shoe,[(x,p.axle_y+j*p.shoe_offset) for x in p.shoe_bolts for j in (-1,1)],p.m3,h,-h)
    hub=cyl(p.flange,p.flange_t).union(cyl(p.pilot,p.pilot_h,z=p.flange_t))
    hub=hub.faces(">Z").edges().chamfer(p.bevel)
    lead=cq.Solid.makeCone(p.flange/2-p.bevel,p.flange/2,p.bevel*1.5)
    hub=hub.intersect(cyl(p.flange+1,p.flange_t+p.pilot_h,z=p.bevel*1.5).union(lead))
    hub=hub.cut(box(p.tap_face*3,p.flange,p.flange_t+1,p.flange/2+p.tap_face/2,0,-.5))
    hub=bolt_cut(hub,[(p.pcd*cos(a)/2,p.pcd*sin(a)/2) for a in (pi/3,pi,5*pi/3)],p.m3,p.flange_t,0)
    d=p.shaft+2*p.shaft_slack
    flat=p.shaft_flat-p.shaft/2+p.shaft_slack
    length=p.flange_t+p.pilot_h+1
    bore=cyl(d,length,z=-.5).intersect(box(2*d,2*d,length,flat-d,0,-.5))
    grub=cq.Workplane('YZ',origin=(0,0,p.flange_t/2)).circle(p.grub/2).extrude(p.flange)
    return shoe,hub.cut(bore).cut(grub)


def sensors(p):
    def panel(w,h,fix):
        s=box(w,p.fascia_t,h,0,p.fascia_t/2)
        s=s.edges("|Y and >Z").fillet(p.face_r).faces("<Y").edges().chamfer(p.bevel)
        return bolt_cut(s,[(i*fix,p.fascia_t/2) for i in (-1,1)],p.sensor_tip,p.sensor_depth-.5,0)
    sonic=panel(p.sonar_w,p.sonar_h,p.sonar_fix)
    for i in (-1,1):
        bore=cq.Workplane('XZ',origin=(i*p.sonar_pitch/2,-.5,p.sonar_z)).circle(p.sonar_d/2).extrude(-p.fascia_t-1)
        sonic=sonic.cut(bore)
    sonic=sonic.faces("<Y").edges("%CIRCLE").filter(lambda e: e.radius()>p.face_r).chamfer(p.lip)
    for z in p.sonar_slot_z:
        sonic=sonic.cut(box(p.sonar_clamp,p.fascia_t+1,p.strap_w,0,p.fascia_t/2,z-p.strap_w/2))
    ir=panel(p.ir_w,p.ir_h,p.ir_fix)
    ir=ir.cut(box(p.ir_open,p.fascia_t+1,p.ir_open_h,0,p.fascia_t/2,p.shelf_z))
    tray=box(p.shelf_w,p.shelf,p.shelf_t,0,p.shelf/2,p.shelf_z-p.shelf_t)
    tray=tray.edges("|Z and >Y").fillet(p.corner)
    tray=slots(tray,[(i*p.ir_strap,p.ir_tie_y) for i in (-1,1)],p.strap_len,p.strap_w,p.shelf_t,p.shelf_z-p.shelf_t,90)
    ir=ir.union(tray)
    return [s.translate((0,-p.radius_face,p.plate)) for s in (sonic,ir)]


def chassis_feet(p):
    caster=box(p.caster_w,p.caster_d,p.cast,0,p.caster_y,-p.cast)
    caster=caster.edges("|Z").fillet(p.face_r).faces("<Z or >Z").edges().chamfer(p.bevel)
    caster=bolt_cut(caster,[(i*p.caster_pitch/2,p.caster_y) for i in (-1,1)],p.m3,p.cast,-p.cast)
    caster=caster.cut(cyl(p.caster_core,p.cast+1,0,p.caster_y,-p.cast-.5))
    leg=cyl(p.line_d,p.leg,0,p.line_y,-p.leg).cut(cyl(p.m3,p.leg+1,0,p.line_y,-p.leg-.5))
    return caster,leg


def build(p):
    p=frame(p)
    if min(p.cast,p.leg)<=0 or p.gap<=p.sonar_h:
        raise ValueError("Check caster height, sensor height and deck spacing")
    if p.motor_face+p.shaft_l-p.hub_x <= (p.flange_t+p.grub)/2:
        raise ValueError("Shaft must reach past the radial set screw")
    low,high=decks(p)
    shoe,hub=drive(p)
    sonar,ir=sensors(p)
    caster,leg=chassis_feet(p)
    parts={}
    def put(name,s,color,rot=(0,0,0)):
        parts[name]=dict(shape=s,color=color,print_rotate=rot)
    put('deck_lower',low,'#24435A')
    put('deck_upper',high,'#168781')
    put('caster_block',caster,'#ED9B38')
    put('sonar',sonar,'#F5AD45',(90,0,0))
    for side,key in [(-1,'L'),(1,'R')]:
        put('motor_'+key,shoe if side>0 else shoe.mirror('YZ'),'#F1A03D')
        put('hub_'+key,outward(hub,side,p.hub_x,p.axle_y,-p.drop),'#ED762F',(0,-side*90,0))
        put('line_'+key,leg.translate((side*p.line_pitch/2,0,0)),'#168781')
        a=side*p.ir_angle
        put('ir_'+key,swivel(ir,a),'#F5AD45',(90,a,0))
    return parts


def export_parts():
    """Stand-alone export for installations without the cad command."""
    import argparse, json
    from pathlib import Path
    import trimesh as tm
    import numpy as np
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',default='build')
    parser.add_argument('--set',action='append',default=[],metavar='KEY=JSON')
    args=parser.parse_args()
    cfg=dict(PARAMS)
    for item in args.set:
        key,value=item.split('=',1)
        if key not in cfg: parser.error('Unknown dimension '+key)
        cfg[key]=json.loads(value)
    root=Path(args.out)
    (root/'parts').mkdir(parents=True,exist_ok=True)
    (root/'src').mkdir(exist_ok=True)
    (root/'src'/'params.json').write_text(json.dumps(cfg,indent=2),encoding='utf-8')
    scene=tm.Scene()
    for name,spec in build(cfg).items():
        obj=spec['shape'].val()
        if not obj.isValid() or len(obj.Solids())!=1: raise ValueError(name+' invalid CAD')
        cq.exporters.export(obj,str(root/'parts'/f'{name}.step'))
        v,f=obj.tessellate(.01,.1)
        mesh=tm.Trimesh([q.toTuple() for q in v],f)
        if not mesh.is_volume: raise ValueError(name+' invalid mesh')
        view=mesh.copy()
        view.apply_transform(tm.transformations.rotation_matrix(-pi/2,[1,0,0]))
        view.apply_scale(.001)
        rgb=list(bytes.fromhex(spec['color'][1:]))
        view.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgb+[255],metallicFactor=0.,roughnessFactor=.6))
        scene.add_geometry(view,node_name=name,geom_name=name)
        mesh.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate']),axes='sxyz'))
        mesh.apply_translation([-mesh.bounds[:,0].mean(),-mesh.bounds[:,1].mean(),-mesh.bounds[0,2]])
        mesh.units='mm'
        mesh.export(root/'parts'/f'{name}.stl')
        mesh.export(root/'parts'/f'{name}.3mf')
    scene.export(root/'printed_only.glb')
    print('Wrote',len(scene.geometry),'parts to',root)


if __name__=='__main__':
    export_parts()
