# SPDX-License-Identifier: MIT
# python3 -I plates.py <build directory> <delivery directory>  (numpy)
import sys, zipfile, json, struct, math
from pathlib import Path
from collections import Counter
import numpy as np
from xml.etree import ElementTree as ET
root,dst=map(Path,sys.argv[1:3]);folder=dst/'print';folder.mkdir(exist_ok=True,parents=True);(dst/'qa').mkdir(exist_ok=True)

def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def edges(t):return [sub(t[1],t[0]),sub(t[2],t[1]),sub(t[0],t[2])]

def clash(a,b,shared):
    # SAT on integer representations of the exact binary vertex coordinates.
    # Include in-plane separating directions for coplanar faces. Ignore only
    # intersection restricted to a shared simplex (one vertex or one edge).
    ea=edges(a);eb=edges(b);na=cross(ea[0],ea[1]);nb=cross(eb[0],eb[1])
    if len(shared)==2:
        if cross(na,nb)!=(0,0,0):return False
        return dot(na,nb)<0
    def axes():
        yield na;yield nb
        for e in ea:yield cross(na,e)
        for e in eb:yield cross(nb,e)
        for e in ea:
            for h in eb:yield cross(e,h)
    for n in axes():
        if n==(0,0,0):continue
        x=[dot(p,n) for p in a];y=[dot(p,n) for p in b]
        if max(x)<min(y) or max(y)<min(x):return False
        if shared:
            if max(x)==min(y) and (x.count(max(x))==1 or y.count(min(y))==1):return False
            if max(y)==min(x) and (y.count(max(y))==1 or x.count(min(x))==1):return False
    # Noncoplanar vertex neighbours can have a common line without a common ray.
    if shared:
        p=next(iter(shared));d=cross(na,nb)
        if d!=(0,0,0):
            def inside(t,n,r):
                i=t.index(p);return dot(cross(sub(t[(i+1)%3],p),r),n)>=0 and dot(cross(r,sub(t[(i-1)%3],p)),n)>=0
            return any(inside(a,na,r) and inside(b,nb,r) for r in [d,tuple(-c for c in d)])
    return True

def verify(v,f):
    edge=Counter((int(i),int(j)) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
    assert all(edge[i,j]==edge[j,i]==1 for i,j in edge)
    assert len(set(map(tuple,v)))==len(v)
    t=v[f];normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(normal,axis=1)/2
    vol=np.sum(t[:,0]*normal)/6;assert area.min()>0 and vol>0
    # Also require a single cycle in every vertex link.
    links=[{} for _ in v]
    for i,j,k in f:links[i][j]=k;links[j][k]=i;links[k][i]=j
    for link in links:
        start=next(iter(link));k=start
        while k in link:k=link.pop(k)
        assert k==start and not link
    denom=max(float(x).as_integer_ratio()[1] for x in v.flat)
    pts=[tuple(int(x*denom) for x in p) for p in v]
    tri=[tuple(pts[i] for i in row) for row in f];lo,hi=t.min(1),t.max(1)
    order=np.argsort(lo[:,0]);lo=lo[order];hi=hi[order];xx=lo[:,0].copy();cnt=0;bad=[]
    for k,i in enumerate(order):
        s=slice(k+1,xx.searchsorted(hi[k,0],side='right'));ids=order[s][np.all((hi[s]>=lo[k])&(lo[s]<=hi[k]),axis=1)]
        for j in ids:
            a,b=tri[i],tri[j];shared=set(a)&set(b);cnt+=1
            if clash(a,b,shared):bad.append([int(i),int(j)])
    print('Tested',cnt,'intersections',len(bad),bad[:6],flush=True);assert not bad
    return dict(vertices=len(v),triangles=len(f),volume_mm3=round(float(vol),3),min_area_mm2=float(area.min()),size_mm=np.ptp(v,axis=0).round(5).tolist(),nonmanifold_edges=0,nonmanifold_vertices=0,intersections=0,tested_pairs=cnt)

def stl(file,v,f):
    t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
    dt=np.dtype([('n','<f4',3),('t','<f4',(3,3)),('attr','<u2')]);data=np.zeros(len(t),dtype=dt);data['n']=n;data['t']=t
    file.write_bytes(b'AcoustiTilt / Creative Guild 2026 / mm'.ljust(80)+struct.pack('<I',len(t))+data.tobytes())
    enc=np.frombuffer(file.read_bytes(),dtype=dt,offset=84);assert np.array_equal(t,enc['t']);return enc['t']

def threemf(path,name,v,f):
    model=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'})
    ET.SubElement(model,'metadata',name='Title').text='AcoustiTilt | '+name
    res=ET.SubElement(model,'resources');bu=ET.SubElement(model,'build')
    for idx,(p,q) in enumerate(zip(v,f),1):
        obj=ET.SubElement(res,'object',id=str(idx),type='model',name=name+' '+str(idx));mesh=ET.SubElement(obj,'mesh');verts=ET.SubElement(mesh,'vertices');tris=ET.SubElement(mesh,'triangles')
        for x,y,z in p:ET.SubElement(verts,'vertex',x=str(float(x)),y=str(float(y)),z=str(float(z)))
        for i,j,k in q:ET.SubElement(tris,'triangle',v1=str(i),v2=str(j),v3=str(k))
        ET.SubElement(bu,'item',objectid=str(idx))
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None;d=ET.fromstring(z.read('3D/3dmodel.model'));assert len(d.findall('.//{*}item'))==len(v)
        for m,p,q in zip(d.findall('.//{*}mesh'),v,f):
            for tag,keys,w in [('vertex','x y z',p),('triangle','v1 v2 v3',q)]:
                arr=np.array([[float(t.get(k)) for k in keys.split()] for t in m.findall('.//{*}'+tag)]);assert np.array_equal(w,arr)
qa={}
for name,label,centers in [('Frame','01_PETG_2x',[(80,125),(170,125)]),('Shoe','02_TPU_8x',[(x,y) for x in (74,108,142,176) for y in (65,185)])]:
    raw=np.load(root/(name+'.npz'));v=raw['vertices'];f=raw['faces'];qa[name]=verify(v,f)
    if name=='Frame':v=v[:,[2,1,0]]*[-1,1,1]
    v-=v.min(0);v[:,:2]-=np.ptp(v,axis=0)[:2]/2
    vset=[];fset=[];qa[label]=[]
    for x,y in centers:
        p=(v+[x,y,0]).astype('float32').astype(float);vset.append(p);fset.append(f)
        qa[label].append(verify(p,f))
        for q in vset[:-1]:assert np.any((p.min(0)>q.max(0))|(p.max(0)<q.min(0)))
    stl(folder/(label+'.stl'),np.vstack(vset),np.vstack([f+i*len(v) for i in range(len(centers))]));threemf(folder/(label+'.3mf'),label,vset,fset)
    one=(v+[0,0,0]).astype('float32').astype(float);qa[name+'_single']=verify(one,f);stl(folder/(name+'_single.stl'),one,f)
(dst/'qa'/'mesh.json').write_text(json.dumps(qa,indent=2))
