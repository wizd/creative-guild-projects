"""MIT | Create sized reference solids, inspect exact fits and package the CAD build.
Run from the release root: cadpython src/package.py build .
"""
import json, math, sys, shutil, itertools
from pathlib import Path
import numpy as np
import trimesh as tm
import cadquery as cq
from model import front, side, rear, block, tube, rows, posts, mounts


def references(p):
    items={}
    def add(k,v,c): items[k]=(v.val(),c)
    y,z,t=p['pcb_y'],p['pcb_z'],p['pcb_t']
    pcb=block(p['pcb_w'],p['pcb_d'],t,y=y,z=z+t/2)
    for i,(x,cy) in enumerate(posts(p)):
        pcb=pcb.cut(tube(p['m3_hole'],0,z+t+1,x,cy))
        add('M3_head_'+str(i+1),tube(p['board_head'],z+t,z+t+p['board_head_h'],x,cy),'#888D94')
    add('Main_PCB',pcb,'#185C54')
    s=p['floor']+p['plate_glue']
    plate=block(p['plate_w'],p['plate_d'],p['plate_t'],y=y,z=s+p['plate_t']/2,r=p['plate_r'])
    lift=s-p['slug_bottom']; g=p['slug_clear']
    plate=plate.union(block(p['heat_w']-2*g,p['heat_d']-2*g,lift,y=y,z=s-lift/2,r=p['heat_r']-g))
    add('Al_spreader',plate,'#9BA4B0')
    x=p['ips_x']; d=p['panel_t']+p['lcd_gap']
    add('IPS',front(p,block(p['lcd_w'],p['lcd_h'],p['lcd_t'],x,0,-d-p['lcd_t']/2,.85)),'#080F19')
    add('Lens',front(p,block(p['glass_w'],p['glass_h'],p['panel_t'],x,0,-d+p['panel_t']/2,p['glass_r'])),'#081423')
    u=p['jack_recess']; e=u+p['jack_depth']; thick=p['io_depth']
    io=block(p['io_w'],p['io_h'],thick,p['io_x'],0,-e-thick/2)
    for x in (p['io_left'],p['io_right']): io=io.cut(tube(p['io_bore'],-e-thick-1,-e+1,x))
    add('IO_PCB',front(p,io),'#224844')
    for i,v in enumerate(rows(p),1):
        x=p['usb_x']; name=str(i)
        can=block(p['jack_w'],p['jack_h'],e-u,x,v,-(e+u)/2,1.82)
        can=can.cut(block(8.45,2.95,8.,x,v,-u-3.5,1.46))
        add('USB_'+name,front(p,can),'#C4CAD1')
        add('Tongue_'+name,front(p,block(6.6,.68,6.5,x,v,-u-4.25,.29)),'#75849A')
        x=p['led_x']; d=p['panel_t']+p['pipe_gap']
        rod=tube(p['pipe_d'],1.2-e,-p['pipe_gap'],x,v).union(tube(p['pipe_base'],-d-p['pipe_t'],-d,x,v))
        add('Lightpipe_'+name,front(p,rod),'#56E9F6')
    x,z=p['fan_x'],p['fan_z']; f=p['fan_size']; q=p['fan_depth']
    fan=block(f,f,q,x,z,p['back']+q/2,1.5)
    for i,j in itertools.product((-1,1),repeat=2):
        fan=fan.cut(tube(p['fan_hole'],0,q+p['back']+1,x+i*p['fan_pitch']/2,z+j*p['fan_pitch']/2))
    add('Fan_4010',rear(p,fan),'#171C22')
    x,z=p['xt_x'],p['jack_z']
    add('XT60_inboard',rear(p,block(16,8.1,16,x,z,8,1.5)),'#EB9937')
    add('DC_blank',rear(p,tube(p['dc_d']-.5,0,p['back']+3,p['dc_x'],z)),'#1E2735')
    deep=p['cup_depth']; b=p['encoder_side']; h=p['encoder_t']
    enc=block(b,b,h,z=-deep-h/2)
    enc=enc.union(tube(6.95,-deep-.2,-deep+4.7)).union(tube(5.95,-deep+4.5,-p['shaft_tip']).cut(block(b,b,b,y=b/2+1.9)))
    add('Encoder',side(p,enc),'#515864')
    return items


def verify(parts):
    bounds={}; records=[]
    for n,(s,c) in parts.items():
        assert s.isValid() and len(s.Solids())==1,n
        a=s.BoundingBox(); bounds[n]=np.array([[a.xmin,a.ymin,a.zmin],[a.xmax,a.ymax,a.zmax]])
    for a,b in itertools.combinations(parts,2):
        x,y=bounds[a],bounds[b]
        if np.maximum(x[0]-y[1],y[0]-x[1]).max()>1: continue
        s,t=parts[a][0],parts[b][0]
        gap=s.distance(t)
        if gap>1: continue
        vol=sum(k.Volume() for k in s.intersect(t).Solids()) if gap<1e-5 else 0.
        records.append(dict(pair=[a,b],gap_mm=round(gap,5),overlap_mm3=round(vol,7)))
        if vol>1e-5: print('INTERFERENCE',a,b,vol,flush=True)
    data=np.stack(list(bounds.values()))
    return dict(solid_count=len(parts),all_pairs=len(parts)*(len(parts)-1)//2,
                extent_mm=(data[:,1].max(axis=0)-data[:,0].min(axis=0)).round(5).tolist(),
                overlaps=sum(r['overlap_mm3']>1e-5 for r in records),
                pairs_within_1mm=records)


def contract(p):
    a=math.radians(p['tilt']); z=(p['height']+p['knee'])/2+p['face_lift']; y=-p['depth']/2+(z-p['knee'])*math.tan(a)
    def xyz(x,v): return [x,round(y+v*math.sin(a),5),round(z+v*math.cos(a),5)]
    def coords(x,z): return [x,p['depth']/2,z]
    return dict(project='DockPower 140',slug='smart-desktop-gan-charging-hub-monitor',category='online-service',batch=3,number=94,
        phase=1,revision='1.0',units='mm',angles='degrees',status='nominal digital prototype',
        axes={'origin':'center of bottom bounding rectangle','+X':'right','+Y':'rear','+Z':'up'},
        body={'width':p['width'],'depth':p['depth'],'height':p['height'],'includes':'recessed dial and closed panels, excludes feet, screws and external hardware'},
        face=dict(tilt_from_vertical_deg=p['tilt'],knee_z=p['knee'],origin=xyz(0,0),U=[1,0,0],V=[0,math.sin(a),math.cos(a)],N=[0,-math.cos(a),math.sin(a)],
          convention='P = origin + x*U + v*V + n*N. n positive out. Aperture sizes measured on face.',
          fascia_whtr=[p[k] for k in ('panel_w','panel_h','panel_t','panel_r')],edge_clearance=p['fit'],adhesive=p['seat']-p['panel_t'],
          ips=dict(diagonal_in=2.0,active_wh=[40.8,30.6],center=xyz(p['ips_x'],0),opening_whr=[p['ips_w'],p['ips_h'],p['ips_r']],
                   module_wht=[p['lcd_w'],p['lcd_h'],p['lcd_t']],module_front_n=-p['panel_t']-p['lcd_gap']),
          usb_c=dict(count=4,layout='single vertical column, horizontal receptacles, top to bottom',pitch_v=p['usb_pitch'],max_plug_body_height=8.,
                     opening_whr=[p['usb_w'],p['usb_h'],p['usb_r']],status_hole_d=p['led_d'],pipe_d=p['pipe_d'],
                     ports=[dict(id='C'+str(i),v=v,center=xyz(p['usb_x'],v),light=xyz(p['led_x'],v)) for i,v in enumerate(rows(p),1)]),
          io_board={'size':[p['io_w'],p['io_h'],p['io_depth']],'center_xv':[p['io_x'],0],'front_n':-p['jack_depth']-p['jack_recess'],
                    'mount_xv':[[p['io_left'],0],[p['io_right'],0]],'holes_d':p['io_bore'],'fastener':'2x M2 x 5 thread forming'}),
        pcb=dict(size=[p['pcb_w'],p['pcb_d'],p['pcb_t']],center_xy=[0,p['pcb_y']],bottom_z=p['pcb_z'],mounts_xy=posts(p),
            spacing_xy=[p['post_dx'],p['post_dy']],post_od=p['post_d'],mount='4x M3 x 5 ultra-low, insert OD4.2 L3.5',insert_bore=p['m3_insert'],pcb_hole=p['m3_hole'],
            keepout='Check reference_fit.step before routing. Board rectangle is bare FR4. Reserve front I/O and LCD, encoder, rear inputs and wiring.'),
        closure=dict(centers_xy=mounts(p),pilot_d=p['latch_pilot'],tray_d=p['latch_clear'],countersink_90_d=p['latch_head'],fastener='4x ST2.5 x 8 flat head'),
        wheel=dict(side='+X',axis=[1,0,0],outer_center=[p['width']/2-p['wheel_inset'],p['wheel_y'],p['wheel_z']],diameter=p['wheel_d'],depth=p['wheel_depth'],
                   cup_id=p['cup_id'],shaft_bore_D=p['shaft_d'],flat_from_axis=p['shaft_flat'],bushing_hole=p['bushing'],encoder_seat_x=p['width']/2-p['cup_depth']),
        rear=dict(fan=dict(type='4010 PWM exhaust',size_x_y_z=[p['fan_size'],p['fan_depth'],p['fan_size']],rear_face_y=p['depth']/2-p['back'],
                            grille_center=coords(p['fan_x'],p['fan_z']),pitch_xz=[p['fan_pitch']]*2,hole_d=p['fan_hole'],
                            holes=[coords(p['fan_x']+i*p['fan_pitch']/2,p['fan_z']+j*p['fan_pitch']/2) for i,j in itertools.product((-1,1),repeat=2)]),
                  dc_input=dict(voltage_V=[24,28],policy='One isolated SELV source only. XT60 default. Blank unused inlet. Derate DC5525 to verified component and cable rating.',
                     XT60=dict(center=coords(p['xt_x'],p['jack_z']),opening_whr=[p['xt_w'],p['xt_h'],p['xt_r']],hole_pitch_x=p['xt_pitch'],hole_d=p['xt_hole']),
                     DC5525=dict(center=coords(p['dc_x'],p['jack_z']),hole_d=p['dc_d']))),
        thermal=dict(window_xy=[0,p['pcb_y']],window_wdr=[p['heat_w'],p['heat_d'],p['heat_r']],aluminum_wdt=[p['plate_w'],p['plate_d'],p['plate_t']],
                     bottom_recess=p['slug_bottom'],insulating_pad_installed_t=round(p['pcb_z']-p['floor']-p['plate_glue']-p['plate_t'],4),
                     path='both sides and top in, rear out',target_aggregate_W=140,validated_power_W=None),parameters=p)


def mesh(s):
    v,f=s.tessellate(.025,.09)
    return tm.Trimesh([q.toTuple() for q in v],f)


def pack(source,out):
    p=json.loads((source/'params.json').read_text()); result=json.loads((source/'result.json').read_text())
    for sub in ('parts','checks','hardware','renders','src'): (out/sub).mkdir(exist_ok=True,parents=True)
    def save(path,data): (out/path).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    save('checks/print.json',result['check']);save('MECHANICAL_INTERFACE.json',contract(p));save('src/params.json',p)
    if (source/'sheet.png').is_file(): shutil.copyfile(source/'sheet.png',out/'renders/sheet.png')
    shutil.copytree(source/'parts',out/'parts',dirs_exist_ok=True)
    items={name:(cq.importers.importStep(str(source/spec['step'])).val(),spec['color']) for name,spec in result['parts'].items()}
    bed=tm.Scene(); assembled=tm.Scene(); solid=cq.Assembly(name='DockPower140'); g=5; x=y=g; top=0
    for name in items:
        m=tm.load(source/'parts'/(name+'.stl')); assert m.is_volume and m.body_count==1
        if x+m.extents[0]>256-g: x,y=g,top+g
        m.apply_translation([x,y,0]-m.bounds[0]);x=m.bounds[1,0]+g;top=max(top,m.bounds[1,1]);assert top<256-g
        bed.add_geometry(m,node_name=name,geom_name=name)
    bed.export(str(out/'parts.3mf'))
    refs=references(p);items.update(refs); tests=verify(items);save('checks/fit.json',tests)
    print(tests['solid_count'],tests['extent_mm'],tests['overlaps'],flush=True)
    assert tests['overlaps']==0
    for n,(s,c) in items.items():
        rgb=list(bytes.fromhex(c[1:]));solid.add(s,name=n,color=cq.Color(*(q/255 for q in rgb)))
        m=mesh(s);assert m.is_volume,n
        if n in ['Al_spreader','Lens','Lightpipe_1']:
            cq.exporters.export(s,str(out/'hardware'/(n+'.step')))
            m.export(str(out/'hardware'/(n+'.stl')))
        m.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=rgb+[255],
             metallicFactor=.62 if n in ('dial','Al_spreader') or n.startswith('USB_') else .18,
             roughnessFactor=.23 if n in ('Lens','fascia','dial') else .48))
        assembled.add_geometry(m,node_name=n,geom_name=n)
    solid.export(str(out/'reference_fit.step'));assembled.export(str(out/'assembly.glb'))
    shutil.copyfile(source/'assembly.glb',out/'renders/enclosure_only.glb')

if __name__=='__main__': pack(Path(sys.argv[1]),Path(sys.argv[2]))
