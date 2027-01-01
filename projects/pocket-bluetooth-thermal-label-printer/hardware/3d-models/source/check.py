# MIT · Copyright (c) 2026 Creative Guild Contributors
# Run on mechanism.blend; all meshes in mm. Ignore triangles adjacent by index for BVH self pairs.
import bpy,bmesh,sys,os,json,math,itertools
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
src=Path(__file__).resolve().parent;out=src.parent;work=out.parent/'work';objects=list(bpy.context.scene.objects);quick='quick' in sys.argv;full='full' in sys.argv
D={};errors=[];records={}
for o in objects:
 m=o.data;n=o.name;v=[p.co.copy() for p in m.vertices];t=[tuple(p.vertices) for p in m.polygons];bvh=BVHTree.FromPolygons(v,t,all_triangles=True);D[n]=(v,t,bvh,o['moving']);bm=bmesh.new();bm.from_mesh(m);si=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(t[i])&set(t[j])];nm=sum(not e.is_manifold for e in bm.edges);nv=sum(not e.is_manifold for e in bm.verts);vol=bm.calc_volume(signed=True);bad=sum(f.calc_area()<1e-10 for f in bm.faces);bm.free()
 if si or nm or nv or vol<=0 or bad: print('bad',n,si[:8],nm,nv,vol,bad);errors.append(n)
 records[n]=dict(self_pairs=len(si),nonmanifold_edges=nm,nonmanifold_vertices=nv,zero_area=bad,volume_mm3=round(vol,4),size_mm=[round(x,4) for x in o.dimensions],triangles=len(t),material=[a.name for a in m.materials],print_part=bool(o['fab']),moving=bool(o['moving']))
# Capsule validation also with different roll widths
pivot=Vector((0,39,22));checks=[]
def pose(angle,width=50,release=0):
 R=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(-angle),4,'X')@Matrix.Translation(-pivot);B={};hits={};coords={}
 for n,(v,t,b,moving) in D.items():
  if n.startswith('X') and (angle or width!=50 or release):continue
  if moving and angle:v=[R@p for p in v]
  elif width!=50 and n.startswith(('R03','R04')):v=[Vector((p.x+(width-50)*(.5 if n.endswith('R') else -.5),p.y,p.z)) for p in v]
  elif width!=50 and n.startswith(('R05','R06')):v=[Vector((p.x*width/50,p.y,p.z)) for p in v]
  elif release and n.startswith(('U06','U07')):v=[Vector((p.x-release*(1 if n.startswith('U06') else max(0,min(1,(p.z-6)/5.65))),p.y,p.z)) for p in v]
  else:B[n]=b;coords[n]=v;continue
  B[n]=BVHTree.FromPolygons(v,t,all_triangles=True);coords[n]=v
 count=0
 for a,c in itertools.combinations(B,2):
  if angle not in [0,90] and D[a][-1]==D[c][-1] and not a.startswith('U') and not c.startswith('U'):continue
  count+=1;h=B[a].overlap(B[c]);key=a+' / '+c
  if h:hits[key]=len(h)
  # For connected closed solids with no surface intersection, full enclosure test via a boundary vertex.
  elif angle in [0,90]:
   for aa,cc in [(a,c),(c,a)]:
    p=coords[aa][0];q,n,idx,d=B[cc].find_nearest(p)
    if d>.0001 and (p-q).dot(n)<-.00005:
     dirs=[Vector(vec).normalized() for vec in [(1,.172,.252),(-.231,1,.097),(.176,.181,1)]];inside=0
     for dr in dirs:
      pos=p.copy();k=0
      while k<200:
       pos,_,_,_=B[cc].ray_cast(pos,dr)
       if pos is None:break
       k+=1;pos+=dr*.00005
      inside+=k%2
     if inside>=2:hits[key]='inside'
 if hits or not angle or angle==90:print(angle,width,'release',release,hits,flush=True)
 checks.append(dict(degrees=angle,width=width,release_mm=release,pairs=count,intersections=hits))
pose(0);pose(90);pose(0,58);pose(0,15);pose(0,50,1.95)
for a in (range(1,90) if full else [2,6,15,30,45,60,75,85,89]):pose(a,50,1.95 if a<=9 else 0)
if full:
 for a in range(1,91):pose(a,58,1.95 if a<=9 else 0)
(work/'mesh_audit.json').write_text(json.dumps(dict(objects=records,failed=errors,poses=checks),ensure_ascii=False,indent=1))
print('total triangles',sum(d['triangles'] for d in records.values()))
if 'qa' in sys.argv:
 sys.path.insert(0,os.environ['OVM_BLENDER_SKILLS']+'/blender-asset-qa/scripts');import qa_check,review_shots
 result=qa_check.run(objects=list(D),profile='print',eps=.0005,tol=.4,uv=False);(work/'qa.json').write_text(json.dumps(result,indent=1,default=str));print('QA',result['pass'],result['errors'][:20],result['warnings'][:10],flush=True)
 if 'review' in sys.argv:
  for mode in ['material','wire']:
   review_shots.run(objects=[n for n in D if not n.startswith('X')],out=str(work/(mode+'.png')),views=['top','front','right','back','bottom','three_quarter'] if mode=='material' else ['top','three_quarter'],mode=mode,res=490)
  for o in objects:
   if o['moving']:o.matrix_world=Matrix.Translation(pivot)@Matrix.Rotation(-math.pi/2,4,'X')@Matrix.Translation(-pivot)
  review_shots.run(objects=[n for n in D if not n.startswith('X')],out=str(work/'random.png'),views=['right','three_quarter','front'],mode='random',res=460)
