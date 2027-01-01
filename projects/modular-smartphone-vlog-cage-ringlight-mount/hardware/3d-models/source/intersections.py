"""CamRing Rig 104. MIT. Copyright 2026 Creative Guild Contributors.
Independent STL audit with integer predicates. Tests triangle intersections including
coplanar contacts other than the shared simplex. Run with stock Python 3.10+.
"""
import struct, json, itertools
from pathlib import Path
base=Path(__file__).resolve().parents[1]
def sub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def normal(t):return cross(sub(t[1],t[0]),sub(t[2],t[0]))
def coplanar(a,b,n,shared):
    k=max(range(3),key=lambda i:abs(n[i]));u=(k+1)%3;v=(k+2)%3
    def side(x,y,p):return (y[u]-x[u])*(p[v]-x[v])-(y[v]-x[v])*(p[u]-x[u])
    for t,s in ((a,b),(b,a)):
        for i,x in enumerate(t):
            y=t[i-2];sgn=1 if side(x,y,t[i-1])>0 else -1;z=[sgn*side(x,y,p) for p in s]
            if max(z)<0:return False
            if max(z)==0 and shared:
                # Touch along this supporting line. Compare its two closed intervals.
                h=u if x[u]!=y[u] else v;lo,hi=sorted((x[h],y[h]));q=[p[h] for p,w in zip(s,z) if w==0]
                if min(hi,max(q))<=max(lo,min(q)):return False
    return True
def interval(t,d,k):
    vals=[(p[k],1) for p,w in zip(t,d) if w==0]
    for i in range(3):
        if d[i]*d[i-1]<0:
            a=abs(d[i]);b=abs(d[i-1]);vals.append((a*t[i-1][k]+b*t[i][k],a+b))
    return vals
def intersects(a,b,na,nb):
    shared=set(a).intersection(b)
    if len(shared)==3:return True
    if len(shared)==2:
        return cross(na,nb)==(0,0,0) and dot(na,nb)<0
    da=tuple(dot(nb,sub(p,b[0])) for p in a)
    if min(da)>0 or max(da)<0:return False
    if not any(da):return coplanar(a,b,na,shared)
    db=tuple(dot(na,sub(p,a[0])) for p in b)
    if min(db)>0 or max(db)<0:return False
    line=cross(na,nb);k=max(range(3),key=lambda i:abs(line[i]));aa,bb=interval(a,da,k),interval(b,db,k)
    if shared:
        q=next(iter(shared))[k];return any((x-q*m)*(y-q*n)>0 for x,m in aa for y,n in bb)
    dif=[x*n-y*m for x,m in aa for y,n in bb];return min(dif)<=0<=max(dif)
def audit(path):
    data=path.read_bytes();faces=[];pts={}
    for row in struct.iter_unpack('<12fH',data[84:]):
        tri=[]
        for i in (3,6,9):
            p=row[i:i+3]
            if p not in pts:pts[p]=tuple(v.as_integer_ratio() for v in p)
            tri.append(p)
        faces.append(tri)
    mul=max(d for r in pts.values() for _,d in r);pts={p:tuple(n*(mul//d) for n,d in r) for p,r in pts.items()};faces=[tuple(pts[p] for p in f) for f in faces];ns=[normal(f) for f in faces];assert all(n!=(0,0,0) for n in ns)
    box=[tuple((min(c),max(c)) for c in zip(*t)) for t in faces];seq=sorted(range(len(box)),key=lambda i:box[i][0][0]);active=[];pairs=0;bad=[]
    for i in seq:
        (x,_),(y,Y),(z,Z)=box[i];keep=[]
        for j in active:
            (_,b),(c,d),(e,f)=box[j]
            if b<x:continue
            keep.append(j)
            if c>Y or d<y or e>Z or f<z:continue
            pairs+=1
            if intersects(faces[i],faces[j],ns[i],ns[j]):bad.append((i,j))
        keep.append(i);active=keep
    print(path.stem,len(faces),pairs,len(bad),bad[:4],flush=True);return dict(triangles=len(faces),candidate_pairs=pairs,intersection_count=len(bad),examples=bad[:10])
report={p.stem:audit(p) for p in sorted((base/'print'/'parts').glob('*.stl'))};assert len(report)==9
(base/'checks'/'intersections.json').write_text(json.dumps(report,indent=2));assert not any(t['intersection_count'] for t in report.values())
