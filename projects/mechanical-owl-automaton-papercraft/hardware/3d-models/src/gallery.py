"""Home-print kit presentation. Inputs are local Cycles renders, cutouts and section drawings."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from pathlib import Path
import functools,numpy as np
work=Path('work');out=Path('output');ink='#142f42';muted='#466173';brass='#99522d';sea='#176c73';line='#c7cfca';bg='#f7f6ef'
@functools.lru_cache(None)
def ft(sz,style):
    if style in ('cn','cnb'):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if style=='cnb' else 'Regular')+'.ttc',sz,index=2)
    return ImageFont.truetype('/usr/share/fonts/truetype/liberation/Liberation'+style+'.ttf',sz)
def text(x,y,s,sz,c=ink,style='Sans-Bold',anchor='lm'):
    d.text((x,y),s,fill=c,font=ft(sz,style),anchor=anchor)
def ln(p,c=line,w=2):d.line(p,c,w,joint='curve')
def layer(key):
    a=Image.open(work/(key+'.png')).convert('RGBA');return ImageEnhance.Color(ImageEnhance.Contrast(a).enhance(1.07)).enhance(1.13)
def mount(key,rect,shadow=True,crop=None):
    a=layer(key);a=a.crop(crop or a.getbbox());x,y,X,Y=rect;f=min((X-x)/a.width,(Y-y)/a.height);a=a.resize((round(a.width*f),round(a.height*f)),Image.Resampling.LANCZOS);w,h=a.size;left=round((X+x-w)/2);top=round((Y+y-h)/2)
    if shadow:
        for blur,opacity,k in [(.051,62,.45),(.013,103,.34)]:
            s=Image.new('L',im.size);sd=ImageDraw.Draw(s);bx=left+w*.526;by=top+h*.974
            sd.ellipse([bx-w*k,by-h*.044,bx+w*k,by+h*.037],opacity);im.paste('#29242b',mask=s.filter(ImageFilter.GaussianBlur(blur*h)))
    im.paste(a,(left,top),a)
# Seamless warm paper backdrop
x,y=np.meshgrid(np.linspace(-1,1,2000,dtype=np.float32),np.linspace(-1,1,1500,dtype=np.float32));t=np.clip(.29*x*x+.24*y*y+.19*x+.07*y+.03,0,1)
im=Image.fromarray((np.array([255,251,239])-t[...,None]*np.array([48,42,34])).astype('uint8'));mount('hero',(70,70,1930,1394));im.save(out/'thumbnail.png')
im=Image.new('RGB',(2000,1460),bg);d=ImageDraw.Draw(im)
text(70,66,'CREATIVE GUILD     /     PAPERCRAFT                                     Nº 46',25,sea)
text(66,154,'Clockwork Owl',98,ink,'Serif-Bold');text(1930,98,'几何机械发条猫头鹰',43,ink,'cnb','rm');text(1930,161,'220 mm    /    A4 × 7    /    24 PARTS',27,brass,'Sans-Bold','rm');ln([(70,226),(1930,226)],ink,3)
mount('hero',(54,275,975,1320));text(74,1387,'01     展翼姿态   /   Open wings',29,ink,'cnb');ln([(1010,270),(1010,1400)])
for j,(name,cap) in enumerate([('front','正面   /   Front'),('side','转头 90°   /   Quarter turn'),('rear','背面   /   Rear'),('hero','护目镜   /   Lens detail')]):
    x=1030+462*(j%2);y=254+594*(j//2)
    mount(name,(x+21,y+22,x+424,y+471),False,(335,304,842,818) if j==3 else None);text(x+226,y+519,f'0{j+2}    '+cap,25,muted,'cn','mm')
ln([(1050,836),(1925,836)]);im.save(out/'preview_sheet.png')
# Exploded assembly view and axial cutaway
im=Image.new('RGB',(2100,1620),bg);d=ImageDraw.Draw(im)
text(66,53,'46    /    CLOCKWORK OWL                                              CREATIVE GUILD',23,sea);text(62,129,'Assembly guide',83,ink,'Serif-Bold');text(2035,74,'拼装顺序与颈轴剖面',42,ink,'cnb','rm');text(2035,139,'L / R 以面对猫头鹰为准    •    Left and right as seen from the front',26,muted,'cn','rm');ln([(64,198),(2036,198)],ink,3)
a=layer('exploded').resize((1290,1290),Image.Resampling.LANCZOS);im.paste(a,(48,224),a);ln([(1290,237),(1290,1520)])
def call(pos,target,s,c):
    x,y=pos;X,Y=[round(v*1290/490)+k for v,k in zip(target,(48,224))];wd=round(d.textlength(s,font=ft(27,'Sans-Bold')))+36
    end=x+wd if x<X else x;ln([(end,y),((X+end)//2,y),(X,Y)],c,3);d.ellipse((X-8,Y-8,X+8,Y+8),c,'white',3);d.rounded_rectangle((x,y-24,x+wd,y+24),9,c);text(x+wd/2,y,s,27,'white','Sans-Bold','mm')
call((82,285),(168,59),'P23 · P24',brass);call((82,451),(184,109),'P20 · P21',brass);call((82,586),(222,126),'P22',brass);call((979,325),(295,74),'P15 – P19','#a74635');call((984,613),(245,165),'P10','#985814');call((989,759),(257,201),'P9','#985814');call((121,757),(244,228),'P8',sea);call((80,1228),(99,307),'P11 · P12','#3a5982');call((1032,1218),(362,300),'P13 · P14','#3a5982');call((591,1069),(237,291),'P5 · P6',sea);call((405,1166),(223,346),'P7',sea);call((206,1302),(185,383),'P3','#815234');call((1078,1332),(289,400),'P4','#815234');call((275,1453),(196,439),'P1 · P2',ink)
for j,(code,title,en) in enumerate([('01','底座与树枝  P1–P4','Close the plinth. Centre the bough. Add the key.'),('02','躯干与轴座  P5–P9','Close the body. Align the holes in P8 and P9.'),('03','纸轴与双翼  P10–P14','Roll P10. Layer short feathers over long ones.'),('04','头壳与五官  P15–P24','Glue S to P18 and B to P15. Fit eyes and brows.'),('05','试转  −90° ↔ +90°','Lower the dry spindle into P9. Turn gently.')]):
    y=262+j*133;text(1345,y,code,33,brass);text(1425,y,title,32,ink,'cnb');text(1425,y+48,en,24,muted,'Sans-Regular');ln([(1345,y+91),(2032,y+91)])
text(1345,947,'双环轴座  /  Neck section',32,ink,'cnb');text(1345,998,'示意，间隙放大  •  Clearance exaggerated',23,muted,'cn')
for x in [1664]:
    def rect(x0,y0,x1,y1,c):d.rectangle((x+x0,y0,x+x1,y1),fill=c)
    rect(-193,1062,193,1082,'#b95b4d');rect(-65,1083,-33,1097,'#99522d');rect(33,1083,65,1097,'#99522d');rect(-65,1094,-52,1371,ink);rect(52,1094,65,1371,ink)
    for s in [-1,1]:
        for x0,x1,y0,y1,c in [(86,152,1124,1138,'#d49230'),(138,152,1138,1210,'#d49230'),(86,152,1210,1224,'#d49230'),(86,197,1226,1241,sea)]:rect(*[min(x0*s,x1*s),y0,max(x0*s,x1*s),y1],c)
    ln([(x,1120),(x,1330)],brass,4);d.polygon([(x-13,1310),(x,1341),(x+13,1310)],brass)
    text(1354,1070,'P18',27);text(1354,1159,'P9',27);text(1354,1232,'P8',27);text(1354,1341,'P10',27);ln([(1414,1341),(1599,1341)],ink,2);text(1868,1128,'Ø24 mm',25,brass);text(1805,1339,'Ø22.5 mm',25,ink)
text(1345,1443,'只粘 S 舌，轴身与圆孔保持干燥。',30,sea,'cnb');text(1345,1492,'Glue the S tabs only. Keep the shaft and bores dry.',25,muted,'Sans-Regular')
ln([(64,1535),(2036,1535)],ink);text(65,1571,'先干拼，再薄涂白胶。  /  Dry-fit before gluing.',26,muted,'cn');text(2035,1571,'A4    /    100%    /    160–200 g/m²',25,sea,'Sans-Bold','rm');im.save(out/'assembly_guide.png')
