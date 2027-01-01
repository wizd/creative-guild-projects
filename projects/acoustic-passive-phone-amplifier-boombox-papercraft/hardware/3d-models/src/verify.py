"""Read back the flat PDF objects and exported glTF binary, independent of Blender."""
from pathlib import Path
import json, struct, zlib, re, math, csv
import numpy as np
from collections import Counter
from PIL import Image
from shapely.affinity import translate
from itertools import combinations
exec(Path(__file__).with_name('design.py').read_text());bw=False;panels()
manifest=json.loads((O/'papercraft_manifest.json').read_text());q={};gaps=[];res=[]
for a,b in combinations(parts,2):
 if a.pg==b.pg:gaps.append(translate(a.shape,a.x,a.y).distance(translate(b.shape,b.x,b.y)))
for a in parts:
 assert a.shape.geom_type=='Polygon' and a.shape.is_valid
 res.append(abs(sum(p.area for p in a.f)+sum(Polygon(t).area for t,k in a.tabs)-a.shape.area))
assert min(gaps)>=1.5 and max(res)<1e-5
q['minimum_part_clearance_mm']=round(min(gaps),6);q['max_union_residual_mm2']=max(res);q['cut_stock_area_cm2']=round(sum(a.shape.area for a in parts)/100,2)
q['part_count']=len(parts);q['fold_lines']=sum(len(a.folds) for a in parts);q['valley']=sum(v for a in parts for _,_,v in a.folds);q['mountain']=q['fold_lines']-q['valley'];q['tab_count']=sum(len(a.tabs) for a in parts);q['cutouts']=sum(len(a.shape.interiors) for a in parts)
assert q['tab_count']==len(links)==manifest['glue_tab_pairs'];assert q['part_count']==manifest['island_count'];assert sum(a.n for a in parts)==manifest['face_count']
with (O/'joints.csv').open('w',newline='',encoding='utf-8-sig') as out:
 cw=csv.writer(out);cw.writerow(['tab','page','part','receiving_face_or_edge','hinge_mm','depth_mm']);n=0
 for a in parts:
  row=next(it for it in manifest['islands'] if it['id']==a.id)
  for t,k in a.tabs:
   cw.writerow([k,a.pg,a.id,row['tab_pairs'][k],round(m.dist(*t[:2]),3),round(LineString(t[:2]).distance(LineString(t[2:])),3)]);n+=1
 assert n==len(links)
# Re-open all 14 streams. Measure the outside tick centres, not the bar stroke.
checks=[]
for key,nchan in [('color_pdf',3),('coloring_pdf',1)]:
 raw=(O/manifest['files'][key]).read_bytes();xref=int(raw.split(b'startxref\n')[-1].splitlines()[0]);rows=raw[xref:].splitlines();assert rows[0]==b'xref';assert rows[1]==b'0 24';assert raw.count(b'/Type /Page ')==7
 offs=[int(row[:10]) for row in rows[3:26]]+[xref]
 for i,off in enumerate(offs[:-1],1):assert raw[off:].startswith(f'{i} 0 obj'.encode())
 for i in range(7):
  k=2+3*i;page=raw[offs[k]:offs[k+1]];width,height=[float(t)*25.4/72 for t in re.search(rb'/MediaBox \[0 0 (\S+) (\S+)\]',page).groups()];assert abs(width-297)<1e-5 and abs(height-210)<1e-5
  chunk=raw[offs[k+2]:offs[k+3]];head,payload=chunk.split(b'stream\n',1);assert b'/Width 3508 /Height 2480' in head;sz=int(re.search(rb'/Length (\d+)',head)[1]);pix=np.frombuffer(zlib.decompress(payload[:sz]),dtype=np.uint8).reshape(2480,3508,nchan);line=np.where(pix[round(197.4*S),round(234*S):round(288*S)].mean(axis=1)<150)[0];groups=np.split(line,np.where(np.diff(line)>1)[0]+1);assert len(groups)==6
  L=(groups[-1].mean()-groups[0].mean())*297/3508;assert abs(L-50)<.09;checks.append(round(L,4))
q['pdf_pages_read_back']=len(checks);q['scale_tick_span_mm']=[min(checks),max(checks)];q['pixel_dimensions']=[3508,2480]
# GLB 2, metre-space Y-up. Compare actual boundary edges of adjoining meshes.
raw=(O/'model.glb').read_bytes();magic,version,length,sz=struct.unpack_from('<4sIII',raw);assert magic==b'glTF' and version==2 and len(raw)==length;js=json.loads(raw[20:20+sz]);blob=raw[28+sz:];assert not any('uri' in i for i in js['images']+js['buffers']);assert len(js['images'])==7

def accessor(i):
 a=js['accessors'][i];v=js['bufferViews'][a['bufferView']];assert 'byteStride' not in v
 return np.frombuffer(blob,dtype={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],count=a['count']*{'SCALAR':1,'VEC3':3}[a['type']],offset=v.get('byteOffset',0)+a.get('byteOffset',0))
bounds={};vertices={};count=0
for node in js['nodes']:
 key=node['name'];pr=js['meshes'][node['mesh']]['primitives'][0];v=accessor(pr['attributes']['POSITION']).reshape(-1,3).astype(float)[:,[0,2,1]]*[1000,-1000,1000];vertices[key]=v;idx=accessor(pr['indices']).reshape(-1,3);count+=len(idx);edges=Counter()
 for tri in idx:
  for i in range(3):edges[tuple(sorted([tuple(np.round(v[tri[j]],4)) for j in (i-1,i)]))]+=1
 bounds[key]={e for e,n in edges.items() if n==1}
assert len(vertices)==len(parts) and count==len(faces);q['glb_triangles']=count;q['glb_bounds_mm']=np.ptp(np.vstack(list(vertices.values())),axis=0).round(4).tolist();assert np.allclose(q['glb_bounds_mm'],[210,90,150]);q['horn_edges_matched']=0
for horn in ['P5','P6']:
 route=['P3',horn+'a',horn+'b',horn+'c','P7']
 for a,b in zip(route,route[1:]):
  common=bounds[a]&bounds[b];assert len(common)==12,(a,b,len(common));q['horn_edges_matched']+=len(common)
slot=[u for u in vertices['P10'] if 1<u[0]<209];q['slot_mm']=np.ptp(slot,axis=0).round(4).tolist()[:2];assert np.allclose(q['slot_mm'],[84,14]);
for id,y,z in [('P2',79,18),('P8',85,18)]:
 for x in (95,115):
  for h in (10,26):assert any(np.allclose(w,(x,y,h)) for w in vertices[id])
for id,h in [('P2',38),('P3',38),('P3',90),('P4r',90.25)]:
 for x in (96,114):
  for y in (57,71):assert any(np.allclose(w,(x,y,h)) for w in vertices[id])
for id,h in [('P3',90),('P4r',90.25)]:
 for x in [72,92,118,138]:
  for y in [58,70]:assert any(np.allclose(w,(x,y,h)) for w in vertices[id])
q['aligned_ports']=True;q['horn_areas_mm2']=[round(12*math.tan(math.pi/12)*a*a,2) for a in rad];q['physical_tests_performed']=False
for name,dims in [('thumbnail',(2304,1296)),('preview_sheet',(1800,1798)),('assembly_guide',(1800,2440))]:
 with Image.open(O/(name+'.png')) as im:assert im.size==dims;im.verify()
manifest['qa'].update(q);(O/'papercraft_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n');print(json.dumps(q,indent=2))
