"""CG 110. Millimetres. Execute scripts from project root (parent of source)."""
from math import sin, cos, atan, pi, radians, degrees, dist
from pathlib import Path
import os, json
W=Path(os.environ.get('PILLOW_WORK','../work'))
W.mkdir(exist_ok=True,parents=True)
# Radius and anchor centre are specified at contact under light preload.
r=10.5
inset=23.0
width=280.
# Sine-law solution. delta = 2 atan(r / (base - inset)).
angles=[52,38,68]
def solve():
    alpha=[60,45,75]
    for _ in range(25):
        low,high=100.,500.
        for j in range(55):
            k=(low+high)*.5
            s=[k*sin(radians(a)) for a in alpha]
            a1=[t+degrees(2*atan(r/(s[(i+1)%3]-inset))) for i,t in enumerate(angles)]
            if sum(a1)>180: low=k
            else: high=k
        alpha=a1
    return alpha,s
alpha,(D,F,H)=solve() # BC, CA, AB
Y=F*cos(radians(alpha[2]));Z=F*sin(radians(alpha[2]))
C=(0.,0.);A=(Y,Z);B=(D,0.)
if __name__=='__main__':
    import bpy,bmesh,sys
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    vs=[];lookup={};faces=[];groups=[]
    def v(p):
        key=tuple(round(x,5) for x in p)
        if key not in lookup: lookup[key]=len(vs);vs.append(tuple(p))
        return lookup[key]
    def grid(a,b,c,d,n,m,g):
        def idx(i,j):
            u=i/n;t=j/m
            return v(tuple((1-t)*((1-u)*a[k]+u*b[k])+t*((1-u)*d[k]+u*c[k]) for k in range(3)))
        for i in range(n):
            for j in range(m):
                faces.append([idx(i,j),idx(i+1,j),idx(i+1,j+1),idx(i,j+1)]);groups.append(g)
    def mid(a,b):return tuple((u+v)/2 for u,v in zip(a,b))
    for g,(a,b) in enumerate([(C,A),(A,B),(B,mid(B,C)),(mid(B,C),C)]):
        grid((-140,*a),(140,*a),(140,*b),(-140,*b),20,12 if g<2 else 6,g)
    for x,g in [(-140,4),(140,5)]:
        pts=[(x,*p) for p in (C,A,B)]
        for i,p in enumerate(pts): grid(p,mid(p,pts[(i+1)%3]),(x,(D+Y)/3,Z/3),mid(p,pts[i-1]),6,6,g)
    me=bpy.data.meshes.new('PillowTab net');me.from_pydata(vs,[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
    assert all(e.is_manifold for e in bm.edges)
    for e in bm.edges:e.seam=len({groups[f.index] for f in e.link_faces})>1
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new('Shell',me);bpy.context.collection.objects.link(ob)
    bpy.ops.wm.save_as_mainfile(filepath=str((W/'00_quad.blend').resolve()))
