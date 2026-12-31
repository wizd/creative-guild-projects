"""Compose product photography and a numbered exploded assembly plate from Blender renders."""
from PIL import Image,ImageDraw,ImageFont,ImageFilter, ImageEnhance, ImageChops
import numpy as np, math,random
from pathlib import Path
from functools import lru_cache
W=Path('work');O=Path('output');navy='#112640';teal='#116868';gold='#ffbc49';gray='#456077';white='#ffffff'
@lru_cache(None)
def font(sz,b,z):
    if z:return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',sz,index=2)
    return ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-'+('Bold' if b else 'Regular')+'.ttf',sz)
def text(d,x,y,s,n,c=navy,b=True,anchor='lm'):
    ft=font(n,b,any(ord(k)>255 for k in s));d.text((x,y),s,fill=c,anchor=anchor,font=ft)
    xx=d.textbbox((x,y),s,font=ft,anchor=anchor);assert xx[2]<=d._image.width-8 and xx[0]>=0,(s,xx)
def backdrop(w,h):
    rng=np.random.default_rng(44);x=np.linspace(-1,1,w,dtype='float32')[None,:];y=np.linspace(-1,1,h,dtype='float32')[:,None]
    gl=np.exp(-((x+.05)**2*2+(y+.1)**2*1.5));halo=np.exp(-((x-.5)**2*3.6+(y+.32)**2*3.2));purple=np.exp(-((x+.74)**2*4+(y-.53)**2*12))
    noise=rng.normal(0,.92,(h,w)).astype('float32');a=np.stack([(v+gl*t+halo*u+purple*q+noise).clip(0,255) for v,t,u,q in [(7,26,5,21),(15,47,10,8),(33,70,31,35)]],axis=-1).astype('uint8');im=Image.fromarray(a);d=ImageDraw.Draw(im,'RGBA');r=random.Random(44)
    for i in range(int(w*h/4700)):
        x=r.randint(0,w);y=r.randint(0,int(.79*h));rad=r.choices([.6,1,1.6,2.3],[.4,.42,.14,.04])[0];alpha=r.randint(60,194);c=(210,233,255,alpha)
        if i%103==0:
            for k in (4,9):d.line((x-k,y,x+k,y),fill=(191,226,255,80),width=1);d.line((x,y-k,x,y+k),fill=(191,226,255,80),width=1)
        d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=c)
    return im
def subject(name):
    im=Image.open(W/(name+'.png')).convert('RGBA');a=im.getchannel('A');im=ImageEnhance.Color(im.convert('RGB')).enhance(1.34);im=ImageEnhance.Contrast(im).enhance(1.095);im.putalpha(a);return im.crop(a.getbbox())
def fit(img,w,h):
    f=min(w/img.width,h/img.height);return img.resize((round(img.width*f),round(img.height*f)),Image.Resampling.LANCZOS)
thumb=backdrop(2048,1536);hero=subject('hero');shadow=Image.new('L',thumb.size);ImageDraw.Draw(shadow).ellipse((394,1240,1706,1462),fill=188);thumb.paste('#020715',mask=shadow.filter(ImageFilter.GaussianBlur(59)))
thumb.paste(hero,((2048-hero.width)//2,88),hero);thumb.save(O/'thumbnail.png')
# Multi-view sheet with one clear view of each subassembly.
im=Image.new('RGB',(2400,1760),'#edf2f6');d=ImageDraw.Draw(im);d.rectangle((0,0,2399,178),fill=navy)
text(d,70,81,'OrigamiScope',72,white);text(d,580,87,'折纸展开式深空望远镜',40,'#b4dcd9');text(d,2325,82,'209.6  ×  144.8  ×  135 mm',40,gold,True,'rm')
for j,(file,en,cn,legend) in enumerate([('hero','FLIGHT VIEW','展开状态','18 HEX MIRRORS'),('front','FRONT','正视','3 + 12 + 3'),('top','HIGH ANGLE','高角度俯视','5 SHIELD LAYERS'),('rear','REAR','背撑位置','2 BRACES')]):
    x=44+j%2*1175;y=213+j//2*770;w,h=1137,736
    panel=backdrop(w,h) if j==0 else Image.new('RGB',(w,h),'#ffffff' if j==1 else '#dce5ef' if j==2 else '#bacddd')
    color=white if not j else navy;obj=fit(subject(file),w-192,h-108);panel.paste(obj,((w-obj.width)//2,81+(h-102-obj.height)//2),obj)
    q=ImageDraw.Draw(panel);text(q,32,39,'0%d    /    '%(j+1)+en,30,color);text(q,w-31,40,cn,28,color,True,'rm');q.line((33,70,w-33,70),fill='#8ba6b8',width=1);text(q,28,h-26,legend,20,'#a4d9e2' if not j else gray)
    im.paste(panel,(x,y))
im.save(O/'preview_sheet.png')
# Projected locations below correspond to the 24 degree exploded plate in scene.py.
im=Image.new('RGB',(2260,2150),'#f5f7fa');d=ImageDraw.Draw(im);d.rectangle((0,0,2259,191),fill=navy)
text(d,62,72,'OrigamiScope',68,white);text(d,65,146,'44     /     CREATIVE GUILD      •      SPACE ENGINEERING',25,'#a9cbdf');text(d,2199,71,'分层拼装指南',52,white,True,'rm');text(d,2196,143,'ASSEMBLY GUIDE     /     A4     01 – 08',28,gold,True,'rm')
a=Image.open(W/'exploded.png');im.paste(a,(-64,215),a);d=ImageDraw.Draw(im)
def call(tag,xy,top,right=False,fill=navy):
    x=xy[0]*2-64;y=xy[1]*2+215;l=1150 if right else 46;end=l if right else l+153;knee=end-51 if right else end+51
    d.line([(end,top),(knee,top),(x,y)],fill='#425771',width=3);d.ellipse((x-7,y-7,x+7,y+7),fill=white,outline=navy,width=3);d.rounded_rectangle((l,top-26,l+153,top+26),radius=10,fill=fill);text(d,l+76,top,tag,26,white,True,'mm')
call('P11',(308,148),342,False,'#a04133');call('P14/B',(263,224),569,False,'#165882');call('P12',(308,259),737,False,'#a04133');call('P13',(386,265),826,True,'#a04133')
call('P8',(517,150),337,True,teal);call('P9 ×18',(480,188),487,True,'#955412');call('P10',(375,190),654,True,teal)
for i in range(5):call('P'+str(7-i),(235-i*6,440+i*57),1091+i*114,False,['#66548f','#615790','#59568c','#464879','#333659'][i])
for i in range(4):call('S'+str(6-i),(410,481+i*56),1182+i*112,True,'#3e4764')
call('P2',(314,754),1721);call('P1',(277,833),1881)
d.line((1344,240,1344,1982),fill='#c9d4e0',width=3)
def step(num,y,cn,en,lines):
    d.ellipse((1399,y-30,1459,y+30),fill=teal);text(d,1429,y,str(num),34,white,True,'mm');text(d,1486,y,cn,36);text(d,1486,y+52,en,25,teal)
    for i,v in enumerate(lines):text(d,1400,y+117+i*44,v,27,gray,False)
step(1,277,'底座与巴士','P1   +   P2     /     BASE & BUS',['同号胶舌贴在盒壁内侧。P2 居中贴在 P1 上。','铭牌、长尖与金色镜面都朝前。','Close both boxes. Centre P2 over the deck mark.','Face the nameplate toward the long shield tip.'])
step(2,600,'五层遮阳罩','P3 → S3 → P4 → S4 → P5 → S5 → P6 → S6 → P7',['从最大层开始，逐层缩小。隔条折成 4 mm 扁管。','四个尖端只微折，中心压平，勿粘合各层边缘。','Start with the widest sheet. Add one 4 mm sleeve','between layers. Keep the centre flat and tips free.'])
step(3,931,'主镜与探测器','P8   +   P9   +   P10     /     MIRROR & DETECTOR',['P8B 背板贴齐底边，20、22 号接左右三角撑。','叠贴镜片时避开翼轴。探测器脚贴 25、26。','Align P8B with the lower edge. Add both braces.','Keep hinges clear. Fit the tower to pads 25 and 26.'])
step(4,1256,'副镜与三点支撑','P11 – P14     /     SECONDARY & TRIPOD',['P14 与 P14B 白背相贴，28 在上。三根桁架折成槽形。','先粘副镜，再试放主镜端。两镜相距约 64 mm。','Join the secondary discs, 28 up. Fold U channels.','Fit the small mirror first. Dry-fit all three feet.'])
for i,(l,r) in enumerate([('P11    /    TOP','27  →  28'),('P12    /    LEFT','29  →  30'),('P13    /    RIGHT','31  →  32')]):
    yy=1570+i*60;d.line((1400,yy-30,2195,yy-30),fill='#cdd5df',width=2);text(d,1411,yy,l,27);text(d,2190,yy,r,29,'#a04133',True,'rm')
step(5,1790,'立起主镜，轻展双翼','19   +   21   +   23     /     MOUNT & DEPLOY',['19 号脚居中，21 在左，23 在右。胶干后再动翼。','Mount all three feet. Let dry before moving the wings.'])
d.rectangle((0,2026,2259,2149),fill=navy);text(d,58,2087,'100%    /    A4    •    160–200 g/m²',31,white);text(d,2200,2086,'分色仅作定位，间距为示意。   Colors identify parts. Spacing is exaggerated.',29,white,False,'rm');im.save(O/'assembly_guide.png')
