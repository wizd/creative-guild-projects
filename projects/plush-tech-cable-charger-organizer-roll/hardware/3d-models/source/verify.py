"""Read saved geometry. All checks use mm unless otherwise stated."""
from pathlib import Path
import numpy as np,ezdxf,xml.etree.ElementTree as ET,json,re,zlib,trimesh,sys
from shapely.geometry import Polygon,LineString
from itertools import combinations
from PIL import Image
from collections import defaultdict
root=Path('patterns');m=json.loads((root/'pattern_manifest.json').read_text());pcs=m['pieces'];H=m['nesting']['used_length_mm'];stats={}
doc=ezdxf.readfile(root/'patterns_aama.dxf');assert doc.dxfversion=='AC1009' and not doc.audit().errors
assert all(e.dxftype()=='POLYLINE' for e in doc.modelspace());cuts=[e for e in doc.modelspace() if e.dxf.layer=='1'];assert len(cuts)==12 and all(e.is_closed for e in cuts)
pts=[np.array(list(e.points()))[:,:2] for e in cuts];polys=[Polygon(p) for p in pts];assert all(p.is_valid for p in polys)
stats['cut_count']=len(pts);stats['min_gap']=min(a.distance(b) for a,b in combinations(polys,2));assert stats['min_gap']>1
svg=ET.parse(root/'patterns.svg').getroot();assert svg.get('width')=='744mm' and svg.get('height')=='490mm'
svgs=[np.array([[float(a),H-float(b)] for a,b in (q.split(',') for q in p.get('points').split())]) for p in svg.find("{*}g[@id='L1']")];assert len(svgs)==12
def hpgl(file):
    ans=[]
    for a,b in re.findall(r'PU([0-9,]+);PD([0-9,]+);',file.read_text()):
        p=np.array([int(v) for v in (a+','+b).split(',')]).reshape((-1,2))/40;assert np.array_equal(p[0],p[-1]);ans.append(p[:-1])
    return ans
plot=hpgl(root/'patterns.plt');assert len(plot)==12
stats['svg_dxf_max_coord_delta']=round(max(abs(a-b).max() for a,b in zip(pts,svgs)),5);assert stats['svg_dxf_max_coord_delta']<.001
stats['plt_dxf_max_coord_delta']=round(max(abs(a-b).max() for a,b in zip(pts,plot)),5);assert stats['plt_dxf_max_coord_delta']<.013
stats['material_files']={}
for mat in m['materials']:
    cutset=hpgl(root/'by_material'/(mat+'.plt'));dxfset=[p for p,q in zip(pts,pcs) if q['fabric']==mat];assert len(cutset)==len(dxfset)
    for a,b in zip(cutset,dxfset):assert abs((a-a.min(0))-(b-b.min(0))).max()<.026
    stats['material_files'][mat]=dict(count=len(cutset),width_height_with_margin_mm=(np.vstack(cutset).max(0)+5).round(2).tolist())
seams=defaultdict(list)
for p in pcs:
    for s in p['seam_segments']:seams[s['seam_id']].append(LineString(s['points']).length)
assert len(seams)==10 and all(len(q)==2 for q in seams.values());stats['max_pair_delta']=round(max(abs(a-b) for a,b in seams.values()),6);assert stats['max_pair_delta']<=.5
stats['min_flat_width']=min(p['min_channel_width_mm'] for p in pcs);assert stats['min_flat_width']>=15
pdf=(root/'patterns_a4_1to1.pdf').read_bytes();pages=re.findall(rb'/MediaBox\s*\[ 0 0 ([.\d]+) ([.\d]+) \]',pdf);assert len(pages)==8 and np.allclose(np.asarray(pages,float)*25.4/72,[210,297]);stats['page_mm']=[210,297];bars=[]
for part in pdf.split(b'\nstream\n')[1:]:
    try:data=zlib.decompress(part)
    except zlib.error:continue
    for a,b in re.findall(rb'([0-9.]+) 39.685039 m\s+([0-9.]+) 39.685039 l',data):bars.append(round((float(b)-float(a))*25.4/72,6))
assert len(bars)==8 and np.allclose(bars,100),bars;stats['rulers_mm']=bars
# Compare relative transforms, avoiding staging rotations and camera perspective.
scene=trimesh.load('model.glb');roll=[];soft=[];op=[]
for name in scene.graph.nodes_geometry:
    parent=scene.graph.transforms.parents[name];M,k=scene.graph.get(name,parent);pts3=trimesh.transform_points(scene.geometry[k].vertices,M)*1000
    assert np.isfinite(pts3).all()
    if 'ROLL' in parent:
        roll.append(pts3)
        if name.startswith(('P01','P02','Rolled','Quilt','Binding','Inner folds')):soft.append(pts3)
    if name=='P01 + P03 | shell':op.append(pts3)
stats['glb_meshes']=len(scene.geometry);stats['shell_open_xyz']=np.ptp(np.vstack(op),axis=0).round(3).tolist()
for label,arr in [('roll_textile',soft),('roll_all',roll)]:
    v=np.vstack(arr);stats[label]=dict(local_xyz_mm=np.ptp(v,axis=0).round(3).tolist(),twice_max_radius=round(float(2*np.linalg.norm(v[:,:2],axis=1).max()),3))
assert np.allclose(np.array(stats['shell_open_xyz'])[[0,2]],[320,210],atol=.1)
assert abs(stats['roll_textile']['twice_max_radius']-95)<2
stats['coupon_W_D_H_mm']=(np.ptp(trimesh.load('qa/coupon.glb').bounds,axis=0)*1000)[[0,2,1]].round(4).tolist()
stats['coupon_pct']=((np.array(stats['coupon_W_D_H_mm'])/[320,6,210]-1)*100).round(3).tolist();stats['cover_pixels']=Image.open('thumbnail.png').size
Path('qa/inspection.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
