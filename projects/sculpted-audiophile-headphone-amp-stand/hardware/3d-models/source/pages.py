# SPDX-License-Identifier: MIT
# python3 -I pages.py exploded.png output /path/to/NotoSansCJK-Regular.ttc /path/to/NotoSansCJK-Bold.ttc
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
raw,root,reg,bold=sys.argv[1:];root=Path(root);ink='#25282a';paper='#f5f2ec';warm='#a15026';dust='#656360';rule='#b9aea1'
def label(x,y,text,size=24,fill=ink,b=False,anchor='lm'):
    d.text((x,y),text,font=ImageFont.truetype(bold if b else reg,size,index=2),fill=fill,anchor=anchor)
im=Image.new('RGB',(1800,2350),paper);d=ImageDraw.Draw(im);src=Image.open(raw).convert('RGBA');im.paste(src,(400,218),src)
label(87,63,'CREATIVE GUILD     /     BATCH 03                                         3D PRINT',23,warm,True);label(1712,63,'ASSEMBLY     102    /    01',23,warm,True,'rm');d.line((87,112,1712,112),fill=rule,width=2)
label(83,184,'Headphone Arch',64,ink,True);label(1712,190,'分件装配图    /    EXPLODED VIEW',31,ink,True,'rm')
def part(side,y,x,k,title,cap):
    y=218+2*y;x=400+2*x;dx=95 if side=='l' else 1335
    line=dx+414 if side=='l' else dx-30
    d.line((x,y,line,y),fill='#ac8266',width=2);d.ellipse((x-6,y-6,x+6,y+6),fill=warm,outline=paper,width=1)
    label(dx,y-30,k,24,warm,True);label(dx,y+9,title,32,ink,True);label(dx,y+53,cap,21,dust)
part('r',72,305,'C02','柔性贴垫','TPU pad  /  centre on C01')
part('r',158,326,'C01','双曲面头梁托','Saddle  /  press on both ribs')
part('l',231,109,'D02','上钩 · 长边朝上','Upper return  /  lip up')
part('l',315,124,'H08','上限位螺钉','M3 × 10  /  upper stop')
part('l',372,110,'D01','下钩 · 长边朝下','Lower return  /  lip down')
part('l',436,123,'H07','下限位螺钉','M3 × 10  /  lower stop')
part('l',491,169,'B01','左肋 · 槽口朝后','Port rib  /  slots face rear')
part('r',330,300,'B02','右肋 · 无滑槽','Starboard rib  /  solid')
part('r',553,338,'F01','背胶植绒片','Adhesive felt  /  1 mm')
part('l',621,162,'A02','托盘盖板','Tray deck  /  recess up')
part('r',753,344,'A01','配重填充仓','Ballast hull  /  opening up')
part('l',884,183,'H01 – H04','后排穿底锁柱','4 × M4 × 35  /  into ribs')
part('r',916,349,'H05 – H06','前排锁盖','2 × M2.5 × 16  /  into deck')
d.line((87,2215,1712,2215),fill=rule,width=2);label(88,2265,'装配顺序    滑钩 → 配重与底盖 → 双肋 → 顶托 → 软垫及植绒片',26,ink,True);label(1712,2266,'SEE README FOR FIT & TAPPING',21,warm,True,'rm')
im.save(root/'renders/assembly.png')
# A4, 10 pixels per mm. PDF page is 210 by 297 mm at 254 dpi.
im=Image.new('RGB',(2100,2970),'white');d=ImageDraw.Draw(im)
label(185,180,'HEADPHONE ARCH     /     102',57,ink,True);label(1915,186,'A4   •   1 : 1',37,warm,True,'rm');d.line((185,280,1915,280),fill=ink,width=3)
label(185,370,'01    托盘内边界    /    RECESS',39,warm,True);label(185,455,'120 × 70 mm   R11      |      虚线内可试放 110 × 60 mm 直角机身。',34);label(185,520,'Place the device inside the outline. Allow for plugs and ventilation.',31,dust)
d.rounded_rectangle((450,650,1650,1350),110,outline=ink,width=3)
for x in range(500,1600,25):
    for y in [700,1300]:d.line((x,y,x+13,y),fill=warm,width=2)
for y in range(700,1300,25):
    for x in [500,1600]:d.line((x,y,x,y+13),fill=warm,width=2)
label(1050,990,'110 × 60 mm',40,dust,False,'mm');label(185,1545,'02    植绒裁切线    /    FELT PATTERN',39,warm,True);label(185,1635,'F01      119 × 69 mm   R10.5      |      沿实线裁切一片。 Cut one on the solid line.',33)
d.rounded_rectangle((455,1780,1645,2470),105,outline=ink,width=3)
label(185,2630,'100% 实际尺寸打印，关闭适应页面。量取下方两刻线间距后再裁切。',32,ink,True);label(185,2690,'Print at actual size. Disable Fit to Page. Verify the distance between ticks.',32,dust)
d.line((550,2820,1550,2820),fill=ink,width=3)
for x in (550,1550):d.line((x,2790,x,2850),fill=ink,width=4)
label(1050,2770,'100 mm',29,warm,True,'mm');im.save(root/'print/Fit_A4.pdf',resolution=254,quality=97)
