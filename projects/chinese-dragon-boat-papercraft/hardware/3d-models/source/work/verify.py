"""Validate the specific lossless single-image PDF format written by pattern.py."""
from pathlib import Path
import re,zlib,json,hashlib,shutil
import numpy as np
from PIL import Image
import trimesh
W=Path('work');O=Path('output')
read=lambda p:json.loads(p.read_text())
for stem in ['color','coloring']:shutil.copyfile(O/f'dragon_boat_{stem}.pdf',O/f'papercraft_a4_{stem}.pdf')
shutil.copyfile(W/'dragon_boat.glb',O/'dragon_boat.glb')
files={};hashes={};measure=[]
for sheet in ['dragon_boat_color','dragon_boat_coloring','assembly_guide']:
 for lt in [False,True]:
  file=sheet+('_letter' if lt else '')+'.pdf';data=(O/file).read_bytes();x=int(re.search(rb'startxref\n(\d+)',data)[1]);assert data[x:x+4]==b'xref'
  index=data[x:].splitlines();cnt=int(index[1].split()[1]);ptr=[int(r[:10]) for r in index[3:cnt+2]]+[x];obj=[None]+[data[a:b] for a,b in zip(ptr,ptr[1:])];pages=4 if sheet=='assembly_guide' else 5;assert len(obj)==3*pages+3
  mm=(215.9,279.4) if lt else (210,297);px=tuple(round(300*v/25.4) for v in mm);sizes=[]
  for n in range(pages):
   pg,code,img=obj[3*n+3:3*n+6];meas=[float(v)*25.4/72 for v in re.search(rb'/MediaBox \[0 0 (\S+) (\S+)\]',pg).groups()];assert np.allclose(meas,mm,atol=.001);assert b'0 0 cm /X Do Q' in code
   meta,raw=img.split(b'\nstream\n',1);dims=tuple(map(int,re.search(rb'/Width (\d+) /Height (\d+)',meta).groups()));assert dims==px;length=int(re.search(rb'/Length (\d+)',meta)[1]);mode='RGB' if b'DeviceRGB' in meta else 'L';assert (mode=='L')==(sheet=='dragon_boat_coloring');payload=zlib.decompress(raw[:length]);assert len(payload)==px[0]*px[1]*len(mode)
   im=Image.frombytes(mode,dims,payload);gray=im.convert('L');box=gray.point(lambda v:255 if v<230 else 0).getbbox();margins=[a*25.4/300 for a in (box[0],box[1],px[0]-box[2],px[1]-box[3])];assert min(margins)>8,(file,n,margins)
   if pages==5:
    x,y=(px[0]-2480)//2,(px[1]-3300)//2;common=im.crop((x,y,x+2480,y+3300));key=sheet,n;digest=hashlib.sha256(common.tobytes()).hexdigest()
    if lt:assert hashes[key]==digest
    else:hashes[key]=digest
    ruler=np.array(common.convert('L'))[round(269.95*300/25.4),100:810];ends=np.where(ruler<100)[0];assert 4<=len(ends)<=8
    size=(np.mean(ends[ends>400])-np.mean(ends[ends<400]))*mm[0]/px[0];assert abs(size-50)<.09;measure.append(size);sizes.append(round(size,3))
  files[file]=dict(pages=pages,mm=mm,px=px,rulers_mm=sizes,sha256=hashlib.sha256(data).hexdigest());print(file,px,pages,sizes)
auto=read(W/'auto/papercraft_manifest.json');met=read(W/'metrics.json');mesh=trimesh.load(W/'02_lowpoly.glb',force='mesh');model=trimesh.load(O/'dragon_boat.glb',force='mesh');extent=mesh.extents*1000;assert np.allclose(extent,[300,60.64,102],atol=.01);assert np.allclose(np.sort(model.extents),np.sort(mesh.extents));assert len(mesh.faces)==auto['face_count']==len(model.faces)
assert met['clearance']>0 and len(met['islands'])==28 and met['pairs']==sum(u['glue_tabs'] for u in met['islands'])==81
# Check profile strips against the exact side plates and socket against the raked bow.
faces=read(W/'faces.json');get=lambda k:[np.array(f['v']) for f in faces if f['part']==k]
for group in ['P4','P6']:
 for a in ['A','B']:
  side=get(group+a)[0];bands=get(group+'C');assert len(bands)==len(side)==9
  for j,band in enumerate(bands):
   for v in [side[j],side[(j+1)%9]]:assert min(np.linalg.norm(v-p) for p in band)<.001
assert min(v[0]-23*(30-v[2])/30 for f in get('P4S') for v in f)>1.2
assert len([f for f in faces if f['part'].startswith('P8')])==10
assert min(v[2] for f in faces if f['part'].startswith('P8') for v in f['v'])>.4
meta=dict(title='锦鳞龙舟 | Dragon Boat',license='MIT',paper='A4',paper_mm=[210,297],alternate_paper_mm=[215.9,279.4],dpi=300,difficulty='hard',difficulty_label='中等偏上',target_height_mm=102,finished_mm=dict(length=300,width=60.64,height=102),face_count=len(mesh.faces),face_count_unit='triangles in the Blender reference mesh',island_count=len(met['islands']),page_count=5,guide_pages=4,guide_steps=18,glue_tab_pairs=81,folded_tab_pairs=68,surface_pairs=13,folds=met['folds'],recommended_paper_gsm='160–200',estimated_build_minutes=210,estimated_range_minutes=[180,240],qa=dict(zero_overlap=met['clearance']>0,min_clearance_mm=round(met['clearance'],3),all_fit_paper=True,paired_labels=81,profiles_match=True,letter_same_scale=True,ruler_mm_range=[round(min(measure),3),round(max(measure),3)],physical_prototype=False,status='PASS (digital)'),method='Custom functional panel nets and Blender geometry share the same measurements. CLI automatic triangulated unfold supplied the baseline only.',baseline={k:auto[k] for k in ['face_count','glue_tab_pairs','page_count','island_count']},islands=met['islands'],island_notes='face_count per island counts designed paper panels. glue_tabs includes surface matches. P4S is the removable socket post.',files=dict(color_pdf='papercraft_a4_color.pdf',coloring_pdf='papercraft_a4_coloring.pdf',preview_sheet='preview_sheet.png',assembly_guide='assembly_guide.png',guide_pdf='assembly_guide.pdf',model='dragon_boat.glb'),print_files=files)
(O/'papercraft_manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
