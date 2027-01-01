import bpy,math
from mathutils import Vector,Matrix
sc=bpy.context.scene
R=lambda ang,axis:Matrix.Rotation(math.radians(ang),4,axis)
T=Matrix.Translation
def setup(kind):
 if not sc.camera:
  c=bpy.data.cameras.new('95mm');sc.camera=bpy.data.objects.new('Product',c);next(k for k in sc.collection.children if k.name.startswith('05')).objects.link(sc.camera)
 cam=sc.camera;cam.data.lens=95;cam.data.clip_start=1;cam.data.clip_end=3000
 models=[o for o in sc.objects if o.type=='MESH' and o.name!='Sweep'];target=(0,-3.7,9)
 if kind=='hero':vec=(.47,-.70,1.32);roll=32;span=181
 if kind=='pair':
  vec=(.29,-.48,1.52);roll=10;span=211;target=(0,0,10)
  for o in models:
   ob=o.copy();o.users_collection[0].objects.link(ob);ob.matrix_world=T((43,7,20))@R(8,'Z')@R(180,'Y')@o.matrix_world;o.matrix_world=T((-43,-7,0))@R(8,'Z')@o.matrix_world
 if kind=='inside':
  vec=(.16,-.74,1.5);roll=8;span=205;target=(0,0,8)
  for o in models:
   if o.name=='01_Front':o.matrix_world=T((-42,-6,18.11))@R(8,'Z')@R(180,'Y')@o.matrix_world
   elif o.name=='02_Back' or o.name.startswith('07_') or o.name=='09_Power':o.matrix_world=T((42,6,0))@R(8,'Z')@o.matrix_world
   else:o.hide_render=True
 if kind=='ports':
  vec=(.34,-1.22,1.05);roll=9;span=101;target=(0,-33,11)
  sc.objects['Upper edge'].hide_render=True
  sc.objects['Key · silk'].data.energy=335000
 z=Vector(vec).normalized();x=Vector((z.z,0,-z.x)).normalized();y=z.cross(x);m=Matrix((x,y,z)).transposed().to_4x4()@R(roll,'Z');m.translation=Vector(target)+z*span*cam.data.lens/36;cam.matrix_world=m
