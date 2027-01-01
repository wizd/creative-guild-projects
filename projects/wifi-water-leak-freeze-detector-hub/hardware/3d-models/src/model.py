"""AquaGuard Hub | Creative Guild Contributors 2026 | MIT. All lengths in mm.
Puck coordinates are floor referenced. Hub is built rear-to-front, then stood up.
"""
import cadquery as cq
from math import sin,cos,radians

PARAMS = dict(
    puck_d=68.,height=21.,ground=1.,split=13.4,bore=57.4,floor=1.5,roof=1.4,
    pcb_d=56.,pcb_z=17.55,pcb_t=1.,post=7.4,mount_x=18.5,mount_y=-16.3,mount_top=24.5,
    pilot=2.,pilot_depth=9.,through=2.9,countersink=5.5,pcb_hole=3.,
    gasket_id=60.,gasket_cs=1.5,groove_pcd=62.,groove_w=2.1,groove_depth=1.16,
    probe_xy=[[-14.,18.5],[14.,18.5],[10.,-22.]],probe_hole=3.4,probe_gap=.3,
    flange_d=6.,probe_length=6.,foot_d=5.,foot_r=30.,foot_angles=[30,150,270],
    dish_y=13.4,dish_w=30.,dish_h=12.,dish_bottom_w=14.,dish_bottom_h=5.4,dish_depth=1.,
    dish_skin=1.25,pins_pitch=6.4,pin_bore=2.3,pin_d=2.,pin_length=5.,pin_via=3.6,
    key_y=-3.,key_d=17.6,key_t=1.2,key_recess=1.25,key_gap=.25,key_skin=1.2,key_drop=9.5,
    sound_y=-18.7,puck_slots=[4.,6.6,9.,6.6,4.],puck_pitch=3.,puck_sw=1.5,
    sound_via=7.,buzzer_d=12.,buzzer_h=7.5,
    hub_w=78.,hub_h=86.,depth=34.,corner=15.,back=26.,wall=2.4,
    hub_x=-77.,hub_y=35.,hub_pcb_w=62.,hub_pcb_h=68.,hub_pcb_z=7.4,hub_pcb_t=1.6,
    hub_post=8.4,hub_mx=26.,hub_my=29.,hub_pilot_depth=13.,head_d=5.6,head_depth=2.2,
    port_h=5.,port_w=11.6,port_y=-15.,port_z=10.65,lip=1.4,lip_depth=1.6,lip_gap=.27,
    light_y=15.5,lens_d=35.,lens_flange=39.,lens_back=1.8,lens_gap=.25,lens_step=.15,
    icon_d=28.4,icon_t=1.6,icon_gap=.24,icon_glue=.1,icon_drop=15.,
    wave_y=-17.8,wave_pitch=4.1,wave_sw=1.85,
    wave=[4.5,8.,13.,18.,12.5,17.,23.,18.,11.,15.,12.,7.5,4.5],
    aaa_d=10.5,aaa_pitch=11.2,aaa_l=45.5,li_d=14.5,li_l=52.5,cell_pad=.25,
    rim=4.3,heel=1.45,seam=.35,back_round=5.,front_round=4.6,edge=.25,
    gusset=3.,gusset_len=5.,eps=.05)
INK='#123447'
MILK='#EFF4F2'
AQUA='#00B8AE'

def disc(d,z0,z1,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,z0)).circle(d/2).extrude(z1-z0)

def ring(od,id_,z0,z1):
    return cq.Workplane('XY',origin=(0,0,z0)).circle(od/2).circle(id_/2).extrude(z1-z0)

def rr(w,h,r,z0,z1,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,z0)).box(w,h,z1-z0,centered=(True,True,False)).edges('|Z').fillet(r)

def capsule(l,d,z0,z1,x,y,ang=0):
    return cq.Workplane('XY',origin=(x,y,z0)).slot2D(l,d,ang).extrude(z1-z0)

def drop(h,y,z0,z1):
    # Tangent shoulders, round nose and a circular belly.
    return (cq.Workplane('XY',origin=(0,y,z0)).moveTo(-.045*h,.506*h)
            .threePointArc((0,.531*h),(.045*h,.506*h)).lineTo(.286*h,.112*h)
            .threePointArc((0,-.469*h),(-.286*h,.112*h)).close().extrude(z1-z0))

def stand(s,p):
    return s.rotate((0,0,0),(1,0,0),90).translate((p['hub_x'],p['hub_y'],p['hub_h']/2))

def part(s,c,rot=0):
    return dict(shape=s,color=c,print_rotate=[rot,0,0])

def mounts(p):
    return [(-p['mount_x'],p['mount_y']),(p['mount_x'],p['mount_y']),(0,p['mount_top'])]

def hub_mounts(p):
    return [(i*p['hub_mx'],j*p['hub_my']) for i in (-1,1) for j in (-1,1)]

def pins(p):
    return [(i*p['pins_pitch']/2,p['dish_y']) for i in (-1,1)]

def feet(p):
    return [(p['foot_r']*cos(radians(a)),p['foot_r']*sin(radians(a))) for a in p['foot_angles']]

def grille(s,lens,pitch,width,y,z0,z1):
    for i,L in enumerate(lens):
        s=s.cut(capsule(L,width,z0,z1,(i-(len(lens)-1)/2)*pitch,y,90))
    return s

def puck(p):
    d,s,t,g=p['puck_d'],p['split'],p['height'],p['ground']
    e=p['eps']; f=g+p['floor']; z=p['pcb_z']; b=z+p['pcb_t']; r=t-p['roof']
    base=(disc(d,g,s).edges('<Z').chamfer(p['heel']).edges('>Z').chamfer(p['seam'])
          .cut(disc(p['bore'],f,t)))
    cap=(disc(d,s,t).edges('>Z').fillet(p['rim']).edges('<Z').chamfer(p['seam'])
         .cut(disc(p['bore'],0,r)))
    gc=p['groove_pcd']; gw=p['groove_w']
    base=base.cut(ring(gc+gw,gc-gw,s-p['groove_depth'],s+e))
    for x,y in p['probe_xy']:
        base=base.cut(disc(p['probe_hole'],0,f+e,x,y))
    for x,y in mounts(p):
        from math import atan2,degrees,hypot
        rib=(cq.Workplane('XY',origin=(hypot(x,y),0,f-e))
             .box(p['gusset_len'],p['gusset'],s-p['groove_depth']-f,centered=(False,True,False))
             .rotate((0,0,0),(0,0,1),degrees(atan2(y,x))))
        base=base.union(disc(p['post'],f-e,z,x,y)).union(rib).cut(disc(p['pilot'],z-p['pilot_depth'],z+e,x,y))
        cap=cap.union(disc(p['post'],b,r+e,x,y)).cut(disc(p['through'],b-e,t+e,x,y))
        cs=(p['countersink']-p['through'])/2
        cap=cap.cut(cq.Solid.makeCone(p['through']/2,p['countersink']/2+e,cs+e,(x,y,t-cs)))
    dy=p['dish_y']; dz=t-p['dish_depth']
    cap=cap.union(capsule(p['dish_w'],p['dish_h'],dz-p['dish_skin'],r+e,0,dy))
    funnel=(cq.Workplane('XY',origin=(0,dy,dz)).slot2D(p['dish_bottom_w'],p['dish_bottom_h'])
            .workplane(offset=p['dish_depth']).slot2D(p['dish_w'],p['dish_h']).loft(ruled=True))
    cap=cap.cut(funnel)
    for x,y in pins(p):
        cap=cap.cut(disc(p['pin_bore'],b-e,t+e,x,y))
    ky=p['key_y']; kd=p['key_d']; kz=t-p['key_recess']
    cap=cap.union(disc(kd+p['key_skin'],kz-p['key_skin'],r+e,0,ky))
    cap=cap.cut(disc(kd+2*p['key_gap'],kz,t+e,0,ky))
    key=disc(kd,t-p['key_t'],t,0,ky).edges('>Z').fillet(p['edge']).cut(drop(p['key_drop'],ky,kz,t+e))
    cap=grille(cap,p['puck_slots'],p['puck_pitch'],p['puck_sw'],p['sound_y'],b,t+e)
    return dict(puck_base=part(base,INK),puck_lid=part(cap,MILK,180),touch_pad=part(key,AQUA))

def hub(p):
    w,h,k,b,a=p['hub_w'],p['hub_h'],p['corner'],p['back'],p['depth']
    e=p['eps']; u=p['wall']; z=p['hub_pcb_z']; c=z+p['hub_pcb_t']; r=a-u
    def contour(shrink,start,end):
        return rr(w-2*shrink,h-2*shrink,k-shrink,start,end)
    tub=(contour(0,0,b).edges('<Z').fillet(p['back_round']).edges('>Z').chamfer(p['seam'])
         .cut(contour(u,u,a).edges('<Z').fillet(p['back_round']-u)))
    shoulder=u+p['lip_gap']
    face=(contour(0,b,a).edges('>Z').fillet(p['front_round']).edges('<Z').chamfer(p['seam'])
          .cut(contour(shoulder+p['lip'],0,r).edges('>Z').fillet(p['front_round']-u)))
    face=face.union(contour(shoulder,b-p['lip_depth'],b+e).cut(contour(shoulder+p['lip'],0,a)))
    for x,y in hub_mounts(p):
        tub=tub.union(disc(p['hub_post'],u-e,z,x,y)).cut(disc(p['through'],0-e,z+e,x,y))
        tub=tub.cut(disc(p['head_d'],-e,p['head_depth'],x,y))
        face=face.union(disc(p['hub_post'],c,r+e,x,y)).cut(disc(p['pilot'],c-e,c+p['hub_pilot_depth'],x,y))
    port=(cq.Workplane('YZ',origin=(w/2-2*u,p['port_y'],p['port_z']))
          .slot2D(p['port_w'],p['port_h']).extrude(3*u))
    tub=tub.cut(port)
    y=p['light_y']; a0=a-p['lens_step']; q=a0-p['icon_t']-p['icon_glue']
    face=face.cut(disc(p['lens_d']+2*p['lens_gap'],0,a+e,0,y))
    lens=disc(p['lens_flange'],r-p['lens_back'],r,0,y).union(disc(p['lens_d'],r-e,a0,0,y))
    lens=lens.edges('>Z').fillet(p['edge']).cut(disc(p['icon_d']+2*p['icon_gap'],q,a+e,0,y))
    badge=disc(p['icon_d'],a0-p['icon_t'],a0,0,y).edges('>Z').fillet(p['edge']).cut(drop(p['icon_drop'],y,q,a+e))
    face=grille(face,p['wave'],p['wave_pitch'],p['wave_sw'],p['wave_y'],b,a+e)
    selection=cq.selectors.BoxSelector((-w/2+u,-h/2+u,a-e),(w/2-u,0,a+e))
    face=face.edges(selection).chamfer(p['edge'])
    return dict(hub_back=part(stand(tub,p),INK,-90),hub_face=part(stand(face,p),MILK,90),
                light_lens=part(stand(lens,p),AQUA,-90),light_mask=part(stand(badge,p),MILK,-90))

def build(p):
    return {**puck(p),**hub(p)}
