"""MIT · Creative Guild Contributors 2026. Interface and 1:1 fabrication templates."""
from pathlib import Path
import sys,json,math
import cadquery as cq
import model as m
from kit import HARDWARE as h,hardware

def write(d,p):
    r=d/'reference';r.mkdir(exist_ok=True,parents=True)
    k=hardware(p)
    for name in ['sensor_pcb','gw_pcb','gw_mesh','puck_eptfe']:
        shape=k[name]['shape']
        if name.startswith('gw_'):
            shape=shape.translate((-p['hub_x'],-p['hub_y'],-p['hub_h']/2)).rotate((0,0,0),(1,0,0),-90)
        mid=shape.val().Center().z
        section=cq.Workplane('XY').newObject([shape.val().translate((0,0,-mid))]).section(0)
        cq.exporters.export(section,str(r/(name+'.dxf')))
    g=p['ground'];z=p['pcb_z'];t=p['height'];f=g+p['floor'];s=p['split'];y=p['dish_y'];cs=p['gasket_cs']
    def bat(li):
        a='li' if li else 'aaa';D=p[a+'_d'];L=p[a+'_l'];b=f+p['cell_pad'];bcenters=[0] if li else [-p['aaa_pitch']/2,p['aaa_pitch']/2]
        return dict(type='14500 protected pack with external protection if required' if li else 'AAA alkaline, series pair',count=len(bcenters),max_finished_cylinder_diameter_mm=D,max_finished_length_mm=L,axis='X',center_xyz_mm=[[0,j,b+D/2] for j in bcenters],clear_to_bare_board_mm=round(z-b-D,4),floor_pad_mm=p['cell_pad'],includes='tabs, wrap, terminal protrusions within envelope. Wires and protection electronics must be routed outside cylinder footprint. No holder or in-device charging.')
    doc=dict(schema_version='1.0',project='AquaGuard Hub',slug='wifi-water-leak-freeze-detector-hub',category='online-service',batch=3,project_number=90,phase=1,license='MIT',units='mm',revision='A',
        scope='Mechanical prototypes. No IP, acoustic, autonomy, electrical or safety certification. STEP millimetres. GLB metres Y-up. Reference hardware simplified.',
        frame='Puck XY origin at axis on flat support, +Z up, -Y front. Hub local (u,v,w)=(right,up,toward viewer) from rear center. Assembly XYZ=(hub_x+u, hub_y-w, hub_h/2+v).',
        detector=dict(diameter_mm=p['puck_d'],height_mm=t,ground_plane_z_mm=0,includes='feet, exposed contacts and flush touch graphic',bottom_face_z_mm=g,floor_inner_z_mm=f,split_z_mm=s,inside_diameter_mm=p['bore'],
            lower_probes=dict(count=3,thread='M3 x 0.5',material='316L stainless steel',clearance_to_floor_mm=p['probe_gap'],positions_xy_mm=p['probe_xy'],bore_d_mm=p['probe_hole'],flange_d_mm=p['flange_d'],flange_thickness_mm=round(g-p['probe_gap'],3),stud_under_head_mm=p['probe_length'],acceptance='Installed, loaded feet on flat reference plate. Shim feet and verify 0.30 +/- 0.05 at all three. Wetting must bridge a pair.'),
            feet=dict(count=3,installed_thickness_mm=g,d_mm=p['foot_d'],centers_xy_mm=m.feet(p),material='firm silicone pads incl. adhesive under load'),
            top_drip=dict(center_xy_mm=[0,y],mouth_length_width_mm=[p['dish_w'],p['dish_h']],floor_length_width_mm=[p['dish_bottom_w'],p['dish_bottom_h']],depth_mm=p['dish_depth'],contact_face_z_mm=t-p['dish_depth'],pin_d_mm=p['pin_d'],pin_length_mm=p['pin_length'],bore_d_mm=p['pin_bore'],positions_xy_mm=m.pins(p),material='gold plated pins, bonded flush, sealed annulus',pcb_relief_d_mm=p['pin_via']),
            o_ring=dict(material='silicone 40 Shore A, nominal',free_id_mm=p['gasket_id'],cross_section_mm=cs,groove_center_d_mm=p['groove_pcd'],groove_width_mm=p['groove_w'],groove_depth_mm=p['groove_depth'],groove_floor_z_mm=round(s-p['groove_depth'],3),nominal_squeeze_pct=round(100*(1-p['groove_depth']/cs),2),groove_fill_pct_at_pitch=round(100*math.pi*cs**2/4/(p['groove_depth']*p['groove_w'])*(p['gasket_id']+cs)/p['groove_pcd'],2)),
            pcb=dict(diameter_mm=p['pcb_d'],thickness_mm=p['pcb_t'],seat_z_mm=z,top_z_mm=z+p['pcb_t'],standoff_count=3,standoff_thread='M2.5 thread-forming for plastic',post_od_mm=p['post'],post_pilot_d_mm=p['pilot'],post_bore_depth_mm=p['pilot_depth'],positions_xy_mm=m.mounts(p),hole_d_mm=p['pcb_hole'],lid_hole_d_mm=p['through'],countersink_90_d_mm=p['countersink'],screw_length_overall_mm=h['puck_screw'],drawing='reference/sensor_pcb.dxf',keepout='No solder or components under the board within battery projection. Keep post lands and electrode reliefs clear on both sides. Touch copper on top. Temperature sense near periphery away from heat.'),
            test_mute=dict(technology='sealed capacitive pad with bonded, nonmoving drop inlay',xy_mm=[0,p['key_y']],inlay_d_mm=p['key_d'],skin_mm=p['key_skin'],adhesive_mm=round(p['key_recess']-p['key_t'],4),electrical_function='test / mute; wet-lockout required in later firmware'),
            sound=dict(target_db=100,target_test_distance_m=.1,weighting='A, proposed test only',verified=False,piezo_d_mm=p['buzzer_d'],piezo_h_mm=p['buzzer_h'],center_xy_mm=[0,p['sound_y']],pcb_acoustic_hole_d_mm=p['sound_via'],slot_width_mm=p['puck_sw'],slot_pitch_mm=p['puck_pitch'],lengths_mm=p['puck_slots'],splash_protection='continuous adhesive perimeter, hydrophobic ePTFE over inner face, never block active area',membrane_wh_mm=[h['film_w'],h['film_h']]),
            battery_options=[bat(False),bat(True)],standby_target_years_min=1,standby_validated=False,supply='Mutually exclusive: 2xAAA alkaline or 1x protected 14500; polarity protection, current limiting, undervoltage cutoff and chemistry-appropriate regulation required.'),
        gateway=dict(width_depth_height_mm=[p['hub_w'],p['depth'],p['hub_h']],rear_center_xyz_mm=[p['hub_x'],p['hub_y'],p['hub_h']/2],wall_mm=p['wall'],joint_w_mm=p['back'],tongue_clearance_per_side_mm=p['lip_gap'],pcb=dict(wh_mm=[p['hub_pcb_w'],p['hub_pcb_h']],corner_r_mm=h['pcb_corner'],seat_w_mm=p['hub_pcb_z'],thickness_mm=p['hub_pcb_t'],mounts_uv_mm=m.hub_mounts(p),hole_d_mm=p['pcb_hole'],fastener='4x M2.5x16 pan head thread-forming',drawing='reference/gw_pcb.dxf'),
            usb_c=dict(side='+u',v_w_center_mm=[p['port_y'],p['port_z']],slot_v_w_mm=[p['port_w'],p['port_h']],slot_center_xyz_mm=[p['hub_x']+p['hub_w']/2,p['hub_y']-p['port_z'],p['hub_h']/2+p['port_y']],connector_recess_mm=h['usb_setback'],power='5 V DC SELV only, dry area. Use restrained wired socket.'),
            lens=dict(center_uv_mm=[0,p['light_y']],lens_d_mm=p['lens_d'],panel_hole_mm=p['lens_d']+2*p['lens_gap'],flange_d_mm=p['lens_flange'],mask_d_mm=p['icon_d'],led_envelope_d_mm=h['led_d']),sound=dict(center_uv_mm=[0,p['wave_y']],slot_pitch_mm=p['wave_pitch'],slot_width_mm=p['wave_sw'],lengths_mm=p['wave'],piezo_d_h_mm=[h['speaker_d'],h['speaker_h']],mesh_template='reference/gw_mesh.dxf')),
        evidence=['qa/cad_run.json','reference/fit.json','qa/readback.json'],source='src/model.py + src/kit.py + src/interface.py')
    (d/'MECHANICAL_INTERFACE.json').write_text(json.dumps(doc,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':
    root=Path(sys.argv[1]);write(root,json.loads((root/'reference/parameters.json').read_text())['model'])
