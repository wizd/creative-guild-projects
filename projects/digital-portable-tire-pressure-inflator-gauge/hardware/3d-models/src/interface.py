"""MIT. Derive the integration contract and the 1:1 PCB fixture drawing from a verified build."""
from pathlib import Path
from math import radians,tan,pi
import json,sys,runpy
import ezdxf
root=Path(sys.argv[1]);src=Path(__file__).parent
m=runpy.run_path(str(src/'model.py'));pattern=m['pattern']
p=json.loads(next(f for f in (root/'params.json',root/'src/params.json') if f.is_file()).read_text())
fit=json.loads((root/'checks/fit.json').read_text())
def r(v):return round(v,5)
s=p['split'];z=s+p['post_h'];top=z+p['pcb_t'];v=p['height']/2;d=p['face']-p['deck']-p['key_lip'];w,h=p['pcb_w'],p['pcb_h']
holes=pattern(p['pcb_pitch_x']/2,p['pcb_pitch_y']/2,p['pcb_y'])
case=pattern(p['case_x'],p['case_y']);sx=p['key_x']
roles=['decrease','increase','unit_mode','start_stop']
buttons=[dict(part=k,role=roles[i],center_uv=[x,y],pcb_xy_lower_left=[r(w/2+x),r(h/2+y-p['pcb_y'])]) for i,(k,x,y) in enumerate(m['keys'](p))]
ctr=p['depth']-p['bezel_h']/2*tan(radians(p['tilt']))
doc=ezdxf.new('R2010',units=ezdxf.units.MM);space=doc.modelspace()
for tag,col in [('PROFILE',7),('NPTH',4),('REFERENCE_ONLY',2)]:doc.layers.add(tag,color=col)
space.add_lwpolyline([(0,0),(w,0),(w,h),(0,h)],close=True,dxfattribs={'layer':'PROFILE'})
xy=[[r(w/2+x),r(h/2+y-p['pcb_y'])] for x,y in holes]
for pt in xy:space.add_circle(pt,p['pcb_clear']/2,dxfattribs={'layer':'NPTH'})
for obj in buttons:
    a,b=obj['pcb_xy_lower_left']
    for x,y in [(2,0),(0,2)]:space.add_line((a-x,b-y),(a+x,b+y),dxfattribs={'layer':'REFERENCE_ONLY'})
doc.saveas(root/'pcb_layout.dxf')
def reserve(n):
    a,b,c=p[n];y=p[n+'_y'];depth=p[n+'_d']
    return dict(size_uvd=[a,b,c],min_uvd=[-a/2,r(y-b/2),depth],max_uvd=[a/2,r(y+b/2),r(depth+c)],clearance_to_tray_and_divider=[fit['distances_mm'][n][k] for k in ('tray','divider')])
vent=p['vent_w']*p['vent_h']-(4-pi)*p['vent_r']**2
project=dict(schema_version='1.0',project='AirGauge Tire',guild_batch=3,project_number=88,slug='digital-portable-tire-pressure-inflator-gauge',category='hybrid',phase=1,license='MIT',units='mm',
 coordinate_system=dict(origin='centre of rear outer plane',u='right',v='toward top port',d='toward keys',cad_XYZ='(u,-d,v)',glb_XYZ_numeric_mm='(u,v,d)',stl='individually rotated onto print bed, independent origins'),
 body=dict(size_mm=fit['size_HWD_mm'],order=['height','width','depth'],height_mm=p['height'],width_mm=p['width'],depth_mm=p['depth'],includes='18 shell parts including TPU guards, ribs, bezel and keeper',excludes='hose, metal fitting and removable hardware',wall=p['wall'],cover_skin=p['deck'],corner_R=p['corner'],side_grips=dict(material='TPU',ribs_each=p['bars'],pitch=p['bar_pitch'],rib_height=r(p['pad']-p['grip_web']),adhesive=p['grip_adh'],guards=4)),
 joint=dict(split_d=s,fasteners='4 x ST3 x 30 low pan head for plastic, rear entry',centers_uv=case,through_dia=p['bore'],head_counterbore_dia_depth=[p['cbore'],p['counter']],pilot_dia_depth=[p['pilot'],p['thread_depth']],boss_OD=p['boss'],nominal_engagement=r(30+p['counter']-s)),
 upper_chamber=dict(divider_size_uvd=[p['plate_w'],p['plate_h'],p['plate']],divider_d=[r(s-p['plate']),s],cable_slot_uv=[p['cable_x'],p['cable_y']],cable_slot_size=[p['cable_w'],p['cable_h']],
  pcb=dict(size_mm=[h,w],order=['long_v','short_u'],size_uvd=[w,h,p['pcb_t']],center_uv=[0,p['pcb_y']],d_range=[r(z),r(top)],mount_count=4,fastener='M2.5 x 5 plastic thread-forming',centers_uv=holes,centers_pcb_xy_lower_left=xy,pattern_uv=[p['pcb_pitch_x'],p['pcb_pitch_y']],NPTH_dia=p['pcb_clear'],boss_height=p['post_h'],boss_OD=p['pcb_post'],through_pilot_dia=p['pcb_pilot'],max_head_dia_height=[p['pcb_head'],p['pcb_head_h']],file='pcb_layout.dxf')),
 lower_chamber=dict(d_range=[p['wall'],r(s-p['plate'])],battery=dict(type='3S1P 18650 flat, 11.1 V nominal, 12.6 V maximum',**reserve('battery')),pump=dict(type='12 V micro compressor, maximum assumed package',**reserve('pump')),fence_v=p['fences'],fence_thickness=p['fence_t'],fence_top_d=p['fence_h']),
 display=dict(diagonal_in=1.54,active_square_side_nominal=r(1.54*25.4/(2**.5)),tilt_deg=p['tilt'],normal='toward front and -v',plane_center_uvd=[0,p['screen_y'],r(ctr)],aperture_in_tilt_plane=[p['opening'],p['opening_h']],opening_R=p['opening_r'],lens_size=[p['lens_w'],p['lens_h'],p['lens_t']],lens_R=p['lens_r'],recess_depth=p['lens_seat'],glass_to_LCD_bond=p['lcd_bond'],bare_LCD_max_in_tilt_plane=p['lcd'],LCD_to_bezel_min=fit['distances_mm']['LCD']['bezel']),
 keypad=dict(count=4,buttons=buttons,cap_size_uv=[p['key_w'],p['key_h']],corner_R=p['key_r'],running_clearance_per_side=p['slide'],lip_each=p['key_step'],retainer_thickness=p['key_lip'],rest_back_d=r(d),rest_top_d=p['key_d'],verified_travel=p['key_travel'],nominal_switch_stack_above_PCB=r(d-top)),
 top_port=dict(center_uvd=[p['port_x'],v,p['port_d']],axis='+v',clearance_dia=p['port_dia'],pad_OD=p['port_flat'],panel_thickness=p['port_thick'],inner_nut_max_dia_length=[18,5],through_part='M10x1 metal bulkhead shank with locknut',external_option='rated M10x1 to 1/8-27 NPT metal adapter outside housing, verify genders and seal',printed_threads=False,pressure_boundary=False),
 hose_keeper=dict(center_uvd=[0,p['clip_y'],p['clip_d']],groove_axis='u',snap_direction='-d',hose_OD=8,channel_dia=2*p['clip_r'],mouth=p['clip_mouth'],length=p['clip_w'],purpose='retains one section of the coiled hose'),
 led=dict(center_uvd=[p['lamp_x'],v,p['lamp_d']],lens=[p['lamp_w'],p['lamp_h'],p['lamp_t']],lens_R=p['lamp_r'],clear_opening=[r(p[k]-2*p['lamp_lip']) for k in ['lamp_w','lamp_h']],module_keepout_uvd=[18,5,8]),
 vents=dict(bottom_center_uvd=[0,-v,p['port_d']],rear_center_uvd=[0,p['intake_y'],0],slots_per_bank=p['vents'],slot_size=[p['vent_w'],p['vent_h']],R=p['vent_r'],pitch=p['vent_pitch'],geometric_open_area_each_bank_mm2=r(vent*p['vents'])),
 general_recess_clearance_each=p['gap'],verification='checks/fit.json',scope='CAD geometry and nominal packaging only. No prototype, pressure, ingress, drop, thermal, electrical or firmware qualification.')
(root/'MECHANICAL_INTERFACE.json').write_text(json.dumps(project,indent=2,ensure_ascii=False)+'\n')
