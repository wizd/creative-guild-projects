from PIL import Image,ImageDraw,ImageFont
import numpy as np
from pathlib import Path
import sys
from studio import render
root=Path(sys.argv[1]);dest=root/'renders';dest.mkdir(exist_ok=True)
if len(sys.argv)==2:
    render(root/'assembly.glb',dest/'exploded.png',1650,1815,(.59,-1,.38),36,.89,'explode')
    render(root/'extension/assembly.glb',dest/'joint.png',1500,900,(.44,-1,-.91),36,.93,'join',((110,0,-4),120))
    render(root/'assembly.glb',dest/'drive.png',1500,900,(.48,-1,-.39),36,.93,'drive',((0,-23,16),103))
im=Image.open(dest/'exploded.png'); W,H=2470,2115
arr=np.pad(np.asarray(im),((170,130),(410,410),(0,0)),mode='edge');page=Image.fromarray(arr);d=ImageDraw.Draw(page)
ink='#172E43'; secondary='#446076';blue='#0E7179';orange='#E96430';rule='#93AABB'
def font(size,bold=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',size)
def text(pt,t,sz,color=ink,b=False,anchor='lm'):d.text(pt,t,fill=color,font=font(sz,b),anchor=anchor)
text((90,93),'MacroRail',76,ink,True);text((550,102),'装配示意图   /   Exploded assembly',43,blue,True);text((2370,107),'CREATIVE GUILD     /     038',30,secondary,True,'rm');d.line((92,178,2378,178),fill=rule,width=3)
def call(num,side,y,target,title,en,desc):
    tx,ty=target; tx=round(tx*1650/740)+410;ty=round(ty*1650/740)+170
    left=side=='L'; x=95 if left else 1850; edge=600 if left else 1810; sign=1 if left else -1
    color=orange if num in [4,5,8] else blue
    d.line([(edge,y),(edge+sign*85,y),(tx-sign*60,ty),(tx,ty)],fill=secondary,width=4)
    d.ellipse((tx-10,ty-10,tx+10,ty+10),fill=color,outline='white',width=3)
    d.ellipse((x,y-33,x+66,y+33),fill=color);text((x+33,y-1),str(num).zfill(2),27,'white',True,'mm')
    text((x+88,y-3),title,39,ink,True);text((x+88,y+50),en,28,blue,True);text((x+88,y+96),desc,27,secondary)
call(8,'R',300,(403,82),'上夹与冷靴','Upper jaw & cold shoe','M5 × 65   /   Ø5 × 60 双导杆')
call(7,'L',640,(350,288),'手机下托','Phone cradle','38 mm 快装脚   /   2 mm 软垫')
call(6,'R',842,(492,456),'活动钳口','Moving jaw','2 × M4 × 22   /   交替锁紧')
call(5,'L',1010,(265,459),'分度手轮','Graduated dial','摩擦垫   /   M5 防松螺母')
call(3,'R',1220,(402,509),'燕尾滑车','Dovetail carriage','双 PTFE 条   /   1/4″-20 嵌件')
call(4,'L',1375,(282,619),'斜齿驱动轴','Helical pinion','18 齿   /   M5 × 45 穿轴')
call(1,'R',1520,(592,609),'刻度导轨','Indexed rail','220 mm   /   两端 M3 限位')
call(2,'L',1728,(120,671),'调平脚架','Levelling feet','M5 × 16   /   底贴防滑垫')
d.line((92,1990,2378,1990),fill=rule,width=3)
text((95,2045),'先装嵌件和滑车传动，再从轨端滑入，最后装挡钉。',31,ink,True);text((2375,2045),'Fit inserts and drive first. Slide on from one end, then install stops.',29,secondary,False,'rm')
page.save(dest/'assembly.png');page.resize((988,846),Image.Resampling.LANCZOS).save(dest/'guide-small.png')
