from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
im=Image.new('RGB',(1800,1200),'#faf8f1');d=ImageDraw.Draw(im);ink='#263b39';green='#167469';faint='#496460'
def txt(x,y,s,size=24,col=ink,b=False):d.text((x,y),s,font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',size,index=2),fill=col,anchor='lm')
txt(75,60,'CALMCAPY     /     CC40                                    03    +    INSERT',21,green,True);txt(72,128,'从三仓胆到腹袋',49,ink,True);txt(1040,134,'净样尺寸  mm      /      按 01 → 02 → 03 装入',25,faint);d.line((75,187,1725,187),fill='#c5d1ca',width=2)
a=Image.open('work/insert.png');a.thumbnail((920,1040));im.paste(a,(62,113),a)
for y,tag,name,size,body in [(317,'01     P17','双道封口三仓胆','106 × 172',['长边开口，翻正后按两道横线分仓。','均分配重，清空针路，再逐仓双缉。']),(572,'02     P18','纯棉外护套','120 × 186',['将已封口的三仓胆整体放入护套。','双缉封边，检查四角和缝隙有无漏料。']),(827,'03     P15 + P16','腹部拉链袋','144 × 224',['隐形尼龙拉链 200 mm，两端各余 12 mm。','装入整包，展平后再拉合，避开绒毛。'])]:
    txt(1040,y-31,tag,22,green,True);txt(1040,y+18,name,35,ink,True);txt(1502,y+18,size,29,ink,True);txt(1040,y+75,body[0],25,faint);txt(1040,y+117,body[1],25,faint)
d.line((75,1050,1725,1050),fill='#c5d1ca',width=2);txt(74,1114,'仅拆取内胆。玻璃珠版限常温，未验证的自制籽包勿微波。清洗外皮前先取出整包、拆下柚子。',27,'#8d4825',True);im.save('output/renders/insert_guide.png')
