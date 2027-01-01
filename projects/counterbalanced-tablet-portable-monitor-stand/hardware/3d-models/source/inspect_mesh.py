# MIT • read-only triangle checks in mm. BVH broad phase; plane clipping + planar SAT.
import bpy, numpy as np, itertools, json, bmesh,sys
from mathutils.bvhtree import BVHTree
from pathlib import Path
from mathutils import Vector
OUT=Path(__file__).resolve().parents[1]
def mesh(verts,faces):
 v=np.array(verts,dtype=float);f=np.array(faces,dtype=int);return v,f,BVHTree.FromPolygons(v,f,all_triangles=True),v.min(0),v.max(0)
dot=lambda a,b:np.einsum('...i,...i->...',a,b)
def unit(n):return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)
def normal(a):return unit(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]))
def interval(t,d,ax):
 w=dot(t,ax[:,None]);h=np.roll(d,1,axis=1);w2=np.roll(w,1,axis=1);p=(w*h-w2*d)/np.where(d==h,1,h-d);hit=(d*h<=0)&(d!=h);return np.where(hit,p,np.inf).min(1),np.where(hit,p,-np.inf).max(1)
def crossing(a,b,e=0.00006,internal=False):
 na=normal(a);nb=normal(b);d=dot(a-b[:,:1],nb[:,None]);h=dot(b-a[:,:1],na[:,None]);both=lambda k:(k.min(1)<-e)&(k.max(1)>e);ix=both(d)&both(h);ax=unit(np.cross(na[ix],nb[ix]));x,y=interval(a[ix],d[ix],ax);u,v=interval(b[ix],h[ix],ax);out=np.zeros(len(a),bool);out[ix]=np.minimum(y,v)-np.maximum(x,u)>e
 if internal:
  ix=(abs(d).max(1)<e)&(abs(h).max(1)<e)
  if ix.any():
   A=a[ix];B=b[ix];k=np.ones(len(A),bool)
   for T in [A,B]:
    for i in range(3):
     axis=unit(np.cross(T[:,i]-T[:,i-1],na[ix]));r=dot(A,axis[:,None]);s=dot(B,axis[:,None]);k&=np.minimum(r.max(1),s.max(1))-np.maximum(r.min(1),s.min(1))>e
   out[ix]=k
 return out
def test(m,n=None):
 same=n is None
 if same:n=m
 v,f,b,lo,hi=m;w,g,c,l,h=n
 if np.min(np.minimum(hi,h)-np.maximum(lo,l))<.00007:return []
 pairs=np.array(b.overlap(c),int)
 if not pairs.size:return []
 i,j=pairs.T
 if same:
  k=(i<j)&(np.sum(np.any(f[i,:,None]==f[j,None,:],axis=2),axis=1)<2);i,j=i[k],j[k]
 if not i.size:return []
 hit=crossing(v[f[i]],w[g[j]],internal=same);return np.array([i[hit],j[hit]]).T.tolist()
def main():
 raw={};data={};inter=[]
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  me=o.data;me.calc_loop_triangles();m=mesh([tuple((o.matrix_world@v.co)*1000) for v in me.vertices],[t.vertices[:] for t in me.loop_triangles]);raw[o.name]=m;hit=test(m);b=bmesh.new();b.from_mesh(me);err=sum(not e.is_manifold for e in b.edges);bad=sum(not v.is_manifold for v in b.verts);data[o.name]=[err,bad,len(hit)]
  if err or bad or hit:print('SELF',o.name,err,bad,len(hit),hit[:2]);
  b.free()
 for a,b in itertools.combinations(raw,2):
  hit=test(raw[a],raw[b]);
  if hit:inter.append([a,b,len(hit)]);print('PAIR',a,b,len(hit))
 (OUT.parent/'work'/'collision.json').write_text(json.dumps({'self':data,'crossings':inter},indent=1))
if __name__=='__main__':main()
