"""Reopen published paths. Validate scale, arcs, mirrored cuts and path consistency."""
import json,re,struct,math,sys,os,csv
from pathlib import Path
from collections import Counter,defaultdict
from shapely.geometry import LineString,Polygon
from shapely import affinity
import ezdxf,numpy as np,trimesh
from PIL import Image
from xml.etree import ElementTree
D=Path('patterns');m=json.loads((D/'pattern_manifest.json').read_text());P={p['id']:p for p in m['pieces']};E=Path('engineering');E.mkdir(exist_ok=True)
report={};nest=m['nesting'];places=nest['placements'];assert len(places)==sum(p['cut_qty'] for p in P.values())
def cad(path):
    path.read_bytes().decode('ascii');d=ezdxf.readfile(path);assert d.dxfversion=='AC1009' and not d.audit().errors
    pr=defaultdict(list)
    for o in d.modelspace():
        assert o.dxftype()=='POLYLINE';layer=int(o.dxf.layer)
        if layer in [1,8]:assert o.is_closed
        pr[layer].append(np.array([tuple(x)[:2] for x in o.points()]))
    return pr
c=cad(D/'patterns_aama.dxf');assert len(c[1])==len(c[8])==len(places)
report['r12_entities_by_layer']={str(k):len(v) for k,v in c.items()};assert math.isclose(math.dist(c[15][-1][2],c[15][-1][3]),100)
def geo(p,pl):
    a=Polygon(p['cut_poly']);a=affinity.scale(a,xfact=-1,origin='center') if pl['mirrored'] else a
    return affinity.translate(a,pl['x']-a.bounds[0],pl['y']-a.bounds[1])
def plt(path):
    f=path.read_text();assert f.startswith('IN;PA;') and f.endswith('SP0;');r=defaultdict(list)
    for block in f.split('SP')[1:]:
        sp=int(block.split(';')[0]);
        for a,b in re.findall('PU([0-9,-]+);PD([0-9,-]+);PU;',block):r[sp].append(np.array([int(z) for z in (a+','+b).split(',')]).reshape((-1,2))/40.)
    return r
pl=plt(D/'patterns.plt');assert len(pl[1])==len(places)
svg=ElementTree.parse(D/'patterns.svg');assert svg.getroot().attrib['width']=='1600mm';svgcuts=svg.findall('.//{*}g[@id="Layer1"]/{*}path');assert len(svgcuts)==len(places)
polys=[];errs=[];arcs=defaultdict(list);groups=defaultdict(list);sewer=[]
for i,pp in enumerate(places):
    p=P[pp['piece_id']];g=geo(p,pp);assert g.is_valid and Polygon(c[1][i]).is_valid and g.bounds[2]<1600 and g.bounds[0]>=0
    svgpoints=np.fromstring(svgcuts[i].attrib['d'][1:-1].replace(',',' '),sep=' ').reshape((-1,2));assert Polygon(svgpoints).hausdorff_distance(g)<.001
    assert g.hausdorff_distance(Polygon(c[1][i]))<.0001 and np.allclose(pl[1][i][0],pl[1][i][-1]);errs.append(g.hausdorff_distance(Polygon(pl[1][i])))
    polys.append(g);groups[p['fabric']].append(affinity.translate(g,yoff=-nest['by_material'][p['fabric']]['origin_y_mm']))
    if pp['copy']!=1:continue
    bb=p['cut_bbox'];delta=np.array([pp['x']-bb['xmin'],pp['y']-bb['ymin']]);path=np.vstack([c[8][i],c[8][i][:1]])-delta
    assert LineString(path).is_simple and Polygon(path).is_valid
    for sm in p['seam_segments']:
        v=LineString(sm['points']);dist=max(LineString(path).distance(v.interpolate(a,normalized=True)) for a in np.linspace(0,1,101));sewer.append(dist);assert dist<.001,(p['id'],sm['seam_id'],dist)
        arcs[sm['seam_id']].append(v.length)
for material,geos in groups.items():
    paths=cad(D/f'cut_only/{material}.dxf');hp=plt(D/f'cut_only/{material}.plt');assert list(paths)==list(hp)==[1] and len(paths[1])==len(hp[1])==len(geos)
    for j,g in enumerate(geos):
        assert g.hausdorff_distance(Polygon(paths[1][j]))<.0001;errs.append(g.hausdorff_distance(Polygon(hp[1][j])))
smallest=min(a.distance(b) for i,a in enumerate(polys) for b in polys[:i]);assert smallest>4.9 and max(errs)<.019
assert all(len(v)==2 for v in arcs.values());worst=max(abs(x-y) for x,y in arcs.values());assert worst<=.5 and len(arcs)==len(m['seam_pairs'])
report.update(seam_groups=len(arcs),max_delta_mm=worst,max_arc_to_dxf_mm=max(sewer),max_hpgl_offset_mm=max(errs),min_cut_gap_mm=smallest,cut_only_counts={i:len(a) for i,a in groups.items()})
for p in P.values():
    assert .8<=p['distortion']['min_stretch']<=p['distortion']['max_stretch']<=1.25 and p['distortion']['max_angle_deg']<=22
    assert p['min_channel_width_mm']>=15
report['minimum_turn_mm']=min(p['min_channel_width_mm'] for p in P.values())
raw=(D/'patterns_a4_1to1.pdf').read_bytes();assert raw.endswith(b'%%EOF\n');xref=int(raw.split(b'startxref\n')[-1].splitlines()[0]);tab=raw[xref:].splitlines();assert tab[0]==b'xref';n=int(tab[1].split()[1]);assert n==4+2*m['pdf_pages']
for j,line in enumerate(tab[3:n+2],1):assert raw[int(line[:10]):].startswith(('%d 0 obj'%j).encode())
streams=re.findall(rb'<< /Length (\d+) >>\nstream\n(.*?)endstream',raw,re.S);assert len(streams)==raw.count(b'/MediaBox [0 0 595.275591 841.889764]')==m['pdf_pages']
for (size,stream),key in zip(streams,m['tiles']):
    assert len(stream)==int(size) and b'12.00000 11.00000 m 112.00000 11.00000 l' in stream and stream.startswith(b'q 2.83464566929 0 0 2.83464566929') and key['tile'].encode() in stream and b'188 248 re W n' in stream
    assert b'nan' not in stream.lower() and b'np.' not in stream and key['pieces']
report.update(a4_pages=len(streams),bar_length_mm=round(2.83464566929*100*25.4/72,7),overlap_mm=10)
with (D/'seams.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=m['seam_pairs'][0]);w.writeheader();w.writerows(m['seam_pairs'])
if Path('draped.glb').exists():
    g=trimesh.load('draped.glb');report['display_glb_meshes']=len(g.geometry);assert all(np.isfinite(i.vertices).all() for i in g.geometry.values());report['body_extents_XYZ_mm']={}
    for tag in ['A1','B1']:
        points=np.vstack([x.vertices for n,x in g.geometry.items() if n.startswith(tag)]);report['body_extents_XYZ_mm'][tag]=np.ptp(points,axis=0)[[0,2,1]].__mul__(1000).round(2).tolist()
    assert Path('scene.blend').stat().st_size>50000
    for key in ['thumbnail','renders/A_travel','renders/B_shiba','renders/B_reverse','renders/qa_sheet','renders/assembly_guide']:
        im=Image.open(key+'.png');im.verify()
if Path('BOM.csv').exists():
    entries=list(csv.DictReader(open('BOM.csv',encoding='utf-8-sig')));assert all(round(float(i['qty'])*float(i['unit_price_cny']),2)==float(i['subtotal_cny']) for i in entries);report['BOM_CNY']=round(sum(float(i['subtotal_cny']) for i in entries),2)
print(json.dumps(report,indent=2));(E/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
