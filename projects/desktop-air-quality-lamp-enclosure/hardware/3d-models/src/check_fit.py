# SPDX-License-Identifier: MIT
"""Reopen STEP/STL and check *nominal* keep-outs. No electrical or airflow model."""
import json,sys
from math import pi
from pathlib import Path
import cadquery as cq
import trimesh as tm


def check(root):
    cfg=root/'params.json'
    p=json.loads((cfg if cfg.exists() else root/'src'/'params.json').read_text())
    result={'solids':{},'overlap_mm3':{},'clearance_mm':{}}
    parts={}
    for k in ('base','deck','shade'):
        item=cq.importers.importStep(str(root/'parts'/(k+'.step'))).val()
        m=tm.load_mesh(root/'parts'/(k+'.stl'))
        assert item.isValid() and len(item.Solids())==1 and m.is_volume and m.body_count==1
        dv=abs(m.volume/item.Volume()-1)
        assert dv<.005 and abs(m.bounds[0,2])<1e-5
        result['solids'][k]=dict(step_valid=True,stl_volume=True,step_cm3=round(item.Volume()/1000,4),mesh_delta_pct=round(100*dv,4))
        parts[k]=item
    def box(x,y,z,w,d,h):
        return cq.Solid.makeBox(w,d,h,(x-w/2,y,z))
    def probe(obj,key,*names):
        for n in names:
            vol=sum(a.Volume() for a in parts[n].intersect(obj).Solids())
            result['overlap_mm3'][key+' / '+n]=round(vol,6)
            assert vol<1e-5,(key,n,vol)
    h=p['base_h']; z=h+p['deck_t']; floor=p['floor']+p['pm_tape']; y=p['pm_front']
    pm=box(0,y,floor,p['pm_w'],p['pm_d'],p['pm_h'])
    result['clearance_mm']['sensor_to_case']=round(pm.distance(parts['base']),4)
    probe(box(0,y,floor,p['pm_w'],p['pm_d'],h),'PMS5003_top_insertion','base')
    probe(box(11,y+p['pm_d'],floor+7,18,10,7),'harness','base')
    back=p['pcb_back']; pcb_z=h-p['pcb_tape']-p['pcb_t']; port=pcb_z-p['usb_drop']
    pcb=box(0,back-p['pcb_d'],pcb_z,p['pcb_w'],p['pcb_d'],p['pcb_t'])
    result['clearance_mm']['pcb_to_case']=round(pcb.distance(parts['base']),4)
    probe(box(0,back-p['pcb_d'],pcb_z-4,p['pcb_w'],p['pcb_d'],p['pcb_t']+10),'PCB_and_4mm_components_drop_in','base')
    probe(box(0,back,port-3.25,13,18,6.5),'plug_13x6.5_insertion','base','deck')
    probe(box(0,back-6,port-1.65,9,7,3.3),'USBC_socket','base','deck')
    led=cq.Solid.makeCylinder(p['ring_d']/2,4,(0,0,z+.2))
    probe(led,'LED_D50x4','deck','shade')
    for s in [-1,1]:
        probe(cq.Solid.makeCylinder(2.5,2,(s*p['screw_x'],0,z)),'screw_head_'+str(s),'deck','shade')
    probe(box(0,-21,25,6,4,z-25+1),'lead_clear_path','base','deck')
    counts=range(p['grille_n'])
    for s in [-1,1]:
        for i in counts:
            x=s*(p['slot_start']+i*p['pitch'])
            probe(box(x,-p['foot_r']-1,12,p['slot_w']-.2,p['foot_r']+y+1,10),'open_vent_'+str(s*(i+1)),'base')
    w=p['slot_w']
    result['projected_area_per_bank_mm2']=round(sum(w*(p['slot_high']-p['slot_drop']*i*i-p['slot_low']-w)+pi*w*w/4 for i in counts),2)
    result['clearance_mm']['shade_radial']=p['fit']
    result['clearance_mm']['ring_radial']=p['ring_gap']
    result['clearance_mm']['USB_center_z']=port
    return result


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),indent=2))
