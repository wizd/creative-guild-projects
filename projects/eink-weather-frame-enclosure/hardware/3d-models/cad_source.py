# SPDX-License-Identifier: MIT
"""Daybreak 296 | Maker Guild. All dimensions in mm. X right, Y rear, Z up."""
from math import radians, tan, sin, cos
import cadquery as cq

PARAMS = dict(
    raw=False, width=95., raw_width=90., height=60., depth=17., raw_depth=15.6,
    corner=6., wall=1.8, back=2.2, front=2.2, split=5.6, rear_bevel=.6,
    panel_w=89.5, panel_h=38., raw_w=79., raw_h=36.7, panel_z=29.,
    offset_x=2.7, raw_offset_x=3., offset_z=0., active_w=66.89, active_h=29.05,
    window_gap=.25, window_r=.45, stand_angle=15., stand_w=34., stand_d=22.,
    stand_h=16.4, stand_pad=3.4, stand_toe=3.2, sole=3., sole_gap=.3, inset=1.4,
    stand_x=11., stand_z=12.7, stand_post=6., stand_drill=5.4,
    post_d=6.2, sleeve_d=6.8, post_x_in=6., post_z_in=5.8, post_end=10.7,
    pilot=1.6, screw_clear=2.4, head_d=4.8, head_sink=1.8, blind_floor=1.6,
    seat_gap=.3, seat_t=1.6, seat_len=15., seat_ht=2.1, seat_x=26.,
    hang_z=51.2, hang_d=6.8, neck_d=3.6, neck_len=3.8,
    usb_z=22.5, usb_w=12.4, usb_h=5.6, usb_r=2.3, usb_setback=3.4,
    reset_z=43., reset_setback=2.5, reset_d=3.8, button_body=4.5, button_d=2.6,
    cell_w=45., cell_h=30., cell_x=-17.5, cell_z=31.8, cell_clear=.65,
    c3_w=23., c3_h=18.2, c3_x=20., c3_z=45.1, charge_w=26., charge_h=17.8,
    rail_t=1.6, rail_ht=2.4, rail_len=9., pcb_clear=.35, switch_clear=.2,
    switch_rib=3.8, pcb_stop=5., raw_ear=6.,
    tab_len=9., tab_x=24., tab_t=2., tab_gap=.25, tab_reach=1.7,
    outer_bevel=.85, window_bevel=.95, bevel_ratio=.8, seam=.24, foot_radius=1.25,
    mark_z=5.4, mark_depth=.55, mark_weight=.88, sun_r=2.75,
    horizon=16., ray_start=4.55, ray_end=5.85, ray_angles=[24,57,90,123,156],
    module_stack=6., panel_tape=.2, raw_glass=1.05, mount_tape=.25,
    cell_t=5.5, pcb_t=5.5, raw_driver_w=32., raw_driver_h=22., raw_driver_t=3.,
    stem_len=2.5, socket_w=9.2, socket_h=3.5, socket_reach=1.5,
)


def slab(w,h,r,start,end,x,z):
    s = cq.Workplane('XZ',origin=(x,start,z)).rect(w,h).extrude(start-end)
    return s.edges('|Y').fillet(r) if r else s


def size(p):
    prefix = 'raw_' if p['raw'] else ''
    return p[prefix+'width'],p['height'],p[prefix+'depth']


def foot(p,d):
    w,L=p['stand_w'],p['stand_d']
    slope=tan(radians(p['stand_angle']))
    start=p['inset']-d
    gap=p['sole_gap']
    toe=L*slope-gap-p['sole']
    top=toe+p['stand_toe']
    profile=[(start,-gap),(0,-gap),(0,p['stand_h']),(p['stand_pad'],p['stand_h']),
             (p['stand_pad'],top),(L,top),(L,toe),(start,start*slope-gap-p['sole'])]
    part=cq.Workplane('YZ',origin=(-w/2,d,0)).polyline(profile).close().extrude(w)
    part=(part.edges('|X').filter(lambda e: abs(e.Center().y-d)>.01 or e.Center().z>0)
          .fillet(p['foot_radius']))
    for x in (-p['stand_x'],p['stand_x']):
        part=part.cut(bore(x,p['stand_z'],p['screw_clear'],d-1,d+p['stand_pad']+1))
    return part


def bore(x,z,d,a,b):
    return cq.Workplane('XZ',origin=(x,a,z)).circle(d/2).extrude(a-b)


def hardware(p,lid,tray):
    w,h,d=size(p)
    end=p['post_end']
    for sign in (-1,1):
        x=sign*(w/2-p['post_x_in'])
        for z in (p['post_z_in'], h-p['post_z_in']):
            boss=bore(x,z,p['post_d'],p['front']-.1,end)
            lid=lid.union(boss).cut(bore(x,z,p['pilot'],p['blind_floor'],end+1))
            sleeve=bore(x,z,p['sleeve_d'],end,d)
            tray=tray.union(sleeve).cut(bore(x,z,p['screw_clear'],end-1,d+1))
            tray=tray.cut(bore(x,z,p['head_d'],d-p['head_sink'],d+1))
        x=sign*p['stand_x']
        end2=d-p['stand_drill']-p['blind_floor']
        tray=tray.union(bore(x,p['stand_z'],p['stand_post'],end2,d))
        tray=tray.cut(bore(x,p['stand_z'],p['pilot'],d-p['stand_drill'],d+1))
    z=p['hang_z']
    a=d-p['back']-1
    hole=bore(0,z,p['hang_d'],a,d+1).union(bore(0,z+p['neck_len'],p['neck_d'],a,d+1))
    hole=hole.union(slab(p['neck_d'],p['neck_len'],0,a,d+1,0,z+p['neck_len']/2))
    return lid,tray.cut(hole)


def seat(p,lid):
    pw,ph=(p['raw_w'],p['raw_h']) if p['raw'] else (p['panel_w'],p['panel_h'])
    f,g,t=p['front'],p['seat_gap'],p['seat_t']
    for i in (-1,1):
        for j in (-1,1):
            x=i*p['seat_x']
            z=p['panel_z']+j*(ph/2+g+t/2)
            lid=lid.union(slab(p['seat_len'],t,.5,f-.1,f+p['seat_ht'],x,z))
            if p['raw']:
                x=i*(pw/2+g+t/2)
                z=p['panel_z']+j*(ph/2-p['raw_ear'])
                lid=lid.union(slab(t,p['raw_ear'],.5,f-.1,f+p['seat_ht'],x,z))
    return lid


def fittings(p,tray):
    w,h,d=size(p)
    base,edge=d-p['back'],w/2-p['wall']
    usby=base-p['usb_setback']
    by=base-p['reset_setback']
    port=(cq.Workplane('YZ',origin=(edge-1,usby,p['usb_z'])).rect(p['usb_h'],p['usb_w'])
          .extrude(p['wall']+2).edges('|X').fillet(p['usb_r']))
    key=cq.Workplane('YZ',origin=(edge-1,by,p['reset_z'])).circle(p['reset_d']/2).extrude(p['wall']+2)
    tray=tray.cut(port).cut(key)
    t,l,g=p['rail_t'],p['rail_len'],p['pcb_clear']
    def stop(x,z,dx,dz,height=p['rail_ht']):
        return slab(dx,dz,.45,base-height,base+.1,x,z)
    for i in (-1,1):
        x=p['cell_x']+i*(p['cell_w']/2+p['cell_clear']+t/2)
        tray=tray.union(stop(x,p['cell_z'],t,l))
        z=p['cell_z']+i*(p['cell_h']/2+p['cell_clear']+t/2)
        tray=tray.union(stop(p['cell_x']-p['cell_w']/4,z,l,t))
        z=p['usb_z']+i*(p['charge_h']/2+g+t/2)
        tray=tray.union(stop(edge-l/2-t,z,l,t))
        z=p['c3_z']+i*(p['c3_h']/2+g+t/2)
        tray=tray.union(stop(p['c3_x'],z,l,t))
        x=p['c3_x']+i*(p['c3_w']/2+g+t/2)
        tray=tray.union(stop(x,p['c3_z'],t,p['pcb_stop']))
        z=p['reset_z']+i*(p['button_body']/2+p['switch_clear']+t/2)
        tray=tray.union(stop(edge-p['button_body']/2,z,p['button_body'],t,p['switch_rib']))
    # Both lanes stay open on the inboard side so the connector and plunger
    # can slide out through the sidewall before bonding to the back plate.
    return tray


def finish(p,lid):
    # Short, tapered alignment tongues inside the two long edges.
    t=p['tab_t']
    for sign in (-1,1):
        z=p['height']/2+sign*(p['height']/2-p['wall']-p['tab_gap']-t/2)
        for x in (-p['tab_x'],p['tab_x']):
            tab=slab(p['tab_len'],t,.55,p['front']-.1,p['split']+p['tab_reach'],x,z)
            lid=lid.union(tab.faces('>Y').edges().chamfer(.4))
    # A recessed sunrise is printable on the bed and can be paint-filled.
    z=p['mark_z']
    r=p['sun_r']
    a,b=-1,p['mark_depth']
    wp=cq.Workplane('XZ',origin=(0,b,z))
    mark=wp.slot2D(p['horizon'],p['mark_weight']).extrude(b-a)
    sun=bore(0,z,2*r,a,b).intersect(slab(2*r+1,r+1,0,a-1,b+1,0,z+(r+1)/2))
    lid=lid.cut(mark.union(sun))
    length=p['ray_end']-p['ray_start']+p['mark_weight']
    radius=(p['ray_end']+p['ray_start'])/2
    for deg in p['ray_angles']:
        alpha=radians(deg)
        lid=lid.cut(wp.center(radius*cos(alpha),radius*sin(alpha)).slot2D(length,p['mark_weight'],deg).extrude(b-a))
    return lid


def envelopes(p):
    """Fit gauges, excluded from all manufacturing parts. Tape lies behind the rear boards."""
    w,h,d=size(p)
    edge,base=w/2-p['wall'],d-p['back']
    f=p['front']+p['panel_tape']
    m=base-p['mount_tape']
    items={}
    if p['raw']:
        items['glass']=slab(p['raw_w'],p['raw_h'],0,f,f+p['raw_glass'],0,p['panel_z'])
        y=f+p['raw_glass']+p['mount_tape']
        items['driver']=slab(p['raw_driver_w'],p['raw_driver_h'],0,y,y+p['raw_driver_t'],p['cell_x'],p['panel_z'])
    else:
        items['module']=slab(p['panel_w'],p['panel_h'],0,f,f+p['module_stack'],0,p['panel_z'])
    items['cell']=slab(p['cell_w'],p['cell_h'],0,m-p['cell_t'],m,p['cell_x'],p['cell_z'])
    items['c3']=slab(p['c3_w'],p['c3_h'],0,m-p['pcb_t'],m,p['c3_x'],p['c3_z'])
    y=base-p['usb_setback']
    charger=slab(p['charge_w'],p['charge_h'],0,m-p['pcb_t'],m,edge-p['charge_w']/2,p['usb_z'])
    socket=cq.Workplane('YZ',origin=(edge-.1,y,p['usb_z'])).rect(p['socket_h'],p['socket_w']).extrude(p['socket_reach']+.1)
    items['charger']=charger.union(socket)
    y=base-p['reset_setback']
    size_b=p['button_body']
    body=slab(size_b,size_b,0,y-size_b/2,y+size_b/2,edge-size_b/2,p['reset_z'])
    stem=cq.Workplane('YZ',origin=(edge-.1,y,p['reset_z'])).circle(p['button_d']/2).extrude(p['stem_len']+.1)
    items['switch']=body.union(stem)
    return items


def build(p):
    w,h,d=size(p)
    r,f,t,b,s=p['corner'],p['front'],p['wall'],p['back'],p['split']
    cx=p['raw_offset_x'] if p['raw'] else p['offset_x']
    cz=p['panel_z']+p['offset_z']
    win=slab(p['active_w']+2*p['window_gap'],p['active_h']+2*p['window_gap'],
             p['window_r'],-1,s+1,cx,cz)
    lid=slab(w,h,r,0,s,0,h/2).faces('<Y').edges().chamfer(p['outer_bevel'],p['outer_bevel']*p['bevel_ratio'])
    lid=lid.faces('>Y').edges().chamfer(p['seam']).cut(slab(w-2*t,h-2*t,r-t,f,s+1,0,h/2)).cut(win)
    lid=(lid.faces('<Y').edges().filter(lambda e: abs(e.Center().x-cx)<p['active_w']/2+2
                                          and abs(e.Center().z-cz)<p['active_h']/2+2)
         .chamfer(p['window_bevel']*p['bevel_ratio'],p['window_bevel']))
    lid=finish(p,lid)
    tray=slab(w,h,r,s,d,0,h/2).faces('>Y').edges().chamfer(p['rear_bevel'])
    tray=tray.faces('<Y').edges().chamfer(p['seam'])
    tray=tray.cut(slab(w-2*t,h-2*t,r-t,s-1,d-b,0,h/2))
    lid,tray=hardware(p,seat(p,lid),fittings(p,tray))
    stand=foot(p,d)
    return dict(front_cover=dict(shape=lid,color='#F2E5CA',print_rotate=[90,0,0]),
                rear_shell=dict(shape=tray,color='#286166',print_rotate=[-90,0,0]),
                stand=dict(shape=stand,color='#DF8852',print_rotate=[0,90,0]))


def export(p, folder):
    """Standalone CadQuery + trimesh export, no dependency on the host cad command."""
    import json
    from pathlib import Path
    import trimesh as tm
    import numpy as np
    root=Path(folder)
    parts=root/'parts'
    parts.mkdir(exist_ok=True,parents=True)
    plate,scene=tm.Scene(),tm.Scene()
    left=0.
    for name,spec in build(p).items():
        solid=spec['shape'].val()
        if not solid.isValid() or len(solid.Solids())!=1:
            raise ValueError('Invalid part: '+name)
        cq.exporters.export(solid,str(parts/(name+'.step')))
        v,faces=solid.tessellate(.01,.1)
        mesh=tm.Trimesh([pt.toTuple() for pt in v],faces)
        if not mesh.is_volume:
            raise ValueError('Invalid mesh: '+name)
        view=mesh.copy()
        view.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        view.visual.face_colors=list(bytes.fromhex(spec['color'][1:]))+[255]
        scene.add_geometry(view,geom_name=name,node_name=name)
        mesh.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate'])))
        mesh.apply_translation(-mesh.bounds[0])
        mesh.export(str(parts/(name+'.stl')))
        tm.Scene(mesh).export(str(parts/(name+'.3mf')))
        mesh.apply_translation([left,0,0])
        left=mesh.bounds[1,0]+10
        plate.add_geometry(mesh,geom_name=name,node_name=name)
    plate.export(str(root/'parts.3mf'))
    scene.export(str(root/'assembly.glb'))
    (root/'params.json').write_text(json.dumps(p,indent=2),encoding='utf-8')


if __name__=='__main__':
    import argparse,ast
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',default='build')
    cli.add_argument('--raw',action='store_true',help='Use the bare glass variant')
    cli.add_argument('--set',action='append',default=[],metavar='NAME=VALUE')
    args=cli.parse_args()
    config=PARAMS.copy()
    if args.raw:
        config['raw']=True
    for item in args.set:
        key,value=item.split('=',1)
        if key not in config:
            cli.error('Unknown parameter '+key)
        config[key]=ast.literal_eval(value)
    export(config,args.out)
