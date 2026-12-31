"""Build the mechanical contract from the model parameters and the successful fit study."""
from pathlib import Path
import sys, json, math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import dims,posts,pattern
root=Path(sys.argv[1]);p=json.loads((root/'src/params.json').read_text());fit=json.loads((root/'checks/fit.json').read_text());box=fit['bounds_mm']
w,d,h,a,k,l,t,top,F,C,A,H=dims(p); y=p['beam_y'];z=p['floor']+p['foot_gap'];R=p['corner'];K=w/2-k; j=p['pcb_right'];m=p['pcb_front']
def tidy(o):
    if isinstance(o,float):return round(o,6)
    if isinstance(o,dict):return {k:tidy(v) for k,v in o.items()}
    if isinstance(o,(tuple,list)):return [tidy(v) for v in o]
    return o
contract={
 'project':'BrewFlow','slug':'smart-coffee-roast-brew-scale','category':'online-service','batch':2,'sample':63,'phase':1,'revision':'1.0','license':'MIT',
 'scope':'Mechanical prototype. Component geometries are reference envelopes. No ingress rating or physical load validation.',
 'units':{'length':'mm','angle':'deg','mass':'g','battery':'mAh'},
 'frame':{'origin':'overall XY center on bottom plane','X':'right','Y':'rear','Z':'up','front':'-Y','STEP':'assembled mm','STL':'on build plate mm','assembly.glb':'metres, [X,Z,-Y] / 1000'},
 'overall_mm':[w,d,h],'overall_aabb_mm':[[-w/2,F,0],[w/2,d/2,h]],'corner_radius_mm':R,'chassis':{'aabb_mm':box['chassis'],'wall':p['wall'],'floor':p['floor'],'fixed_wall_top':p['deck'],'front_corner_R':p['base_R'],'rear_dam_R':R-k,'gutter_floor':p['gutter_z'],'gutter_y':[F+p['front_rise']+p['flat'],F+a+k]},
 'load_cell':{'type':'single point parallel beam, 4 tapped M4x0.7 holes required','rated_gross_g':1000,'size_mm':[p['beam_L'],p['beam_W'],p['beam_H']],'axis':'X','aabb_mm':box['beam'],
 'fixed_end':{'part':'chassis','mount_z':z,'hole_xy':[[-v,y] for v in pattern(p)],'screw_direction':'+Z','head_plane_z':0},
 'live_end':{'part':'bridge','mount_z':z+p['beam_H'],'hole_xy':[[v,y] for v in pattern(p)],'screw_direction':'-Z','head_plane_z':top},
 'mount_land_mm':[p['seat_l'],p['seat_w']],'end_offset':p['end'],'pair_pitch':p['pair'],'clear_diameter':p['hole'],'countersink':{'major_diameter':p['csk'],'included_deg':90,'depth':(p['csk']-p['hole'])/2},
 'fastener':'4x M4x10 90deg flat head, head diameter <=8.6; confirm thread length before assembly',
 'load_path':['ripple','bridge','right raised land','beam','left raised land','chassis','counter'],'gross_includes':['bridge','ripple','live-end screws','vessel','liquid','other payload'],
 'verify':'Match actual tapped ends, cable exit, rated deflection, eccentric loading and torque to vendor drawing. Do not drill the load cell.'},
 'platform':{'center_xy':[0,a/2],'sleeve_size':[w,d-a,h-p['drop_z']],'bridge_size_xy':[w-2*l,d-a-2*l],'bridge_sheet':p['al'],'bridge_top':top,'removal':'+Z lift silicone, then release two live-end screws to remove bridge','skirt_bottom':p['drop_z'],'skirt_thickness':t,'sleeve_side_fit':l-t,'skin':p['skin'],'crest_count':p['ridge_count'],'pitch_y':p['pitch'],'relief':p['relief'],'perimeter_lip_width':p['rim'],'overhang_side':k,'front_gap':a-p['front_rise']-p['flat'],'side_inner_gap':k-t,'bottom_gutter_gap':p['drop_z']-p['gutter_z']},
 'console':{'local_origin_xyz':[0,C,H],'local_to_world':'translate(origin) * rotateX(angle), +v toward rear, +n outward','angle_from_horizontal_deg':A,'lens_wh_t':[p['lens_w'],p['lens_h'],p['lens_t']],'lens_radius':p['lens_R'],'lens_back_n':-p['inset'],'lens_front_n':p['lens_t']-p['inset'],'edge_clearance':p['lens_play'],'adhesive':p['tape'],
 'display':{'diagonal_in':.96,'type':'bare OLED FPC','glass_wh_t':[p['oled_w'],p['oled_h'],p['oled_t']],'nominal_active_wh':[21.74,10.86],'center_uv':[0,0],'aperture_wh':[p['oled_w']+2*p['oled_play'],p['oled_h']+2*p['oled_play']],'glass_bond':.15,'FPC_passage_wh':[p['flex_w'],p['flex_h']],'passage_floor_z':p['flex_z']},
 'touch':[{'name':n,'center_uv':[s*p['pad_x'],0],'electrode_diameter':12,'pocket_diameter':p['pad_d'],'lead_channel':[p['lead_w'],p['flex_h']]} for n,s in [('TIMER',-1),('TARE',1)]]},
 'pcb':{'size_mm':[p['pcb_w'],p['pcb_d'],p['pcb_t']],'aabb_mm':box['board'],'holes_xy':posts(p),'holes_from_lower_left':[[x-j+p['pcb_w'],v-m] for x,v in posts(p)],'clearance_hole_d':2.3,'post_od':p['post_d'],'mount_z':p['pcb_z'],'pilot_d':p['pilot'],'pilot_depth':p['pcb_z']-p['blind'],'screws':'4x M2x5 thread forming for polymer','component_budget_above_board':8,'component_budget_below_board':1.5,'keepout':'Allow 3 mm around bosses and room for USB tail, cable loops and RF antenna.'},
 'battery':{'nominal_capacity_mAh':1000,'chemistry':'1S 3.7 V protected LiPo','reference':'603048 with protection included in selected envelope','max_xyz':[p['pack_w'],p['pack_d'],p['pack_h']],'aabb_mm':box['battery'],'bay_clear_xy':[p['pack_w']+2*p['pack_play'],p['pack_d']+2*p['pack_play']],'fence_height':p['fence_h'],'adhesive':.4,'wire_exit':'between corner stops; route around left end of beam'},
 'usb_c':{'wall':'+X','opening_center_xyz':[K,p['port_y'],p['pcb_z']+p['pcb_t']+p['port_h']/2],'opening_whR':[p['usb_w'],p['usb_h'],p['usb_r']],'recess_whR_depth':[p['recess_w'],p['recess_h'],p['recess_r'],p['rebate']],'cap_insertion':p['plug_depth'],'cap_per_side_clearance':p['plug_gap'],'stem_fit':'nominal line to line; tune on soft material','connector_aabb_mm':box['usb'],'connector_face_setback':p['port_face'],'connector_overhang_from_pcb':K-p['port_face']-j,'remarks':'Select supported long overhang or independently retained flex-tail receptacle. Validate plug insertion and strain relief.'},
 'checks':{'nominal_pairs':len(fit['nominal']),'max_common_mm3':max(r['common_mm3'] for r in fit['nominal'].values()),'travel_study':{'cases':len(fit['travel']),'down_mm':[0,.5],'sleeve_xy_offsets_mm':[[0,0],[.25,.25],[-.25,-.25],[.25,-.25],[-.25,.25]],'minimum_mm':fit['travel_min_mm'],'method':'Rigid translation and analytical free-zone limits, no FEA. XY shift = tolerance study relative to housing only.'},'data':'checks/fit.json'},'cad_bounds_mm':box}
(root/'MECHANICAL_INTERFACE.json').write_text(json.dumps(tidy(contract),indent=2,ensure_ascii=False)+'\n')
