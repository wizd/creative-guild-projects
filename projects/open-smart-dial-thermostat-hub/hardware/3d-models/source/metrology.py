# MIT. Probe actual meshes in the finished .blend against the mechanical contract.
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(sys.argv[sys.argv.index('--')+1]);contract=json.loads((p/'MECHANICAL_INTERFACE.json').read_text());out={};trees={}
for o in bpy.context.scene.objects:
    if o.type!='MESH' or o.name[0] not in 'ABCDET':continue
    pts=[tuple(1000*x for x in (v.co.x,v.co.z,-v.co.y)) for v in o.data.vertices];trees[o.name[:3]]=BVHTree.FromPolygons(pts,[tuple(f.vertices) for f in o.data.polygons],all_triangles=True)
def hit(o,a,b,d=200):return trees[o].ray_cast(a,b,d)[3]
def gap(o,x,y,d):return hit(o,(x,y,d),(1,0,0))+hit(o,(x,y,d),(-1,0,0))
def eq(k,x,y):
    out[k]=round(x,6);assert abs(x-y)<.001,(k,x,y)
eq('aperture_mm',gap('E01',0,0,27),contract['display']['aperture_diameter_mm']);eq('ir_width_mm',gap('E01',0,-32,26),10.6);eq('ir_height_mm',sum(hit('E01',(0,-32,26),(0,i,0)) for i in (-1,1)),3.25)
eq('board_diameter_mm',100-sum(hit('C01',(i*50,0,15.3),(-i,0,0)) for i in (-1,1)),contract['main_pcb']['diameter_mm']);eq('bezel_od_mm',100-sum(hit('D01',(i*50,0,22),(-i,0,0)) for i in (-1,1)),86);eq('thickness_mm',40-hit('A01',(11,14,-5),(0,0,1))-hit('D01',(41.2,0,35),(0,0,-1)),28)
for i,(x,y) in enumerate(contract['wall']['mount_xy_mm']):eq('dock_hole_%d_mm'%i,gap('A01',x,y,1),4.6)
for o,xy in [('T01',contract['wall']['mount_xy_mm']),('T02',contract['wall']['T02']['box_holes_xy_mm'])]:
    for i,(x,y) in enumerate(xy):eq(o+'_hole_%d_mm'%i,gap(o,x,y,-3.5),4.6 if o=='T01' else 4.7)
for o,xy in [('A01',contract['quick_release']['magnet_keeper_xy_mm']),('B01',contract['quick_release']['magnet_keeper_xy_mm'])]:
    for i,(x,y) in enumerate(xy):eq(o+'_pocket_%d_mm'%i,gap(o,x,y,4 if o=='A01' else 5),8.3)
for d in [9.55]:
    bits=[hit('B02',(0,0,d),(math.sin(i*math.pi/36),-math.cos(i*math.pi/36),0),42) is None for i in range(72)];assert bits==[True,False]*36;out['open_vent_centres']=sum(bits);out['intact_bridges']=72-sum(bits)
profile=[hit('D01',(0,0,21),(math.cos(i*math.pi/144),math.sin(i*math.pi/144),0)) for i in range(288)]
assert all(abs(t-38.7)<.001 for t in profile)
dist=[hit('D01',(50*math.cos(i*math.pi/144),50*math.sin(i*math.pi/144),21),(-math.cos(i*math.pi/144),-math.sin(i*math.pi/144),0)) for i in range(288)];assert all(abs(t-7-(i%2)*.37)<.001 for i,t in enumerate(dist));out['flutes']=len(dist)//2;eq('flute_depth_mm',max(dist)-min(dist),.37)
for k,o1,o2,pt in [('hall_gap_mm','B03','D02',(0,39.78,12.8)),('endplay_mm','D03','E01',(39.3,0,24.75))]:eq(k,hit(o1,pt,(0,0,-1))+hit(o2,pt,(0,0,1)),.5 if k=='hall_gap_mm' else .1)
print(out);(p/'validation/metrology.json').write_text(json.dumps(out,indent=2))
