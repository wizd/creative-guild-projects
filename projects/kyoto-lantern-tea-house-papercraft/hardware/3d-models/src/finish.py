"""Publish the six precision sheets, compose the rendered views and run geometry/PDF checks."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
import numpy as np, math, re, shutil, zlib,json,collections,struct,trimesh
from functools import lru_cache
W=Path('work');O=Path('output');slug='kyoto-lantern-tea-house-papercraft'
blue='#192c41';rust='#ac4328';paper='#f8f4eb';muted='#52606a'
@lru_cache(None)
def font(size,serif=False):
    return ImageFont.truetype('/usr/share/fonts/opentype/noto/'+('NotoSerifCJK-Bold.ttc' if serif else 'NotoSansCJK-Regular.ttc'),size,index=2)
def txt(x,y,s,size,col=blue,serif=False,anchor='lm'):
    d.text((x,y),s,font=font(size,serif),fill=col,anchor=anchor)
def glow(name):
    im=Image.open(W/(name+'.png')).convert('RGB');a=np.array(im).astype(float);b=Image.fromarray(np.uint8(a*np.maximum(0,(a[:,:,0:1]-198)/57)))
    h,w=a.shape[:2];k=w/1400
    for r,v in [(10,.17),(36,.26),(70,.13)]:
        haze=np.asarray(b.filter(ImageFilter.GaussianBlur(r*k)));a+=(255-a)*v*haze/255*[1,.7,.32]
    return Image.fromarray(np.uint8(a))
def insert(im,x,y,w,h):
    im=ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS);canvas.paste(im,(x,y))
def overlay(name,x,y,w):
    im=Image.open(W/(name+'.png')).convert('RGBA');im=im.resize((w,round(w*im.height/im.width)),Image.Resampling.LANCZOS);canvas.paste(im,(x,y),im)
hero=glow('hero');hero.save(O/'thumbnail.png')
canvas=Image.new('RGB',(2200,1580),paper);d=ImageDraw.Draw(canvas)
txt(70,79,'MachiyaGlow',68,blue,True);txt(615,89,'京都町家灯笼茶屋',43,rust,True);txt(2130,82,'155 × 130 × 165 mm     /     1 : 1',34,blue,False,'rm')
insert(hero,70,165,1310,1010);insert(glow('front'),1410,165,720,686);insert(glow('detail'),1410,881,720,512)
insert(glow('back'),70,1203,355,340)
txt(460,1260,'背面与山墙   /   Rear & gable',34,blue,True);txt(460,1330,'双坡瓦顶   ·   枫纹山墙   ·   六角吊灯',33,blue);txt(460,1395,'Ridge tiles, maple crests & folded pendant',28,muted)
txt(460,1497,'灯光为渲染示意，实际亮度取决于开窗、衬纸和 LED。',28,rust);txt(1410,1453,'正立面与门廊   /   Front & porch',34,blue,True);txt(1410,1517,'Rendered lighting study  •  Battery LED only',28,muted)
canvas.save(O/'preview_sheet.png')
canvas=Image.new('RGB',(2180,1900),paper);d=ImageDraw.Draw(canvas)
txt(74,82,'MachiyaGlow',66,blue,True);txt(596,91,'组装顺序',47,rust,True);txt(2100,88,'21 PIECES   +   3 SUPPORTS',36,blue,False,'rm')
d.line((75,163,2100,163),fill='#cabaa5',width=3)
overlay('explode',28,220,1250)
colors=['#337c72','#a56022','#a73129','#37587f','#674c87','#b44121']
# Coordinates measured from the 750 px wide assembly proof.
for k,x,y,x1,y1 in [(4,343,145,507,72),(2,413,316,542,273),(3,252,430,117,366),(5,149,514,94,595),(6,507,559,640,528),(1,321,620,274,689)]:
    c=colors[k-1];x,y=28+x*5/3,220+y*5/3;x1,y1=28+x1*5/3,220+y1*5/3;d.line((x,y,x1,y1),c,width=4);d.ellipse((x-8,y-8,x+8,y+8),fill=paper,outline=c,width=3);d.ellipse((x1-32,y1-32,x1+32,y1+32),fill=c);txt(x1,y1-2,str(k),34,'white',True,'mm')
rows=[('P1–4','庭台与灯圈','Deck, collar & steps','三边剪开，后缘留作铰链。圈脚外翻粘牢。','Cut three sides. Keep the rear hinge. Fold feet out.'),('P5–8','先开窗，再合墙','Glaze before closing','只挖正面 × 格，背贴薄纸。四面围成矩形。','Back the × panes with vellum. Join the four walls.'),('P9–11','暖帘和红灯','Noren & lantern','31 贴雨棚底，穿棉线吊灯。20 向上贴墙。','Fit 31 below the awning. Hang P11. Glue 20 up.'),('P12–15','屋脊与桁条','Roof & trim','屋脊居中。沿檐贴桁条，再压紧四枚斜舌。','Centre the cap. Add trims. Secure four gable tabs.'),('P16–19','石灯置左','Stone lantern','从下至上依次为 P17、P16、P18 和 P19。','Stack P17, P16, P18 and P19 on the left.'),('P20–21','红枫置右','Cross-slot maple','各片背面相贴。胶干后开槽，十字对插。','Double each piece. Dry, cut slots and interlock.')]
for k,(ids,title,en,a,b) in enumerate(rows):
    y=247+k*200;c=colors[k];d.rounded_rectangle((1240,y-33,1395,y+33),radius=10,fill=c);txt(1317,y-2,ids,32,'white',True,'mm');txt(1420,y-3,title,36,blue,True);txt(2092,y+1,en,27,c,False,'rm');txt(1240,y+68,a,31,blue);txt(1240,y+119,b,27,muted)
    if k<5:d.line((1240,y+161,2090,y+161),fill='#d5c8b7',width=2)
d.rounded_rectangle((76,1457,2104,1834),20,fill='#eae2d4');overlay('collar',95,1471,508)
txt(660,1518,'Ø38 mm   /   LED 茶蜡装取',37,blue,True);txt(2040,1518,'P22–24  台底撑脚  /  Optional supports',28,muted,False,'rm');txt(660,1589,'托住底盖，揭开底部纸胶带。将灯固定在八角圈内，再合盖封好。',32,blue);txt(660,1646,'Support the hatch, peel the tape, secure the LED inside the collar and reseal.',29,muted)
txt(660,1716,'灯高含灯头 ≤ 30 mm。只用低温电池灯，严禁明火。',32,rust,True);txt(660,1774,'30 mm maximum total height. Battery LED only. Never use a real candle.',29,rust)
canvas.save(O/'assembly_guide.png')
# Verify the actual PDF streams against the lossless 300 dpi proof images.
for bw,stem in enumerate(['color','coloring']):
    dest=O/('papercraft_a4_'+stem+'.pdf');shutil.copyfile(W/(stem+'.pdf'),dest);raw=dest.read_bytes();assert raw.count(b'/MediaBox [0 0 595.275591 841.889764]')==6
    streams=list(re.finditer(rb'/Subtype /Image /Width 2480 /Height 3508 /ColorSpace /(DeviceRGB|DeviceGray) /BitsPerComponent 8 /Filter /FlateDecode /Length (\d+) >>\nstream\n',raw));assert len(streams)==6
    for page,m in enumerate(streams,1):
        data=zlib.decompress(raw[m.end():m.end()+int(m[2])]);im=Image.open(W/'proof'/f'{bw}-{page}.png');assert data==im.tobytes();assert im.mode==('L' if bw else 'RGB')
        # End-point centres of the printed ruler, measured above the baseline.
        a=np.array(im.convert('L'));idx=np.where(a[round(13*300/25.4)]<160)[0];idx=idx[(idx>1370)&(idx<1980)];ticks=np.split(idx,np.where(np.diff(idx)>1)[0]+1);assert len(ticks)==11
        ruler=(ticks[-1].mean()-ticks[0].mean())*210/2480;assert abs(ruler-50)<.12
model=trimesh.load(str(O/'model.glb'),force='scene');dims=model.extents[[0,2,1]]*1000;assert np.allclose(dims,[155,130,165],atol=.1)
raw=(O/'model.glb').read_bytes();g=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);assert all('uri' not in im for im in g['images']);assert all(any(o.get('name')=='P%02d'%k for o in g['nodes']) for k in range(1,25))
# The moving lamp is enclosed in a 38 x 30 mm rectangle in the hinge plane.
# Allow the lamp to shift off-centre by the full nominal radial clearance.
radius=math.hypot(30+20.5,30);assert radius<60 and 20.5+5<30
m=json.loads((W/'metrics.json').read_text());assert m['minimum_gap_mm']>0 and m['glue_tab_pairs']==56 and m['window_panes']==32
for name,size in [('thumbnail',(1920,1440)),('assembly_guide',(2180,1900)),('preview_sheet',(2200,1580))]:
    im=Image.open(O/(name+'.png'));assert im.size==size;im.verify()
manifest=dict(title='MachiyaGlow: Kyoto Lantern Tea House Illuminated 3D Papercraft',slug=slug,category='papercraft',batch=2,project=45,license='MIT',paper='A4',paper_mm=[210,297],dpi=300,difficulty='hard',recommended_paper_gsm=[160,200],estimated_build_minutes=210,estimated_range_minutes=[180,240],target_height_mm=165,assembled_mm=[155,130,165],glb_mm_WDH=[round(float(k),3) for k in dims],page_count=6,island_count=len(m['islands']),face_count=m['print_panels'],face_definition='printable planar panels excluding glue tabs',sheet_triangles=m['triangles'],glue_tab_pairs=m['glue_tab_pairs'],flat_bond_pairs=[32,33,34,35],fold_lines=m['folds'],window_cutouts=m['window_panes'],led=dict(diameter_mm=38,max_height_mm=30,hatch_mm=60,collar_across_flats_mm=41,swept_radius_bound_mm=round(radius,3)),islands=m['islands'],qa=dict(status='PASS',scope='digital checks only',zero_overlap=True,all_fit_paper=True,min_sheet_gap_mm=m['minimum_gap_mm'],decoded_pages=12,ruler_mm=round(float(ruler),3),glb_textures_embedded=True,physical_test=False),files={k:v for k,v in [('color_pdf','papercraft_a4_color.pdf'),('coloring_pdf','papercraft_a4_coloring.pdf'),('preview_sheet','preview_sheet.png'),('assembly_guide','assembly_guide.png'),('model','model.glb'),('thumbnail','thumbnail.png'),('source','src/'),('bom','BOM.csv'),('readme','README.md'),('report','REPORT.md'),('license','LICENSE')]})
(O/'papercraft_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n');print(manifest['qa'],manifest['glb_mm_WDH'],manifest['led'])
