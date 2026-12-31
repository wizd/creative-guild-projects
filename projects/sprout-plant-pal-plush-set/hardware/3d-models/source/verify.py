"""Recheck physical exports, including A4 rulers, geometry, elastic reach and glTF scene units."""
import json,re,math,struct,csv
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np,ezdxf,trimesh
from PIL import Image
from shapely.geometry import Polygon,LineString
from itertools import combinations
O=Path(__file__).resolve().parent.parent;P=O/'patterns';W=Path('work');S=O/'source'
read=lambda f:json.loads(f.read_text())
def put(f,x):f.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def glb(file):
    b=file.read_bytes();assert b[:4]==b'glTF' and len(b)==struct.unpack_from('<I',b,8)[0];n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[20+n:]
# CLI sim writes coordinates as mm. Preserve mesh buffers, set the GLB node scale to convert to metres.
if (W/'sim/model_inflated.glb').exists():
    j,raw=glb(W/'sim/model_inflated.glb');assert len(j['nodes'])==1 and 'scale' not in j['nodes'][0];j['nodes'][0]['scale']=[.001]*3
    hdr=json.dumps(j,ensure_ascii=True,separators=(',',':')).encode();hdr+=b' '*(-len(hdr)%4);(O/'model_inflated.glb').write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(hdr)+len(raw)+20,len(hdr),b'JSON')+hdr+raw)
    sr=read(W/'sim/sim_report.json');sr['glb']='model_inflated.glb';put(O/'sim_report.json',sr)
M=read(P/'pattern_manifest.json');ps={p['id']:p for p in M['pieces']};qa=read(O/'check_report.json');assert not qa['errors'];qa['sim_summary']=read(O/'sim_report.json')
D=ezdxf.readfile(P/'patterns_aama.dxf');audit=D.audit();assert not audit.errors and not audit.fixes and D.dxfversion=='AC1009';ms=list(D.modelspace());assert all(e.dxftype()=='POLYLINE' for e in ms)
assert (P/'patterns_aama.dxf').read_bytes().isascii()
cut=[p for p in ms if p.dxf.layer=='1'];assert len(cut)==len(ps)==22 and all(p.is_closed for p in cut)
coords=lambda e:np.array([tuple(v.dxf.location)[:2] for v in e.vertices]);polys=[Polygon(coords(p)) for p in cut];assert all(p.is_valid for p in polys);gap=min(a.distance(b) for a,b in combinations(polys,2));assert gap>4
plt=lambda file:[np.array([(int(x),int(y)) for x,y in re.findall('[UD](\\d+),(\\d+);',s)])/40 for s in file.read_text().splitlines() if s.startswith('PU')]
cp=plt(P/'cut_only.plt');assert len(cp)==22 and all(np.array_equal(q[0],q[-1]) for q in cp);assert len(plt(P/'patterns.plt'))==len(ms)
errors=[];byfab=defaultdict(list);sews={};ds=[m for m in ms if m.dxf.layer=='8'];assert len(ds)==18
for i,(pl,d,h) in enumerate(zip(M['nesting']['placements'],cut,cp)):
    k=pl['piece_id'];p=ps[k];off=np.array([pl['x']-p['cut_bbox']['xmin'],pl['y']-p['cut_bbox']['ymin']]);c=np.array(p['cut_poly'])+off
    errors.append([np.max(abs(c-coords(d))),np.max(abs(c-h[:-1]))]);byfab[p['fabric']].append(c)
    if p['seam_allowance_mm']:
        sews[k]=coords(ds.pop(0))-off;assert np.max(abs(sews[k]-np.array(p['sew_poly'])))<.00006
assert np.max(errors,axis=0)[0]<.00006 and np.max(errors,axis=0)[1]<=.01251
for f,rows in byfab.items():
    sub=plt(P/'by_fabric'/(f+'.plt'));assert len(sub)==len(rows)
    for p,q in zip(rows,sub):assert np.max(abs(p-p.min(axis=0)-q[:-1]+q.min(axis=0)))<.0251
    assert all(Polygon(a).distance(Polygon(b))>4.95 for a,b in combinations(sub,2))
# Walk the actual exported stitch edges, including duplicate side joins on the same piece.
walk=defaultdict(list)
for k,q in sews.items():
    for edge in ps[k]['seam_segments']:
        d=np.linalg.norm(np.array(edge['points'])[:,None,:]-q[None,:,:],axis=2);idx=d.argmin(axis=1)
        if k in ('F','G') and len(idx)>2:idx=idx[[0,-1]]
        else:assert d.min(axis=1).max()<.0001
        path=q[idx];v=LineString(path).length;assert abs(v-edge['length_mm'])<.002;walk[edge['seam_id']].append(v)
walk['R4']=[walk['R1'][0],walk['R2'][0]];walk['R5']=[walk['R1'][0],walk['R3'][0]]
assert len(walk)==19 and all(len(v)==2 for v in walk.values());worst=max(abs(a-b) for a,b in walk.values());assert worst<.5
slots=[LineString(p['turning_slot']['path']).length for p in ps.values() if p['turning_slot']];assert min(slots)>=15
pdf=(P/'patterns_a4_1to1.pdf').read_bytes();boxes=re.findall(rb'/MediaBox\s*\[(.*?)\]',pdf);assert len(boxes)==12
for b in boxes:assert np.allclose(sorted(np.fromstring(b.decode(),sep=' ')[2:]*25.4/72),[210,297])
bars=re.findall(rb'28.346457 25.511811 m\s+311.811024 25.511811 l',pdf);assert len(bars)==12
svg=(P/'patterns.svg').read_text();assert 'width="853mm" height="726mm"' in svg or ('mm" height=' in svg and 'viewBox=' in svg)
j,_=glb(O/'draped.glb');groups=[n['name'] for n in j['nodes'] if n.get('children')];assert len(groups)==2 and any(m.get('weights')==[1] for m in j['meshes'])
model=trimesh.load(O/'draped.glb');dims=model.extents[[0,2,1]]*1000;assert abs(dims[2]-180)<.01
bulb=trimesh.load(O/'model_inflated.glb').to_geometry();bulb.merge_vertices(merge_tex=True,merge_norm=True);bd=bulb.extents[[0,2,1]]*1000;assert bulb.is_volume and np.max(abs(bd-qa['sim_summary']['inflated_dims_mm']))<.11
for path in ['thumbnail.png','renders/lift.png','renders/qa_sheet.png','renders/assembly_guide.png','renders/sewing_steps.png']:
    im=Image.open(O/path);im.verify()
check=dict(dxf_entity_count=len(ms),closed_cuts=len(cut),sew_contours=len(sews),min_cut_gap_mm=round(gap,4),dxf_hpgl_max_axis_error_mm=np.max(errors,axis=0).round(6).tolist(),material_plot_files=len(byfab),pdf_A4_pages=len(boxes),pdf_100mm_bars=len(bars),glb_dims_xyz_mm=dims.round(4).tolist(),glb_groups=groups,bulb_sim_xyz_mm=bd.round(4).tolist(),sim_closed_after_uv_weld=bool(bulb.is_volume),min_opening_mm=min(slots),seam_max_delta_mm=round(worst,6),dxf_seam_lengths_mm={k:[round(i,6) for i in v] for k,v in walk.items()})
qa['independent_readback']=check;put(O/'check_report.json',qa);print(check)
