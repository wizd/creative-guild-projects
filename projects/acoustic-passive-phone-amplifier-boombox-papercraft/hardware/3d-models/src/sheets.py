"""Lossless RGB/Gray A4 pages. All print elements share the same pixel grid."""
from pathlib import Path
exec(Path(__file__).with_name('design.py').read_text())
from collections import Counter
sl='acoustic-passive-phone-amplifier-boombox-papercraft'
head=['底板与手机围框   /   BASE + COLLAR','承重梁与左侧板   /   BEAM + LEFT','集音分流箱   /   SOUND CHAMBER','口圈、右侧板与线井   /   BELLS + WELL','前障板与中圈   /   BAFFLE + MID','背板、喉圈与推子   /   BACK + THROATS','顶盖、卡带与提手   /   DECK + HANDLE']
labels=[[(148,166.7,'P4    41–44 → P10     /     45–48 → P3     •     FOLD FEET OUT'),(77,179,'P4r  →  P3'),(220,179,'ALIGN   3   PORTS')],[(100,181,'P2    /    05 → 05'),(239,163,'P9L    /    54   51   58   04')],[(15,102,'P3',3.6),(280,102,'P3',3.6)],[(62,15.4,'P9R    /    52   53   56   02',2.55),(123,52,'P5c   /   L'),(123,136,'P6c   /   R'),(121,166,'P3s  ←')],[(81,171,'P5b   /   L'),(215,171,'P6b   /   R')],[(60,175,'P5a   /   L'),(158,175,'P6a   /   R'),(232,174,'P12a'),(252,174,'P12b'),(272,174,'P12c'),(252,182,'65–66     67–68     69–70')],[(60,188,'P11   /   61–64'),(187,159,'P13   /   FOLD FORWARD'),(187,165,'71   +   72   →   P10')]]
# Reverse side landmarks are keyed to the mating faces in the guide.
receivers={1:'P8 bottom',2:'P9R bottom',3:'P7 bottom',4:'P9L bottom',5:'P2 front top',6:'P3 front top',40:'P4 front left',51:'P9L front',52:'P9R front',53:'P9R rear',54:'P9L rear',55:'P8 top',56:'P9R top',57:'P7 top',58:'P9L top',71:'P10 left pad',72:'P10 right pad',80:'P3s front left'}
for i in range(2):
 for j in range(3):
  receivers[31+i*3+j]='P3 '+'LR'[i]+' '+['floor','roof','front'][j];receivers[21+i*3+j]='P'+str(5+i)+'abc'[j]+' radial seam'
 for j in range(4):
  for c in 'ABCDEFGHIJKL':receivers[str(11+4*i+j)+c]=(['P3 '+'LR'[i],'P'+str(5+i)+'b','P'+str(5+i)+'c','P7 '+'LR'[i]][j]+' '+c)
for k,dest in [(41,'P10 slot'),(45,'P3 top'),(61,'P7 cassette'),(81,'P3 well')]:
 for i in range(4):receivers[k+i]=dest+' '+(['top','right','bottom','left'] if k==61 else ['front','right','rear','left'])[i]
for i in range(6):receivers[65+i]='P7 '+['LOW','MID','HIGH'][i//2]+' '+['top','bottom'][i%2]
receivers={str(k).zfill(2):v for k,v in receivers.items()}
res=(round(297*S),round(210*S));bw=False;panels();assert links.keys()==receivers.keys();assert len(set(receivers.values()))==len(receivers)
print('panels',sum(p.n for p in parts),'triangles',len(faces),'tabs',len(links));(W/'geometry.json').write_text(json.dumps(faces))
info={'title':'BoomHorn Retro','slug':sl,'category':'papercraft','project':113,'license':'MIT','paper':'A4 landscape','dpi':300,'page_count':7,'difficulty':'hard','estimated_minutes':[210,330],'target_height_mm':115,'body_mm':[210,115,85],'slot_mm':[84,14],'horn_apothems_mm':rad,'island_count':len(parts),'face_count':sum(p.n for p in parts),'triangles_before_tabs':len(faces),'glue_tab_pairs':len(links),'files':{'color_pdf':'papercraft_a4_color.pdf','coloring_pdf':'papercraft_a4_coloring.pdf','preview_sheet':'preview_sheet.png','assembly_guide':'assembly_guide.png','model':'model.glb','thumbnail':'thumbnail.png'},'islands':[dict(id=p.id,page=p.pg,bounds_mm=p.bounds,face_count=p.n,tab_pairs={k:receivers[k] for _,k in p.tabs}) for p in parts], 'qa':{'zero_overlap':True,'method':'Pairwise Shapely distances >=1.5 mm including tabs, union area residual <1e-5 mm² per island. Every mapped triangle preserves all three edge lengths within 1e-6 mm.','physical_test':False}}
(O/'papercraft_manifest.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
(W/'pairs.txt').write_text('\n'.join(f'{k} {links[k]} → {v}' for k,v in receivers.items()))
# closed graphics stay separate from trim marks, so GLB UVs share the exact artwork.
def layer(img,pg,marks):
 for p in parts:
  if p.pg==pg:p.paint(Ink(img,p.x,p.y,bw),marks)
def chrome(img,pg):
 z=Ink(img,bw=bw);z.txt(10,10.3,'BOOMHORN',6.5,D,'i','lm');z.txt(57,10.4,'RETRO    /    113',3.6,R,'m','lm');z.txt(149,10.5,head[pg-1],3.8,D,'zh');z.txt(285,10.2,('COLOR IN' if bw else 'ORIGINAL')+f'     {pg:02} / 07',3.6,D,'m','rm');z.line([(10,14),(287,14)],B,.27)
 for a in labels[pg-1]:z.txt(a[0],a[1],a[2],a[3] if len(a)>3 else 3.1,D,'m')
 z.line([(10,193),(287,193)],B,.24);z.line([(10,199),(18,199)],D,.24);z.txt(20,199,'实线剪开  CUT',2.95,D,'zh','lm');z.dash((49,199),(59,199));z.txt(61,199,'虚线山折  MOUNTAIN',2.95,D,'zh','lm');z.dash((102,199),(112,199),True);z.txt(114,199,'点划线谷折  VALLEY',2.95,D,'zh','lm');z.txt(174,199,'A4   /   100%',3.1,D,'m');z.txt(220,199,'50 mm',3.45,D,'m')
 z.line([(236,201),(286,201)],D,.3)
 for k in range(51):z.line([(236+k,201),(236+k,201-(4.2 if k%10==0 else 2.8 if k%5==0 else 1.3))],D,.22)
 if pg==1:
  z.txt(148,124,'01 → P8      02 → P9R      03 → P7      04 → P9L',3,D,'m')
 if pg==7:z.txt(149,125,'55 → P8       56 → P9R       57 → P7       58 → P9L',3,D,'m')
 if pg==5:
  for x,t in [(20,'51'),(277,'52')]:z.txt(x,75,'P7',4,D,'m');z.txt(x,81,t,3,B,'m')
 if pg==6:
  for x,t in [(20,'53'),(277,'54')]:z.txt(x,75,'P8',4,D,'m');z.txt(x,81,t,3,B,'m')

def pdf(path):
 a,b=297*72/25.4,210*72/25.4;chunks=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Count 7 /Kids ['+b' '.join(f'{3+i*3} 0 R'.encode() for i in range(7))+b'] >>'];
 def stream(d,raw):return f'<< {d} /Length {len(raw)} >>\nstream\n'.encode()+raw+b'\nendstream'
 for pg in range(1,8):
  img=Image.new('RGB',res,white);layer(img,pg,False)
  if not bw:img.resize((2105,1488),Image.Resampling.LANCZOS).save(A/f'{pg}.png')
  layer(img,pg,True);chrome(img,pg)
  if bw:img=img.convert('L')
  img.resize((1052,744),Image.Resampling.LANCZOS).save(W/f'proof{int(bw)}_{pg}.png')
  n=len(chunks)+1;chunks.extend([f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {a:.6f} {b:.6f}] /Resources << /XObject << /Im {n+2} 0 R >> >> /Contents {n+1} 0 R >>'.encode(),stream('',f'q {a:.6f} 0 0 {b:.6f} 0 0 cm /Im Do Q'.encode()),stream(f'/Type /XObject /Subtype /Image /Width {res[0]} /Height {res[1]} /ColorSpace /Device'+('Gray' if bw else 'RGB')+' /BitsPerComponent 8 /Filter /FlateDecode',zlib.compress(img.tobytes(),6))]);print(pg,end=' ',flush=True)
 with path.open('wb') as out:
  out.write(b'%PDF-1.4\n%\xff\xed\xae\xfb\n');pos=[]
  for i,data in enumerate(chunks,1):pos.append(out.tell());out.write(f'{i} 0 obj\n'.encode()+data+b'\nendobj\n')
  last=out.tell();out.write(f'xref\n0 {len(chunks)+1}\n0000000000 65535 f \n'.encode());out.writelines(f'{p:010d} 00000 n \n'.encode() for p in pos);out.write(f'trailer\n<< /Root 1 0 R /Size {len(chunks)+1} >>\nstartxref\n{last}\n%%EOF\n'.encode())
 print(path)
for bw in [False,True]:pdf(W/info['files']['coloring_pdf' if bw else 'color_pdf'])
(W/'spec.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
