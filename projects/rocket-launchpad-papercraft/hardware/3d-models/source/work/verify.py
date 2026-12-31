from net import *
from shapely.geometry import Point
from PIL import Image,ImageChops
from collections import Counter
import trimesh,zlib,re
out=Path('output');gap,overlap=check();mesh=trimesh.load('work/02_lowpoly.glb',force='mesh');data=json.loads(Path('work/geometry.json').read_text());source=np.array([q for p in data for q,f in p['tris']]);uv=np.array([f for p in data for q,f in p['tris']]);orig=mesh.triangles*1000
err=np.abs(orig-source).max();edge=np.max(np.abs(np.linalg.norm(orig-np.roll(orig,1,axis=1),axis=2)-np.linalg.norm(uv-np.roll(uv,1,axis=1),axis=2)));assert err<.0001 and edge<.0001
assert set(pairs)==set(range(1,64));assert Counter((n,k) for p in parts for n,v,k in p.ids)==Counter((n,k) for n in pairs for k in ['tab','to'])
for p in parts:
 for n,v,k in p.ids:
  assert p.border().contains(Point(v).buffer(2.07))
 for (n,a,k),(m,b,l) in itertools.combinations(p.ids,2):assert dist(a,b)>4.14
 for j,t in enumerate(p.tabs):assert Polygon(t).contains(Point([v for n,v,k in p.ids if k=='tab'][j]))
for p in data:
 pp=parts[p['i']-1];shapes=[Polygon(f) for q,f in p['tris']];assert abs(sum(s.area for s in shapes)-unary_union(shapes).area)<1e-6
 assert abs(sum(s.area for s in shapes)-sum(Polygon(f).area for f,q in pp.faces))<1e-6
assert abs(A-26.124)<.01 and A*5/7-9*sqrt(2)>5
print('max GLB coordinate and edge errors',err,edge)
checks={}
for name in ['rocket_launchpad_color','rocket_launchpad_coloring','rocket_launchpad_color_letter','rocket_launchpad_coloring_letter','assembly_guide']:
 b=(out/(name+'.pdf')).read_bytes();guide=name=='assembly_guide';letter=name.endswith('letter');bw='coloring' in name;N=3 if guide else 4;mm=(215.9,279.4) if letter else (210,297);sz=(2550,3300) if letter else (2480,3508)
 sx=int(b.split(b'startxref\n')[-1].splitlines()[0]);assert b[sx:sx+4]==b'xref';offsets=b[sx:].splitlines()[3:3+2+N*3];assert len(offsets)==2+N*3
 for i,s in enumerate(offsets,1):assert b[int(s[:10]):].startswith(('%d 0 obj'%i).encode())
 assert b.count(b'/Type /Page ')==N and b.count(b'/MediaBox [0 0 %.7f %.7f]'%tuple(t*72/25.4 for t in mm))==N
 mins=[]
 for j in range(N):
  pos=int(offsets[3+3*j][:10]);hd,body=b[pos:].split(b'stream\n',1);n=int(hd.split(b'/Length ')[1].split()[0]);assert b'/Width %d /Height %d'%sz in hd
  pix=zlib.decompress(body[:n]);a=Image.frombytes('L' if bw else 'RGB',sz,pix);f='work/'+('manual' if guide else 'bw' if bw else 'full')+str(j+1)+('-us' if letter else '')+'.png';assert a.tobytes()==Image.open(f).tobytes()
  x,y,r,t=ImageChops.invert(a.convert('L')).getbbox();mins.append(min(x,y,a.width-r,a.height-t)*25.4/300)
  if not guide:
   for st,en in [(89,139),(145,195.8)]:
    y0=round(275*300/25.4)-(104 if letter else 0);cx=[round(v*300/25.4)+(35 if letter else 0) for v in [st,en]];assert all(a.convert('L').getpixel((x,y0))<100 for x in cx);assert abs((cx[1]-cx[0])*mm[0]/sz[0]-(en-st))<.09
 assert min(mins)>7.4;checks[name+'.pdf']=dict(pages=N,media_mm=mm,px=sz,min_ink_margin_mm=round(min(mins),2),image_streams_verified=True)
for k in ['color','coloring']:assert (out/('rocket_launchpad_'+k+'.pdf')).read_bytes()==(out/('papercraft_a4_'+k+'.pdf')).read_bytes()
print(checks)
manifest=dict(title='Creative Guild 11 / 32 · Rocket Launchpad 火箭发射台',license='MIT',paper='A4',paper_mm=[210,297],dpi=300,difficulty='medium',target_height_mm=286,rocket_height_mm=250,deck_mm=[150,150,36],face_count=len(orig),island_count=len(parts),page_count=4,guide_pages=3,illustrated_steps=12,glue_tab_pairs=len(pairs),tab_width_mm=[5,6],estimated_build_minutes=105,estimated_range_minutes=[90,120],recommended_paper_gsm='160–200',method='Blender 5.3 + papercraft prep/unfold baseline + custom seam-constrained rigid net, paired tabs and UV artwork',qa=dict(zero_overlap=True,all_fit_paper=True,status='PASS',max_intersection_mm2=overlap,min_net_spacing_mm=gap,model_max_coordinate_error_mm=float(err),model_max_edge_error_mm=float(edge),paired_ids_verified=True,print_and_assembly_tested=False,pdf_checks=checks),islands=[dict(id='P'+str(p.i),label=p.name,page=p.s,face_count=len(data[p.i-1]['tris']),glue_tabs=len(p.tabs),fold_lines=len(p.folds),bbox_mm=[round(x,4) for x in p.globalpoly().bounds]) for p in parts],pairs={str(k):v for k,v in sorted(pairs.items())},files=dict(color_pdf='papercraft_a4_color.pdf',coloring_pdf='papercraft_a4_coloring.pdf',preview_sheet='preview_sheet.png',assembly_guide='assembly_guide.png',guide_pdf='assembly_guide.pdf',model='CG11.glb',readme='README.md',report='REPORT.md',**{k:k+'.pdf' for k in ['rocket_launchpad_color','rocket_launchpad_coloring','rocket_launchpad_color_letter','rocket_launchpad_coloring_letter']}))
(out/'papercraft_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
