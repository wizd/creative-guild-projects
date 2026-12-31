"""Standalone Blender geometry primitives for computers without the studio helper module."""
import bpy,bmesh
from mathutils import Vector,Matrix

def mesh(name,b,collection):
    data=bpy.data.meshes.new(name)
    b.to_mesh(data);b.free()
    ob=bpy.data.objects.new(name,data);collection.objects.link(ob)
    return ob

def make_box(name,center,half_extents,collection):
    b=bmesh.new()
    bmesh.ops.create_cube(b,size=2,matrix=Matrix.Translation(center)@Matrix.Diagonal((*half_extents,1)))
    return mesh(name,b,collection)

def make_rod(name,start,end,radius,segments,collection):
    a,z=Vector(start),Vector(end);n=(z-a).normalized()
    up=Vector((1,0,0)) if abs(n.z)>=.99 else Vector((0,0,1))
    x=n.cross(up).normalized();y=n.cross(x)
    import math
    bm=bmesh.new();rings=[]
    for h in (a,z):
        row=[]
        for j in range(segments):
            p=math.tau*j/segments
            row.append(bm.verts.new(h+radius*(x*math.cos(p)+y*math.sin(p))))
        rings.append(row)
    lo,hi=rings
    bm.faces.new(lo[::-1]);bm.faces.new(hi)
    for j in range(segments):bm.faces.new([lo[j-1],lo[j],hi[j],hi[j-1]])
    return mesh(name,bm,collection)

def world_bounds(ob):
    xyz=list(zip(*[ob.matrix_world@v.co for v in ob.data.vertices]))
    return {'size':tuple(max(q)-min(q) for q in xyz),**{k:(min(q),max(q)) for k,q in zip('xyz',xyz)}}

def check_overlap(a,b,axis,min_overlap):
    left,right=world_bounds(a)[axis],world_bounds(b)[axis]
    d=min(left[1],right[1])-max(left[0],right[0]);return dict(ok=d>=min_overlap,a=a.name,b=b.name,axis=axis,overlap=d)

def finalize_object(ob):
    assert ob.matrix_world==Matrix.Identity(4)
    return ob

def audit_transforms(objects=None):
    return {'ok':all(o.matrix_world==Matrix.Identity(4) for o in bpy.context.scene.objects if o.type=='MESH')}
