# MIT. Create the phase 2 datums and 1:1 mechanical drawing (DXF mm).
import json,csv,math
from pathlib import Path

from decimal import Decimal
out=Path('output');w=Path('work');X=list(range(-75,76,25));codes='..-.--.';ports=[]
def uv(x,z):return [87.5-x,z-10]
for name,x,W,H,R,h in [('USB-C',-52,11.8,6.6,2.65,8.1),('MUTE',40,6.6,6.6,3.3,8.3),('TEST',58,6.6,6.6,3.3,8.3)]:
 ports.append(dict(id=name,center_XZ=[x,28],center_uv=uv(x,28),size_WH=[W,H],shape='rounded_rectangle' if x<0 else 'circle',corner_radius=R,axis='+Y',face_Y=24,through_Y=[21.5,24],part_projection_from_pcb=h,part_tip_Y=round(15.5+h,2),envelope='9.10 x 3.50 vertical socket' if x<0 else '6 x 6 switch base, round cap diameter 5.3'))
mounts=[dict(center_XZ=[x,z],center_uv=uv(x,z)) for x in (-83,83) for z in (14,42)]
meta=dict(slug='kinetic-morse-flipdot-notifier',project='MorseDot',batch=2,id=57,category='hybrid',revision='P1-A',units='mm',status='digital fit model, physical verification pending',datum={'origin':'desk directly below plan centre','X':'right seen from front','Y':'toward rear','Z':'up','face_normal':[0,-1,0],'pcb_rear_view':'Look from +Y toward -Y. Origin lower left of board viewed from outside rear. u increases right, v up. X=87.5-u, Z=10+v. Do not mirror again.'},body=dict(width=196,height_with_feet=56,depth=48,limits_XYZ=[[-98,98],[-24,24],[0,56]],case_Z=[1.6,56],corner_radius=6,inner_XYZ=[[-95.6,95.6],[-21.5,21.5],[4,53.6]],wall=2.4,endplate_thickness=2.5,rear_screws=dict(centers_XZ=[[x,z] for x in [-93,93] for z in [7.2,50.4]],screw='M2 x 8 low profile, head <= 4.0 x 1.1',clearance_diameter=2.4,counterbore_D_depth=[4.7,1.2],pilot_diameter=1.65),feet=dict(diameter=10,height=1.6,centers_XY=[[x,y] for x in [-77,77] for y in [-14,14]])),pcb=dict(width=175,height=36,thickness=1.6,corner_radius=1,plane='XZ',center_XYZ=[0,14.7,28],limits_XYZ=[[-87.5,87.5],[13.9,15.5],[10,46]],rear_component_side_Y=15.5,interior_side_Y=13.9,mounts=mounts,mount_spec=dict(hole='NPTH',diameter=2.9,pitch=[166,28],keepout_diameter=7.5,boss_od=6.4,boss_height=6,pilot_diameter=2.1,pilot_depth=6.45,fastener='M2.5 x 6 thread forming for plastic. Seat on inside board face, axis +Y.'),limits=dict(max_height_toward_lid_except_ports=5.0,max_height_toward_interior=12.0,exceptions='Reserve mounting disks on both sides, plugs, servo leads and cable bends. Never route leads in front of baffle above z24.'),servo_headers=[dict(channel=i+1,center_XZ=[x,20],center_uv=uv(x,20),axis='-Y',pitch=2.54,pin_count=3,pin_order='TBD by Phase 2') for i,x in enumerate(X)],ports=ports,alignment_target_mm=0.2),rotors=dict(count=7,pitch=25,diameter=18,thickness=2,overall_height_with_foot=19,foot_diameter=5.6,foot_Z=26.5,axis=[0,0,1],travel_deg=[0,180],front_deg=0,back_deg=180,bore_diameter=22.6,outer_flare_diameter=23.58,axles=[dict(channel=i+1,center_XYZ=[x,-16.9,36.5],color='yellow' if codes[i]=='.' else 'orange') for i,x in enumerate(X)],radial_sweep_max=9.03,front_protrusion_max=1.93,free_space_in_front_min_recommended=4,baffle_XYZ=[[-88,88],[-5,-3.4],[24,53.6]]),drive=dict(type='GH-S37D class 180 degree positional servo. Must check travel, horn and dimensions on purchased sample.',qty=7,linkage='trimmed factory horn diameter 6 + adhesive foot coaxial 1:1',case_WDH=[20,8.5,18],case_center_offset_from_rotor_XYZ=[5.5,0,-23],body_base_Z=4.5,shaft_x_from_case_left=4.5,shaft_y_from_case_front=4.25,base_to_horn_seat=22,shim=0.5,comb_slot_width=20.5,comb_XYZ=[[-81.5,92.5],[-21.2,-10.4],[4,7.5]],lead_exit='rear or side turned to rear, avoid comb ribs, verify actual plug clearance'),acoustic=dict(panel='front',count=66,through_diameter=1.06,entry_diameter=1.34,centers_XZ=[[49+2.25*i+(j%2)*1.125,round(10.4+j*2.0,2)] for j in range(4) for i in range(17-j%2)],note='uncharacterized vent array; no measured acoustic gain'),demo=dict(text='UP',code='..- .--.',fps=24,dit_frames=5,dah_frames=15,starts_zero_based=[0,10,20,50,60,80,100],motion_frames=5,hold='latch until reset',electrical='Determine stall and inrush on a current-limited bench supply. Check USB-C advertised current before enabling motors. Sequence one channel at a time. No schematic or firmware in Phase 1.'))
(out/'MECHANICAL_INTERFACE.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
# DXF mechanical reference geometry, absolute millimetres. Separate layers for physical outline and alignment references.
lines=[]
def tags(*args):lines.extend(map(str,args))
def circle(layer,p,r):tags(0,'CIRCLE',8,layer,10,p[0],20,p[1],30,0,40,r)
def rect(layer,x,y,w,h,r):
 l=x-w/2;b=y-h/2;t=b+h;u=l+w
 for xa,ya,xb,yb in [(l+r,b,u-r,b),(u,b+r,u,t-r),(u-r,t,l+r,t),(l,t-r,l,b+r)]:tags(0,'LINE',8,layer,10,xa,20,ya,11,xb,21,yb)
 for xc,yc,f in [(u-r,t-r,0),(l+r,t-r,90),(l+r,b+r,180),(u-r,b+r,270)]:tags(0,'ARC',8,layer,10,xc,20,yc,40,r,50,f,51,f+90)
tags(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1015',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES');rect('BOARD',87.5,18,175,36,1)
for m in mounts:circle('NPTH',m['center_uv'],1.45);circle('KEEPOUT_REF',m['center_uv'],3.75)
for p in ports:
 if p['id']=='USB-C':rect('LID_ONLY',*p['center_uv'],11.8,6.6,2.65)
 else:circle('LID_ONLY',p['center_uv'],3.3)
for x in X:circle('HEADER_REF',uv(x,20),.45)
tags(0,'ENDSEC',0,'EOF');(out/'PCB_reference_mm.dxf').write_text('\n'.join(lines)+'\n')
