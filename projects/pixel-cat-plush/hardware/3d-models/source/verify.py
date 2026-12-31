from pathlib import Path
import re,json,ezdxf,trimesh,sys
from shapely.geometry import LineString,Polygon
from xml.etree import ElementTree as ET
from collections import Counter
D=Path(sys.argv[1]);P=D/'patterns';M=json.loads((P/'pattern_manifest.json').read_text());stats={}
def testcad(path,count):
 d=ezdxf.readfile(path);assert d.dxfversion=='AC1009' and not d.audit().has_errors
 ls=list(d.modelspace());assert all(e.dxftype()=='POLYLINE' for e in ls);c=[e for e in ls if e.dxf.layer=='1'];assert len(c)==count and all(e.is_closed for e in c)
 g=[Polygon([(p.x,p.y)for p in e.points()])for e in c];assert all(t.is_valid and t.area>200 for t in g)
 dist=min([t.distance(f) for i,t in enumerate(g) for f in g[:i]] or [100]);assert dist>4
 stats[path.stem]=dict(cut_count=len(c),entities=len(ls),min_gap_mm=round(dist,3) if count>1 else None)
 if count==17:
  sew=[Polygon([(p.x,p.y) for p in e.points()]) for e in ls if e.dxf.layer=='8' and e.is_closed];assert len(sew)==14
  for t,s in zip(g,sew):assert t.hausdorff_distance(s.buffer(7,join_style=2,mitre_limit=2))<1e-4
  assert abs(sum(t.area for t in g)-sum(p['cut_area_mm2']*p['cut_qty'] for p in M['pieces']))<1
  assert max(abs(a.length-b.length)for a,b in [(sew[12],sew[13])])<1e-5
  for e in ls:
   if e.dxf.layer=='7' and len(e.vertices)==2:assert e.vertices[0].dxf.location.y>e.vertices[1].dxf.location.y
 paths=path.with_suffix('.plt') if count!=17 else P/'patterns.plt';txt=paths.read_text();cur=None;plt=[]
 for s in txt.splitlines():
  if s.startswith('SP'):cur=int(s[2:-1])
  if cur==1 and s.startswith('PU'):
   v=list(map(int,re.findall(r'-?\d+',s)));xy=list(zip(v[::2],v[1::2]));assert xy[0]==xy[-1];plt.append(Polygon([(x/40,y/40)for x,y in xy]))
 assert len(plt)==count;dev=max(a.hausdorff_distance(b) for a,b in zip(g,plt));assert dev<.018;stats[path.stem]['PLT_max_mm']=round(dev,5);return g
g=testcad(P/'patterns_aama.dxf',17)
for name,count in [('orange',14),('white',1),('black',2)]:testcad(P/'cut_only'/f'{name}.dxf',count)
bl=ezdxf.readfile(P/'cad_blocks.dxf');assert len(bl.modelspace().query('INSERT'))==17 and not bl.audit().has_errors
svg=ET.parse(P/'patterns.svg').getroot();v=list(svg.find("{*}g[@id='layer1']"));assert len(v)==17
for a,q in zip(g,v):assert a.hausdorff_distance(Polygon([(float(x),278-float(y))for x,y in re.findall(r'([-.\d]+),([-.\d]+)',q.get('points'))]))<.001
pdf=(P/'patterns_a4_1to1.pdf').read_bytes();boxes=re.findall(rb'/MediaBox \[ 0 0 ([\d.]+) ([\d.]+) \]',pdf);assert len(boxes)==5 and all(abs(float(a)*25.4/72-210)<.001 and abs(float(b)*25.4/72-297)<.001 for a,b in boxes)
assert pdf.count(b'31.181102 31.181102 m\n314.645669 31.181102 l')==5
layout=M['print_layout'];assert Counter(item[0]for page in layout for item in page)==Counter({i+1:p['cut_qty']for i,p in enumerate(M['pieces'])})
for page in layout:
 boxes=[]
 for i,n,a,b,*r in page:
  j=M['pieces'][i-1]['cut_bbox'];w,h=j['w'],j['h'];w,h=(h,w) if r else (w,h);assert a>=10 and b>=17 and a+w<=200 and b+h<=274
  z=Polygon([(a,b),(a+w,b),(a+w,b+h),(a,b+h)]);assert all(z.distance(y)>2 for y in boxes);boxes.append(z)
assert len(M['seam_pairs'])==16
for p in M['seam_pairs']:
 paths=[LineString(seg['points'])for item in M['pieces'] for seg in item['seam_segments']if seg['seam_id']==p['seam_id']];assert len(paths)==2 and abs(paths[0].length-paths[1].length)<.005
for i in [6,7,8,9,10]:
 p=M['pieces'][i];opening=p['turning_slot']['length_mm']/(2 if i<9 else 1);assert opening>=22
for glb in ['design','model_inflated']:
 dims=trimesh.load(D/(glb+'.glb')).extents[[0,2,1]]*1000;stats[glb]=dims.round(3).tolist()
assert abs(stats['design'][2]-200)<.01
stats.update(ABF_panels=6,pairs=16,pages_A4=5,scales_100mm=5,allowance_verified_mm=7,overlaps=0,svg_contours=17,units='mm',physical_prototype=False);print(stats);(D/'verification.json').write_text(json.dumps(stats,indent=2))
