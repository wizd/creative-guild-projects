# MIT · Creative Guild Contributors 2026. Measure finished meshes independently of the construction script.
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out=Path('output');(out/'qa').mkdir(exist_ok=True);contract=json.loads((out/'MECHANICAL_INTERFACE.json').read_text());obs=bpy.data.objects;res={}
def tree(name):
    o=obs[name];return BVHTree.FromPolygons([(o.matrix_world@v.co)*1000 for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons],all_triangles=True)
b=tree('02_Case');lid=tree('03_Door');mat=tree('01_Mat');cap=tree('04_Crown')
def hit(m,pt,di):
    p,n,i,d=m.ray_cast(pt,di);assert p is not None,(pt,di);return p
X=Vector((1,0,0));Y=Vector((0,1,0));Z=Vector((0,0,1))
def test(label,value,target,eps=.0001):
    assert abs(target-value)<eps,(label,value,target);res[label]=round(value,6)
def span(m,pt,di):return (hit(m,pt,di)-hit(m,pt,-di)).length
pf=contract['page_frame'];q=Vector(pf['basis_q_up']);d=Vector(pf['basis_d_into_case']);pt=Vector(pf['origin_xyz'])+d*3
test('window_width',span(mat,pt,X),84.8);test('window_height',span(mat,pt,q),63.6)
n=mat.ray_cast(pt+X*50-d*15,d)[1];test('normal_elevation_deg',math.degrees(math.asin(n.z)),12)
test('bay_width',span(b,(0,43,38),X),110);test('bay_height',span(b,(0,43,38),Z),78)
for x,y,z in contract['pcb']['hole_centers_xyz']:
    label=f'post_{x}_{z}_';face=hit(b,(x+2,40,z),-Y).y;bottom=hit(b,(x,40,z),-Y).y;test(label+'face_y',face,32);test(label+'pilot_depth',face-bottom,7);test(label+'diameter',span(b,(x,30,z),X),2.1)
for x,z in contract['rear']['magnet_centers_xz']:
    test(f'body_magnet_{x}_{z}',span(b,(x,51,z),X),5.3);test(f'lid_magnet_{x}_{z}',span(lid,(x,53,z),X),5.3)
test('tray_w',span(lid,(0,46,46),X),70);test('tray_h',span(lid,(0,46,46),Z),44);test('tray_depth',hit(lid,(0,42,46),Y).y-hit(lid,(36,42,46),Y).y,8.5)
test('encoder_bore',span(b,(56,31,52),Z),7.4);test('socket_depth',hit(cap,(61,31,52),X).x-hit(cap,(61,35,52),X).x,6)
test('usb_w',span(b,(-29,40.5,12),X),11);test('usb_h',span(b,(-29,40.5,12),Y),5)
# End point degree test on DXF perimeter, NPTH centers must be coincident with projected posts.
from collections import Counter
chunks=(out/'PCB_OUTLINE.dxf').read_text().splitlines();entities=[]
for k,v in zip(chunks[::2],chunks[1::2]):
    if k=='0':entities.append({0:v})
    elif entities:entities[-1][int(k)]=v
points=Counter();holes=[]
for e in entities:
    if e[0] not in ['LINE','ARC','CIRCLE']:continue
    x,y=float(e[10]),float(e[20]);ends=[]
    if e[0]=='LINE':ends=[(x,y),(float(e[11]),float(e[21]))]
    if e[0]=='ARC':
        for i in [50,51]:
            a=math.radians(float(e[i]));r=float(e[40]);ends.append((x+math.cos(a)*r,y+math.sin(a)*r))
    if e[0]=='CIRCLE':holes.append([x-54.5,32,y+13.5]);assert float(e[40])==1.45
    for x,y in ends:points[round(x,5),round(y,5)]+=1
assert len(points)==14 and set(points.values())=={2};assert holes==contract['pcb']['hole_centers_xyz'];res['dxf_matched_holes']=len(holes);res['dxf_open_endpoints']=0
print(res);(out/'qa/probes.json').write_text(json.dumps(res,indent=2))
