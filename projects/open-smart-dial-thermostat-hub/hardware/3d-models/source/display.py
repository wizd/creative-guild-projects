# Copyright 2026 Creative Guild Contributors. MIT
from PIL import Image, ImageDraw, ImageFont
from math import sin,cos,pi,radians
from pathlib import Path
import os
K=4
im=Image.new('RGB',(480*K,480*K),'#09131a'); pen=ImageDraw.Draw(im)
ink='#fffbef'; muted='#aec3c9'; amber='#e36c22'
def line(pts,w,c):
    pen.line([(round(x*K),round(y*K)) for x,y in pts],fill=c,width=round(w*K),joint='curve')
def dot(x,y,r,c):pen.ellipse(tuple(round(a*K) for a in (x-r,y-r,x+r,y+r)),fill=c)
def label(x,y,s,size,c,track=0,bold=False):
    f=ImageFont.truetype(os.getenv('HALO_FONT_DIR','/usr/share/fonts/truetype/liberation')+'/LiberationSans-'+('Bold' if bold else 'Regular')+'.ttf',int(K*size))
    widths=[f.getlength(i) for i in s]; pos=x*K-(sum(widths)+(len(s)-1)*track*K)/2
    for a,w in zip(s,widths):
        pen.text((pos+w/2,y*K),a,anchor='mm',fill=c,font=f);pos+=w+track*K
def polar(a,r):return 240+cos(radians(a))*r,240+sin(radians(a))*r
for i in range(65):
    a=142+4*i; major=i%4==0
    line([polar(a,216),polar(a,196 if major else 205)],3.6 if major else 2.4,amber if i<=42 else ('#93a5ae' if major else '#4a5b65'))
line([polar(142+i/4,222) for i in range(673)],2.5,amber)
x,y=polar(310,207);dot(x,y,13,'#09131a');dot(x,y,10,amber);dot(x,y,5.6,ink)
for off in (-10,0,10):
    line([(240+off+2.25*sin(i*pi/14),85+i) for i in range(29)],4,amber)
label(240,136,'HEATING',18,ink,4,True)
def bez(a,b,c,d):return [tuple((1-t)**3*x+3*t*(1-t)**2*y+3*t*t*(1-t)*z+t**3*q for x,y,z,q in zip(a,b,c,d)) for t in [i/64 for i in range(65)]]
for x in [96,183]:
    pts=bez((x,202),(x+3,158),(x+65,163),(x+63,201))+bez((x+63,201),(x+63,229),(x,251),(x,279))+[(x+67,279)]
    line(pts,10,ink)
dot(270,277,7,ink)
line([(351,175),(300,175),(296,228)]+bez((296,228),(327,201),(357,222),(355,249))+bez((355,249),(353,292),(297,291),(293,258)),10,ink)
dot(382,181,14,ink);dot(382,181,8,'#09131a')
label(240,326,'SET   /   °C',15,muted,2,True)
line([(238,369),(238,393)],1.6,'#60747b');label(181,380,'21°',29,ink,0);label(312,380,'46%',27,ink)
line([(124,391),(124,377),(136,366),(148,377),(148,391),(124,391)],2.8,muted)
line(bez((254,382),(254,377),(259,373),(264,365))+bez((264,365),(269,373),(274,377),(274,382))+bez((274,382),(274,395),(254,395),(254,382)),2.8,muted)
out=Path(__file__).parent
im.save(out/'dial.png'); im.resize((480,480),Image.Resampling.LANCZOS).save(out/'dial_480.png')
