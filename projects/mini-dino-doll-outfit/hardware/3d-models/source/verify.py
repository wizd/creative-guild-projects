"""Independent checks on the exported CG09 millimetre file set. MIT."""
import sys,re,json,math,ezdxf
import numpy as np
import xml.etree.ElementTree as ET
from pathlib import Path
from shapely.geometry import Polygon,LineString
R=Path(sys.argv[1] if len(sys.argv)>1 else 'patterns')
m=json.loads((R/'pattern_manifest.json').read_text());p={x['id']:x for x in m['pieces']};layout=m['nesting']['placements'];N=len(layout);assert N==24
D=ezdxf.readfile(R/'patterns_aama.dxf');assert D.dxfversion=='AC1009' and not D.audit().errors
es=list(D.modelspace());assert all(x.dxftype()=='POLYLINE' for x in es)
layer=lambda k:[x for x in es if x.dxf.layer==str(k)]
def pts(e):return np.array([list(x)[:2] for x in e.points()])
assert all(z.is_closed for z in layer(1)+layer(8));assert len(layer(1))==len(layer(8))==N and len(layer(7))==N*2
assert all(pts(e)[0,1]>pts(e)[1,1] for e in layer(7)[::2]);cuts=[Polygon(pts(x)) for x in layer(1)];sews=[Polygon(pts(x)) for x in layer(8)]
assert all(x.is_valid and y.is_valid and x.contains(y) for x,y in zip(cuts,sews));gap=min(x.distance(y) for j,x in enumerate(cuts) for y in cuts[:j]);assert gap>=4.99
assert len(layer(4))==sum(len(x['notches'])*x['cut_qty'] for x in p.values())
for z in layer(4):
 s=LineString(pts(z));assert 1.799<s.length<1.801 and min(a.boundary.distance(s) for a in cuts)<.00005 and min(a.boundary.distance(s) for a in sews)>3.19
for q,cut,sew in zip(layout,cuts,sews):
 part=p[q['piece_id']];bb=part['cut_bbox']
 for geom,key in [(cut,'cut_poly'),(sew,'sew_poly')]:
  A=np.array(part[key]);A[:,0]=q['x']+(bb['xmax']-A[:,0] if q['mirrored'] else A[:,0]-bb['xmin']);A[:,1]+=q['y']-bb['ymin'];assert np.max(abs(np.array(geom.exterior.coords)[:-1]-A))<.00001
pairs=[]
for entry in m['seam_pairs']:
 a,b=[LineString(entry[n]) for n in ['path_a','path_b']];i,j=entry['piece_a'],entry['piece_b']
 for k,s in [(i,a),(j,b)]:
  if entry['seam_id']=='17' and k=='B':
   half=LineString(next(z for z in p['B']['seam_segments'] if z['seam_id']=='17')['points'])
   assert Polygon(p['B']['sew_poly']).boundary.buffer(.0001).covers(half) and abs(s.length-2*half.length)<1e-5
   continue
  assert Polygon(p[k]['sew_poly']).boundary.buffer(.0001).covers(s),(entry['seam_id'],k)
 pairs.append(abs(a.length-b.length))
assert len(pairs)==22 and max(pairs)<.5
svg=ET.parse(R/'patterns.svg');shapes=svg.findall('.//{*}g[@id="L1"]/{*}polygon');assert len(shapes)==N
# Both writers round to 5 places. Allow one last place per XY axis.
for a,b in zip(cuts,shapes):assert a.equals_exact(Polygon([list(map(float,x.split(','))) for x in b.attrib['points'].split()]),.000015)
def hp(file,ids):
 cmd=(R/file).read_text().split('SP1;')[1].split('SP')[0];v=[np.array(list(map(int,re.findall(r'-?\d+',item)))).reshape(-1,2)/40 for item in cmd.split('PU;') if 'PD' in item];t=[a for a,b in zip(cuts,layout) if b['piece_id'] in ids];assert len(v)==len(t)
 offset=np.min(np.vstack([a.exterior.coords for a in t]),axis=0)-5 if len(t)!=N else np.zeros(2)
 for a,b in zip(t,v):
  assert np.all(b[0]==b[-1]) and Polygon(b).is_valid and np.max(abs(np.array(a.exterior.coords)-b-offset))<.01252
 return len(t)
counts=[hp('patterns.plt','ABCDEFG'),hp('mint_cut.plt','ABCDEF'),hp('honey_cut.plt','G')]
pdf=(R/'patterns_a4_1to1.pdf').read_bytes();media=re.findall(rb'/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]',pdf);assert len(media)==4 and all(max(abs(float(x)*25.4/72-210),abs(float(y)*25.4/72-297))<.001 for x,y in media)
bar=re.findall(rb'(36\.850394) 42\.519685 m\s+([\d.]+) 42\.519685 l',pdf);assert len(bar)==4 and all(abs((float(y)-float(x))*25.4/72-100)<.0001 for x,y in bar)
s=dict(r12=D.dxfversion,entities=len(es),closed_cut=len(cuts),closed_sew=len(sews),notches=len(layer(4)),arrows=len(layer(7))//2,seam_pairs=len(pairs),max_difference_mm=round(max(pairs),7),minimum_spacing_mm=round(gap,3),hpgl_counts=counts,svg_count=len(shapes),A4_pages=len(media),rulers_100mm=len(bar),passed=True)
print(json.dumps(s,indent=2));(R/'verification.json').write_text(json.dumps(s,indent=2)+'\n')
