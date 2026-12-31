import bpy,bmesh,os
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=.001
v={};f=[]
def panel(n,m,func):
 for j in range(m):
  for i in range(n):
   f.append([v.setdefault(tuple(round(a,5) for a in func(x/n,y/m)),len(v)) for x,y in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]])
for d in [-1,1]:panel(18,18,lambda u,h:(144*u-72,d*44,h*148))
for d in [-1,1]:panel(11,18,lambda u,h:(d*72,88*u-44,h*148))
for z in [148,0]:panel(18,11,lambda u,h:(144*u-72,88*h-44,z))
m=bpy.data.meshes.new('Six panels | mm');m.from_pydata(list(v),[],f);m.update()
b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
for e in b.edges:
 assert e.is_manifold
 e.seam=e.calc_face_angle()>.5
b.to_mesh(m);b.free();obj=bpy.data.objects.new('PlushBody',m);s.collection.objects.link(obj)
obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/core.blend'))
