"""Static gauge tests in millimetres, Blender 5.3. MIT. Copyright 2026 Creative Guild Contributors."""
import bpy,bmesh,json
from pathlib import Path
from mathutils import Matrix,Vector
out=Path(__file__).resolve().parents[1]/'checks';out.mkdir(exist_ok=True)
objects=bpy.data.objects;pick=lambda name:objects[name]
items=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='Sweep']
for o in items:o.data.transform(Matrix.Scale(1000,4)@o.matrix_world);o.matrix_world=Matrix.Identity(4);o.data.update()
def gauge(cx,cy,cz,w,d,h):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.transform(Matrix.Translation((cx,cy,cz))@Matrix.Diagonal((w,d,h,1)));me=bpy.data.meshes.new('gauge');bm.to_mesh(me);bm.free();obj=bpy.data.objects.new('gauge',me);bpy.context.scene.collection.objects.link(obj);return obj
def overlap(a,b):
    m=a.modifiers.new('Test overlap','BOOLEAN');m.operation='INTERSECT';m.solver='EXACT';m.object=b;bpy.context.view_layer.update();bm=bmesh.new();bm.from_object(a,bpy.context.evaluated_depsgraph_get());q=abs(bm.calc_volume());bm.free();a.modifiers.remove(m);return round(q,6)
A=pick('A01_Chassis');data={}
for x in (-157,-72,-35,70,157):
    t=A if abs(x)!=157 else pick('B01_Palm_L' if x<0 else 'C01_Palm_R');g=gauge(x,0,146.22,18.5,24,2.2);u=gauge(x,0,149.8,12.4,24,7);data['shoe_'+str(x)]=[overlap(g,t),overlap(u,t)]
for width in (62,78,92):
    moving=[o for o in items if o.name.startswith(('E01','T02','Guide.','Lead.','Dial','Lead thread'))]
    for o in moving:o.location.z=width-78
    bpy.context.view_layer.update();low=max(v.co.z for v in pick('T01_Lower').data.vertices);high=min(v.co.z for v in pick('T02_Upper').data.vertices)+width-78
    g=gauge(0,0,24+width*.5,156,10,width-.02);hits={o.name:overlap(g,o) for o in items if o.get('plate')};hits.update({o.name+' vs A':overlap(o,A) for o in moving});assert max(hits.values())<.01
    data[str(width)]={'pad_gap_mm':round(high-low,4),'guide_overlap_mm':round(min(145,max(v.co.z for v in pick('Guide.1').data.vertices)+width-78)-129,4),'clearance_to_beam_mm':round(129-max(v.co.z for v in pick('E01_Pressure').data.vertices)-width+78,4),'overlap_mm3':hits}
    assert abs(high-low-width)<.001
for key,v in data.items():
    if key.startswith('shoe'):assert v==[0,0]
print(data);(out/'gauges.json').write_text(json.dumps(data,indent=2))
