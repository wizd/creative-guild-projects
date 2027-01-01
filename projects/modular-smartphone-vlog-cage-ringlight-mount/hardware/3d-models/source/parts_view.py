"""CamRing 104 parts key. Run with scene.blend. MIT, Copyright 2026 Creative Guild Contributors."""
import bpy,sys
from pathlib import Path
from mathutils import Vector,Matrix
from math import pi
root=Path(__file__).resolve().parents[1];s=bpy.context.scene;preview='preview' in sys.argv
# Top-down technical view, virtual 640 x 400 mm board. Each item uses the same scale.
slots={'A':(316,166),'B':(131,166),'C':(501,166),'D':(154,311),'E':(244,311),'F':(374,311),'G':(507,311),'T01':(154,335),'T02':(244,335)}
for o in list(s.objects):
    if o.get('plate'):
        k=o.name[:3] if o.name.startswith('T') else o.name[0];x,y=slots[k];ang={'A':-pi/2,'B':-pi/2,'C':-pi/2,'E':0,'F':-pi/2,'G':pi/2}.get(k,0);r=Matrix.Rotation(ang,4,'X');
        if k=='G':r=Matrix.Rotation(pi,4,'Z')@r
        if k in ('D','E'):r=Matrix.Rotation(-.47,4,'X')@r
        o.matrix_world=Matrix.Translation((x/1000-.32,.2-y/1000,-min((r@v.co).z for v in o.data.vertices)))@r
    elif o.name=='Sweep':
        m=o.data.materials[0];bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.51,.57,.63,1);bs.inputs['Roughness'].default_value=.9
    else:o.hide_render=True
cam=bpy.data.cameras.new('Key');cam.type='ORTHO';cam.ortho_scale=.64;obj=bpy.data.objects.new('Key',cam);s.collection.objects.link(obj);obj.location=(0,0,.92);s.camera=obj
for i,(loc,size,power) in enumerate([((-.38,.32,.72),.55,12),((.36,.01,.6),.47,6.2),((0,-.4,.41),.35,3.2)]):
    l=bpy.data.lights.new('Box','AREA');l.energy=power;l.size=size;ob=bpy.data.objects.new('Box',l);s.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
# Live Blender lettering, kept outside manufacturing geometry.
for key,color in (('Type',(.012,.022,.035,1)),('Accent',(.36,.032,.003,1))):
    m=bpy.data.materials.new(key);bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=color;bs.inputs['Specular IOR Level'].default_value=0

def text(label,x,y,h,align='CENTER',ink='Type'):
    d=bpy.data.curves.new(label,'FONT');d.body=label;d.align_x=align;d.align_y='CENTER';d.space_character=1.12;d.size=h*.001;d.offset=.000065;d.materials.append(bpy.data.materials[ink]);o=bpy.data.objects.new(label,d);s.collection.objects.link(o);o.location=(x/1000-.32,.2-y/1000,.000035);o.visible_shadow=False
text('CAMRING   /   104',57,36,14,'LEFT');text('09    /    PRINTED COMPONENTS',582,36,8,'RIGHT','Accent');text('B01     LEFT GRIP',131,70,9);text('A01     CHASSIS',316,70,9);text('C01     RIGHT GRIP',501,70,9)
for v,x in [('D01    SADDLE',154),('E01    PRESS',244),('F01    OPTICS',374),('G01    MEDIA',507)]:text(v,x,370,8.5)
text('T01',118,335,7.8,ink='Accent');text('T02',280,335,7.8,ink='Accent');text('95A',118,345,6.3);text('95A',280,345,6.3)
s.view_settings.exposure=-.32;s.render.resolution_x=2240;s.render.resolution_y=1400;s.render.resolution_percentage=40 if preview else 100;s.cycles.samples=6 if preview else 32;s.cycles.adaptive_threshold=.04;s.render.filepath=str((root.parent/'work' if preview else root/'renders')/'parts.png');bpy.ops.render.render(write_still=True)
