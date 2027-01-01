"""MIT. Standalone export, single-bed packing and mechanical verification. No host CLI required."""
import argparse, json, itertools, math
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh as tm
from model import PARAMS, build, bolt_points, stations, slope, top_z, plunge, pin, block


def dump(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def mesh(shape):
    v,t=shape.tessellate(.01,.1)
    return tm.Trimesh([u.toTuple() for u in v],t,process=True)


def export(path,p):
    (path/'parts').mkdir(parents=True,exist_ok=True)
    parts=build(p)
    scene=tm.Scene()
    for name,d in parts.items():
        obj=d['shape'].val()
        assert obj.isValid() and len(obj.Solids())==1, name
        cq.exporters.export(obj,str(path/f'parts/{name}.step'))
        m=mesh(obj)
        look=m.copy().apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]))
        look.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=[*bytes.fromhex(d['color'][1:]),255],metallicFactor=0.,roughnessFactor=.6))
        scene.add_geometry(look,geom_name=name,node_name=name)
        m.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(d.get('print_rotate',[0,0,0]))))
        m.apply_translation([-m.bounds.mean(axis=0)[0],-m.bounds.mean(axis=0)[1],-m.bounds[0,2]])
        m.export(path/f'parts/{name}.stl')
    scene.export(path/'assembly.glb')
    dump(path/'params.json',p)


def pack(path,names):
    arranged=tm.Scene()
    pos={'tray':(128,62),'deck':(128,130),'lens':(64,187)}
    for i in range(4):
        pos['guide_'+str(i+1)]=(100+29*i,187)
        pos['key_'+str(i+1)]=(100+29*i,214)
    for name in names:
        obj=tm.load_mesh(path/f'parts/{name}.stl')
        assert obj.is_volume and obj.body_count==1,name
        x,y=pos[name]
        obj.apply_translation((x-obj.bounds.mean(0)[0],y-obj.bounds.mean(0)[1],-obj.bounds[0,2]))
        arranged.add_geometry(obj,node_name=name,geom_name=name)
    arranged.export(path/'parts.3mf')
    scene=tm.load_scene(path/'parts.3mf')
    loaded=scene.dump()
    assert len(loaded)==len(names) and all(m.is_volume and abs(m.bounds[0,2])<.001 for m in loaded)
    assert scene.bounds[0,:2].min()>0 and scene.bounds[1].max()<256
    gap=min(max(np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1])) for a,b in itertools.combinations(loaded,2))
    assert gap>3
    return dict(count=len(loaded),bounds=scene.bounds.round(4).tolist(),minimum_box_separation_mm=round(float(gap),4))


def interface(p):
    w,d=p['width'],p['depth']
    xs=stations(p)
    z=top_z(p)
    usb=dict(profile='rounded_rectangle',wh=[p['usb_w'],p['usb_h']],r=p['usb_r'],pocket_wh=[p['usb_lip_w'],p['usb_lip_h']],pocket_r=p['usb_lip_r'],plug_test_wh_r=[12.4,6.4,3.0])
    dc=dict(profile='circle',diameter=p['jack_hole'],pocket_d=p['jack_lip'],plug_test_d=10.4)
    ports=[dict(id=f'OUT{i+1}',interface='USB-C PD' if i<2 else 'DC 5.5x2.1 mm',axis_out=[0,-1,0],center=[x,-d/2,p['usb_z' if i<2 else 'jack_z']],hole=usb if i<2 else dc) for i,x in enumerate(xs)]
    ports.extend([dict(id='DC_IN',interface='DC 5.5x2.5 mm, center positive, 24 V 5 A max design target',center=[w/2,p['dc_y'],p['jack_z']],axis_out=[1,0,0],hole=dict(dc,diameter=p['in_hole'])),dict(id='PD_IN',interface='USB-C PD sink, negotiated only, <=24 V',center=[w/2,p['pd_y'],p['usb_z']],axis_out=[1,0,0],hole=usb)])
    return dict(project='SmartPlug Meter',number=89,batch=3,slug='matter-wifi-energy-monitoring-plug',category='online-service',phase=1,revision='1.0',license='MIT',units='mm',
        coordinates=dict(origin='bottom center of bare enclosure',x='right',y='rear',z='up',front='-Y',ui='rotate local plane about X by tilt_deg then translate by [0,0,plane_origin_z]'),
        enclosure=dict(size_mm=[w,d,p['height']],tilt_deg=p['angle'],plane_origin_z=round(z,7),wall=p['wall'],base=p['floor'],cover_normal_thickness=p['skin'],parting_z=p['split'],corner_r=p['corner'],rail_clearance=p['rail_gap'],excludes='external adhesive pads, wall screws and cables'),
        pcb=dict(size_mm=[p['pcb_w'],p['pcb_d']],thickness=p['pcb_t'],bottom_z=p['board_z'],center_xy=[0,0],mount_count=4,fastener='M3x14 low head, insert OD 4.6 L6 flush in deck',pitch_mm=[p['bolt_x'],p['bolt_y']],holes_xy=bolt_points(p),npth_d=3.5,keepout_radius=5,boss_od=p['boss'],tray_bore=p['clear_bore'],counterbore_d_depth=[p['head_d'],p['head_h']],insert_pilot_d_depth=[p['insert_d'],p['insert_depth']],min_clearance_to_wall_along_axes=[(w-p['pcb_w'])/2-p['wall'],(d-p['pcb_d'])/2-p['wall']],underside_keepout='No protrusions over both keyhole hoods or within mounting disks. General underside height <= 4.5.'),
        connectors=ports,connector_rules=dict(pocket_depth=p['recess'],face_setback=2.9,front_edge_overhang=round((d-p['pcb_d'])/2-2.9,3),right_edge_overhang=round((w-p['pcb_w'])/2-2.9,3),output_variant='DC5521 selected, not XT30',test_housing_width_depth_height={'C':[10.6,10,3.6],'DC':[10.6,13,10]}),
        channels=[dict(id=i+1,output=ports[i]['id'],switch_center_xy=[x,0],button_local_xy=[x,0],indicator='diffusing ring, two bicolor LEDs',suggested_led_xy=[[x-7,0],[x+7,0]],led_tip_z_max=23.) for i,x in enumerate(xs)],
        button=dict(bore=p['button_d']+2*p['button_gap'],core_d=p['button_d'],cap_d=p['key_d'],flange_d=p['flange_d'],radial_gap=p['button_gap'],rest_flange_gap=round(-p['skin']-plunge(p)-p['flange_t'],5),switch_over_pcb=p['switch_h'],assumed_stroke=.3,contact='rounded plunger, confirm height on actual switch'),
        display=dict(type='0.96 inch OLED, total power',center_local_xy=[p['screen_x'],0],aperture_wh=[p['window_w'],p['window_h']],aperture_r=p['window_r'],lens_wht=[p['lens_w'],p['lens_h'],p['lens_t']],lens_r=p['lens_r'],pocket_depth=p['seat'],pocket_gap_each=p['lens_gap'],module_test_wht=[27,27,4],adhesive=.2),
        feet=dict(centers_xy=[[a*p['foot_x'],b*p['foot_y']] for a in (-1,1) for b in (-1,1)],pocket_d=p['foot_d'],depth=p['foot_sink'],pad_d_t=[10,1.5]),
        keyholes=dict(entry_xy=[[x,-p['travel']/2] for x in (-p['hang_x'],p['hang_x'])],seat_xy=[[x,p['travel']/2] for x in (-p['hang_x'],p['hang_x'])],pitch=2*p['hang_x'],entry_d=p['entry_d'],slot_w=p['neck'],hood_wh=[p['hood_w'],p['hood_d']],hood_top_z=p['floor']+p['head_space']+p['shield'],head_cavity_h=p['head_space'],test_head_d_t=[7.5,2.4],test_shank=3.5,wall_up='+Y',slide_enclosure='-Y'),
        louvers=dict(faces=['-X','+Y'],groups=[2,6],rows=p['vent_n'],length=p['vent_len'],cut_h=p['vent_h'],pitch_z=p['vent_pitch'],ramp_deg=p['vent_angle'],end_land=p['vent_flat'],group_pitch=p['vent_step'],midwall_first_z=p['vent_z']),
        power=dict(type='isolated SELV only',dc_v_range=[5,24],max_dc_input_a_target=5,mains_allowed=False,inputs='choose one, interlock and reverse blocking required',requirements=['input fuse / current limit','per-output OCP and thermal cutoff','negotiate PD before higher voltage','verify connector rating, insulation and temperature before power']),status='Mechanical prototype only. No electrical qualification. Mock dimensions are test gauges, not vendor footprints.')


def verify(path, p, itf):
    objs={f.stem:cq.importers.importStep(str(f)).val() for f in sorted((path/'parts').glob('*.step'))}
    assert len(objs)==11 and all(o.isValid() and len(o.Solids())==1 for o in objs.values())
    assy=cq.Assembly(name='Meter04')
    for name,shape in objs.items():
        assy.add(shape,name=name)
    assy.export(str(path/'assembly.step'))
    full=cq.importers.importStep(str(path/'assembly.step'))
    assert len(full.solids().vals())==11
    bb=cq.Compound.makeCompound(list(objs.values())).BoundingBox()
    size=[round(v,5) for v in (bb.xlen,bb.ylen,bb.zlen)]
    assert np.allclose(size,itf['enclosure']['size_mm'],atol=.0001),size
    tests={}
    def probe(name,obj,targets):
        volume=sum(abs(obj.val().intersect(objs[n]).Volume()) for n in targets)
        assert volume<.0001,(name,volume)
        tests[name]=round(volume,6)
    bot=p['board_z']
    top=bot+p['pcb_t']
    pcb=block(p['pcb_w'],p['pcb_d'],bot,top)
    for x,y in bolt_points(p):
        pcb=pcb.cut(pin(x,y,3.5,bot-1,top+1))
    probe('board',pcb,objs)
    ref=path/'reference'
    ref.mkdir(exist_ok=True)
    cq.exporters.export(pcb,str(ref/'pcb_gauge.step'))
    mid=bot+p['pcb_t']/2
    cq.exporters.export(pcb.section(mid).translate((0,0,-mid)),str(ref/'pcb_outline.dxf'))
    lens=block(p['lens_w'],p['lens_h'],0,p['lens_t'],p['lens_r'])
    cq.exporters.export(lens.section(p['lens_t']/2).translate((0,0,-p['lens_t']/2)),str(ref/'lens.dxf'))
    sockets={}
    for j,port in enumerate(itf['connectors']):
        is_c=port['interface'].startswith('USB')
        dep=itf['connector_rules']['face_setback']
        plug=block(12.4,6.4,-dep,7,3) if is_c else pin(0,0,10.4,-dep,7)
        sw,sd,sh=itf['connector_rules']['test_housing_width_depth_height']['C' if is_c else 'DC']
        socket=block(sw,sh,-dep-sd,-dep)
        def at(obj):
            obj=obj.rotate((0,0,0),(1,0,0),90)
            if j>=4:
                obj=obj.rotate((0,0,0),(0,0,1),90)
            return obj.translate(tuple(port['center']))
        probe(port['id']+'_plug',at(plug),['tray','deck'])
        probe(port['id']+'_body',at(socket),['tray','deck'])
        sockets[port['id']]=at(socket).val()
    separation={}
    for a,b in itertools.combinations(sockets,2):
        gap=sockets[a].distance(sockets[b])
        assert gap>.5,(a,b,gap)
        separation[a+'__'+b]=round(gap,5)
    panel=slope(block(27,27,-p['skin']-4.2,-p['skin']-.2,x=p['screen_x']),p,top_z(p))
    probe('OLED',panel,objs)
    for i,x in enumerate(stations(p),1):
        stem=pin(x,0,3.4,top+4,top+p['switch_h']-.2)
        probe('switch_'+str(i),block(6,6,top,top+4,x=x).union(stem),objs)
        for j in (-1,1):
            probe(f'led_{i}_{j}',pin(x+j*7,0,3,top,23.),objs)
        for n in ('key_','guide_'):
            moved=cq.Workplane(obj=objs[n+str(i)].translate((0,0,-.3)))
            probe(f'{n}{i}_pressed',moved,['deck'])
    for x in [-p['hang_x'],p['hang_x']]:
        f=p['floor']
        shaft=block(3.5,p['travel'],-1,f+.2,x=x)
        head=block(7.5,p['travel'],f+.2,f+2.6,x=x)
        for side in (-1,1):
            y=side*p['travel']/2
            shaft=shaft.union(pin(x,y,3.5,-1,f+.2))
            head=head.union(pin(x,y,7.5,f+.2,f+2.6))
        probe('hang_sweep_'+str(x),shaft.union(head).union(pin(x,-p['travel']/2,7.5,-1,f+.3)),['tray'])
    glb=tm.load_scene(path/'assembly.glb')
    assert len(glb.geometry)==len(objs) and np.allclose(glb.extents,np.array(size)[[0,2,1]],atol=.01)
    return dict(mm=size,step_solids=len(objs),glb_nodes=len(glb.geometry),print_pack=pack(path,objs),intersection_volume_mm3=tests,socket_pair_gap_mm=separation)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--reuse',action='store_true',help='Use existing cad run parts and assembly.glb')
    parser.add_argument('--params',type=Path)
    args=parser.parse_args()
    p=PARAMS.copy()
    if args.params:
        p.update(json.loads(args.params.read_text()))
    if not args.reuse:
        export(args.output,p)
    contract=interface(p)
    dump(args.output/'MECHANICAL_INTERFACE.json',contract)
    (args.output/'checks').mkdir(exist_ok=True)
    report=verify(args.output,p,contract)
    dump(args.output/'checks'/'fit.json',report)
    print(report)
