"""Print single sided, A4 landscape. Cut at the middle horizontal rule and accordion fold."""
import sys,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]);fontdir=Path(os.getenv('ARC_FONT_DIR','/usr/share/fonts/opentype/noto'))
w,h=3508,2480;im=Image.new('RGB',(w,h),'#ffffff');d=ImageDraw.Draw(im);navy='#16334a';gold='#a46123';teal='#116c6e'
def text(x,y,t,pt,col=navy,bold=False):
    font=ImageFont.truetype(str(fontdir/('NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc')),pt,index=2)
    assert font.getlength(t)<w/4-130,(t,font.getlength(t));d.text((x,y),t,col,font,anchor='lt')
contents=[('01','底面的第一道门','The first gate','双菱纹朝自己，盒底前缘藏着\n一枚偏向右边的小滑片。','向盒子右侧推 16 mm，扶住它，\n再去看前面两枚方钮。','Face the twin diamonds. Slide the\nunderside tab right 16 mm. Hold it\nwhile you start the next move.'),
('02','同一把锁','Two windows','前面两枚方钮连接同一根长键，\n任选一枚，顺着斜槽走。','先下 1 mm，然后右移 5 mm\n同时下移 4.5 mm，最后再向下\n1.5 mm，落到右下端。','Either button works. Move down 1,\nright 5 while descending 4.5, then\ndown 1.5 mm to the lower right.'),
('03','星盘的暗号','Read the sky','两枚方钮中间的图形指向答案。\n找到转盘边缘相同的符号。','从顶面看顺时针转 90°。\n让右侧小四芒星对准前轨三角，\n此时轮底开口正对右侧。','Turn clockwise 90° as seen from\nabove. Align the small four-pointed\nstar with the front triangle.'),
('04','取出钥匙','The hidden key','右面上沿有一块金色小片，\n用指甲勾住它两侧的浅槽。','朝右水平抽出钥匙。\n保持圆销朝上、短翅朝下，\n平端仍然朝右。','Pull the brass key straight out to\nthe right. Keep its peg up, its fin\ndown and the flat end to the right.'),
('05','另一侧的门','Across the box','保持钥匙的方向，移到左面\n靠后的小孔，平端先入。','向右送 4.5 mm，再压入 8 mm。\n继续按住钥匙，使上下两道\n插销同时退开。','Insert into the rear of the left face.\nTake up 4.5 mm, then push 8 mm\nmore. Keep the key pressed.'),
('06','借用重力','Let gravity work','托住盒子，先不要推顶盖。\n抬起前缘，使背面朝下。','按住钥匙，后倾约 60° 或更多，\n让小闩向后滑入固定导轨。\n切勿敲击。','Tilt the back down about 60° or\nmore. Allow the bolt to slide back.\nDo not push sideways on the lid.'),
('07','打开宝舱','The reveal','维持后倾与钥匙压力，\n抓住盖板的侧缘。','轻推顶盖向右 73.5 mm。\n触到止挡就停，托稳后放平。\n请保管好钥匙。','Still tilted, slide the cover right\n73.5 mm. Stop gently. Support the\nlid, level the box and keep the key.'),
('R','交给下一位','Reset for replay','压钥匙、后倾、向左合盖。\n前倾回闩，慢松钥匙再取出。','销朝上先入右侧。逆转 90°\n使圆点朝前。底片向左推到底\n抬回长键，确认盖已锁好。','Hold key. Tilt back to close, then\nforward to lock. Return key at right.\nDial back to dot. Slide tab left.')]
for i,(tag,title,en,hint,solution,english) in enumerate(contents):
    x=round((i%4)*w/4)+74;y=(i//4)*h//2
    text(x,y+86,'ARCANABOX     /     48      •      '+tag,36,teal,True);d.line((x,y+155,x+714,y+155),fill=teal,width=5)
    text(x,y+203,title,65,navy,True);text(x,y+309,en,41,gold,True)
    for arr,top,step,pt,col in [(hint,433,66,40,navy),(solution,640,64,40,teal),(english,925,54,34,navy)]:
        for r,line in enumerate(arr.splitlines()):text(x,y+top+r*step,line,pt,col)
for n in range(1,4):
    for y in range(36,h-40,37):d.line([(n*w//4,y),(n*w//4,y+17)],'#9fafb6',3)
d.line([(38,h//2),(w-38,h//2)],'#6b7d83',3)
im.save(root/'Pocket-guide.pdf',resolution=300,quality=94)
