"""Net blocks in millimetres. Pure Python so Blender and the cutter share landmarks."""
from math import *
R=107.5
D=107.5
W=41.
B=116.
ZIP=270.
N=64
C=16
L=18
M=8
K=72

def height(y):
    return 84+14*min(1,max(0,y/105))**2*(3-2*min(1,max(0,y/105)))+6*exp(-((y+55)/32)**2)

def spine(w):
    r=R+w
    return [(-r,-D+D*i/L) for i in range(L)]+[(-r*cos(i*pi/N),r*sin(i*pi/N)) for i in range(N)]+[(r,-D*i/L) for i in range(L+1)]

def cap(sign,r):
    return [(sign*(R+r*cos(i*pi/(2*C))),-D-r*sin(i*pi/(2*C))) for i in range(2*C+1)]

def rails():
    a,b=cap(-1,W),cap(1,W)
    return [a[C:0:-1]+spine(W)+b[1:C+1],a[C:2*C]+spine(-W)+b[-2:C-1:-1]]

def bib(angle):
    d=abs(angle)
    return -28+29*exp(-(d/14)**2)+11*exp(-((d-35)/13)**2)-58*(d/90)**4

def flat(lon,lat):
    return B*.935*asin(sin(lon)*cos(lat)),B*.905*atan2(sin(lat),cos(lat)*cos(lon))

def gore(lon):
    return [flat(radians(lon),pi*(i/K-.5)) for i in range(K+1)]

def shell():
    vs=[]; ids={}; faces=[]; tags=[]
    def idx(p):
        t=tuple(round(i,6) for i in p)
        if t not in ids: ids[t]=len(vs);vs.append(t)
        return ids[t]
    def grid(rows,tag):
        rows=[[idx(p) for p in row] for row in rows]
        for a,b in zip(rows,rows[1:]):
            for i in range(len(a)-1):
                f=list(dict.fromkeys((a[i],b[i],b[i+1],a[i+1])))
                if len(f)>2: faces.append(f);tags.append(tag)
    for s in (-1,1):
        def lift(ps):return [(x,y,s*height(y)/2) for x,y in ps]
        grid([lift(spine(i*W/M)) for i in range(-M,M+1)],'deck'+str(s))
        for side in (-1,1):grid([lift(cap(side,i*W/M)) for i in range(M+1)],'deck'+str(s))
    for j,row in enumerate(rails()):
        for s in (-1,1):grid([[(x,y,s*height(y)*i/24) for x,y in row] for i in range(13)],'inside' if j else 'outside'+str(s))
    return vs,faces,tags

def sphere():
    vs=[];faces=[];tags=[];ids={};coords=[]
    for j,(lo,hi) in enumerate(zip([-180,-150,-90,-30,30,90,150],[-150,-90,-30,30,90,150,180])):
        rows=[];uv=[]
        for i in range(K+1):
            lat=pi*(i/K-.5);row=[];fl=[]
            for lon in range(lo,hi+1,5):
                a=radians(lon);t=tuple(round(x,7) for x in (B*cos(lat)*sin(a),-101*cos(lat)*cos(a),B*sin(lat)))
                if t not in ids:ids[t]=len(vs);vs.append(t)
                row.append(ids[t]);fl.append(flat(radians(lon-round((lo+hi)/120)*60),lat))
            rows.append(row);uv.append(fl)
        for i in range(K):
            for k in range(len(row)-1):
                d={rows[u][v]:uv[u][v] for u,v in [(i,k),(i,k+1),(i+1,k+1),(i+1,k)]}
                faces.append(list(d));tags.append('B'+str(j));coords.append(list(d.values()))
    return vs,faces,tags,coords

if __name__=='__main__':
    import bpy,bmesh,os,json
    from pathlib import Path
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length=.001
    for key,raw in [('A',shell()),('B',sphere())]:
        vs,fs,tags=raw[:3];mesh=bpy.data.meshes.new(key);mesh.from_pydata(vs,[],fs);mesh.update()
        ob=bpy.data.objects.new('PlushBody',mesh);bpy.context.collection.objects.link(ob)
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert all(e.is_manifold for e in bm.edges)
        for e in bm.edges:e.seam=len({tags[f.index] for f in e.link_faces})>1
        stats=dict(volume_L=round(bm.calc_volume()/1e6,5),faces=len(fs),quads=sum(len(f)==4 for f in fs),manifold=True,seams=sum(e.seam for e in bm.edges))
        print(key,stats);Path('work/'+key+'_stats.json').write_text(json.dumps(stats,indent=2));bm.to_mesh(mesh);bm.free()
        bpy.context.view_layer.objects.active=ob;ob.select_set(True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/'+key+'_net.blend'))
        bpy.data.objects.remove(ob,do_unlink=True)
