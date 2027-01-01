"""Purchased item envelopes. Not for the print plate. Simplified threads/fasteners."""
from model import PARAMS, X,Y,Z,box,features,part
from types import SimpleNamespace
import cadquery as cq
STEEL='#8194A1'; DARK='#243440'; PCB='#15655F'; GOLD='#C28549'

def references(d=PARAMS,usb=False):
    p=SimpleNamespace(**d); h=p.pivot; m=p.motor_face; r=p.roof-p.bearing_h; a=p.gap+p.arm
    b=p.pcb_z; q=p.hinge_z; t=h-p.shoe_drop+p.shoe_t; y=p.hinge_y
    result={}
    def put(k,o,c=STEEL):result[k]=part(o,c)
    # F = fixed, L = hinged, R = pan rotor, T = tilt carriage
    pcb=Z(p.pcb_d/2,b,b+p.pcb_t)
    for j,(x0,y0) in enumerate(features(p)):
        pcb=pcb.cut(Z(1.4,b-1,b+p.pcb_t+1,x0,y0))
        put('F_pcb_head'+str(j),Z(2.25,b+p.pcb_t,b+p.pcb_t+1.6,x0,y0))
    put('F_board',pcb,PCB)
    jack=box(9.2,9,3.4,0,26.5,b+p.pcb_t).edges('|Y').fillet(1.45)
    jack=jack.cut(box(8.4,8,2.6,0,28,b+p.pcb_t+.4).edges('|Y').fillet(1.1))
    put('F_type_C',jack);put('F_tongue',box(6.6,6,.65,0,27,b+p.pcb_t+1.375),DARK)
    put('F_pan_motor',box(p.motor_side,p.motor_side,p.motor_len,0,0,m-p.motor_len).edges('|Z').chamfer(1.3).union(Z(p.pan_pilot/2,m,m+p.pan_pilot_h)),DARK)
    put('F_608',Z(p.bearing_od/2,r,p.roof).cut(Z(p.bearing_id/2,r-1,p.roof+1)))
    put('R_shaft',Z(p.shaft/2,m+p.pan_pilot_h,m+p.shaft_depth))
    put('R_sleeve',Z(p.bearing_id/2,r,r+p.sleeve_h).cut(Z(p.shaft/2,r-1,r+p.sleeve_h+1)),GOLD)
    z=p.pan_floor-p.pan_drop
    put('R_pan_stop',Z(p.pan_pin_r,z,z+p.pin_len,0,-p.pan_track))
    put('F_axle',X(1.5,-23.5,26.5,y,q).union(X(2.75,-26.5,-23.5,y,q)),DARK)
    put('F_locknut',cq.Workplane('YZ',origin=(23.5,y,q)).polygon(6,6.35).extrude(2.8).cut(X(1.55,23,27,y,q)))
    for s in (-1,1):
        c=s*(p.leg_w/2+.25)
        put('F_shim'+str(s),X(3.55,c-.25,c+.25,y,q).cut(X(1.6,c-1,c+1,y,q)),DARK)
        put('L_ballast'+str(s),Y(p.rod_d/2,p.leg_front,p.leg_front+p.rod_l,s*p.weight_x,q),GOLD)
    z=q+p.leg_r-.1
    put('L_tripod',Z(p.flange_d/2,z-p.flange_t,z).union(Z(p.insert_d/2,z-8,z-p.flange_t)).cut(Z(3.175,z-9,z+1)),GOLD)
    start=a-p.tilt_recess
    put('R_tilt_motor',X(p.tilt_motor_d/2,start,start+p.tilt_motor_l,0,h),DARK)
    put('T_output',X(p.tilt_shaft/2,start-p.tilt_axle_l,start,0,h))
    put('T_pivot',X(1.5,-30.7,-18.7,0,h))
    put('T_travel',X(p.stop_pin/2,-30.7,-18.7,p.tilt_track,h),GOLD)
    for s in (-1,1):
        x=s*p.magnet_pitch/2
        put('T_magnet_lower'+str(s),Z(p.mag_d/2,t-p.mag_t,t,x))
        put('T_magnet_upper'+str(s),Z(p.mag_d/2,t,t+p.mag_t,x))
    if usb:
        put('T_USB_max',box(p.usb_w,p.usb_d,p.usb_h,0,0,t+p.adapter_t),DARK)
    else:
        v=p.imager_back
        put('T_camera',box(p.imager_w,p.imager_t,p.imager_h,0,v-p.imager_t/2,h-p.imager_h/2),PCB)
        put('T_barrel',Y(p.optic_d/2,-p.optic_reach,v-p.imager_t,0,h).cut(Y(5.65,-p.optic_reach-1,-p.optic_reach+1.55,0,h)),'#111925')
        put('T_glass',Y(5.6,-p.optic_reach+.25,-p.optic_reach+1.55,0,h).faces('<Y').edges().fillet(.8),'#123B5D')
        put('T_trim_mass',box(22,3,6,0,p.head_d/2-p.hatch_t-1.5,h+5),GOLD)
    return result

def group(k):
    if k[0].isalpha():return k[0]
    return {'01':'F','02':'L','03':'F','04':'R','05':'R','13':'R'}.get(k[:2],'T')

def move(parts,pan=0,tilt=0,fold=0,p=PARAMS):
    out={}; h=p['pivot']; u=p['hinge_z']; y=p['hinge_y']
    for k,v in parts.items():
        g=group(k); o=v['shape']
        if g=='L' and fold:o=o.rotate((0,y,u),(1,y,u),fold)
        if g=='T' and tilt:o=o.rotate((0,0,h),(1,0,h),-tilt)
        if g in ('R','T') and pan:o=o.rotate((0,0,0),(0,0,1),pan)
        out[k]=dict(v,shape=o)
    return out
