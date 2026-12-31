import itertools
from collections import Counter
V={};T={};tree={};status=True
for n,o in P.items():
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00023);bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.00015);bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.normal_update();bm.to_mesh(o.data);o.data.update()
 nm=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);nm+=sum(not v.is_manifold for v in bm.verts);vol=bm.calc_volume(signed=True);bm.free()
 used=sorted(set(p.material_index for p in o.data.polygons));mm=[o.data.materials[i] for i in used];ids=[used.index(p.material_index) for p in o.data.polygons];o.data.materials.clear()
 for m in mm:o.data.materials.append(m)
 for p,i in zip(o.data.polygons,ids):p.material_index=i
 ah.finalize_object(o);bounds=ah.world_bounds(o);v=V[n]=[a.co.copy() for a in o.data.vertices];t=T[n]=[tuple(p.vertices) for p in o.data.polygons];b=tree[n]=BVHTree.FromPolygons(v,t,all_triangles=True)
 issues=[(i,j) for i,j in b.overlap(b) if i<j and not set(t[i])&set(t[j])];deg=sum(p.area<1e-9 for p in o.data.polygons)
 def comps(t):
  adj=collections.defaultdict(set)
  for a,b,c1 in t:adj[a].update((b,c1));adj[b].update((a,c1));adj[c1].update((a,b))
  counts=[]
  while adj:
   stack=[next(iter(adj))];group=set()
   while stack:
    a=stack.pop();group.add(a);stack.extend(adj.pop(a,set())-group)
   counts.append(group)
  return sorted(counts,key=len,reverse=True)
 groups=comps(t);spec[n]=dict(size=[round(j,4) for j in bounds['size']],volume=round(vol,3),faces=len(t),nonmanifold=nm,degenerate=deg,self_intersections=len(issues),shells=len(groups),materials=[i.name for i in mm]);
 if nm or issues or deg or len(groups)!=1 or vol<=0:
  status=False;print('CHECK',n,spec[n],[(len(g),tuple(round(i,3) for i in v[next(iter(g))])) for g in groups[1:10]],[(tuple(v[t[i][0]]),tuple(v[t[j][0]])) for i,j in issues[:3]])
for a,b in itertools.combinations(P,2):
 # Surface intersection candidates beyond axis-aligned butt contacts
 pairs=tree[a].overlap(tree[b]);
 if not pairs:continue
 spans=[min(max(q[k] for q in V[n]) for n in [a,b])-max(min(q[k] for q in V[n]) for n in [a,b]) for k in range(3)]
 if min(spans)>.0005:
  print('JOINT',a,b,len(pairs),[tuple(round(q,2) for q in V[a][T[a][i][0]]) for i,j in pairs[:2]])
print('AUDIT',status,ah.audit_transforms());(W/'prelim.json').write_text(json.dumps(spec,indent=2))

connections=[]
for n,(ori,par,delta) in guide.items():
 if not par:continue
 if n.startswith('M3'):par='Q'
 if n.startswith('T'):par='S'
 mate=next(k for k in P if k.split('_')[0]==par)
 test=[ah.check_overlap(P[n],P[mate],k,-.0001) for k in 'xyz'];connections.extend(test);assert all(x['ok'] for x in test),(n,mate,test)
for left,right in [('T1_Catenary','C_East'),('T2_Catenary','Q_Substation'),('D_Roof','C_East'),('E_MoonGate','C_East')]:
 for k in 'xyz':
  check=ah.check_overlap(P[left],P[right],k,-.0001);connections.append(check);assert check['ok']
if 'publish' in sys.argv:(ROOT/'qa'/'joints_mm.json').write_text(json.dumps(connections,indent=2))
