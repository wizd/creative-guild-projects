# SPDX-License-Identifier: MIT
"""Illustrative hardware for the default R150. Make a metric glTF, assembly STEP and fit report."""
import math, runpy, sys, json
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
from math import sin, cos, pi
root=Path(sys.argv[1])
m=runpy.run_path(str(root/'cad_source.py'))
p=m['frame'](json.loads((root/'src/params.json').read_text()))
box,cyl,swivel,outward=[m[k] for k in ['box','cyl','swivel','outward']]
metal='#C0CDD4'; dark='#233243'; gold='#CE9346'; pcb='#125776'; rubber='#263340'; amber='#FFAE41'; mint='#41CCBE'; pearl='#E8EDE5'
records={}
def add(k,s,c): records[k]=(s.val() if hasattr(s,'val') else s,c)
def ring(d,b,h,z): return cyl(d,h,z=z).cut(cyl(b,h+2,z=z-1))
def hexagon(d,h,x,y,z): return cq.Workplane('XY',origin=(x,y,z)).polygon(6,d).extrude(h)
def head(x,y,z):
    return cyl(5.6,1.7,x,y,z).edges('>Z').fillet(.6).cut(hexagon(2.4,1,x,y,z+.9))
for k in json.loads((root/'qa/check.json').read_text())['parts']:
    s=cq.importers.importStep(str(root/'parts'/f'{k}.step')).val()
    assert s.isValid() and len(s.Solids())==1
    add(k,s,json.loads((root/'qa/check.json').read_text())['parts'][k]['color'])
printed=list(records)
for i,(x,y) in enumerate(p.fix):
    add(f'brass_{i}',hexagon(6.35,p.gap,x,y,p.plate).cut(cyl(3,p.gap+1,x,y,p.plate-.5)),gold)
    add(f'top_{i}',head(x,y,p.top+p.plate),metal)
    add(f'base_{i}',head(x,y,0).rotate((x,y,0),(x+1,y,0),180),metal)
by=p.box_cy
tray=box(76,40,18,0,by,p.plate).edges('|Z').fillet(1.7).cut(box(72,37.6,22,0,by,p.plate+1.6))
add('holder',tray,dark)
for i in [-1,1]:
    cell=outward(cyl(18.3,65).edges().fillet(.8),i,-32.5,by+i*9.4,p.plate+11)
    add(f'cell_{i}',cell,mint)
    add(f'anode_{i}',outward(cyl(9,1),i,32.5,by+i*9.4,p.plate+11),metal)
    band=box(3.2,53,27,i*p.strap_x,by,-1.3).edges('|X').fillet(2).cut(box(5,51,25,i*p.strap_x,by,-.3).edges('|X').fillet(1))
    add(f'strap_{i}',band,dark)
# Actual wheel web and centered rubber rings. Clearance to the plate is checked below.
for side,key in [(-1,'L'),(1,'R')]:
    def ax(label,s,c,x): add(label+'_'+key,outward(s,side,x,p.axle_y,-p.drop),c)
    def wheel(label,s,c): ax(label,s,c,p.hub_x+p.flange_t)
    body=box(10,12,p.motor_len-9,z=0).edges('|Z').fillet(2.5)
    ax('motor_can',body,metal,p.start)
    ax('gearbox',box(10,12,9).edges('|Z').fillet(.6),gold,p.motor_face-9)
    ax('bushing',cyl(5,2.6),gold,p.motor_face)
    shaft=cyl(p.shaft,p.shaft_l-2.6).cut(box(3,5,p.shaft_l,2.5,0,-.5))
    ax('D_shaft',shaft,metal,p.motor_face+2.6)
    for j,x in enumerate(p.shoe_bolts):
        for q in (-1,1):
            y=p.axle_y+q*p.shoe_offset
            add(f'nut_{key}{j}{q}',hexagon(6.35,2.4,x*side,y,p.plate),metal)
            add(f'shoe_fastener_{key}{j}{q}',head(x*side,y,0).rotate((0,y,0),(1,y,0),180).translate((0,0,-2*p.drop-p.shoe_t)),metal)
    w=p.tire_w
    tread=ring(p.tire_od-1.8,52,w,0).edges('%CIRCLE').fillet(1.3)
    wheel('tire',tread,rubber)
    blocks=[]
    for j in range(40):
        for row in (-1,1):
            tooth=box(1.35,3.1,6.6,p.tire_od/2-.715,0,1.2+(row+1)*3.5).edges('|X').fillet(.4)
            blocks.append(swivel(tooth,j*9+row*.9).val())
    wheel('tread',cq.Compound.makeCompound(blocks),'#313E4A')
    rim=ring(52,47,w-.8,.4).edges('>Z').fillet(.6)
    wheel('rim',rim,pearl)
    web=ring(29,8.4,3,0)
    for j in range(6):
        web=web.union(swivel(box(10.2,4.6,3,18.9,0,0),j*60))
    web=web.intersect(cyl(47,4))
    for j in range(3):
        a=pi/3+j*2*pi/3
        x,y=p.pcd/2*cos(a),p.pcd/2*sin(a)
        web=web.cut(cyl(p.m3,5,x,y,-1))
        wheel(f'wheel_nut{j}',hexagon(6.35,2.4,x,y,3),metal)
        ax(f'wheel_bolt{j}',cyl(5.5,1.7,x,y),metal,p.hub_x-1.7)
    wheel('spokes',web,amber)
    wheel('bead',ring(51,48,1,w-.4),amber)
    # Outward looking IR fork, stock board on printed shelf.
    def eye(label,s,c):add(label+'_'+key,swivel(s.translate((0,-p.radius_face,p.plate+p.shelf_z)),side*p.ir_angle),c)
    eye('IRboard',box(14,30,1.6,0,p.fascia_t+15),pcb)
    eye('IRtrim',box(7,6,5,0,24,1.6),metal)
    for j in [-1,1]:
        eye(f'IR{j}',cq.Workplane('XZ',origin=(j*4,p.fascia_t,5)).circle(2.5).extrude(9).edges('<Y').fillet(2.2),dark if j==-1 else '#7CD9F2')
# HC-SR04
fy=-p.radius_face+p.fascia_t
mz=p.plate+p.sonar_z
add('HC_board',box(45,1.6,20,0,fy+.8,mz-10).edges('|Y').fillet(1.2),pcb)
for i in (-1,1):
    x=i*p.sonar_pitch/2
    def front(d,h,off): return cq.Workplane('XZ',origin=(x,fy-off,mz)).circle(d/2).extrude(h)
    add(f'sonar_can_{i}',front(16,12,0).edges('<Y').fillet(.5).cut(front(13.2,2,10.4)),metal)
    add(f'grille_{i}',front(13,1,10.4),dark)
    add(f'cone_{i}',front(6,.3,11.4),'#596875')
    add(f'line_nut_{i}',hexagon(6.35,2.4,i*p.line_pitch/2,p.line_y,p.plate),metal)
    add(f'caster_nut_{i}',hexagon(6.35,2.4,i*p.caster_pitch/2,p.caster_y,p.plate),metal)
line=box(44,15,1.6,0,p.line_y,-p.leg-1.6).edges('|Z').fillet(2)
for i in (-1,1):line=line.cut(cyl(3.4,3,i*p.line_pitch/2,p.line_y,-p.leg-2))
add('line_board',line,pcb)
for i in [-1,0,1]: add('reflect_'+str(i),box(5,9,3.4,i*8,p.line_y,-p.leg-p.line_drop),dark)
cy=p.caster_y
cas=box(34,18,2,0,cy,-p.cast-2).edges('|Z').fillet(3)
for i in [-1,1]: cas=cas.cut(cyl(3.4,3,i*12,cy,-p.cast-2.5))
add('caster_plate',cas,metal)
ball=cq.Workplane('XY',origin=(0,cy,-p.floor+7.5)).sphere(7.5)
add('ball',ball,metal)
add('cup',cyl(17,11,0,cy,-p.cast-13).cut(ball),dark)
# Validate against each imported printed solid, including mating faces.
issues=[]; tested=0
for name,(obj,_) in records.items():
    if name in printed:continue
    a=obj.BoundingBox()
    for key in printed:
        solid=records[key][0]; b=solid.BoundingBox()
        if min(min(getattr(a,k+'max'),getattr(b,k+'max'))-max(getattr(a,k+'min'),getattr(b,k+'min')) for k in 'xyz')<1e-5:continue
        tested+=1
        v=solid.intersect(obj).Volume()
        if abs(v)>.0001: issues.append([key,name,round(v,5)])
print('hardware',len(records)-len(printed),'narrow pairs',tested,'collisions',issues)
report=dict(reference_only=True,printed_step_files=len(printed),free_grid_holes=len(list(m['grid_points'](p))),narrow_pairs=tested,overlaps_mm3=issues,track_mm=2*(p.hub_x+p.flange_t)+p.tire_w,nominal_ground_z=-p.floor)
(root/'qa/fit.json').write_text(json.dumps(report,indent=2))
if issues: raise ValueError(issues)
scene=tm.Scene(); asm=cq.Assembly(name='R150'); pr=cq.Assembly(name='R150_printed')
for k,(obj,color) in records.items():
    rgb=np.array(list(bytes.fromhex(color[1:])))/255
    if k in printed:pr.add(obj,name=k,color=cq.Color(*rgb))
    asm.add(obj,name=k,color=cq.Color(*rgb))
    vs,fs=obj.tessellate(.02,.12)
    part=tm.Trimesh(np.array([v.toTuple() for v in vs]),fs)
    part.apply_transform(tm.transformations.rotation_matrix(-pi/2,[1,0,0]));part.apply_scale(.001)
    part.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=k,baseColorFactor=[*rgb,1.],metallicFactor=.36 if color in [gold,metal] else .02,roughnessFactor=.51))
    scene.add_geometry(part,node_name=k,geom_name=k)
scene.export(str(root/'assembly.glb'))
pr.export(str(root/'printed_only.step'))
asm.export(str(root/'assembly.step'))
print('Assembly extents (m)',tm.load_scene(root/'assembly.glb').extents)
