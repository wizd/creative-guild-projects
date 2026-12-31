"""Blender 5.3 | clean cubed ellipsoid with four offset meridians."""
import bpy, math
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.001
n=10
ids={}; xyz=[]; faces=[]
def vertex(coord):
    if coord not in ids:
        ids[coord]=len(xyz)
        x,y,z=[math.tan(math.pi/4*q/n) for q in coord]
        k=(x*x+y*y+z*z)**-.5
        xyz.append(((x-y)*k*56/math.sqrt(2),(x+y)*k*56/math.sqrt(2),51+z*k*51))
    return ids[coord]
for a in range(3):
    for s in [-1,1]:
        for i in range(-n,n):
            for j in range(-n,n):
                f=[]
                for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                    co=(n*s,u,v); f.append(vertex(co[-a:]+co[:-a]))
                faces.append(f[::s])
m=bpy.data.meshes.new('Four panels'); m.from_pydata(xyz,[],faces); m.update()
for e in m.edges:
    e.use_seam=any(all(abs(xyz[v][0]-sign*xyz[v][1])<1e-6 for v in e.vertices) for sign in [-1,1])
obj=bpy.data.objects.new('SproutPal',m); sc.collection.objects.link(obj)
for p in m.polygons: p.use_smooth=True
bpy.context.view_layer.objects.active=obj; obj.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(Path('work/00.blend').resolve()))
