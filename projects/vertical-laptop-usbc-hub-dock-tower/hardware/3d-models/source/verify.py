# SPDX-License-Identifier: MIT
# Standalone check: python3 -I verify.py output/plates  (NumPy)
# Check 3MF and STL coordinates agree exactly, then use exact integer predicates
# on those binary32 coordinates. Adjacent triangles may only meet on their shared simplex.
import sys,struct,zipfile,csv
from pathlib import Path
import numpy as np
from collections import Counter,defaultdict
import xml.etree.ElementTree as ET

def sub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def cross(a,b):return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def sides(T,p,n):return [dot(sub(v,p),n) for v in T]
def onehalf(h):return min(h)>0 or max(h)<0
def interval(T,h,ax):
 # Intersection of one triangle with the other plane, projected on a common axis.
 q=[(p[ax],1) for p,d in zip(T,h) if d==0]
 for i in range(3):
  j=i-1
  if h[i]*h[j]<0:q.append((T[i][ax]*abs(h[j])+T[j][ax]*abs(h[i]),abs(h[i])+abs(h[j])))
 if len(q)==1:return q[0],q[0]
 a,b=q;return (b,a) if gt(a,b) else (a,b)
def gt(a,b):return a[0]*b[1]>b[0]*a[1]
def hit(A,B,N,M,n):
 h=sides(B,A[0],N)
 if onehalf(h):return False
 if not any(h):
  # Coplanar convex polygons. A supporting edge can separate adjacent faces.
  for P,Q,U in ((A,B,N),(B,A,M)):
   for i in range(3):
    u=cross(U,sub(P[i],P[i-1]));ds=sides(Q,P[i],u)
    if max(ds)<0:return False
    if n and max(ds)==0:
     if n==2 or ds.count(0)==1:return False
     edge=sub(P[i],P[i-1]);a,b=sorted(dot(P[k],edge) for k in (i,i-1));c,d=sorted(dot(x,edge) for x,v in zip(Q,ds) if v==0)
     if min(b,d)<=max(a,c):return False
  return True
 if n==2:return False
 if n and h.count(0)==1 and min(h)*max(h)==0:return False
 g=sides(A,B[0],M)
 if onehalf(g):return False
 if n and g.count(0)==1 and min(g)*max(g)==0:return False
 v=cross(N,M);ax=max(range(3),key=lambda i:abs(v[i]));a,b=interval(A,g,ax);c,d=interval(B,h,ax)
 if n:return gt(b,c) and gt(d,a) and gt(b,a) and gt(d,c)
 return not (gt(c,b) or gt(a,d))

def test(V,F):
 assert len(set(map(tuple,V)))==len(V) and np.isfinite(V).all() and min(V[:,2])==0
 # Convert all coordinates to one exact integer grid using their common power-of-two denominator.
 den=max(float(x).as_integer_ratio()[1] for x in V.flat);P=[tuple(int(float(x)*den) for x in p) for p in V];T=[tuple(P[i] for i in f) for f in F];N=[cross(sub(b,a),sub(c,a)) for a,b,c in T];assert all(any(n) for n in N)
 edges=Counter();stars=defaultdict(dict)
 for f in F:
  for i in range(3):
   a,b,c=f[i],f[i-1],f[i-2];edges[a,b]+=1;stars[a][b]=c
 nm=sum(v!=1 or edges[b,a]!=1 for (a,b),v in edges.items());assert nm==0
 for fan in stars.values():
  start=next(iter(fan));v=fan[start];num=1
  while v!=start:v=fan[v];num+=1;assert num<=len(fan)
  assert num==len(fan)
 seen={0};stack=[0]
 while stack:
  for v in stars[stack.pop()]:
   if v not in seen:stack.append(v);seen.add(v)
 assert len(seen)==len(P)
 volume=sum(dot(t[0],n) for t,n in zip(T,N))/(6*den**3);assert volume>0
 Q=V[np.array(F)];lo=Q.min(axis=1);hi=Q.max(axis=1);order=np.argsort(lo[:,0]);end=np.searchsorted(lo[order,0],hi[:,0],side='right');hits=[];sets=list(map(set,F));count=0
 for k,i in enumerate(order):
  idx=order[k+1:end[i]];idx=idx[(lo[idx,1]<=hi[i,1])&(hi[idx,1]>=lo[i,1])&(lo[idx,2]<=hi[i,2])&(hi[idx,2]>=lo[i,2])];count+=len(idx)
  for j in idx:
   if hit(T[i],T[j],N[i],N[j],len(sets[i]&sets[j])):hits.append((int(i),int(j)))
 return len(P),len(F),round(volume/1000,5),nm,count,len(hits),hits[:3]

def batch(folder):
 rows=[]
 for path in sorted(folder.glob('*.3mf')):
  with zipfile.ZipFile(path) as z:
   assert not z.testzip();tree=ET.fromstring(z.read('3D/3dmodel.model'));assert tree.attrib['unit']=='millimeter'
  data=path.with_suffix('.stl').read_bytes();cnt=struct.unpack_from('<I',data,80)[0];assert len(data)==84+50*cnt
  stl=np.frombuffer(data,dtype=[('norm','<f4',3),('xyz','<f4',(3,3)),('flags','<u2')],offset=84);off=0;rects=[]
  objs=tree.findall('.//{*}object');assert [i.attrib['objectid'] for i in tree.findall('.//{*}item')]==[o.attrib['id'] for o in objs]
  for ob in objs:
   n=ob.attrib['name'];V=np.array([[float(v.attrib[k]) for k in 'xyz'] for v in ob.findall('.//{*}vertex')]);F=[tuple(int(t.attrib[k]) for k in ['v1','v2','v3']) for t in ob.findall('.//{*}triangle')];P=V[np.array(F)];s=stl[off:off+len(F)];assert np.array_equal(s['xyz'],P);off+=len(F);assert np.all((np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])*s['norm']).sum(axis=1)>0)
   a,b=V[:,:2].min(axis=0),V[:,:2].max(axis=0);assert min(a)>=0 and max(b)<=220
   for c,d in rects:assert max(np.max(a-d),np.max(c-b))>=3
   rects.append((a,b));row=test(V,F);print(n,row,flush=True);rows.append([path.stem,n,*row[:-1]])
  assert off==cnt
 assert len(rows)==21 and all(r[-1]==0 for r in rows)
 with open(folder.parent/'checks'/'roundtrip.csv','w',newline='') as f:csv.writer(f).writerows([['plate','part','vertices','triangles','volume_cm3','nonmanifold_edges','candidate_pairs','self_intersections']]+rows)
if __name__=='__main__':batch(Path(sys.argv[1]))
