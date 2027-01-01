# SPDX-License-Identifier: MIT
"""Release drawing exchange files. Centred board DXF, world-space assembly in JSON."""
import json,sys,math
from pathlib import Path
import ezdxf
from model import frame,pcb_centres,locks


def drawing(path,w,h,r,holes=()):
    doc=ezdxf.new('R2010',units=4);m=doc.modelspace();x=w/2;y=h/2
    if r:
        t=math.tan(math.pi/8)
        outline=[(-x+r,-y,0),(x-r,-y,t),(x,-y+r,0),(x,y-r,t),(x-r,y,0),(-x+r,y,t),(-x,y-r,0),(-x,-y+r,t)]
    else:outline=[(-x,-y,0),(x,-y,0),(x,y,0),(-x,y,0)]
    m.add_lwpolyline(outline,format='xyb',close=True)
    for u,v,d in holes:m.add_circle((u,v),d/2)
    doc.saveas(path);check=ezdxf.readfile(path);assert check.units==4 and len(check.modelspace())==1+len(holes)
    from ezdxf import bbox
    box=bbox.extents(check.modelspace()); assert abs(box.size.x-w)<.0001 and abs(box.size.y-h)<.0001


def main(root):
    p=json.loads((root/'src/params.json').read_text());out=root/'reference'
    fit=json.loads((out/'fit.json').read_text());assert fit['ok']
    y,z,c,s=frame(p)
    def xyz(x,v,n=0):return [round(a,6) for a in (x,y+v*c-n*s,z+v*s+n*c)]
    def pm(a):return [-a,a]
    w=p['wall'];u=p['key'];g=p['cap_gap'];mid=p['run']/2
    normal=-w-p['bond']; pcb=p['seat']+p['pcb_t'];j=p['flare']
    windows=[]
    for row in range(2):
        v=mid+(.5-row)*p['pitch_s']
        for i in (-1,0,1):
            x=i*p['pitch_x']
            windows.append(dict(id=len(windows)+1,center_xs=[x,round(v,4)],hood_surface_xyz=xyz(x,v),
                                window_outer_xyz=xyz(x,v,p['tape']+p['mask_t']),display_xyz=xyz(x,v,normal)))
    contract={
        'project':'StreamKey LCD','slug':'open-lcd-key-stream-deck','category':'hybrid','batch':3,'sample':81,
        'phase':1,'revision':'1.0','units':'mm','angle_units':'deg','license':'MIT',
        'coordinate_system':{'origin':'desk at footprint center','X':'right','Y':'rear','Z':'up','STEP':'world','STL':'print position','GLB':'metres, (X,Z,-Y) / 1000'},
        'overall_mm':[p['width'],p['depth'],p['height']],'measured_step_mm':fit['size_mm'],'includes':['feet','lens caps','removable weighted tray'],'excludes':['attached cable'],
        'tilt_deg':p['tilt'],'panel':{'axis':'rotate about +X from horizontal','slope_length':p['run'],'origin':xyz(0,0),
            's_unit':[0,c,s],'n_unit':[0,-s,c],'formula':'P = origin + (x,0,0) + s*s_unit + n*n_unit',
            'bezel_whtr':[p['mask_w'],p['mask_h'],p['mask_t'],p['mask_r']],'adhesive':p['tape'],'hood_wall':w,
            'rows':2,'columns':3,'order':'left to right, upper row first','window_mm':[u,u],'window_r':p['key_r'],
            'pitch_xs':[p['pitch_x'],p['pitch_s']],'hood_relief_wh':[u+2*p['relief']]*2,
            'lens_whtr':[u-2*g,u-2*g,w+p['rise'],p['key_r']-g],'lens_n_range':[-w,p['rise']],
            'lens_clearance_per_side':g,'lens_material':['clear PMMA','transparent silicone'],'mode':'fixed capacitive overlay, no plunger travel','keys':windows},
        'display':{'mount_center_xyz':xyz(0,mid,normal),'front_n':normal,'optical_stack_gap':p['bond'],
            'exclusive_options':[{'count':1,'type':'IPS','diagonal_in':3.5,'resolution_px':[480,320],
               'max_body_wst':[p['screen_w'],p['screen_h'],p['screen_t']],'active_min_for_full_windows':[2*p['pitch_x']+u,p['pitch_s']+u],
               'alignment':'active and body centered at x=0, s=run/2','reference':'reference/ips.step'},
              {'count':6,'type':'GC9107','diagonal_in':.85,'max_per_module_wst':[p['module_w'],p['module_h'],p['module_t']],
               'alignment':'one per key, use black perimeter mask for smaller active area','reference':'reference/six.step'}],
            'note':'Bare-module volume only, no headers. Verify flex routing, electrode stack, inactive margins and optics on selected sample.'},
        'page_controls':{'count':2,'type':'capacitive pad under cover','center_at_seat_xyz':[[x,p['page_y'],round(z-p['page_sink'],6)] for x in pm(p['page_x'])],
             'key_whtr':[p['page_w'],p['page_h'],p['page_t'],p['page_r']],'pocket_whd':[p['page_w']+2*p['page_gap'],p['page_h']+2*p['page_gap'],p['page_sink']],
             'wall_below_pad':w-p['page_sink'],'decorative_dimples_only':3},
        'pcb':{'cavity_mm':[p['pcb_w'],p['pcb_h']],'orientation':'horizontal','center_xy':[0,p['pcb_y']],'bottom_z':p['seat'],'top_z':pcb,'thickness':p['pcb_t'],
             'mount_hole_pitch_mm':[p['mount_dx'],p['mount_dy']],'count':4,'centers_xy':pcb_centres(p),'board_hole_d':p['pcb_hole'],'boss_d':p['boss_d'],
             'insert':'M2.5 brass OD3.6 L3','insert_pilot_d':p['melt'],'pilot_depth':p['melt_depth'],'screw':'M2.5x4',
             'keepout':'Leave front strip -32 <= Y <= -18 free of top components except mounting heads. No bottom components over weight. Check reference/ips.step before routing.',
             'recommended_top_z_in_rear_zone':{'xmin':-50,'xmax':50,'ymin':0,'ymax':32,'zmax':22}},
        'usb_c':{'exit':'+Y','opening_center_xyz':[0,p['depth']/2,p['usb_z']],'opening_whr':[p['port_w'],p['port_h'],p['port_r']],
             'recess_whr_depth':[p['port_w']+2*j,p['port_h']+2*j,p['port_r']+j,p['recess']],
             'receptacle_front_xyz':[0,42.8,p['usb_z']],'socket_gauge_whd':[10,4,7],'plug_gauge_wh':[14,6],'setback':round(p['depth']/2-42.8,4)},
        'base':{'removable':True,'seam_z':p['seam'],'lid_holes_xy':locks(p),'lid_boss_d':p['rail_d'],'lid_hole_d':p['lid_hole'],
             'head_counterbore_d_depth':[p['head'],p['counter']],'insert':'4 x M2.5 brass OD3.6 L3, same pilot as PCB','screw':'M2.5x6',
             'weight_whtr':[p['ballast_w'],p['ballast_h'],p['ballast_t'],1.0],'weight_center_xy':[0,0],
             'weight_slot_whd':[p['ballast_w']+2*p['ballast_gap'],p['ballast_h']+2*p['ballast_gap'],p['pocket']],
             'feet_xy':[[x,y] for x in pm(p['foot_x']) for y in pm(p['foot_y'])],'silicone_foot_dt':[p['foot_d'],p['foot_t']],
             'foot_slot_d_depth':[p['foot_d']+2*p['foot_play'],p['foot_t']-p['sole']],'projection':p['sole']},
        'verification':{'method':'CAD only, STEP re-import and solid distances','physical_test':False,'results':'reference/fit.json','mesh_results':'reference/cad_run.json'}}
    (root/'MECHANICAL_INTERFACE.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2)+'\n')
    drawing(out/'pcb.dxf',p['pcb_w'],p['pcb_h'],0,[(x,v-p['pcb_y'],p['pcb_hole']) for x,v in pcb_centres(p)])
    drawing(out/'weight.dxf',p['ballast_w'],p['ballast_h'],1.)
    drawing(out/'lens.dxf',u-2*g,u-2*g,p['key_r']-g)


if __name__=='__main__':main(Path(sys.argv[1]))
