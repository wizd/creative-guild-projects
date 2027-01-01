"""Compose the manual from Cycles views. No network or included font files."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
W=Path('work');O=Path('output');D='#102A3A';P='#FAF7EF';B='#216D72';T='#25B4A8';C='#FFEBCA';Y='#FFB431';R='#EC5731';G='#D9E2DA'
def f(sz,kind='zh'):
 if kind=='zh':return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',sz,index=2)
 return ImageFont.truetype('/usr/share/fonts/truetype/liberation/Liberation'+{'b':'Sans-Bold','i':'Sans-BoldItalic','m':'Mono-Bold'}[kind]+'.ttf',sz)
def text(x,y,s,n,kind='zh',c=D,anc='lm'):
 d.text((x,y),s,c,font=f(n,kind),anchor=anc)
def header(tag,sub):
 d.rectangle((0,0,1800,147),fill=D)
 for i,c in enumerate((T,Y,R)):
  x=58+32*i;d.polygon([(x,102),(x+25,102),(x+53,40),(x+28,40)],c)
 text(201,72,'BOOMHORN',72,'i',P);text(678,74,'RETRO',51,'i',Y);text(1742,52,tag,34,'b',P,'rm');text(1742,100,sub,25,'zh','#B3DDDA','rm')
def crop(file,x,y,w,h):
 im=Image.open(file).convert('RGB');a,b=im.size;k=max(w/a,h/b);im=im.resize((round(a*k),round(b*k)),Image.Resampling.LANCZOS);l=(im.width-w)//2;t=(im.height-h)//2;img.paste(im.crop((l,t,l+w,t+h)),(x,y))
img=Image.new('RGB',(1800,1798),P);d=ImageDraw.Draw(img);header('01    /    PRODUCT VIEWS','复古手提音响    •    被动声学手机支架     /     BH–113')
crop(O/'thumbnail.png',44,181,1064,646);crop(W/'fit.png',1123,181,633,646)
for x,y,title,n in [(44,868,'整机视图   /   210 × 115 × 85 mm',1),(1123,868,'插槽试配示意   /   76 × 10.5 mm',2)]:
 text(x,y,'%02d'%n,29,'m',R);text(x+60,y,title,28)
for i,(name,caption,sub) in enumerate([('deck','顶盖   /   DECK','84 × 14 mm 插槽，提手向前折平'),('inside','内部   /   CORE','开壳视图，双号角对接分流箱'),('rear','背面   /   BACK','20 × 16 mm 走线口，穿线后再合盖')]):
 x=44+574*i;crop(W/(name+'.png'),x,931,560,442);text(x,1425,'%02d'%(i+3),29,'m',R);text(x+60,1425,caption,28);text(x,1473,sub,25,'zh',B)
d.line((44,1532,1756,1532),G,3);text(44,1591,'BOOMHORN   /   BH–113',32,'i');text(44,1652,'单声源分流，经两组三段式十二边形号角向前出声。',31);text(44,1707,'图为数字装配预览。提手仅作装饰，承重、适配性与增益需实物验证。',26,'zh',B)
text(1756,1591,'CREATIVE GUILD    /    BATCH 03',27,'m',B,'rm');text(1756,1707,'PAPERCRAFT     •     MIT',24,'m',B,'rm');img.save(O/'preview_sheet.png')
steps=[('折承重梁','BASE + BEAM','P1   P2','P1 翻至白面朝上，03 朝前。05 收口。','P2 左距 22、前距 49 mm，线孔朝后。'),('搭集音箱','SOUND CHAMBER','P3   P3s   P4r   P4','先把右示的 P3s 装入箱内中央，粘 81–84。','封 P3 后，叠粘三孔补强片，再围上 P4。'),('卷双号角','TWIN HORNS','P5a–c   P6a–c','印花向内，小圈 a 接中圈 b，再接大圈 c。','每圈先合径向缝。字母 A–L 逐一对齐。'),('对接前板','BAFFLE','P3   P5   P6   P7','小口 11、15 对 P3，大口 14、18 贴 P7 背面。','先试合全部接口，再把 P3 固定到 P2 顶面。'),('合围机身','SHELL','P7   P8   P9L/R','先试穿线，再按 01–04 粘底边，51–54 粘侧边。','左右均以面对正面为准。合盖前检查通道。'),('盖顶与装饰','FINISH','P10   P11   P12a–c   P13','对齐插槽粘 41–44 和 55–58。贴仓门与推子。','71、72 粘提手。放手机前，向前折平提手。')]
img=Image.new('RGB',(1800,2440),P);d=ImageDraw.Draw(img);header('02    /    ASSEMBLY','分色拼装图     •     先压折、再试合、最后薄涂胶')
for i,(title,eng,ids,l1,l2) in enumerate(steps):
 x=44+i%2*866;y=189+i//2*700;d.rounded_rectangle((x,y,x+846,y+675),radius=16,fill='#FFFFFF',outline=G,width=2);d.rounded_rectangle((x+24,y+24,x+91,y+83),radius=9,fill=D);text(x+58,y+54,'%02d'%(i+1),31,'m',P,'mm');text(x+110,y+51,title,35);text(x+819,y+52,eng,25,'m',B,'rm')
 im=Image.open(W/f'step{i}.png').convert('RGBA');im=im.crop(im.getbbox());im.thumbnail((752,375),Image.Resampling.LANCZOS);img.paste(im,(x+(846-im.width)//2,y+101+(375-im.height)//2),im)
 text(x+30,y+517,ids,30,'m',R);text(x+30,y+573,l1,26);text(x+30,y+618,l2,26)
text(50,2335,'A4   /   100%     •     50 mm',29,'m');text(1750,2335,'实线剪开     /     虚线山折     /     点划线谷折     /     编号舌片贴在背面或指定胶位',25,'zh',B,'rm');text(50,2395,'BH–113     /     CREATIVE GUILD',22,'m',B);text(1750,2395,'提手不可承重。先用等重替代物试放，保持充电线松弛。',24,'zh',D,'rm');img.save(O/'assembly_guide.png')
