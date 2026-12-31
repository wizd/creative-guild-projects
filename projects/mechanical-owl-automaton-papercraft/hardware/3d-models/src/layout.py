"""Nest rigid nets and emit model polygons with print UVs. Run from project root."""
from pathlib import Path
import runpy
vars().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('owl.py'))).items() if not k.startswith('__')})
# centre on A4 (mm from lower left), quarter turns
plan=[[(1,69,146,1),(7,162,235,0),(8,161,181,0),(4,162,103,0)],
      [(2,65,146,1),(17,156,192,0),(10,156,95,0)],
      [(3,105,208,0),(9,76,101,0),(22,167,105,0),(23,55,39,0),(24,155,39,0)],
      [(5,105,209,0),(6,105,83,0)],
      [(11,56,216,0),(13,154,216,0),(12,56,129,0),(14,154,129,0),(18,58,57,0),(19,155,57,0)],
      [(15,105,210,0),(16,105,86,0)],[(20,105,210,0),(21,105,86,0)]]
# Optional per-part nudges. Adjacent parts stay separate, including cut tabs.
plan[0][0]=(1,65.5,146,1);plan[0][2]=(8,161,181,0)
scene=[]; margins=[]; gaps=[]; errors=[]; alltabs=[]
for page,row in enumerate(plan,1):
    others=[]
    for index,x,y,r in row:
        p=parts[index-1];p['page']=page; x0,y0,x1,y1=unary_union(p['poly']).bounds
        p['rot']=R=A([[0,1],[-1,0]]) if r else np.eye(2);p['off']=O=A([x,y])-A([(x0+x1)/2,(y0+y1)/2])@R
        polys=[Polygon(A(sh.exterior.coords)@R+O) for sh in p['poly']]; region=unary_union(polys)
        for h,k in itertools.combinations(polys,2):assert h.intersection(k).area<1e-5,(index,'self')
        for j,other in others:
            dist=other.distance(region);gaps.append(dist);assert dist>2,(page,j,index,dist)
        others.append((index,region));l,b,u,t=region.bounds; margins.append(min(l,b,210-u,297-t));assert l>=9 and b>=22 and u<=201 and t<=271,(index,region.bounds)
        p['bounds']=region.bounds;p['region']=region
        for fi in p['faces']:
            F=faces[fi]; xyz=F['a']; uv=F['local']; poly=Polygon(uv,F['holes']); assert poly.is_valid
            mm=F['xy']@R+O; transform=np.linalg.lstsq(np.column_stack([uv,np.ones(len(uv))]),xyz,rcond=None)[0]
            errors.extend(abs(np.linalg.norm(mm-np.roll(mm,1,axis=0),axis=1)-np.linalg.norm(xyz-np.roll(xyz,1,axis=0),axis=1)))
            # Retain true apertures, including the two bow holes.
            mesh=[]
            for tr in constrained_delaunay_triangles(poly).geoms:
                tri=A(tr.exterior.coords)[:3];tri=tri if tr.exterior.is_ccw else tri[::-1]; verts=np.column_stack([tri,[1]*3])@transform
                tex=((tri@F['mat']+F['d'])@R+O)/[210,297]
                mesh.append([verts.tolist(),tex.tolist()])
            scene.append(dict(index=index,group=p['group'],name=p['name'],page=page,color=F['base'],art=F['art'][0],mesh=mesh))
assert max(errors)<1e-6 and len(scene)==len(faces)
for e,o,w,num in tabs:
    if o:
        a,b=endpoints(e);c,d=endpoints(o);assert abs(np.linalg.norm(b-a)-np.linalg.norm(c-d))<1e-6
    alltabs.append(dict(id=num,tab=faces[e[0]]['p']['id'],mate=faces[o[0]]['p']['id'] if o else ('P18' if num=='S' else 'P15'),depth_mm=w))
print('triangles',sum(len(x['mesh']) for x in scene),'margin',min(margins),'gap',min(gaps))
(work/'scene.json').write_text(json.dumps(scene))
