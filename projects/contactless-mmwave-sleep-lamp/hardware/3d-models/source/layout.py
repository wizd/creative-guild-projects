# SPDX-License-Identifier: MIT
# Optional contact sheet. Python 3 + Pillow + Noto Sans CJK.
from PIL import Image, ImageDraw, ImageFont
bg='#f6f4ee';ink='#252f38';rust='#994721';fig=Image.new('RGB',(1800,1280),bg);d=ImageDraw.Draw(fig)
def text(pos,line,size=24,color=ink,bold=False):
    f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size,index=2);d.text(pos,line,color,font=f,anchor='lm')
text((63,66),'SleepHalo',53,ink,True);text((396,71),'内部装配   /   Assembly views',29);text((1360,74),'CREATIVE GUILD      •      058',24,rust,True)
labels=[('配重槽','Ballast pocket','P01    /    Ø82.8 mm'),('主控与电源','Main board & power','Ø115 mm    /    USB-C'),('雷达托架','Radar cradle','P04    /    +15°    /    LD2410B'),('后部开孔','Rear port','P02    /    13 × 7 mm'),('散热与灯环','Light engine','P03    /    24 × RGBWW    /    PCD 84 mm'),('触摸环背面','Touch electrode','P06    /    Ø46 × Ø34 mm')]
for k,(cn,en,det) in enumerate(labels):
    x=62+568*(k%3);y=141+548*(k//3);d.line((x,y,x+536,y),fill='#cec7b9',width=2);im=Image.open('work/inspection%d.png'%k).convert('RGBA').resize((536,369),Image.Resampling.LANCZOS);fig.paste(im,(x,y+22),im);text((x+8,y+432),'0'+str(k+1),25,rust,True);text((x+75,y+432),cn+'   /   '+en,25,ink,True);text((x+75,y+479),det,21,rust)
fig.save('output/renders/assembly.png')
