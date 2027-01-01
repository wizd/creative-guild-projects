import bpy,sys,os,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draft import blanks
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
v=[];f=[]
def grid(w,h,y,n,m,reverse=False):
    k=len(v)
    v.extend([(w*(i/n-.5),y,h*j/m) for j in range(m+1) for i in range(n+1)])
    for j in range(m):
        for i in range(n):
            a=k+j*(n+1)+i
            q=[a,a+1,a+n+2,a+n+1];f.append(q[::-1] if reverse else q)
def save(file):
    me=bpy.data.meshes.new('Draft');me.from_pydata(v,[],f);me.update()
    ob=bpy.data.objects.new('PlushBody',me);bpy.context.scene.collection.objects.link(ob)
    import bmesh
    bm=bmesh.new();bm.from_mesh(me)
    for e in bm.edges: e.seam=e.is_boundary
    bm.to_mesh(me);bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(file))
for i,(_,w,h,_,_) in enumerate(blanks): grid(w,h,i*12,math.ceil(w/24),math.ceil(h/24))
save('blocks.blend')
bpy.ops.wm.read_factory_settings(use_empty=True);v.clear();f.clear()
n,m=32,21
for y in [-3,3]:grid(320,210,y,n,m,y>0)
k=(n+1)*(m+1)
r=list(range(n))+[j*(n+1)+n for j in range(m)]+[k-1-i for i in range(n)]+[j*(n+1) for j in range(m,0,-1)]
for a,b in zip(r,r[1:]+r[:1]):f.append([b,a,a+k,b+k])
v[:]=[tuple(c*.001 for c in p) for p in v]  # SI for Blender physics
save('coupon.blend')
