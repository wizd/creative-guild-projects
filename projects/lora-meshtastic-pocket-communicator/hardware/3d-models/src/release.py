# SPDX-License-Identifier: MIT
"""Run with cadpython release.py BUILD RELEASE. Both paths are directories."""
from pathlib import Path
import json,sys,shutil,math,csv,itertools
import numpy as np
import trimesh as tr
import manifold3d as mf
import cadquery as cq
from model import slab,bore,keys,bosses,right,north

build,out=map(Path,sys.argv[1:3]); result=json.loads((build/'result.json').read_text());p=result['params']
for folder in ('reference','src','renders','verification','parts'): (out/folder).mkdir(parents=True,exist_ok=True)
for spec in result['parts'].values():
    for fmt in ('step','stl'):shutil.copy2(build/spec[fmt],out/spec[fmt])
for a,b in [('sheet.png','renders/sheet.png'),('result.json','verification/portable.json' if result.get('source')=='portable.py' else 'verification/cad_run.json'),('params.json','src/params.json'),('assembly.glb','assembly.glb')]:
    if a=='sheet.png' and result.get('source')=='portable.py':continue
    shutil.copy2(build/a,out/b)
for src in ['release.py','portable.py','studio.py','model.py']:
    f=Path(__file__).with_name(src)
    if f.is_file() and f.resolve()!=(out/'src'/src).resolve():shutil.copy2(f,out/'src'/src)

def dump(name,data):
    def tidy(t):
        if isinstance(t,dict):return {key:tidy(value) for key,value in t.items()}
        if isinstance(t,(list,tuple)):return [tidy(x) for x in t]
        if isinstance(t,float):return round(t,7)
        return t
    (out/name).write_text(json.dumps(tidy(data),ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def bounds(s):
    b=s.BoundingBox();return np.round([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]],5).tolist()

def vec(x,y):return [round(x+bw/2,5),round(bl/2-y,5)]

def cyl(s,axis,rad):
    rows=[]
    for f in s.Faces():
        if f.geomType()!='CYLINDER':continue
        primitive=f._geomAdaptor().Cylinder();d=primitive.Axis().Direction()
        if abs(primitive.Radius()-rad)<1e-5 and abs(abs(d.Coord()[axis])-1)<1e-6:
            rows.append(bounds(f))
    return rows

W,L=p['width']/2,p['length']/2; z=p['board_z'];top=z+p['board_t'];face=p['height']-p['cap_rise'];bw,bl=p['bay_w']-2*p['board_gap'],p['bay_l']-2*p['board_gap'];X=p['cell_x'];Y=p['window_y']
# Only the closed board perimeter belongs on Edge.Cuts. NPTHs use footprints.
import ezdxf
from ezdxf import bbox
perimeter=slab(bw,bl,0,1,r=p['board_r']).faces('<Z').wires()
dxf_path=out/'reference/Edge_Cuts.dxf'
cq.exporters.exportDXF(perimeter,str(dxf_path))
doc=ezdxf.readfile(dxf_path);box=bbox.extents(doc.modelspace())
assert doc.units==4 and np.allclose(tuple(box.size),(bw,bl,0))
assert len(doc.modelspace().query('LINE'))==4 and len(doc.modelspace().query('ARC'))==4
board=slab(bw,bl,z,top,r=p['board_r']);holes=[]
for n,(x,y) in enumerate(bosses(p),1):
    board=board.cut(bore(p['npth'],z-1,top+1,x,y));holes.append(dict(id='H'+str(n),xy=[x,y],kicad_xy=vec(x,y),npth_d=p['npth'],insert_top_z=z))
# These are provisional component keep-outs, not a PCB design.
slot=[p['flex_x'],p['flex_y'],p['flex_w'],p['flex_h']]; board=board.cut(slab(slot[2],slot[3],z-1,top+1,*slot[:2],p['flex_r']))
board=board.cut(bore(2.2,z-1,top+1,p['led_x'],p['led_y']))
cell=north(bore(p['cell_d'],-p['cell_l']/2,p['cell_l']/2,X,-p['cell_z']))
screen=slab(p['display_w'],p['display_h'],top+.05,top+.05+p['display_t'],0,Y,p['screen_r'])
proxies={'pcb':(board,'#26715e'),'cell':(cell,'#528b9a'),'epd':(screen,'#c1c7ac'),
    'GNSS_patch':(north(slab(12,12,47.6,51.6,p['gps_x'],-p['gps_z'],.5)),'#dfc59a'),
    'USB_module':(right(slab(13,6,16.4,28.9,p['usb_y'],p['usb_z'],.8)),'#929da4'),
    'switch_body':(right(slab(13,6,22,28.9,p['power_y'],p['power_z'],.6)),'#52636a'),
    'slider':(right(slab(3.6,3.2,28.9,33.85,p['power_y']+1.8,p['power_z'],.5)),'#ffaa30'),
    'SOS_switch':(right(slab(9,9,21,27.2,p['sos_y'],p['sos_z'],.6)),'#53535c'),
    'SMA_body':(north(bore(9.2,42.9,52,p['sma_x'],-p['sma_z'])),'#b4974f'),
    'SMA_barrel':(north(bore(6.3,52,62,p['sma_x'],-p['sma_z'])),'#e8bd72')}
# 10 mm wide reference tail, 0.12 wall and R0.60 internal bend.
fy=p['flex_y'];fy1=Y-p['display_h']/2;fz=top-.04;bx=p['flex_x']-5
flex=(cq.Workplane('YZ',origin=(bx,0,0)).moveTo(fy,z-1).lineTo(fy,fz)
    .radiusArc((fy+.72,fz+.72),.72).lineTo(fy1,fz+.72).lineTo(fy1,fz+.60)
    .lineTo(fy+.72,fz+.60).radiusArc((fy+.12,fz),-.60).lineTo(fy+.12,z-1).close().extrude(10))
proxies['FPC']=(flex,'#c58431')
for n,(x,y) in enumerate(bosses(p),1):
    seat=face-p['head_sink']
    fast=bore(5.2,seat,seat+.85,x,y).edges('>Z').fillet(.18).union(bore(2.5,seat-6,seat+.1,x,y))
    fast=fast.cut(cq.Workplane('XY').polygon(6,2.35).extrude(1).translate((x,y,seat+.3)))
    proxies['bolt_'+str(n)]=(fast,'#85939b')
    insert=bore(p['insert_d'],z-5,z,x,y).cut(bore(2.55,z-6,z+1,x,y))
    proxies['insert_'+str(n)]=(insert,'#caa051')
# STEP in assembly coordinates, including a separate version with keep-out dummies.
solids={};assem=cq.Assembly(name='MeshDeck');layout=tr.Scene();xx=6;yy=6;line=0
for name,spec in result['parts'].items():
    s=cq.importers.importStep(str(build/spec['step'])).val(); assert s.isValid() and len(s.Solids())==1,name
    solids[name]=s;assem.add(s,name=name,color=cq.Color(spec['color']))
    g=tr.load_mesh(build/spec['stl']);assert g.is_volume and g.is_watertight and g.body_count==1,name
    if xx+g.extents[0]>250:xx=6;yy+=line+6;line=0
    g.apply_translation([xx,yy,0]-g.bounds[0]);xx+=g.extents[0]+6;line=max(line,g.extents[1]);layout.add_geometry(g,node_name=name,geom_name=name)
    assert np.all(g.bounds[1]<256)
layout.export(out/'parts.3mf');back=tr.load_scene(out/'parts.3mf');assert len(back.geometry)==len(solids)
assem.export(str(out/'assembly.step'))
for name,(s,color) in proxies.items():assem.add(s.val(),name='REF_'+name,color=cq.Color(color))
assem.export(str(out/'reference/with_keepouts.step'));cq.exporters.export(board,str(out/'reference/PCB_blank.step'))
case=solids['chassis'];lid=solids['fascia']
measured={'boss_pilot':cyl(case,2,p['insert_d']/2),'SMA':cyl(case,1,p['sma_d']/2),'screw':cyl(lid,2,p['screw_d']/2),'cord':cyl(case,2,p['cord_d']/2),'lightpipe':cyl(lid,2,p['led_d']/2)}
measured['lightpipe']=[v for v in measured['lightpipe'] if abs(v[1][0]-v[0][0]-p['led_d'])<1e-5]
for k,v in measured.items():assert v,k
assert len(measured['boss_pilot'])==4
# Exact horizontal sections on the exported B-rep, independent of mesh tessellation.
def loops(s,h):
    section=cq.Workplane('XY').newObject([s]).section(h)
    return [bounds(w) for w in section.wires().vals()]
outline=loops(lid,face-.68); bay=loops(case,top-.12)
assert any(np.allclose(np.subtract(b,a)[:2],[p['bay_w'],p['bay_l']]) for a,b in bay)
assert any(np.allclose(np.subtract(b,a)[:2],[p['window_w'],p['window_h']]) for a,b in outline)
key_table=[]
for i,j,txt,x,y,d in keys(p):
    dx=d+2*p['key_gap'];dy=p['key_h']+2*p['key_gap']
    assert any(np.allclose(np.subtract(b,a)[:2],[dx,dy],atol=.00002) and np.allclose(np.add(a,b)[:2],[2*x,2*y],atol=.00002) for a,b in outline)
    key_table.append(dict(id='K%02d'%(len(key_table)+1),row=i+1,col=j+1,legend=txt,xy=np.round([x,y],6).tolist(),kicad_xy=vec(x,y),cap_wh=np.round([d,p['key_h']],6).tolist(),window_wh=np.round([dx,dy],6).tolist()))
assert len(key_table)==35
with (out/'reference/centres.csv').open('w',newline='') as fp:
    writer=csv.writer(fp);writer.writerow(['ref','legend','x_mm','y_mm','KiCad_x_mm','KiCad_y_mm'])
    for row in holes+key_table:writer.writerow([row['id'],row.get('legend','NPTH'),*row['xy'],*row['kicad_xy']])
mesh=tr.load_scene(build/'assembly.glb'); dims=mesh.extents[[2,0,1]].tolist()
assert np.allclose(dims,[p['length'],p['width'],p['height']]);assert result['ok']
# All component to shell and component to component overlaps checked on B-reps.
ref={k:s.val() for k,(s,_) in proxies.items()};pairs={};checks=0
for a,b in itertools.chain(itertools.product(ref,solids),itertools.combinations(ref,2)):
    sa,sb=ref[a],solids[b] if b in solids else ref[b];checks+=1
    A,B=np.array(bounds(sa)),np.array(bounds(sb))
    if np.any(np.minimum(A[1],B[1])-np.maximum(A[0],B[0])<=1e-6):continue
    v=sa.intersect(sb).Volume();pairs[a+' / '+b]=round(v,7)
    if v>.00001:print('Overlap',a,b,v,flush=True)
assert max(pairs.values())<1e-5

def solid(key):
    s=mesh.geometry[key].copy();s.apply_transform(tr.transformations.rotation_matrix(np.pi/2,[1,0,0]))
    return mf.Manifold(mf.Mesh(np.asarray(s.vertices,dtype=np.float32),np.asarray(s.faces,dtype=np.uint32)))
a=solid('chassis');b=solid('hatch');py=p['door_l']/2+p['door_gap'];pz=p['tab_z']+p['tab_t']/2
pivot=(0,py,pz);ang=p['hinge_deg'];sweep=[];flex=[]
for angle,offset in [(ang,t) for t in np.linspace(-p['slide_start'],-p['tab_bias'],18)]+[(t,-t*p['tab_bias']/ang) for t in np.linspace(ang,0,44)]:
    s=b.translate((0,-py,-pz)).rotate((angle,0,0)).translate((0,py+offset,pz));hit=s^a
    obj={'deg':round(angle,4),'offset_y':round(offset,5),'rigid_overlap_mm3':round(hit.volume(),6)}
    if hit.volume()>1e-6:
        bb=hit.bounding_box();assert bb[4]<-p['door_l']/2 and bb[0]>=X-p['hook_w']/2-.001 and bb[3]<=X+p['hook_w']/2+.001
        assert angle<ang
        flex.append(-py-bb[1]);obj['hook_only_y_overlap']=round(flex[-1],4)
    sweep.append(obj)
assert max(flex)<p['hook_back'] and sweep[-1]['rigid_overlap_mm3']==0
cellpath=[]
for dz in np.linspace(-22,0,23):
    v=cell.val().translate((0,0,dz)).intersect(case).Volume();cellpath.append(round(v,8))
assert max(cellpath)<1e-5
checks_report=dict(shell_lwh=dims,stl_step_count=len(solids),step_cylinders_aabb=measured,section_fascia_aabbs=outline,section_bay_aabbs=bay,plate_xyz_bounds=back.bounds.tolist(),reference_pairs=checks,reference_nontrivial_tests_mm3=pairs,cell_path_overlap_mm3=cellpath,hook_required_y_mm=round(max(flex),4),hatch_sweep=sweep)
dump('verification/geometry.json',checks_report)


def edge(name,axis,ctr,opening,**data):return dict(id=name,axis=axis,center_xyz=ctr,section=opening,**data)
ports=[edge('SMA','+Y',[p['sma_x'],L,p['sma_z']],{'diameter':p['sma_d']},through_y=[p['bay_l']/2,L-p['guard_depth']],guard_counterbore_d=p['guard_d'],guard_depth=p['guard_depth']),
       edge('GPS','+Y',[p['gps_x'],L,p['gps_z']],{'xz':[p['gps_w'],p['gps_h']],'r':p['port_r']},seat_xz=[p['gps_w']+2*p['gps_lip'],p['gps_h']+2*p['gps_lip']],seat_r=p['port_r']+p['gps_lip'],depth=p['gps_depth']),
       edge('USB-C','+X',[W,p['usb_y'],p['usb_z']],{'yz':[p['usb_w'],p['usb_h']],'r':p['plug_r']},seat_yz=[p['usb_w']+2*p['usb_lip'],p['usb_h']+2*p['usb_lip']],seat_r=p['plug_r']+p['usb_lip'],depth=p['usb_depth'],pick_relief_yz=[p['usb_y']-p['usb_w']/2-p['usb_lip'],p['usb_z']],pick_d=p['plug_pull'],boot_inner_x=W-p['usb_depth']-p['plug_depth'],nominal_bead_interference=0),
       edge('POWER','+X',[W,p['power_y'],p['power_z']],{'yz':[p['power_w'],p['power_h']],'r':p['slot_r']},slider_center_y_range=[p['power_y']-1.8,p['power_y']+1.8]),
       edge('SOS','+X',[W,p['sos_y'],p['sos_z']],{'diameter':p['sos_d']},counterbore_d=p['sos_seat'],depth=p['sos_depth'],travel=p['boot_stroke'],plunger_at_rest_x=p['bay_w']/2-p['port_step']-p['sos_flange_t']),
       edge('CORD','+Z',[p['cord_x'],p['cord_y'],face],{'diameter':p['cord_d']},through_z=[0,face],chamfer=p['strap_bevel']),
       edge('LED','+Z',[p['led_x'],p['led_y'],face],{'diameter':p['led_d']},seat_d=p['led_flange'],seat_from_bottom=p['pipe_seat'],kicad_xy=vec(p['led_x'],p['led_y']))]
X0=p['cell_x'];H=p['door_l']/2;R=(p['rail_gap']+p['rail_t'])/2
interface=dict(slug='lora-meshtastic-pocket-communicator',project='MeshDeck',category='hybrid',phase=1,revision='MD55-A',units='mm',
 axes=dict(origin='rear face centre',X='right',Y='antenna end',Z='towards keypad',kicad='component view. Origin at virtual upper left of blank. u=x+width/2, v=length/2-y. No mirroring.',glb='numeric mm (x,z,-y). Use STEP for manufacture.'),
 enclosure=dict(length_width_height=[p['length'],p['width'],p['height']],aabb=[[-W,-L,0],[W,L,p['height']]],corner_r=p['radius'],split_z=top,face_z=face,excludes='installed coax hardware and external accessories'),
 pcb=dict(cavity_length_width=[p['bay_l'],p['bay_w']],cavity_corner_r=p['bay_r'],cavity_bounds_xy=[[-p['bay_w']/2,-p['bay_l']/2],[p['bay_w']/2,p['bay_l']/2]],floor_z=p['floor'],
          recommended_blank_length_width=[bl,bw],thickness=p['board_t'],corner_r=p['board_r'],z_bottom=z,z_top=top,edge_gap=p['board_gap'],hole_pitch_length_width=[p['pitch_y'],p['pitch_x']],holes=holes,
          provisional_reverse_LED_hole=dict(xy=[p['led_x'],p['led_y']],d=2.2),provisional_epd_flex_slot=dict(xywh=slot,r=p['flex_r'],kicad_xy=vec(*slot[:2]),underside_relief_xywh_depth=[p['flex_x'],p['relief_y'],p['relief_w'],p['relief_h'],p['relief_t']]),
          keepout_notes=['Front flush except EPD pocket, key domes and reverse LED opening. No ordinary top components.','Reserve full bottom rectangle x=-20..8, y=-46..46 for cell, catch, supports and insulation. Cross-check adjacent hardware and wiring with reference/with_keepouts.step.','Reserve diameter 8 around each mounting centre on both faces, plus support bridges to nearest X edge.','Plan panel-mount or separate boards with flexible leads for all side and north interfaces.'],
          support_rectangles=[dict(xy=[round(X0+i*R,4),j],wh=[p['rail_t'],p['saddle_length']],z_max=z-p['saddle_edge']) for i in (-1,1) for j in p['saddle_positions']]),
 fasteners=dict(qty=4,insert='M2.5 OD3.8 x 5 heat-set, flush',boss_d=p['boss_d'],pilot_d=p['insert_d'],pilot_depth=p['insert_depth'],screw='M2.5 x 6, head diameter <=5.2, head height <=0.90',fascia_through_d=p['screw_d'],counterbore_d=p['head_d'],depth=p['head_sink'],seat_z=face-p['head_sink']),
 display=dict(xy=[0,Y],kicad_xy=vec(0,Y),aperture_wh=[p['window_w'],p['window_h']],r=p['window_r'],panel_pocket_wh=[p['window_w']+2*p['panel_margin'],p['window_h']+2*p['panel_margin']],panel_pocket_r=p['window_r']+p['panel_margin'],panel_pocket_z=[top,top+p['panel_relief']],lens_seat_wh=[p['window_w']+2*p['lens_lip'],p['window_h']+2*p['lens_lip']],lens_seat_r=p['window_r']+p['lens_lip'],lens_seat_z=face-p['lens_depth'],lens_t=p['lens_t'],type='2.13 inch bare glass. Verify active area and tail before PCB release.'),
 keyboard=dict(count=len(key_table),keys=key_table,window_r=p['key_r']+p['key_gap'],cap_r=p['key_r'],radial_gap=p['key_gap'],underside_z=top+p['web_depth']-p['web_t'],dome_stack_max=p['web_depth']-p['web_t'],mat_pocket_center=[0,p['key_start']-1.5*p['key_dy']],pocket_wh=[p['key_deck_w']+2*p['web_gap'],p['key_deck_h']+2*p['web_gap']],pocket_depth=p['web_depth']),ports=ports,
 battery=dict(type='single flat top 18650 / integrated open frame + separate leaf contacts',axis='+Y',center_xyz=[X0,0,p['cell_z']],max_d=p['cell_d'],max_length=p['cell_l'],clear_wh=[p['rail_gap'],p['stop_gap']],contact_slots=[dict(xyz=[X0,i*p['stop_gap']/2,p['cell_z']],width_x=p['contact_slot'],z=[p['contact_sill'],p['rail_h']],depth_y=p['stop_t']) for i in (-1,1)],cover_center=[X0,0],cover_wh=[p['door_w'],p['door_l']],cover_t=p['door_t'],clearance=p['door_gap'],tab_centers_x=[X0-p['tab_offset'],X0+p['tab_offset']],tab_start_y=H,tab_span_y=p['tab_l'],tab_width=p['tab_w'],tab_z=[p['tab_z'],p['tab_z']+p['tab_t']],release_xyz=[X0,-py-p['hook_land']/2,0],release_wh=[p['release_w'],p['hook_land']+2*p['door_gap']],clip_undercut=p['hook_bite'],clip_z=p['hook_z'],opening_tilt_deg=ang),
 reference_aabb={k:bounds(v) for k,v in ref.items()},source_parameters=p)
dump('MECHANICAL_INTERFACE.json',interface)
print('Checked',len(key_table),'switch locations,',checks,'proxy pairs. Max latch engagement during sweep',round(max(flex),4))
