# SPDX-License-Identifier: MIT
# A4 full-size template. Usage: python3 -I fit.py build_dir drawing.pdf [NotoSansCJK-Regular.ttc]
from PIL import Image, ImageDraw, ImageFont
import sys, math
import numpy as np
from pathlib import Path
src,dest=Path(sys.argv[1]),Path(sys.argv[2]);font=sys.argv[3] if len(sys.argv)>3 else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
k=12;im=Image.new('RGB',(210*k,297*k),'white');d=ImageDraw.Draw(im)
ink='#152f37';muted='#53676c';hot='#c33f10';tint='#ffd1b6';grid='#a9b6b7'
def xy(x,y):return round(k*x),round(k*y)
def text(x,y,s,h=3.2,c=ink,a='lm'):
    f=ImageFont.truetype(font,round(h*k),index=2);d.text(xy(x,y),s,fill=c,font=f,anchor=a)
def line(x,y,w,h,c=ink,t=.23):d.line((xy(x,y),xy(w,h)),c,round(t*k))
def rect(x,y,w,h,r=0,c=ink,fill=None,t=.25):d.rounded_rectangle([xy(x,y),xy(x+w,y+h)],r*k,fill,c,round(t*k))
text(16,14,'AcoustiTilt    /    15°',7);text(194,14,'CREATIVE GUILD     /     101     +     FIT     /     1 : 1',3.2,hot,'rm');line(16,23,194,23,ink,.45)
text(16,31,'音箱底面试配纸样     /     Cabinet footprint check',4.6)
text(16,40,'A4  ·  原始大小 100% 打印，关闭缩放，实测下方标尺后再用。   Print at actual size. Verify the scale first.',3.18,muted)
text(105,54,'后止挡    /    REAR  ·  LOW',3.2,hot,'mm')
# n=0, u increases towards rear. y=65 marks u=0.
for y in [61.3,183]:line(41,y,169,y,hot,.46)
for x in (47.5,162.5):line(x,61.3,x,183,ink,.24)
for cx in (69,141):
    rect(cx-13,65,26,114,8,hot,tint)
    for j in range(-8,9):
        for i in ([-.5,.5] if j%2 else [-1,0,1]):
            h=[xy(cx+i*7.30+3.5*math.cos((q+.5)*math.pi/3),122+j*7.30*math.sqrt(3)/2+3.5*math.sin((q+.5)*math.pi/3)) for q in range(6)]
            d.polygon(h,'white',hot,2)
for i,w in enumerate([14,24,35,21,29,18,10]):rect(105-w/2,122-(i-3)*9-2.4,w,4.8,2.39,grid,None,.18)
for j in range(12):line(105,62+j*10,105,67+j*10,muted,.15)
for x in (69,141):line(x,71,x,82,muted,.22)
line(69,76,141,76,ink);text(105,71,'72 mm',3.2,ink,'mm')
for y in (61.3,183):line(32,y,39,y)
line(35.5,61.3,35.5,183);rect(22,117,18,10,0,'white','white');text(35,122,'121.7',3.5,ink,'mm')
text(169,114,'TPU',3.2,hot);text(169,120,'26 × 114',3.2);text(169,126,'mm',3.2);line(154,112,166,112,hot)
line(47.5,190,162.5,190);line(47.5,186,47.5,193);line(162.5,186,162.5,193);rect(94,186,22,8,0,'white','white');text(105,190,'115 mm',3.5,ink,'mm');text(105,199,'前挡唇    /    FRONT  ·  HIGH',3.2,hot,'mm')
text(16,211,'01    居中放置箱底轮廓，两侧都需压到橙色蜂窝区，避开两条止挡线。建议底深 100–118 mm。',3.48)
text(16,218,'Center the footprint over both pads. Stay inside the red stops. Suggested depth 100–118 mm.',3.31,muted)
text(16,230,'02    核对原厂脚垫与重心，确保不摇摆。纸样仅供尺寸预检，不能验证载荷、稳定性或隔振性能。',3.48)
text(16,237,'Check feet and center of gravity. This template checks fit only. Test stability under a safe dummy load.',3.3,muted)
line(16,249,194,249,grid)
text(16,260,'比例校验     /     SCALE CHECK',3.4);line(16,274,116,274,ink,.42)
for i in range(11):line(16+i*10,274,16+i*10,274-(5 if i%5==0 else 2.5),ink,.28)
text(16,280,'0',3.2);text(66,280,'50',3.2,ink,'mm');text(116,280,'100 mm',3.2,ink,'mm');text(194,274,'A4     /     210 × 297 mm',3.6,muted,'rm')
im.save(dest,'PDF',resolution=25.4*k,quality=96,subsampling=0);im.resize((840,1188),Image.Resampling.LANCZOS).save(src/'fit-preview.png')
