"""Run in Blender. Units in drafting files are numeric mm."""
import bpy,bmesh,math,json,numpy as np
from pathlib import Path
from math import sin,cos,pi
bpy.ops.wm.read_factory_settings(use_empty=True)
# longitudinal stations: y, half breadth, belly, crown
K=np.array([[-161,73,19,147],[-151,84,11,156],[-132,92,7,163],[-104,96,5,166],[-74,96,4,162],[-48,95,3,154],[-27,97,2,151],[18,104,1,153],[65,110,0,157],[100,109,1,155],[133,103,4,148],[154,94,10,139],[171,80,20,127]],float)
D=np.gradient(K[:,1:],K[:,0],axis=0)
for i in range(1,len(K)-1):
    D[i][(K[i,1:]-K[i-1,1:])*(K[i+1,1:]-K[i,1:])<=0]=0
V=[];F=[];N=48; seams=set();rows=[]
def mark(i,j):seams.add(tuple(sorted((i,j))))
def add(p):V.append(p);return len(V)-1
def join(p,q):
    for i in range(N):F.append((p[i-1],p[i],q[i],q[i-1]))
for i in range(len(K)-1):
    L=K[i+1,0]-K[i,0]; n=round(L/7)
    for t in np.linspace(0,1,n+1)[int(i>0):]:
        y=K[i,0]+L*t
        r,b,h=K[i,1:]*(1-3*t*t+2*t**3)+K[i+1,1:]*(3*t*t-2*t**3)+L*t*(1-t)*((1-t)*D[i]-t*D[i+1])
        row=[]
        for a in np.arange(N)*2*pi/N:
            u,v=sin(a),cos(a); f=1+.32*u*u*v*v
            row.append(add((r*u*f,y,(h+b+(h-b)*v*f)/2)))
        if rows:
            join(rows[-1],row)
            for j in [4,12,18,24,30,36,44]:mark(rows[-1][j],row[j])
        rows.append(row)
for row,d,depth in [(rows[0],-1,21),(rows[-1],1,23)]:
    # Harmonic square grid spanning the elliptical end seam
    n=N//4; grid=np.zeros((n+1,n+1,2)); ids={}
    for j in range(N):
        mark(row[j-1],row[j]);i=(j+6)%N;k=i%n
        cell=[(k,0),(n,k),(n-k,n),(0,n-k)][i//n];ids[cell]=row[j]
        grid[cell]=[sin(2*pi*j/N),cos(2*pi*j/N)]
    for _ in range(550):grid[1:-1,1:-1]=(grid[2:,1:-1]+grid[:-2,1:-1]+grid[1:-1,2:]+grid[1:-1,:-2])/4
    y,r,b,h=K[0 if d<0 else -1]
    for i in range(1,n):
        for j in range(1,n):
            u,v=grid[i,j]; f=1+.32*u*u*v*v
            ids[i,j]=add((r*u*f,y+d*depth*(1-u*u-v*v),(b+h+(h-b)*v*f)/2))
    for i in range(n):
        for j in range(n):F.append((ids[i,j],ids[i+1,j],ids[i+1,j+1],ids[i,j+1]))
me=bpy.data.meshes.new('CC40 | loft');me.from_pydata(V,[],F);me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));assert all(e.is_manifold for e in bm.edges);bm.to_mesh(me);bm.free()
for e in me.edges:e.use_seam=tuple(sorted(e.vertices)) in seams
ob=bpy.data.objects.new('PlushBody',me);bpy.context.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob
for p in me.polygons:p.use_smooth=True
Path('work/grid.json').write_text(json.dumps(rows));bpy.ops.wm.save_as_mainfile(filepath=str(Path('work/loft.blend').resolve()))
