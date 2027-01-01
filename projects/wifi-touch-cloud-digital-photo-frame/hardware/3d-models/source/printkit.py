# MIT · Python 3 + numpy. Write four one-plate 3MF jobs and binary STL, then read both back.
from pathlib import Path
import math,struct,json,zipfile,itertools,collections,xml.etree.ElementTree as ET
import numpy as np
P=Path('output'); W=Path('work');D=json.loads((W/'parts.json').read_text()); stats={}
for d in ('stl','3mf','qa'):(P/d).mkdir(exist_ok=True,parents=True)
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(t):return cross(sub(t[1],t[0]),sub(t[2],t[0]))
def edges(t):return ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))
def uniform(v):return min(v)>=0 or max(v)<=0
def pierce(t,n,p,q):
    u=dot(n,sub(p,t[0]));v=dot(n,sub(q,t[0]))
    if u*v>0:return False
    if u or v:
        d=sub(q,p);return uniform([dot(d,cross(sub(a,p),sub(b,p))) for a,b in edges(t)])
    k=max(range(3),key=lambda i:abs(n[i]));i=(k+1)%3;j=(k+2)%3
    def side(a,b,c):return (b[i]-a[i])*(c[j]-a[j])-(b[j]-a[j])*(c[i]-a[i])
    if any(uniform([side(a,b,h) for a,b in edges(t)]) for h in (p,q)):return True
    for a,b in edges(t):
        if side(a,b,p)*side(a,b,q)<=0 and side(p,q,a)*side(p,q,b)<=0 and all(max(min(a[z],b[z]),min(p[z],q[z]))<=min(max(a[z],b[z]),max(p[z],q[z])) for z in (i,j)):return True
    return False
def collision(a,b,na,nb):
    shared=set(a)&set(b)
    if len(shared)==2:
        p,q=shared;u=next(iter(set(a)-shared));v=next(iter(set(b)-shared));d=sub(q,p)
        return dot(na,sub(v,p))==0 and dot(cross(d,sub(u,p)),cross(d,sub(v,p)))>0
    if not shared:
        for t,n,o in ((a,na,b),(b,nb,a)):
            s=[dot(n,sub(p,t[0])) for p in o]
            if max(s)<0 or min(s)>0:return False
    return any(pierce(t,n,p,q) for t,n,o in ((a,na,b),(b,nb,a)) for p,q in edges(o) if p not in shared and q not in shared)
def audit(v,f):
    # map every binary coordinate to an exact integer on a common power-of-two lattice
    scale=max(float(x).as_integer_ratio()[1] for x in v.flat); pts=[tuple(int(float(x)*scale) for x in p) for p in v]
    t=[tuple(pts[i] for i in g) for g in f];ns=[norm(a) for a in t];assert all(any(n) for n in ns)
    counts=collections.Counter(edge for face in f for edge in edges(face));assert all(val==1 and counts[b,a]==1 for (a,b),val in counts.items())
    links=collections.defaultdict(dict)
    for a,b,c in f:
        for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):links[i][j]=k
    for l in links.values():
        start=next(iter(l));p=start
        while p in l:p=l.pop(p)
        assert not l and p==start
    lo=v[f].min(axis=1);hi=v[f].max(axis=1);bad=[];tests=0
    order=np.argsort(lo[:,0]);lo=lo[order];hi=hi[order]
    for i,a in enumerate(order):
        end=np.searchsorted(lo[:,0],hi[i,0],'right');s=slice(i+1,end)
        cand=(hi[s,0]>=lo[i,0])&(hi[s,1]>=lo[i,1])&(lo[s,1]<=hi[i,1])&(hi[s,2]>=lo[i,2])&(lo[s,2]<=hi[i,2])
        for b in order[s][cand]:
            tests+=1
            if collision(t[a],t[b],ns[a],ns[b]):bad.append((int(a),int(b)))
    print('candidate pairs',tests,'intersections',len(bad),bad[:3]);assert not bad
    return tests
for name,data in D.items():
    v=np.array(data['v'],float);f=np.array(data['f']);s=v.max(0)-v.min(0)
    if name.startswith('03'):v[:,1:]*=-1
    v[:,2]-=v[:,2].min(); v=v.astype('<f4').astype(float)
    t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);vol=np.sum(t[:,0]*n)/6;assert vol>0
    n/=np.linalg.norm(n,axis=1)[:,None];stl=P/'stl'/(name+'.stl')
    with stl.open('wb') as fp:
        fp.write(name.encode().ljust(80,b' ')+struct.pack('<I',len(f)))
        for normal,tri in zip(n,t):fp.write(struct.pack('<12fH',*normal,*tri.ravel(),0))
    raw=stl.read_bytes();vv=np.frombuffer(raw[84:],dtype=[('n','<f4',(3,)),('v','<f4',(3,3)),('x','<u2')])['v'];assert np.array_equal(vv,t)
    assert len(np.unique(v,axis=0))==len(v)
    tx,ty=110-(v.min(0)+v.max(0))[:2]/2
    job=P/'3mf'/(name+'.3mf');xml='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><object id="1" type="model" name="'+name+'"><mesh><vertices>'
    xml+=''.join(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>' for x,y,z in v)+'</vertices><triangles>'
    xml+=''.join(f'<triangle v1="{x}" v2="{y}" v3="{z}"/>' for x,y,z in f)+f'</triangles></mesh></object></resources><build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 {tx} {ty} 0"/></build></model>'
    with zipfile.ZipFile(job,'w',compression=8) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',xml)
    with zipfile.ZipFile(job) as z:
        assert z.testzip() is None;m=ET.fromstring(z.read('3D/3dmodel.model'));va=np.array([[p.get(x) for x in 'xyz'] for p in m.findall('.//{*}vertex')],dtype=float);fa=np.array([[p.get(x) for x in ('v1','v2','v3')] for p in m.findall('.//{*}triangle')],int);assert np.array_equal(fa,f) and np.array_equal(va.astype('f'),v)
    print(name,vol,flush=True);tests=audit(v,f)
    if not np.array_equal(va,v):audit(va,fa)
    stats[name]=dict(size_mm=s.round(4).tolist(),vertices=len(v),triangles=len(f),volume_mm3=round(vol,3),non_manifold_edges=0,non_manifold_vertices=0,degenerate=0,self_intersecting_pairs=0,stl_candidate_pairs=tests,stl_3mf_match_float32=True)
(P/'qa/printed.json').write_text(json.dumps(stats,indent=2))
