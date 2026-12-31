import bpy,os,sys
from mathutils import Vector
s=bpy.context.scene;s.frame_set(119);o=bpy.data.objects
for a in list(s.objects):
 k=a.users_collection[0].name[:2];n=a.name
 if a.type!='MESH' or a.parent or k=='07':continue
 delta=0
 if n.startswith('A02') or (k=='06' and a.data.vertices[0].co.y<0):delta=-148
 if k in ('02','03') or n.startswith(('A04','A05')):delta=-79
 if k=='04' or n.startswith('M2.5') or n.startswith('Fastener_core') and a.data.vertices[0].co.y<.018:delta=82
 if n.startswith(('A03','M2_')) or (k=='06' and a.data.vertices[0].co.y>0) or n.startswith('Fastener_core') and a.data.vertices[0].co.y>.018:delta=118
 a.location.y+=delta*.001
cam=o['Service'];cam.data.type='ORTHO';cam.data.ortho_scale=.445;cam.location=(.38,-.64,.53);cam.rotation_euler=(Vector((0,-.004,.027))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
s.cycles.samples=8 if 'draft' in sys.argv else 128;s.cycles.adaptive_threshold=.04;s.render.resolution_x=1920;s.render.resolution_y=1440;s.render.resolution_percentage=40 if 'draft' in sys.argv else 100;s.render.filepath=os.path.abspath('work/exploded.png' if 'draft' in sys.argv else 'output/renders/exploded.png');bpy.ops.render.render(write_still=True)
