# MIT | Render a separate visual key using actual print coordinates, numbered sides up.
from pathlib import Path
import bpy,json
from mathutils import Vector
out=Path(__file__).resolve().parents[1];work=out.parent/'work';geo=json.loads((work/'prints.json').read_text());s=bpy.context.scene
for o in list(s.objects):
    if o.type=='MESH' and o.name!='Stage':o.hide_render=True
    if o.type=='LIGHT':o.location*=1.3;o.data.energy*=1.1
s.camera.data.type='ORTHO';s.camera.data.ortho_scale=.376;s.camera.location=(0,0,.56);s.camera.rotation_euler=(0,0,0)
for i,n in enumerate(sorted(k for k in geo if k.startswith('Vane'))):
    vs,fs,d=geo[n];me=bpy.data.meshes.new('Printed');me.from_pydata([((x-d[0]*.5)*.001,(y-d[1]*.5)*.001,z*.001) for x,y,z in vs],[],fs);me.update();o=bpy.data.objects.new('Index',me);s.collection.objects.link(o);o.location=((i%9-4)*.039,.057-(i//9)*.114,0);me.materials.append(bpy.data.materials[f'Silk {i+1:02}']);me.materials.append(bpy.data.materials['Carbon | soft touch'])
    for p in me.polygons:
        if all(abs(vs[j][2]-4.2)<.0001 for j in p.vertices):p.material_index=1
        p.use_smooth=abs(p.normal.z)<.999
    data=bpy.data.curves.new('Legend','FONT');data.body=f'{i+1:02}   /   {20*i:03}°';data.size=.005;data.align_x='CENTER';data.materials.append(bpy.data.materials['Champagne | print']);legend=bpy.data.objects.new('Label',data);s.collection.objects.link(legend);legend.location=o.location+Vector((0,-.054,.0002))
s.render.resolution_x=2256;s.render.resolution_y=1440;s.cycles.samples=12;s.cycles.max_bounces=3;s.cycles.adaptive_threshold=.06;s.render.filepath=str(out/'renders/phase_guide.png');bpy.ops.render.render(write_still=True)
