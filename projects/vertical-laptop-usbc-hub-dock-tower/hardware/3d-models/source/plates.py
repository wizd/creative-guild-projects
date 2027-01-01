# SPDX-License-Identifier: MIT
# DeskHub plate layout. Runs in build.py namespace.
import xml.etree.ElementTree as ET
from collections import defaultdict

def meshdata(ob):
 ob.data.calc_loop_triangles();return np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices],dtype=np.float64),np.array([tuple(t.vertices) for t in ob.data.loop_triangles],dtype=np.int32)
def volume(v,f):
 p,q,r=(v[f[:,i]]-v[0] for i in range(3));return np.einsum('ij,ij->',p,np.cross(q,r))/6

def saveplate(plate,pack):
 ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';model=ET.Element('model',{'unit':'millimeter','xmlns':ns,'xml:lang':'en-US'});ET.SubElement(model,'metadata',name='Title').text='DeskHub Tower / '+plate;res=ET.SubElement(model,'resources');build=ET.SubElement(model,'build');fout=O/'plates'/plate
 with open(fout.with_suffix('.stl'),'wb') as fh:
  fh.write(b'DeskHub Tower   |   mm   |   MIT'.ljust(80,b' '));fh.write(struct.pack('<I',sum(len(f) for _,v,f in pack)))
  for idx,(n,v,f) in enumerate(pack,1):
   ob=ET.SubElement(res,'object',id=str(idx),name=n,type='model');me=ET.SubElement(ob,'mesh');ve=ET.SubElement(me,'vertices');fa=ET.SubElement(me,'triangles')
   for x,y,z in v:ET.SubElement(ve,'vertex',x=str(float(x)),y=str(float(y)),z=str(float(z)))
   for a,b,c in f:ET.SubElement(fa,'triangle',v1=str(a),v2=str(b),v3=str(c))
   ET.SubElement(build,'item',objectid=str(idx))
   p=v[f].astype(float);norm=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
   dt=np.dtype([('n','<f4',3),('xyz','<f4',(3,3)),('pad','<u2')]);buff=np.zeros(len(f),dtype=dt);buff['n']=norm;buff['xyz']=p;fh.write(buff.tobytes())
 with zipfile.ZipFile(fout.with_suffix('.3mf'),'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
  z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))

def layout():
 packs=defaultdict(list);stats=[];rects=defaultdict(list);ii=0
 for n,(plate,ori) in parts.items():
  o=bpy.data.objects[n];v,f=meshdata(o);vol=volume(v,f);assert vol>0,n
  d=np.ptp(v,axis=0);b=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True);bad=[(i,j) for i,j in b.overlap(b) if i<j and not set(f[i]).intersection(f[j])]
  bm=bmesh.new();bm.from_mesh(o.data);nm=sum(not e.is_manifold for e in bm.edges);bm.free()
  print('mesh',n,len(f),round(vol,1),'open',nm,'hits',len(bad),bad[:3],flush=True)
  if ori=='GRIP':v=v@np.array(Matrix.Rotation(a,3,'X')).T
  if ori in ('GRIP','FACE') or n.startswith('C'):
   v=v[:,[0,2,1]];v[:,2]*=-1
   if n.startswith('C3'):v[:,[1,2]]*=-1
  v-=v.min(axis=0);w,h,t=v.max(axis=0)
  if plate.startswith('01'):x,y=17,(4.5 if n.startswith('A1') else 128)
  elif n.startswith('B'):x,y=(36,74) if n.startswith('B1') else (104,118)
  elif n.startswith('C'):x,y=110-w/2,{'C1':22,'C2':73,'C3':144}[n[:2]]
  elif n.startswith('T1'):x,y=(70 if n.endswith('L') else 92),30
  elif n.startswith('T2'):x,y=112+ii*19,28;ii+=1
  else:
   jj=sum(nm.startswith('T3') for nm,_,_ in packs[plate]);x,y=40+jj*18,78
  assert 0<=x<x+w<=220 and 0<=y<y+h<=220,(n,x,y,w,h)
  for x0,y0,x1,y1 in rects[plate]:assert x>=x1+3 or y>=y1+3 or x+w<=x0-3 or y+h<=y0-3,n
  rects[plate].append((x,y,x+w,y+h));v+=np.array([x,y,0]);v=v.astype(np.float32)
  packs[plate].append((n,v,f));stats.append([plate,n,o.data.materials[0].name,*np.round(d,3),len(f),round(vol/1000,4),round(x,3),round(y,3),round(t,3)])
 for key,pack in packs.items():saveplate(key,pack)
 with open(O/'checks'/'print.csv','w',encoding='utf-8-sig') as fh:csv.writer(fh).writerows([['plate','part','material','X_mm','Y_mm','Z_mm','triangles','solid_cm3','bed_x','bed_y','print_height']]+stats)
bpy.context.view_layer.update();layout()
