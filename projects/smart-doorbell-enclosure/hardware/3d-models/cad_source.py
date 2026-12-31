# SPDX-License-Identifier: MIT
"""Guild doorbell. Local XY = fascia, Z = distance from wall (mm)."""
import cadquery as cq

PARAMS = dict(
    width=60., height=90., corner=10., wall=3.2, face=27.6, skin=3.,
    tray=10.8, back=2.8, seam=.35, eps=.05,
    boss_x=23.1, boss_y=38.4, boss_d=7.6, pilot=2.4, pilot_depth=10.,
    through=3.4, sink=6.6, hang_x=15., hang_y=23., hang_slide=8., entry=9., neck=4.5,
    lip=1.5, lip_gap=.35, lip_h=2., lip_side=55., lip_end=32., lip_cut=18.,
    pocket_w=10.4, pocket_depth=5.4, pocket_skin=1.6, pocket_r=3.8,
    roof_run=2.65, roof_rise=2.75,
    edge=1.35, back_edge=.65, joint_edge=.3, lens_bevel=.85,
    bezel_d=25., bezel_w=1.1, engraving=.4, band_d=22.4, band_w=.9, band_depth=.5,
    bell_scale=1., clapper=2.5, annulus_d=22., annulus_skin=1.6, cap_edge=.7,
    usb_w=10.4, usb_h=4.6, usb_r=1.9, usb_z=6.65, usb_offset=1.6,
    usb_pcb_w=12., usb_pcb_l=15.5, usb_pcb_t=1.2, usb_play=.35, rail=1.6, usb_fence=3.,
    lens_y=22., lens_d=14.4, glass_seat=20.6, glass_depth=1.2,
    cam_w=40.5, cam_h=27., cam_dx=0., cam_dy=0., cam_z=16., cam_play=.4,
    cam_land=1.9, cam_guide=3.6, cam_rail_len=18.,
    speaker_y=2., spk_w=15., spk_h=8., spk_play=.35, spk_fence=3.5,
    grille_pitch=2.65, grille_w=1.4, grille_l=(2.6,4.4,5.4,4.4,2.6),
    button_y=-20., cap_d=30., play=.35, rim=2., protrude=2.4,
    rim_gap=.4, rim_thick=1.5, ramp=2.1, cap_skin=2.1, light_wall=1.7,
    pcb_z=16.6, pcb_x=20.5, pcb_boss=6., pcb_pilot=1.6, pcb_depth=6.3,
    switch_h=4.3, stem=5.2)


def rect(w,h,a,b,x=0,y=0,r=0):
    obj=cq.Workplane('XY', origin=(x,y,a)).box(w,h,b-a,centered=(True,True,False))
    return obj.edges('|Z').fillet(r) if r else obj


def disc(d,a,b,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,a)).circle(d/2).extrude(b-a)


def cone(d1,d2,a,b,x=0,y=0):
    return cq.Workplane('XY').add(cq.Solid.makeCone(d1/2,d2/2,b-a,cq.Vector(x,y,a)))


def fastening(p,front,rear):
    m,b,e=p['tray'],p['back'],p['eps']
    u=m+p['seam']
    inside=p['face']-p['skin']
    w,h=p['width']-2*p['wall'],p['height']-2*p['wall']
    for side in (-1,1):
        x=side*p['boss_x']
        for y in (-p['boss_y'],p['boss_y']):
            front=front.union(disc(p['boss_d'],u,inside+e,x,y))
            front=front.cut(disc(p['pilot'],u-e,u+p['pilot_depth'],x,y))
            rear=rear.union(disc(p['boss_d'],b-e,m,x,y))
            rear=rear.cut(disc(p['through'],-e,m+e,x,y))
            rear=rear.cut(cone(p['sink']+2*e,p['through'],-e,(p['sink']-p['through'])/2,x,y))
        # Head enters the large opening. Lower case to lock both shanks.
        x,y=side*p['hang_x'],p['hang_y']
        drop=p['hang_slide']
        # Blind pocket keeps water by the mounting head outside the electronics.
        width,depth,t=p['pocket_w'],p['pocket_depth'],p['pocket_skin']
        rear=rear.union(rect(width+2*t,width+drop+2*t,b-e,b+depth+t,
                             x,y-drop/2,p['pocket_r']+t))
        pocket=rect(width,width+drop,b,b+depth,x,y-drop/2,p['pocket_r'])
        pocket=pocket.faces('>Z').edges().chamfer(p['roof_rise'],p['roof_run'])
        rear=rear.cut(pocket)
        rear=rear.cut(disc(p['entry'],-e,b+e,x,y-drop))
        rear=rear.cut(disc(p['neck'],-e,b+e,x,y))
        rear=rear.cut(rect(p['neck'],drop,-e,b+e,x,y-drop/2))
        # Overlapping feet tie the locating strips to the inner wall.
        for end in (False,True):
            span=h if end else w
            length=p['lip_end'] if end else p['lip_side']
            def strip(t,offset,lo,hi):
                pos=side*(span/2-offset-t/2)
                if end and side < 0:
                    # Break either side of the connector so the board can slide in.
                    half=(length-p['lip_cut'])/2
                    dx=(length-half)/2
                    return rect(half,t,lo,hi,-dx,pos).union(rect(half,t,lo,hi,dx,pos))
                if end:
                    return rect(length,t,lo,hi,0,pos)
                return rect(t,length,lo,hi,pos,0)
            rear=rear.union(strip(p['lip']+p['lip_gap']+e,-e,b-e,m))
            rear=rear.union(strip(p['lip'],p['lip_gap'],m-e,u+p['lip_h']))
    return front,rear


def power(p,rear):
    b,e,z=p['back'],p['eps'],p['usb_z']
    edge=-p['height']/2+p['wall']
    a=z-p['usb_offset']-p['usb_pcb_t']
    # Slot faces the floor. Seat a breakout by sliding it toward the wall opening.
    port=rect(p['usb_w'],p['usb_h'],-e,p['wall']+e,r=p['usb_r'])
    rear=rear.cut(port.rotate((0,0,0),(1,0,0),90).translate((0,edge,z)))
    width=p['usb_pcb_w']+2*p['usb_play']
    length=p['usb_pcb_l']
    rear=rear.union(rect(width,length,b-e,a,0,edge+length/2))
    for sign in (-1,1):
        rear=rear.union(rect(p['rail'],length,b-e,a+p['usb_fence'],sign*(width+p['rail'])/2,edge+length/2))
    return rear


def groove(p,d,width,y,z):
    depth,eps=p['engraving'],p['eps']
    return disc(d,z-depth,z+eps,0,y).cut(disc(d-2*width,z-depth-eps,z+2*eps,0,y))


def emblem(p,cy,tip):
    # Bell outline in normalized design coordinates. The clapper is a separate dot.
    k=p['bell_scale']
    depth,e=p['engraving'],p['eps']
    def line(x,y):
        return x*k,y*k
    plane=cq.Workplane('XY',origin=(0,cy,tip-depth))
    bell=(plane.moveTo(*line(-6,-4)).lineTo(*line(6,-4)).lineTo(*line(6,-2.9))
          .lineTo(*line(4.7,-1.35)).lineTo(*line(4.7,1.25))
          .threePointArc(line(3.7,4.15),line(1.05,5.85)).lineTo(*line(1.05,6.25))
          .threePointArc(line(0,7.3),line(-1.05,6.25)).lineTo(*line(-1.05,5.85))
          .threePointArc(line(-3.7,4.15),line(-4.7,1.25)).lineTo(*line(-4.7,-1.35))
          .lineTo(*line(-6,-2.9)).close().extrude(depth+e))
    inner=(cq.Workplane('XY',origin=(0,cy,tip-depth-e)).moveTo(*line(-2.35,-2.65))
           .lineTo(*line(2.35,-2.65)).threePointArc(line(3.022,-2.372),line(3.3,-1.7))
           .lineTo(*line(3.3,1.25)).threePointArc(line(0,4.55),line(-3.3,1.25))
           .lineTo(*line(-3.3,-1.7)).threePointArc(line(-3.022,-2.372),line(-2.35,-2.65))
           .close().extrude(depth+3*e))
    return bell.cut(inner).union(disc(p['clapper']*k,tip-depth,tip+e,0,cy-6.7*k))


def optics_audio(p,front):
    f,e=p['face'],p['eps']
    z=f-p['skin']
    ly=p['lens_y']
    front=front.cut(disc(p['lens_d'],z-e,f+e,0,ly))
    front=front.cut(disc(p['glass_seat'],z-e,z+p['glass_depth'],0,ly))
    bevel=p['lens_bevel']
    front=front.cut(cone(p['lens_d'],p['lens_d']+2*(bevel+e),f-bevel,f+e,0,ly))
    front=front.cut(groove(p,p['bezel_d'],p['bezel_w'],ly,f))
    # Glue only along the short PCB end lands, away from the lens ribbon.
    for sign in (-1,1):
        x=p['cam_dx']+sign*(p['cam_w']/2+p['cam_play'])
        y=ly+p['cam_dy']
        guide=p['rail']
        base=p['cam_z']
        front=front.union(rect(guide,p['cam_rail_len'],base-p['cam_guide'],z+e,x+sign*guide/2,y))
        land=p['cam_land']+p['cam_play']
        front=front.union(rect(land+e,p['cam_rail_len'],base,z+e,x-sign*(land-e)/2,y))
        top=y+sign*(p['cam_h']/2+p['cam_play']+guide/2)
        front=front.union(rect(p['cam_rail_len'],guide,base-p['cam_guide'],z+e,p['cam_dx'],top))
    sy=p['speaker_y']
    for i,l in enumerate(p['grille_l']):
        x=(i-(len(p['grille_l'])-1)/2)*p['grille_pitch']
        slot=cq.Workplane('XY',origin=(x,sy,z-e)).slot2D(l,p['grille_w'],90).extrude(p['skin']+2*e)
        front=front.cut(slot)
    for sign in (-1,1):
        x=sign*(p['spk_w']/2+p['spk_play']+p['rail']/2)
        front=front.union(rect(p['rail'],p['spk_h'],z-p['spk_fence'],z+e,x,sy))
    return front


def actuator(p,front):
    f,e=p['face'],p['eps']
    z=f-p['skin']
    c,cy=p['cap_d'],p['button_y']
    stop=z-p['rim_gap']
    tip=f+p['protrude']
    lip=c+2*p['rim']
    mouth=c+2*p['play']
    front=front.cut(disc(mouth,z-e,f+e,0,cy))
    flare=p['ramp']-p['rim_gap']
    front=front.cut(cone(mouth+2*(flare+e),mouth,z-e,z+flare,0,cy))
    for sign in (-1,1):
        x=sign*p['pcb_x']
        front=front.union(disc(p['pcb_boss'],p['pcb_z'],z+e,x,cy))
        front=front.cut(disc(p['pcb_pilot'],p['pcb_z']-e,p['pcb_z']+p['pcb_depth'],x,cy))
    cap=disc(c,stop+p['ramp']-e,tip,0,cy).edges('>Z').chamfer(p['cap_edge'])
    # A tapered reveal separates the masked centre from the diffuser.
    mid=(p['band_d']-p['band_w'])/2
    half=p['band_w']/2*(1+e/p['band_depth'])
    reveal=(cq.Workplane('XZ',origin=(0,cy,tip)).polyline([(mid-half,e),
            (mid+half,e),(mid,-p['band_depth'])]).close().revolve())
    cap=cap.cut(reveal).cut(emblem(p,cy,tip))
    cap=cap.union(cone(lip,c,stop,stop+p['ramp'],0,cy))
    cap=cap.union(disc(lip,stop-p['rim_thick'],stop,0,cy))
    cap=cap.cut(disc(c-2*p['light_wall'],stop-p['rim_thick']-e,tip-p['cap_skin'],0,cy))
    annulus=disc(c-2*p['light_wall'],tip-p['cap_skin']-e,tip-p['annulus_skin'],0,cy)
    annulus=annulus.cut(disc(p['annulus_d'],tip-p['cap_skin']-2*e,tip,0,cy))
    cap=cap.cut(annulus)
    cap=cap.union(disc(p['stem'],p['pcb_z']+p['switch_h'],tip-p['cap_skin']+e,0,cy))
    return front,cap


def parts(p):
    w,h,r,t=(p[k] for k in ('width','height','corner','wall'))
    f,s,b,m,e=(p[k] for k in ('face','skin','back','tray','eps'))
    u=m+p['seam']
    def cavity(a,z):
        return rect(w-2*t,h-2*t,a,z,r=r-t)
    front=rect(w,h,u,f,r=r).edges('>Z').chamfer(p['edge']).edges('<Z').chamfer(p['joint_edge'])
    front=front.cut(cavity(u-e,f-s))
    rear=rect(w,h,0,m,r=r).edges('<Z').chamfer(p['back_edge']).edges('>Z').chamfer(p['joint_edge'])
    rear=rear.cut(cavity(b,m+e))
    front,rear=fastening(p,front,rear)
    rear=power(p,rear)
    front=optics_audio(p,front)
    front,cap=actuator(p,front)
    return front,rear,cap


def build(p):
    front,rear,cap=parts(p)
    def place(item,color,angle):
        obj=item.rotate((0,0,0),(1,0,0),90).translate((0,0,p['height']/2))
        return dict(shape=obj,color=color,print_rotate=[angle,0,0])
    return dict(front_shell=place(front,'#EAE7DB',90),rear_shell=place(rear,'#324351',-90),
                button_cap=place(cap,'#38BCB7',90))


def export():
    """Standalone exports. The optional cad runner supplies checks and a contact sheet."""
    import argparse
    import json
    from pathlib import Path
    import numpy as np
    import trimesh as tm
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',default='rebuild')
    parser.add_argument('--set',action='append',default=[],metavar='KEY=JSON')
    args=parser.parse_args()
    p=PARAMS.copy()
    for assignment in args.set:
        key,value=assignment.split('=',1)
        if key not in p:
            parser.error('Unknown parameter: '+key)
        p[key]=json.loads(value)
    out=Path(args.out)
    dest=out/'parts'
    dest.mkdir(parents=True,exist_ok=True)
    plate,assembly=tm.Scene(),tm.Scene()
    cursor=0.
    for name,item in build(p).items():
        shape=item['shape'].val()
        if not shape.isValid() or len(shape.Solids())!=1:
            raise ValueError(name+' is not a single valid solid')
        cq.exporters.export(shape,str(dest/(name+'.step')))
        vertices,faces=shape.tessellate(.01,.1)
        mesh=tm.Trimesh([v.toTuple() for v in vertices],faces)
        if not mesh.is_volume:
            raise ValueError(name+' is not a closed volume')
        view=mesh.copy()
        view.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        view.visual.face_colors=list(bytes.fromhex(item['color'][1:]))+[255]
        assembly.add_geometry(view,node_name=name,geom_name=name)
        mesh.apply_transform(tm.transformations.rotation_matrix(np.deg2rad(item['print_rotate'][0]),[1,0,0]))
        mesh.apply_translation([-mesh.centroid[0],-mesh.centroid[1],-mesh.bounds[0,2]])
        mesh.export(str(dest/(name+'.stl')))
        mesh.apply_translation([cursor-mesh.bounds[0,0],-mesh.bounds[0,1],0])
        plate.add_geometry(mesh,node_name=name,geom_name=name)
        cursor=mesh.bounds[1,0]+10.
        single=mesh.copy()
        single.apply_translation([-single.bounds[0,0],0,0])
        tm.Scene({name:single}).export(str(dest/(name+'.3mf')))
    plate.export(str(out/'parts.3mf'))
    assembly.export(str(out/'assembly.glb'))
    (out/'params.json').write_text(json.dumps(p,indent=2)+'\n')


if __name__=='__main__':
    export()
