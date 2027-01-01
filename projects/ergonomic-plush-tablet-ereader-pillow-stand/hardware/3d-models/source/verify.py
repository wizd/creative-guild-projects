"""Read back manufactured geometry. No load or empirical fabric data are inferred."""
from pathlib import Path
import sys,re,zlib,json,math,struct,xml.etree.ElementTree as etree,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import numpy as np,ezdxf,trimesh
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import nearest_points
p=Path('patterns');qa=Path('qa');d=json.loads((p/'pattern_manifest.json').read_text());pieces={i['id']:i for i in d['pieces']};doc=ezdxf.readfile(p/'patterns_aama.dxf');assert doc.dxfversion=='AC1009';assert not doc.audit().errors
layers=collections.defaultdict(list)
for e in doc.modelspace():
 assert e.dxftype()=='POLYLINE'
 if e.dxf.layer in ('1','8'):assert e.is_closed
 layers[int(e.dxf.layer)].append(np.array([v.dxf.location[:2] if isinstance(v.dxf.location,tuple) else list(v.dxf.location)[:2] for v in e.vertices]))
pl=d['nesting']['placements'];assert len(layers[1])==len(layers[8])==len(pl)==17
out=dict(dxf=doc.dxfversion,layer_counts={k:len(v) for k,v in layers.items()});lens=collections.defaultdict(list);extra=[];clear=[];polys=[]
for k,slot in enumerate(pl):
 pid=slot['piece_id'];a=pieces[pid];bb=a['cut_bbox'];off=[slot['x']-bb['xmin'],slot['y']-bb['ymin']];sew=Polygon(layers[8][k]);cut=Polygon(layers[1][k]);assert sew.is_valid and cut.is_valid and cut.contains(sew);assert cut.hausdorff_distance(Polygon(np.array(a['cut_poly'])+off))<.001
 assert abs(cut.boundary.distance(sew.boundary)-8)<.0001
 clear.extend(cut.distance(other) for other in polys);polys.append(cut)
 for seg in a['seam_segments']:
  xy=np.array(seg['points'])+off;points=[nearest_points(Point(t),sew.boundary)[1] for t in xy];assert all(Point(q).distance(t)<.001 for q,t in zip(xy,points));lens[seg['seam_id']].append(LineString(points).length)
 for mk in a['marks']:
  if mk['kind'] not in ['rail','patch']:continue
  ln=LineString(np.array(mk['points'])+off);assert any(ln.hausdorff_distance(LineString(t))<.001 for t in layers[11]);v=np.array(ln.coords);target=[240] if mk['kind']=='rail' else ([70,76,70] if v[0,1]-off[1]>60 else [33,46,33]);extra.extend(abs(float(t)-l) for t,l in zip(np.linalg.norm(np.diff(v,axis=0),axis=1),target))
assert len(lens)==19 and all(len(v)==2 for v in lens.values()) and len(extra)==18
out['seam_pairs_mm']={k:[round(x,5) for x in v] for k,v in lens.items()};out['seam_delta_max_mm']=round(max(abs(x-y) for x,y in lens.values()),6);out['attached_edges']=len(extra);out['attachment_delta_max_mm']=round(max(extra),6);out['min_gap_mm']=round(min(clear),4);assert min(clear)>2 and out['seam_delta_max_mm']<=.5 and max(extra)<.5
errs=[]
for fam in 'VKL':
 text=(p/f'cut_{fam}.plt').read_text();lst=re.findall(r'PU([0-9,]+);PD([0-9,]+);',text);select=[i for i,plc in enumerate(pl) if plc['fabric']==fam];assert len(lst)==len(select)
 for (u,v),ix in zip(lst,select):
  poly=np.array([int(x)/40 for x in (u+','+v).split(',')]).reshape(-1,2)+[0,d['stock'][fam]['offset_y']];assert np.array_equal(poly[0],poly[-1]);errs.append(Polygon(poly).hausdorff_distance(polys[ix]))
assert max(errs)<.02;out['plt_max_quantization_mm']=round(max(errs),5)
svg=etree.parse(p/'patterns.svg').getroot();assert svg.get('width')=='1600mm';contours=[list(e)[0] for e in svg];assert len(contours)==17
for c,ref in zip(contours,polys):
 pts=np.fromstring(c.get('points').replace(',',' '),sep=' ').reshape(-1,2);pts[:,1]=1050-pts[:,1];assert Polygon(pts).hausdorff_distance(ref)<.001
pdf=(p/'patterns_a4_1to1.pdf').read_bytes();boxes=re.findall(rb'MediaBox\s*\[\s*0 0 ([0-9.]+) ([0-9.]+)',pdf);assert len(boxes)==20 and all(np.allclose(np.array(x,float)*25.4/72,[210,297]) for x in boxes)
bars=[]
for buf in re.findall(rb'stream\n(.*?)\nendstream',pdf,re.S):
 try:s=zlib.decompress(buf)
 except zlib.error:continue
 for group in re.findall(rb'([0-9.]+) ([0-9.]+) m\s+([0-9.]+) ([0-9.]+) l',s):
  x,y,u,v=np.array(group,float)*25.4/72
  if abs(x-13)<.01 and abs(y-14)<.01 and abs(u-113)<.01 and abs(v-14)<.01:bars.append(u-x)
assert len(bars)==20;out['a4_sheets']=len(boxes);out['calibration_bars_mm']=[round(x,5) for x in bars]
s=[D,F,H];out['positions']=[]
for i,angle in enumerate(alpha):
 b=s[(i+1)%3];l=s[i-1];t=2*atan(r/(b-inset));a=radians(angle)-t
 lip_y=23*cos(a)-r*sin(a);front_z=b*sin(t);foot_y=23*cos(t)-r*sin(t);rear_y=b*cos(t)
 assert abs(degrees(a)-angles[i])<1e-7
 out['positions'].append(dict(corner='ABC'[i],angle=round(degrees(a),4),interior=round(angle,5),lift=round(degrees(t),5),base=round(b,4),face=round(l,4),depth=round(rear_y-min(lip_y-r,0),3),height=round(front_z+l*sin(a),3),front_support_y=round(foot_y,3),rear_support_y=round(rear_y,3),compressed_2mm_angle=round(angle-degrees(2*atan((r-1)/(b-inset))),3)))
# Scale correction for CLI's millimetre-valued raw GLB. Preserve the unsmoothed simulation vertices.
if (W/'sim/model_inflated.glb').exists():
 sim=trimesh.load(W/'sim/model_inflated.glb').to_geometry();sim.merge_vertices();assert sim.is_volume;sim.apply_scale(.001);sim.export('model_inflated.glb')
 stats=json.loads((W/'sim/sim_report.json').read_text());stats['glb']='model_inflated.glb';(qa/'sim_report.json').write_text(json.dumps(stats,indent=2)+'\n')
if Path('model.glb').exists():
 for name in ['model','model_inflated']:
  scene=trimesh.load(name+'.glb',force='scene');out[name+'_xyz_mm']=np.round(scene.extents[[0,2,1]]*1000,3).tolist();assert .27<scene.extents[0]<.32
 out['sim_volume_l']=round(scene.volume*1000,4)
(qa/'geometry.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=1))
