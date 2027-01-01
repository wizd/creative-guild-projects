# MIT • A4 print gauge • run with Python 3 and Pillow, Liberation Sans fonts
from PIL import Image,ImageFont,ImageDraw
import json
from pathlib import Path
s=20; img=Image.new('RGB',(210*s,297*s),'white');d=ImageDraw.Draw(img);A='#143F39';B='#B9562A';C='#53635E';G='#B1BEB9';params=json.loads(Path('work/params.json').read_text())
def text(x,y,t,h=3,c=A,b=False,anchor='lm'):
    f=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-'+('Bold' if b else 'Regular')+'.ttf',round(h*s));d.text((x*s,y*s),t,fill=c,font=f,anchor=anchor)
def line(x,y,a,b,c=C,w=.18):d.line((round(x*s),round(y*s),round(a*s),round(b*s)),fill=c,width=round(s*w))
def rect(x,y,w,h,c,r=0):d.rounded_rectangle(((x-w/2)*s,(y-h/2)*s,(x+w/2)*s,(y+h/2)*s),r*s,outline=c,width=4)
def hole(x,y,r,c):
    d.ellipse(((x-r)*s,(y-r)*s,(x+r)*s,(y+r)*s),outline=c,width=4);line(x-2.4,y,x+2.4,y,c,.1);line(x,y-2.4,x,y+2.4,c,.1)
text(14,15,'MemoFrame WiFi',7,A,True);text(196,15,'92    /    01     +     FIT CHECK     /     MM',3,B,True,'rm');line(14,23,196,23)
text(14,31,'01     Screen module',4,A,True);text(196,31,'Front view    /    165 × 100 reference    /    154 × 86 clear',3,C,False,'rm')
rect(105,92,165,100,A);rect(105,92,154,86,B,1);line(102,92,108,92);line(105,89,105,95);text(105,103,'Align the active area with the inner line.',3.1,B,False,'mm')
text(14,155,'02     Board mounting',4,A,True);text(196,155,'Viewed from the screen side    /    hole centres',3,C,False,'rm')
for i,(w,h,x,name,sub,c) in enumerate([(65,30,51,'Zero 2 W','58 × 23',A),(90,60,148,'P4 carrier','82 × 52',B)]):
    rect(x,196,w,h,c);text(x,193,name,3.5,c,True,'mm');text(x,199,sub,3,c,False,'mm')
    for u,v in params['boards'][i]:hole(x+u+29,196-v,1.42,c)
line(14,237,196,237);text(14,246,'03     Print at 100% on A4',4,A,True);text(14,254,'Disable page fitting. Measure between the two end marks before comparing parts.',3.15,C)
line(15,268,115,268,A,.28)
for n in range(101):line(15+n,268,15+n,268-(4 if n%10==0 else 2 if n%5==0 else 1),A,.15)
text(15,274,'0',3,C);text(115,274,'100 mm',3,C,False,'rm');text(196,268,'CREATIVE GUILD     /     2026',3,B,True,'rm')
img.save('output/fit-check-A4.pdf','PDF',resolution=508.0,quality=96,subsampling=0);img.thumbnail((630,891));img.save('work/gauge.png')
