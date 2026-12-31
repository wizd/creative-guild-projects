import bpy,sys,os,math
from pathlib import Path
from mathutils import Vector,Matrix
S=bpy.context.scene;D=bpy.data;w=Path.cwd()/'work';out=Path.cwd()/'output';bpy.context.preferences.filepaths.save_version=0
for nm in ('01 Carbon','02 Slate'):
 m=next(q for q in D.materials if q.name.startswith(nm));n=m.node_tree.nodes;b=next(a for a in n if a.type=='BSDF_PRINCIPLED');b.inputs['Specular IOR Level'].default_value=.32
 a=n.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=5400;a.inputs['Detail'].default_value=2;a.location=(-570,-260);tc=n.new('ShaderNodeTexCoord');tc.location=(-800,-260);bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.000022;bump.location=(-260,-200);lk=m.node_tree.links;lk.new(tc.outputs['Object'],a.inputs['Vector']);lk.new(a.outputs['Fac'],bump.inputs['Height']);lk.new(bump.outputs[0],b.inputs['Normal'])
for o in S.objects:
 if o.name.startswith('Print_MorseDot') and o.data.vertices[0].co.y<0:
  p=Vector((-.0596,0,.0136));o.data.transform(Matrix.Translation(p)@Matrix.Diagonal((.914,1,.914,1))@Matrix.Translation(-p))
 if o.type=='LIGHT':
  if o.name.startswith('Pearl'):o.data.energy=.45;o.location=(.08,-.32,.08)
  if o.name.startswith('Key'):o.data.energy=3.9;o.location=(-.28,-.30,.28);o.data.size=.19;o.data.size_y=.205
  if o.name.startswith('Ribbon'):o.data.energy=1.5
  if o.name.startswith('Edge'):o.data.energy=.45
  o.rotation_euler=(Vector((0,0,.024))-o.location).to_track_quat('-Z','Y').to_euler()
next(a for a in S.world.node_tree.nodes if a.type=='BACKGROUND').inputs[0].default_value=(.15,.16,.19,1)
S.view_settings.exposure=-.27
for m in D.materials:
 if m.name.startswith(('06 Sun','07 Ver')):
  b=next(a for a in m.node_tree.nodes if a.type=='BSDF_PRINCIPLED');b.inputs['Specular IOR Level'].default_value=.27
  if m.name.startswith('07 Ver'):b.inputs['Base Color'].default_value=(1,.13,.002,1)
def pose(n,xyz,at,l):
 o=D.objects[n];o.location=Vector(xyz)/1000;o.rotation_euler=(Vector(at)/1000-o.location).to_track_quat('-Z','Y').to_euler();o.data.lens=l;return o
S.camera=pose('Hero',(163,-535,153),(4,-2,27),86);pose('Detail',(-93,-238,57),(-50,-18,34),91);pose('Service',(-189,518,156),(-3,2,27),86)
S.cycles.adaptive_threshold=.022;S.cycles.samples=128;S.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(w/'03_final.blend'))
if 'preview' in sys.argv:
 for n,t in [('Hero',119),('Detail',14),('Service',119)]:
  S.camera=D.objects[n];S.frame_set(t);S.render.resolution_percentage=45;S.cycles.samples=7;S.render.filepath=str(w/('look_'+n+'.png'));bpy.ops.render.render(write_still=True)
