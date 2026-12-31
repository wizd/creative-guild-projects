# Execute from Blender via export.py. Nominal print bodies omit studio bevels.
from pathlib import Path
import bpy,os,sys,json,math,struct,zipfile,csv,collections
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update()
D=Path(__file__).resolve().parent;OUT=D.parent;W=OUT.parent/'work';W.mkdir(exist_ok=True)
M=.001;ah=None;plate=7;layer=0;CC=sc.collection;objs=[];mats={m.name:m for m in bpy.data.materials}
from math import *
from mathutils.geometry import delaunay_2d_cdt
import bmesh
src=(D/'build.py').read_text();exec(src[src.index('def polar('):src.index('def teeth(')])
length=bpy.data.objects['42_Flex_INSTALLED']['straight_length_mm'];pipe('42_Flex_blank',1.75,0,0,length,'Ink',bev=0,n=64)
plate=8
slab('fit_test',hull(circ(15,15,15)+circ(4,80,4)+circ(4,80,26)),[circ(11.125,15,15)]+[circ(r,x,y,n=56) for x,y,r in [(36,9,3.125),(48,9,3.25),(60,9,4.125),(74,9,5.25),(36,21,1.29),(46,21,1.75),(56,21,1.875),(66,21,2),(76,21,4)]],0,7,'Ink',bev=0)
parts=collections.defaultdict(list);report=[];tri_sum=0
for o in sorted([o for o in sc.objects if o.type=='MESH' and o.name!='Backdrop'],key=lambda x:x.name):
 me=o.data;me.calc_loop_triangles();v=np.array([list(v.co) for v in me.vertices])*1000;f=np.array([tuple(t.vertices) for t in me.loop_triangles],dtype=np.int32);dims=np.ptp(v,axis=0);p=o['plate'];mat='+'.join(m.name for m in me.materials)
 if o.get('equator_down',0)<0:v*=np.array([1,-1,-1])
 if o.get('lay_flat',False):v=v[:,[0,2,1]]*[1,1,-1]
 if o.name=='42_Flex_blank':v=v[:,[2,1,0]]*[1,1,-1]
 if o.name.startswith(('04_','09_','47_')):v*=np.array([1,-1,-1]) if o.name.startswith('09_') else np.array([1,1,1])
 v=np.round(v-v.min(axis=0),5);v=np.where(abs(v)<1e-5,0,v);dx,dy,dz=np.ptp(v,axis=0);tr=v[f];cross=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]);volume=np.einsum('ij,ij->',tr[:,0],cross)/6;size=np.linalg.norm(cross,axis=1);assert min(size)>1e-7 and volume>0,o.name
 edge=collections.Counter((int(a),int(b)) for a,b,c in []);
 for a,b,c in f:edge.update(((a,b),(b,c),(c,a)))
 assert all(val==1 and edge[b,a]==1 for (a,b),val in edge.items()),o.name
 tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True);ix=[(i,j) for i,j in tree.overlap(tree) if i<j and set(f[i]).isdisjoint(f[j])];assert not ix,(o.name,len(ix))
 report.append([o.name,p or 'REF',len(v),len(f),*np.round(dims,3),round(volume/1000,4),mat,0,0]);
 if not p:continue
 tri_sum+=len(f);norm=cross/size[:,None];body=np.zeros(len(f),dtype=[('n','<f4',3),('t','<f4',(3,3)),('attr','<u2')]);body['n']=norm;body['t']=tr
 path=(OUT/'stl'/(o.name+'.stl')) if p!=8 else OUT/'fit_test.stl';path.write_bytes(struct.pack('<80sI',('HelioOrrery | MIT | mm | '+o.name).encode(),len(f))+body.tobytes());parts[p].append((o.name,v,f,dx,dy))
with (OUT/'parts.csv').open('w',newline='') as fh:
 w=csv.writer(fh);w.writerow('id,plate,vertices,triangles,local_x_mm,local_y_mm,local_z_mm,solid_cm3,finish,bad_edges,self_crossings'.split(','));w.writerows(report)
for p,arr in parts.items():
 files=[];items=[];x=y=0;height=0;boxes=[];arr.sort(key=lambda item:-item[4]);
 for j,(name,v,f,dx,dy) in enumerate(arr,1):
  if x+dx>246:x=0;y+=height+5;height=0
  assert y+dy<=246,(p,name,y,dy);height=max(height,dy);boxes.append((j,x,y,dx,dy));x+=dx+5
  vert=''.join('<vertex x="%.5f" y="%.5f" z="%.5f"/>'%tuple(t) for t in v);faces=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(t) for t in f)
  files.append(f'<object id="{j}" type="model" name="{name}"><mesh><vertices>{vert}</vertices><triangles>{faces}</triangles></mesh></object>')
 ox=128-max(i[1]+i[3] for i in boxes)/2;oy=128-max(i[2]+i[4] for i in boxes)/2
 for j,x,y,dx,dy in boxes:items.append(f'<item objectid="{j}" transform="1 0 0 0 1 0 0 0 1 {ox+x:.5f} {oy+y:.5f} 0"/>')
 doc='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">HelioOrrery %02d</metadata><resources>%s</resources><build>%s</build></model>'%(p,''.join(files),''.join(items))
 with zipfile.ZipFile(OUT/'plates'/('%02d_'%p+['','plinth','crank','annual','ecliptic','train','sun','TPU','coupon'][p]+'.3mf'),'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>');z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',doc)
 print('Plate',p,len(arr),round(256-ox*2,2),round(256-oy*2,2))
print('Nominal triangles',tri_sum,'spindle length',length)
