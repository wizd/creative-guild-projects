# Core 3MF 1.3 and binary STL, all coordinates in millimetres. Each plate is a separate file.
import numpy as np
assert status
# Orthonormal, positive determinant. First element points towards screen right, third upwards.
rot={'Z':(1,2,3),'-Z':(1,-2,-3),'X':(2,3,1),'-X':(-2,3,-1),'-Y':(1,3,-2),'Y':(-1,3,2)}
plans=[('01_street_roof',[('A',9,35),('D',132,35)]),('02_west',[('B',35,17)]),('03_east',[('C',35,17)]),('04_gate_utility',[('E',14,22),('Q',130,22),('F',230,32)]),('05_facades',[('L',12,14),('S',12,93),('G',145,16),('J',191,16),('N',195,90),('P',147,135),('T1',10,211),('T2',106,211)]),('06_tables',[('H1',48,59),('H2',95,59),('H3',142,59),('K1',48,94),('K2',95,94),('K3',142,94),('M1',45,163),('M2',92,163),('M3',139,163),('K4',48,128),('K5',95,128),('K6',142,128),('R',187,110)])]
# Small beds have the same origin choice as large ones. Slicers may center as a group.
ct='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
def mf(path,obs):
 items=[];bld=[]
 for i,(n,v,t) in enumerate(obs,1):
  items.append(f'<object id="{i}" type="model" name="{n}"><mesh><vertices>'+''.join(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>' for x,y,z in v)+'</vertices><triangles>'+''.join(f'<triangle v1="{x}" v2="{y}" v3="{z}"/>' for x,y,z in t)+'</triangles></mesh></object>');bld.append(f'<item objectid="{i}"/>')
 body='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">NeoRamen Nook 36</metadata><resources>'+''.join(items)+'</resources><build>'+''.join(bld)+'</build></model>'
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for k,d in [('[Content_Types].xml',ct),('_rels/.rels',rels),('3D/3dmodel.model',body)]:z.writestr(k,d)
def stl(path,obs):
 with path.open('wb') as f:
  f.write(b'Creative Guild / 36 / mm'.ljust(80,b' ')+struct.pack('<I',sum(len(t) for n,v,t in obs)))
  for n,v,t in obs:
   a=v[np.array(t)];norm=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None];dt=np.dtype([('data','<f4',(12,)),('att','<u2')]);out=np.zeros(len(a),dtype=dt);out['data'][:,:3]=norm;out['data'][:,3:]=a.reshape(-1,9);f.write(out.tobytes())
allnames=[];lines=[]
for file,plan in plans:
 obs=[]
 for idx,x,y in plan:
  n=next(n for n in P if n.split('_')[0]==idx);allnames.append(n);ori,par,ex=guide[n];a=np.array(V[n]);r=rot[ori];v=np.array([a[:,abs(k)-1]*(1 if k>0 else -1) for k in r]).T;v-=v.min(axis=0);t=T[n];stl(ROOT/'parts'/(n+'.stl'),[(n,v,t)]);v=v+[x,y,0];assert v.max()<253,(n,v.max());obs.append((n,v,t));spec[n].update(plate=file,up=ori,origin_mm=[round(float(q),4) for q in a.min(axis=0)]);lines.append([file,n,ori,x,y,*spec[n]['origin_mm'],*spec[n]['size'],len(t),spec[n]['volume'],' '.join(spec[n]['materials'])])
 for (n,a,_),(k,b,_) in itertools.combinations(obs,2):assert np.any(np.maximum(a.min(axis=0),b.min(axis=0))[:2]-np.minimum(a.max(axis=0),b.max(axis=0))[:2]>=3),(n,k)
 mf(ROOT/'plates'/(file+'.3mf'),obs);stl(ROOT/'plates'/(file+'.stl'),obs)
assert sorted(allnames)==sorted(P)
mf(ROOT/'assembly.3mf',[(n,np.array(V[n]),T[n]) for n in P]);(ROOT/'qa'/'geometry.json').write_text(json.dumps(spec,indent=2))
with (ROOT/'PARTS.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow('plate,part,up,bed_x,bed_y,assembly_min_x,assembly_min_y,assembly_min_z,width,depth,height,triangles,solid_mm3,finish'.split(','));w.writerows(lines)
