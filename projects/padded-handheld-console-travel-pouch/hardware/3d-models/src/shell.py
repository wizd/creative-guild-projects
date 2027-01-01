"""Build the sewn reference surface in mm, with explicit fold and join edges."""
import bpy, math, json,sys
from pathlib import Path
sizes=json.loads(Path(sys.argv[-1]).read_text())
for size,(w,d,h,r) in sizes.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    W,D,H=w+16,d+16,h+28
    def axis(L,pads):
        a=L/2-r
        s=[-L/2+i*r/6 for i in range(6)]
        f=a-pads
        n=math.ceil(f/4)
        mid=[f*i/n for i in range(-n,n+1)]
        if pads: s.extend([-a+i*pads/2 for i in range(2)])
        return s+mid+[-x for x in reversed(s)]
    X,Y=axis(W,16),axis(D,0)
    Z=[i*(H-8)/6 for i in range(4)]+[H/2,H/2+4]+[H-i*(H-8)/6 for i in range(2,-1,-1)]
    m,n,k=len(X)-1,len(Y)-1,len(Z)-1
    vs=[];fs=[];ix={};seams=set()
    for i,x in enumerate(X):
        for j,y in enumerate(Y):
            u=max(0,abs(x)-W/2+r)/r; v=max(0,abs(y)-D/2+r)/r
            xx=x+math.copysign(r*u,x)*(math.sqrt(1-v*v/2)-1)
            yy=y+math.copysign(r*v,y)*(math.sqrt(1-u*u/2)-1)
            for t,z in enumerate(Z):
                if i in (0,m) or j in (0,n) or t in (0,k):
                    ix[i,j,t]=len(vs);vs.append((xx,yy,z))
    for t in [0,k]:
        for i in range(m):
            for j in range(n):
                f=[ix[i,j,t],ix[i+1,j,t],ix[i+1,j+1,t],ix[i,j+1,t]]
                fs.append(f if t else f[::-1])
    ring=[(i,0) for i in range(m)]+[(m,j) for j in range(n)]+[(i,n) for i in range(m,0,-1)]+[(0,j) for j in range(n,0,-1)]
    for a,b in zip(ring,ring[1:]+ring[:1]):
        spine=a[1]==b[1]==n and 8<a[0]<=m-8
        for t in range(k):
            p,q,s,l=ix[*a,t],ix[*b,t],ix[*b,t+1],ix[*a,t+1]
            fs.append((p,q,s,l))
            if not t or (not spine and t in (3,5)):seams.add(tuple(sorted((p,q))))
            if t==k-1:seams.add(tuple(sorted((l,s))))
            if a in ((8,n),(m-8,n)):seams.add(tuple(sorted((p,l))))
    mesh=bpy.data.meshes.new('Net');mesh.from_pydata(vs,[],fs);mesh.update()
    for e in mesh.edges:e.use_seam=e.key in seams
    ob=bpy.data.objects.new('PlushBody',mesh);bpy.context.collection.objects.link(ob)
    print(size,len(fs),len(seams),W,D,H)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path('work',size,'base.blend').resolve()))
