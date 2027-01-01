# SPDX-License-Identifier: MIT
# blender -b output/scene.blend -t 6 -P render.py -- hero in_use assembly [proof]
import bpy,sys,os
from mathutils import Vector
s=bpy.context.scene;arg=sys.argv[sys.argv.index('--')+1:];proof='proof' in arg
collections={c.name[:2]:c for c in s.collection.children};base={o.name:o.location.copy() for o in s.objects};desk=bpy.data.materials['White oak'];target=next(t for t in desk.node_tree.nodes if t.type=='BSDF_PRINCIPLED');grain=next(t for t in desk.node_tree.nodes if t.type=='VALTORGB');studio=collections['06'];devices=collections['05']
for name in ['hero','in_use','saddle','assembly']:
 if name not in arg:continue
 s.camera=bpy.data.objects[{'hero':'Hero','in_use':'In_use','saddle':'Saddle','assembly':'Assembly'}[name]]
 devices.hide_render=name not in ['in_use','saddle']
 for ob in devices.objects:ob.hide_render=name=='saddle' and ob.name.startswith('Laptop')
 for o in s.objects:
  o.location=base[o.name];g=o.users_collection[0].name[:2];n=o.name
  if g=='06' and n!='Desk':o.hide_render=name!='hero'
  if name=='assembly':
   v=(0,0,0)
   if n.startswith('Steel'):v=(0,0,32)
   elif n.startswith('A2'):v=(0,0,62)
   elif n.startswith('C1') or n.startswith('T3_C1'):v=(0,-20,90)
   elif n.startswith('C2') or n.startswith('T3_C2'):v=(0,0,112)
   elif n.startswith('C3') or n.startswith('T3_C3'):v=(0,21,132)
   elif n.startswith('T2'):v=(0,0,64)
   elif n.startswith(('B2','Magnet')):v=(20,0,112)
   elif n.startswith(('B1','Transfer','T1')):v=(0,-43,12)
   elif g=='04':v=(0,-64,34)
   o.location+=Vector(v)*.001
 if name=='assembly':
  d=s.camera.data;d.dof.use_dof=False;d.type='ORTHO';d.ortho_scale=.462;s.camera.location=Vector((.36,-.5,.37));s.camera.rotation_euler=(Vector((0,-.009,.11))-s.camera.location).to_track_quat('-Z','Y').to_euler();desk.node_tree.links.remove(target.inputs['Base Color'].links[0]);desk.node_tree.links.remove(target.inputs['Normal'].links[0]);target.inputs['Base Color'].default_value=(.38,.46,.52,1)
 if name=='in_use':s.camera.data.lens=70
 if name=='saddle':
  s.camera.location=Vector((.36,.352,.255));aim=Vector((.01,.014,.086))-s.camera.location;s.camera.rotation_euler=aim.to_track_quat('-Z','Y').to_euler();s.camera.data.dof.focus_distance=aim.length-.044;s.camera.data.lens=51
 s.render.resolution_x,s.render.resolution_y=(2000,1500) if name=='hero' else (1600,1200)
 if name!='hero':s.cycles.samples=48;s.cycles.adaptive_min_samples=5;s.cycles.adaptive_threshold=.047
 if proof:s.cycles.samples=8;s.cycles.adaptive_min_samples=2;s.render.resolution_percentage=36
 s.render.filepath=os.path.abspath(('work/' if proof else 'output/renders/')+name+'.png');bpy.ops.render.render(write_still=True)
