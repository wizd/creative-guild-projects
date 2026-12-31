import numpy as np, json, struct, re, zlib, ezdxf, trimesh
from pathlib import Path
from shapely.geometry import Polygon,LineString,Point
from itertools import combinations
from xml.etree import ElementTree as ET
W=Path('work');O=Path('output');R=O/'renders';D=O/'patterns';M=json.loads((D/'pattern_manifest.json').read_text());P=M['pieces'];q=json.loads((W/'check_report.json').read_text());assert q['ok'] and not q['warnings']
for name,out in [('sim','model_inflated.glb'),('sim_firm','model_firm.glb')]:
    raw=(W/name/'model_inflated.glb').read_bytes();n=struct.unpack('<I',raw[12:16])[0];s=json.loads(raw[20:20+n]);s['nodes'][0]['scale']=[.001]*3;js=json.dumps(s,separators=(',',':')).encode();js+=b' '*(-len(js)%4);dest=O/out if name=='sim' else W/out;dest.write_bytes(raw[:8]+struct.pack('<II',len(raw)-n+len(js),len(js))+raw[16:20]+js+raw[20+n:]);g=trimesh.load(dest);r=json.loads((W/name/'sim_report.json').read_text());assert np.allclose(g.extents[[0,2,1]]*1000,r['inflated_dims_mm'],atol=.1);r['glb']='../model_inflated.glb' if name=='sim' else None
    if name=='sim':q['sim_summary']=r
    else:q['comparison_only']=r
print('Model units OK');qa=[]
for stem,cnt in [('patterns',12),('A_pink',6),('B_violet',6)]:
    doc=ezdxf.readfile(D/(stem+('_aama' if cnt==12 else '')+'.dxf'));assert doc.dxfversion=='AC1009';ms=list(doc.modelspace());assert set(e.dxftype() for e in ms)=={'POLYLINE'};assert not doc.audit().errors
    cut=[e for e in ms if e.dxf.layer=='1'];sew=[e for e in ms if e.dxf.layer=='8'];assert len(cut)==cnt==len(sew) and all(e.is_closed for e in cut+sew)
    polys=[Polygon([list(t)[:2] for t in e.points()]) for e in cut];seams=[Polygon([list(t)[:2] for t in e.points()]) for e in sew];assert all(p.is_valid for p in polys+seams);gap=min(p.distance(y) for p,y in combinations(polys,2));assert gap>5.9
    plt=(D/(stem+'.plt')).read_text();traces=re.findall(r'PU(\d+,\d+);PD([\d,]+);PU;',plt);assert len(traces)==cnt;diff=0;allow=[];segments={}
    for j,(start,body) in enumerate(traces):
        b=np.fromstring(start+','+body,sep=',').reshape((-1,2))/40;assert np.allclose(b[0],b[-1]);diff=max(diff,np.linalg.norm(b-np.asarray(polys[j].exterior.coords),axis=1).max());assert polys[j].contains(seams[j]);allow.append(polys[j].boundary.distance(seams[j].boundary));assert abs(allow[-1]-7)<.001
        if cnt==12:
            for seg in P[j]['seam_segments']:
                a=np.array(seg['points']);offset=np.asarray(seams[j].exterior.coords)[0]-P[j]['sew_poly'][0];actual=np.array(seams[j].exterior.coords);v=a+offset;assert max(Point(vv).distance(seams[j].boundary) for vv in v)<.001
                for k,x in enumerate(v):
                    distances=np.linalg.norm(actual-x,axis=1);ind=distances.argmin();v[k]=actual[ind] if distances[ind]<.001 else seams[j].boundary.interpolate(seams[j].boundary.project(Point(x))).coords[0]
                segments.setdefault(seg['seam_id'],[]).append(LineString(v).length)
    assert diff<.0185;row={'layout':stem,'contours':cnt,'min_gap_mm':round(gap,4),'min_allowance_mm':round(min(allow),5),'max_plt_vertex_difference_mm':round(float(diff),5)}
    if cnt==12:
        assert len(segments)==26 and all(len(l)==2 for l in segments.values());row['max_remeasured_dxf_pair_error_mm']=round(max(abs(x-y) for x,y in segments.values()),6);assert row['max_remeasured_dxf_pair_error_mm']<=.5
    qa.append(row)
svg=ET.parse(D/'patterns.svg');assert len(svg.findall('.//*[@class="L1"]'))==12
pdf=(D/'patterns_a4_1to1.pdf').read_bytes();sheets=re.findall(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',pdf);assert len(sheets)==12;assert all(np.allclose(sorted([float(a)*25.4/72,float(b)*25.4/72]),[210,297]) for a,b in sheets)
bars=[]
for stream in re.findall(rb'\bstream\r?\n(.*?)\r?\nendstream',pdf,re.S):
    try: data=zlib.decompress(stream)
    except zlib.error:continue
    for x,y,v,t in re.findall(rb'([\d.]+) ([\d.]+) m\s+([\d.]+) ([\d.]+) l\s+S',data):
        if y==t and abs(float(v)-float(x)-100*72/25.4)<.001:bars.append((float(v)-float(x))*25.4/72)
print(qa,sheets,len(bars));assert len(bars)==12
q['independent_readback']=qa;q['A4_pages_verified']=len(sheets);q['100mm_vector_bars_verified']=len(bars);(R/'checks.json').write_text(json.dumps(q,ensure_ascii=False,indent=2))
