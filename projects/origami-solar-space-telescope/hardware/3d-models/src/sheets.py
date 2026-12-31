"""Lay out 300 dpi true-size print sheets. No external font embedding or network access."""
import runpy
from pathlib import Path
globals().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('design.py'))).items() if not k.startswith('__')})
from PIL import ImageOps
from shapely.affinity import translate
names=['Flight deck  /  星空底座与巴士']+['Thermal shield  /  遮阳罩 0%d'%n for n in range(1,6)]+['Primary mirror  /  蜂窝主镜','Optics  /  探测器与副镜']
sub=['P1   +   P2','P3   +   S3','P4   +   S4','P5   +   S5','P6   +   S6','P7','P8   +   P9','P10   –   P14']
# Exact filled polygons, including every glue flap, not bounding box approximations.
checks=[]; folded=[];minmargin=999
for pg in range(1,9):
    pool=[p for p in parts if p.page==pg];dist=[];ov=[]
    for a in pool:
        x,y,u,v=a.placed.bounds;minmargin=min(minmargin,x,y,210-u,297-v);assert box(10,23,200,277).covers(a.placed)
        for i,j,k in a.creases:folded.append(k)
    for a,b in itertools.combinations(pool,2):
        ov.append(a.placed.intersection(b.placed).area);dist.append(a.placed.distance(b.placed))
    assert sum(ov)<1e-8 and min(dist,default=50)>2
    checks.append(dict(page=pg,parts=len(pool),pairs_tested=len(ov),intersection_mm2=sum(ov),minimum_clearance_mm=round(min(dist),3) if dist else None))
for i,(x,y) in enumerate(centers):
    c=Polygon(ngon(x,y,R));assert next(p for p in parts if p.id=='P8').outline.covers(c)
    assert all(c.distance(Polygon(ngon(u,v,R)))>.25 for u,v in centers[:i]);assert min(abs(abs(x)-H)-R for x,y in centers)>.25

def rules(p,pg):
    dark=INK if not p.bw else '#191919';accent='#186867' if not p.bw else '#303030'
    p.poly(ngon(15,14,4.2),dark,dark);p.poly(ngon(15,14,2.9),GOLD,dark);p.poly(ngon(15,14,1.6),DARK,dark)
    p.text(22,14,'OrigamiScope',5.8,dark,True,'lm');p.text(68,14,names[pg-1],3.8,dark,True,'lm');p.text(174,14,sub[pg-1],3.1,accent,True,'rm');p.text(199,14,'0%d / 08'%pg,3.7,dark,True,'rm');p.line([(11,21),(199,21)],dark,.25)
    p.line([(11,279),(199,279)],SKY,.17);p.line([(11,284),(21,284)],'#111111',.26,raw=True);p.text(23,284,'剪 Cut',2.55,dark,True,'lm')
    for x,k,s in [(40,'M','山 Mountain'),(76,'V','谷 Valley')]:
        foldline(p,(x,284),(x+12,284),k);p.text(x+14,284,s,2.55,dark,True,'lm')
    p.text(111,284,'A4   /   100%    ·    50 mm',2.65,dark,True,'lm')
    p.line([(149,285),(199,285)],dark,.3)
    for i in range(51):p.line([(149+i,285),(149+i,285-(3 if i%10==0 else 1.8 if i%5==0 else .85))],dark,.17)

def note(p,x,y,title,lines,size=2.85):
    p.text(x,y,title,3.65,'#186867',True,'lm')
    for j,l in enumerate(lines):p.text(x,y+6.1+j*5,l,size,INK,False,'lm')
def label(p,x,y,s):p.text(x,y,s,2.96,'#2a586e',True,'lm')
def arrows(p,x,y):
    p.line([(x-2,y-2),(x,y),(x+2,y-2)],'#32747f',.45)
def captions(p,pg):
    if pg==1:
        label(p,12,28,'P1   /   DISPLAY BASE');label(p,126,28,'P2   /   SPACECRAFT BUS')
        note(p,126,151,'01    先量再剪  /  SCALE',['实际大小打印，关闭适应页面。','实测页脚标尺应为 50 mm。','Print at 100%. Check the 50 mm bar.'])
        note(p,126,178,'02    盒体  /  BOXES',['先压虚线，沿最外围黑实线剪。','按同号把胶舌粘到侧壁内面。','Score first. Cut only the perimeter.','Match numbers on the inside.'])
        note(p,13,222,'03    对准星空台  /  STACK',['合拢 P1 和 P2，最后封底。把 P2 底面粘在 P1 顶部定位框里。','星空台铭牌、遮阳罩长尖和主镜金面都朝前。','Close both boxes. Centre the bus inside the deck rectangle.','The nameplate, long shield tip and gold mirror all face forward.'])
        note(p,13,256,'04    涂色版  /  COLORING',['先涂色再剪。留白胶舌和配对框，装配图用色只作分组。','Color before cutting. Leave tabs and glue pads blank.'])
        for i,(w,y,c,s) in enumerate([(18,226,SKY,'P2'),(34,249,NAVY,'P1')]):
            x=163;h=8 if i==0 else 5; pts=[(x-w,y),(x-w+9,y-6),(x+w,y-6),(x+w-9,y)]
            p.poly(pts,LILAC,INK);p.poly(rect(x-w,y,2*w-9,h),c,INK);p.poly([pts[2],pts[3],(x+w-9,y+h),(x+w,y-6+h)],'#5a6495',INK);p.text(x-4,y+h/2,s,3,PAPER)
        arrows(p,159,240);p.text(160,262,'FRONT   /   正面',2.8,NAVY)
    elif pg<=6:
        k=pg+1;label(p,13,32,'P%d   /   LAYER 0%d'%(k,k-2));p.text(13,39,'长尖朝前   ↓',3.06,NAVY,True,'lm');p.text(13,45,'LONG TIP DOWN',2.5,NAVY,False,'lm')
        note(p,148,32,'折痕  /  5°',['两侧向下，前后微抬。','细浅纹路只作装饰。','Bend sides down, tips up.','Ignore thin panel lines.'],2.7)
        if k<7:
            note(p,123,242,'S%d    层间隔条  /  SPACER'%k,['折成 4 mm 高的空心扁管，粘合接缝。','放在本层方框上，再居中粘 P%d。'%(k+1),'Close the sleeve. Glue it over the box.','Centre P%d on top, long tips aligned.'%(k+1)],2.75)
            p.line([(124,271),(174,271),(174,267),(124,267),(124,271)],INK,.27);p.text(178,269,'4 mm',2.7,NAVY,True,'lm')
        else:
            note(p,13,241,'P7    最上层  /  UPPER DECK',['本层不加隔条。先在桌上装好镜组，最后把 19 号脚粘在中央，21、23 号撑脚粘在两侧。','No spacer here. Build the optics flat first. Mount foot 19 between braces 21 and 23.','从正面看，21 在左、23 在右，主镜背面朝短尖。  Rear braces point to the short tip.'])
    elif pg==7:
        label(p,13,28,'P8   /   12 + 3 + 3');label(p,122,28,'P8L');label(p,160,28,'P8R');label(p,173,96,'P8B');label(p,173,102,'背板');label(p,173,108,'BACK')
        label(p,13,152,'P9   /   18   MIRROR TILES     ·     选装加厚层，按列由上至下粘贴。   Optional overlays, top to bottom by column.')
        for i in range(18):
            label(p,15+31*(i%6),161+31*(i//6),'%02d   %s'%(i+1,['C','L','R','WL','WR'][0 if i<4 else 1 if i<8 else 2 if i<12 else 3 if i<15 else 4]))
        note(p,13,254,'轻折镜翼  /  HINGES',['C 中列，L / R 内列，WL / WR 两翼。27、29、31 对准桁架。两条铰线不涂胶。','Keep folds clear. Match 27 / 29 / 31 to the trusses. Glue P8B low on the back, flush at the foot.'])
    else:
        label(p,16,31,'P10   /   DETECTOR');label(p,106,31,'P14    FRONT');label(p,148,31,'P14B    BACK')
        note(p,104,73,'副镜  /  SECONDARY',['两片白背相贴，28 朝上。','Glue back to back, 28 at the top.'])
        for i,s in enumerate(['P11   TOP','P12   L','P13   R']):label(p,17+i*30,105,s)
        note(p,106,106,'三根桁架  /  CHANNELS',['两长边向背面折成槽形，保留 4 mm 中面。','上端接副镜背面，下端接金色主镜。','Fold the sides back into a U section.','Small end numbers face their matches.'])
        for j,(num,tip,base) in enumerate([(11,28,27),(12,30,29),(13,32,31)]):
            y=141+j*8;p.text(106,y,'P%d     %d    →    P14B        /        %d    →    P8'%(num,tip,base),3.45,NAVY,True,'lm')
        p.line([(110,175),(110,168),(118,168),(118,175)],NAVY,.55);label(p,123,171,'4 mm    /    END VIEW   截面')
        note(p,13,211,'P10    中心塔  /  INSTRUMENT',['先粘 24，折盖后粘 33–35，25 和 26 向外翻，粘到主镜中心。','Close seam 24 and lid tabs 33–35. Turn 25 and 26 out onto the centre of P8.'])
        note(p,13,238,'P11–P14    架起副镜  /  TRIPOD',['主镜平放，金面朝上。先在副镜背面粘三根桁架，再将三个自由端对号试摆，居中后固定。','Lay the gold array face up. Fit the three channels to the secondary first, then dry-fit the feet.','副镜与主镜平行，间距约 64 mm。   Keep the mirrors parallel, about 64 mm apart.'])
# One lossless raster per page. A4 media boxes in points, independently of screen or driver settings.
def pdf(path,bw):
    objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Count 8 /Kids ['+b' '.join(('%d 0 R'%(3+3*i)).encode() for i in range(8))+b'] >>']; ww,hh=round(210*D),round(297*D)
    for pg in range(1,9):
        img=Image.new('RGB',(ww,hh),PAPER);p=Pen(img,bw=bw);rules(p,pg);captions(p,pg)
        for a in parts:
            if a.page==pg:a.draw(img,bw)
        if bw:img=img.convert('L')
        img.resize((620,877),Image.Resampling.LANCZOS).save(W/('sheet%d_%d.png'%(bw,pg)))
        if pg==7 or pg==8:img.save(W/('full%d_%d.png'%(bw,pg)))
        raw=zlib.compress(img.tobytes(),6);space='Gray' if bw else 'RGB';i=len(objs)+1
        objs.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.275591 841.889764] /Resources << /XObject << /P %d 0 R >> >> /Contents %d 0 R >>'%(i+1,i+2)).encode())
        objs.append(('<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /Device%s /BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n'%(ww,hh,space,len(raw))).encode()+raw+b'\nendstream')
        cmd=b'q 595.275591 0 0 841.889764 0 0 cm /P Do Q';objs.append(('<< /Length %d >>\nstream\n'%len(cmd)).encode()+cmd+b'\nendstream')
    with open(path,'wb') as f:
        f.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');offsets=[0]
        for i,o in enumerate(objs,1):offsets.append(f.tell());f.write(('%d 0 obj\n'%i).encode()+o+b'\nendobj\n')
        x=f.tell();f.write(('xref\n0 %d\n0000000000 65535 f \n'%len(offsets)).encode())
        for v in offsets[1:]:f.write(('%010d 00000 n \n'%v).encode())
        f.write(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(len(offsets),x)).encode())
for bw in [False,True]:pdf(OUT/('papercraft_a4_coloring.pdf' if bw else 'papercraft_a4_color.pdf'),bw)
qa=dict(status='PENDING',zero_overlap=True,all_fit_paper=True,min_clearance_mm=min(c['minimum_clearance_mm'] for c in checks if c['minimum_clearance_mm']),min_cut_margin_mm=minmargin,pages=checks,rigid_face_tolerance_mm=1e-5,paired_tabs_verified=len(tabs),physical_test=False)
manifest=dict(title='OrigamiScope: Deployable Hex-Mirror Space Telescope 3D Papercraft',slug='origami-solar-space-telescope',category='papercraft',license='MIT',paper='A4',paper_mm=[210,297],dpi=300,pixels=[2480,3508],difficulty='hard',target_height_mm=135,face_count=sum(len(s['xyz'])-2 for s in surfaces if not s['detail']),face_count_basis='triangles in structural mesh, before optional laminated detail and excluding glue flaps',print_panels=sum(a.faces for a in parts),island_count=len(parts),page_count=8,glue_tab_pairs=len(tabs),estimated_build_minutes=180,recommended_paper_gsm='160–200',folds=dict(mountain=folded.count('M'),valley=folded.count('V')),qa=qa,dimensions_mm_LWH=[209.589,144.844,135],mirror_segments=18,thermal_sheets=5,channels=hinges,islands=[dict(id=a.id,page=a.page,group=a.group,face_count=sum(len(s['xyz'])-2 for s in a.shapes),glue_tabs=a.nt,fold_lines=len(a.creases),bbox_mm=[round(x,4) for x in a.placed.bounds]) for a in parts],pairs=[dict(number=i,tab=tabs[i],mate=targets[i]) for i in sorted(tabs)],files=dict(color_pdf='papercraft_a4_color.pdf',coloring_pdf='papercraft_a4_coloring.pdf',preview_sheet='preview_sheet.png',assembly_guide='assembly_guide.png',model='model.glb',cover='thumbnail.png',bom='BOM.csv',source='src/'))
(OUT/'papercraft_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n');print(qa)
