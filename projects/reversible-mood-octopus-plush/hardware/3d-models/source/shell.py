import bpy,bmesh,os
from math import *
bpy.ops.wm.read_factory_settings(use_empty=True)
verts=[]; faces=[]; regions=[]; links={}
N=128; H=34; K=10
end=acos(-48/86); root=90*sin(end)
def point(k,r,a,z):
    if k not in links:
        links[k]=len(verts); verts.append((r*sin(a),-r*cos(a),z))
    return links[k]
def face(v,s): faces.append(v); regions.append(s)
def tip(a):
    t=(a%(pi/4))*8/pi; t=min(t,2-t)
    # wide rounded end with an eased entry at each valley
    return 103+43*(.5*(1-cos(pi*t))*.55+.45*t**3*(10-15*t+6*t*t))
for side in [1,-1]:
    pole=point(('p',side),0,0,150*side)
    row=[]
    for h in range(1,H+K+1):
        cur=[]
        for j in range(N):
            a=j*2*pi/N
            if h<=H:
                t=end*h/H; r=90*sin(t); z=64+86*cos(t)
            else:
                u=(h-H)/K; r=root+(tip(a)-root)*u; z=16*(1-u**1.45)
            cur.append(point((0 if h==H+K else side,h,j),r,a,side*z))
        for j in range(N):
            k=(j+1)%N; g=((j+N//8)//(N//4))%4 if h<=H else 4+((j+N//4)//(N//2))%2
            if h==1: face([pole,cur[j],cur[k]],(side,g))
            else: face([row[j],cur[j],cur[k],row[k]],(side,g))
        row=cur
me=bpy.data.meshes.new('Tide • paired shell'); me.from_pydata(verts,[],faces);me.update()
obj=bpy.data.objects.new('PlushBody',me);bpy.context.collection.objects.link(obj)
for name,col in [('Sakura',(.97,.24,.40,1)),('Iris',(.20,.088,.50,1))]:
    m=bpy.data.materials.new(name); m.diffuse_color=col;me.materials.append(m)
bm=bmesh.new(); bm.from_mesh(me);bm.faces.ensure_lookup_table()
for f in bm.faces: f.material_index=int(regions[f.index][0]<0);f.smooth=True
for e in bm.edges:
    assert len(e.link_faces)==2
    e.seam=regions[e.link_faces[0].index]!=regions[e.link_faces[1].index]
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
print('R',root,'pool',len(me.polygons));bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/00.blend'))
