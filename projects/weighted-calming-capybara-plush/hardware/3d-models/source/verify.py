"""Independent readback from AC1009, HPGL, vector PDF, SVG and GLB."""
import ezdxf,numpy as np,json,re,xml.etree.ElementTree as ET,trimesh,math
from pathlib import Path
from shapely.geometry import Polygon,LineString,Point
from itertools import combinations
from PIL import Image,ImageDraw,ImageFont
O=Path('output');R=O/'patterns';M=json.load(open(R/'pattern_manifest.json'));P=M['pieces'];doc=ezdxf.readfile(R/'patterns_aama.dxf');E=list(doc.modelspace());assert doc.dxfversion=='AC1009' and set(e.dxftype() for e in E)=={'POLYLINE'};assert not doc.audit().errors
A=np.array
layers={k:[np.array([tuple(v)[:2] for v in e.points()]) for e in E if e.dxf.layer==str(k)] for k in [1,8]}
assert all(e.is_closed for e in E if e.dxf.layer in ['1','8']);assert len(layers[1])==len(layers[8])==sum(p['cut_qty'] for p in P)==38
cut=list(map(Polygon,layers[1]));sew=list(map(Polygon,layers[8]));assert all(p.is_valid for p in cut+sew);gap=min(a.distance(b) for a,b in combinations(cut,2));assert gap>=5
sa=[a.exterior.distance(b.exterior) for a,b in zip(cut,sew)];assert np.max(np.abs(A(sa)-7))<.001
walk={};max_error=0;paths={};uncertainty=[]
for pl,points in zip(M['nesting']['placements'],layers[8]):
    pid=pl['piece_id'];p=P[int(pid[1:])-1];b=p['cut_bbox'];r=pl['mirrored'];shift=[pl['x']+(b['xmax'] if r else -b['xmin']),pl['y']-b['ymin']];Q=(points-shift)*[-1 if r else 1,1];assert np.abs(Q-A(p['sew_poly'])).max()<.00001
    path=LineString(np.vstack([Q,Q[0]]));paths.setdefault(pid,[]).append(path)
    for seg in p['seam_segments']:
        # Locate endpoints AND intermediate points on exported net polygon and walk between them.
        k=seg['seam_id'];a=[]
        for pt in seg['points']:
            assert path.distance(Point(pt))<.00001;a.append(path.project(Point(pt)))
        d=abs(np.diff(a));L=np.minimum(d,path.length-d).sum();walk.setdefault(k,[]).append(float(L));uncertainty.append(abs(L-seg['length_mm']))
    if pid in ['P04','P05','P15']:
        u,v=next(x['points'] for x in p['details'] if x['name']=='ZIP 200');L=abs(path.project(Point(u))-path.project(Point(v)));assert abs(L-200)<.00001;walk.setdefault('Z',[]).append(L)
for k,values in walk.items():assert len(values)%2==0,(k,values)
worst=max(max(d)-min(d) for d in walk.values());assert worst<.01 and max(uncertainty)<.01
svg=ET.parse(R/'patterns.svg').getroot();assert svg.attrib['width']==str(M['nesting']['used_width_mm'])+'mm';polys=svg.findall('.//{*}g[@id="Layer1"]/{*}polygon');assert len(polys)==len(cut)
for a,b in zip(polys,layers[1]):assert np.max(abs(np.array([[float(x) for x in s.split(',')] for s in a.attrib['points'].split()])-b))<.0001
def readplt(p):
    raw=p.read_text().replace('\n','');assert raw.startswith('IN;PA;') and raw.endswith('SP0;');segments=[]
    for match in re.finditer(r'PU([\d,]+);((?:PD[\d,]+;)+)PU;',raw[raw.index('SP1;'):]):
        nums=match[1]+','+match[2].replace('PD','').replace(';',',').strip(',');x=np.fromstring(nums,sep=',').reshape(-1,2)/40;assert all(x[0]==x[-1]);segments.append(x[:-1])
    return segments
plot=readplt(R/'patterns.plt');assert len(plot)==38
err=max(np.abs(a-b).max() for a,b in zip(plot,layers[1]));assert err<.01251
for k,row in M['material_markers'].items():
    polys=readplt(R/'cut_only'/(k+'.plt'));assert len(polys)==len(row['placements'])
    for pl,poly in zip(row['placements'],polys):
        src=A(P[int(pl['piece_id'][1:])-1]['cut_poly']);src[:,0]*=-1 if pl['mirrored'] else 1
        assert np.max(abs(poly-(src-src.min(0)+[pl['x'],pl['y']])))<.01251
    assert min(Polygon(a).distance(Polygon(b)) for a,b in combinations(polys,2))>5.9
pdf=(R/'patterns_a4_1to1.pdf').read_bytes();xref=int(pdf.split(b'startxref\n')[-1].splitlines()[0]);assert pdf[xref:xref+4]==b'xref';
for j,x in enumerate(pdf[xref:].splitlines()[3:3+3+M['pdf_pages']*2],1):assert pdf[int(x[:10]):].startswith(f'{j} 0 obj'.encode())
sheets=re.findall(rb'\nstream\n(.*?)endstream',pdf,re.S);boxes=re.findall(rb'/MediaBox \[0 0 (\S+) (\S+)\]',pdf);assert len(sheets)==len(boxes)==M['pdf_pages'];bars=[]
for i,(s,box) in enumerate(zip(sheets,boxes),1):
    mm=float(s.split()[1])*25.4/72;assert np.allclose(A(box,dtype=float)*25.4/72,[210,297]);assert b'14 13 m 114 13 l S' in s;bars.append(100*mm);assert abs(100*mm-100)<1e-6
    if i<=12:assert (b'15 69 m 195 69 l' if i%2 else b'15 227 m 195 227 l') in s
    # Inspect the emitted vector paths directly (subset used by the project, not a general PDF interpreter).
    if i in [3,5,9,13,14,15,16,18]:
        img=Image.new('RGB',(840,1188),'white');d=ImageDraw.Draw(img)
        for ln in s.decode().splitlines():
            if ' w ' not in ln or ' d ' not in ln:continue
            color=tuple(round(255*float(x)) for x in ln.split()[2:5]);z=ln.split(' d ')[-1];q=[(float(x)*4,1188-float(y)*4) for x,y in re.findall(r'([-\d.]+) ([-\d.]+) [ml]',z)];
            if 'h S' in ln:q+=[q[0]]
            if q:d.line(q,fill=color,width=max(1,round(4*float(ln.split()[0]))))
        img.crop((0,88,840,1104)).save('work/linecheck%02d.png'%i)
scene=trimesh.load(O/'draped.glb');shell=trimesh.load(O/'model_inflated.glb').to_geometry();assert shell.is_watertight and np.isfinite(scene.bounds).all();nominal=A([400,220,180]);body=np.ptp(np.vstack([g.bounds for k,g in scene.geometry.items() if not k.startswith(('Y |','L |'))]),axis=0)[[2,0,1]]*1000
report=dict(dxf_version=doc.dxfversion,entity_count=len(E),entity_types=sorted(set(e.dxftype() for e in E)),cut_count=len(cut),nest_min_gap_mm=gap,allowance_mm=[min(sa),max(sa)],seam_walk_mm=walk,worst_exported_delta_mm=worst,max_plt_axis_rounding_mm=float(err),pdf_pages=len(bars),pdf_bar_mm=bars[0],glb_body_LWH_mm=body.tolist(),glb_all_LWH_mm=(scene.extents[[2,0,1]]*1000).tolist(),body_pct=((body/nominal-1)*100).tolist(),minimum_real_turn_chord_mm=min(p['turning_slot']['width_mm'] for p in P if p['turning_slot']))
(O/'engineering/readback.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='seam_walk_mm'})
