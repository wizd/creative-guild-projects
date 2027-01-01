# Copyright (c) 2026 Creative Guild Contributors. MIT
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from math import pi,cos,sin
folder=Path(__file__).parent
ink='#133640'; warm='#e7e5da'; teal='#00857f'; coral='#ff653a'
fontdir=Path('/usr/share/fonts/truetype/liberation')
def canvas(w,h,col,scale):
 global im,d,k
 k=scale;im=Image.new('RGB',(int(w*k),int(h*k)),col);d=ImageDraw.Draw(im)
def rect(x,y,u,v,c,r=0):d.rounded_rectangle([x*k,y*k,u*k,v*k],r*k,c)
def txt(x,y,t,sz,c,style='Sans-Bold',space=0):
 f=ImageFont.truetype(str(fontdir/('Liberation'+style+'.ttf')),round(sz*k));
 for l in t:
  d.text((x*k,y*k),l,font=f,anchor='ls',fill=c);x+=d.textlength(l,font=f)/k+space
 return x
def save(n):im.save(folder/(n+'.png'))
canvas(106,84,warm,32)
# Two nested folded strips
for i,co in [(0,teal),(1,ink)]:
 x=15.7+i*3.85;y=59.05
 d.polygon([((x+a)*k,(y+b)*k) for a,b in [(0,0),(3,0),(6,3.05),(3,6.1),(0,6.1),(3,3.05)]],co)
e=txt(27,64.55,'LabelSnap',7.15,ink,space=-.24)
rect(e+1.25,59.55,e+7.85,63.85,teal,1.15);txt(e+2.7,62.75,'BT',2.85,'white',space=.07)
save('Crown')
canvas(14,14,'#16323a',80)
d.arc([4.55*k,4.65*k,9.45*k,9.55*k],-57,237,fill='#e5f6ef',width=43)
rect(6.72,3.94,7.28,7.0,'#e5f6ef',.28)
save('Switch')
# Version 1-L byte mode, mask 0. Local inventory string only.
def qr(payload):
 b='0100'+format(len(payload),'08b')+''.join(format(i,'08b') for i in payload)+'0000'
 words=[int(b[i:i+8],2) for i in range(0,len(b),8)]
 words+=([236,17]*10)[:19-len(words)]
 def mul(a,b):
  r=0
  while b:
   if b&1:r^=a
   b>>=1;a=(a<<1)^(285 if a&128 else 0)
  return r
 ec=[0]*7
 for v in words:
  q=v^ec[0];ec=[a^mul(q,c) for a,c in zip(ec[1:]+[0],[127,122,154,164,11,68,117])]
 bits=iter(''.join(format(i,'08b') for i in words+ec));m={}
 for x,y in [(3,3),(17,3),(3,17)]:
  for i in range(-4,5):
   for j in range(-4,5):m[x+i,y+j]=max(abs(i),abs(j)) in [0,1,3]
 for i in range(8,13):m[i,6]=m[6,i]=i%2==0
 m[8,13]=1
 for i in range(15):
  bit=(0x77c4>>i)&1
  m[(8,i if i<6 else i+1) if i<8 else (7 if i==8 else 14-i,8)]=bit
  m[(20-i,8) if i<8 else (8,i+6)]=bit
 for n,x in enumerate([20,18,16,14,12,10,8,5,3,1]):
  for y in (range(21) if n%2 else reversed(range(21))):
   for i in (x,x-1):
    if (i,y) not in m:m[i,y]=int(next(bits))^int((i+y)%2==0)
 assert not list(bits)
 return [(x,y) for (x,y),v in m.items() if v and 0<=x<21 and 0<=y<21]
canvas(50,52,'#edece5',40); black='#171c20'
rect(1.2,8,48.8,46,'#d4d1c7',2.6);rect(1.29,8.09,48.71,45.91,'#faf9f4',2.51)
rect(4.3,11.3,13.3,16.6,black,.8);txt(5.55,15.35,'08',4.4,'white',space=.95)
txt(15.2,15.38,'STUDIO  /  KIT',3.83,black,space=.18);rect(4.3,18.6,45.6,18.85,black)
for x,y in qr(b'LS-086'):rect(4.5+x*.75,21.55+y*.75,4.5+(x+1)*.75,21.55+(y+1)*.75,black)
txt(23.2,27.12,'USB-C',6.9,black,space=-.24);txt(23.45,31.42,'CABLES',3.65,black,space=.42);txt(23.54,36.86,'2 M   /   06',3.03,black,'Mono-Regular')
for j in range(42):rect(4.5+j,40.82,4.94+j,41.13,black)
save('Stock')
canvas(48,8,'#1c343a',48)
for i in range(9):
 x=9+i*3.75;rect(x-.14,4.7 if i%4 else 4.0,x+.14,6.1,'#e2f3e4' if i!=0 else coral,.13)
save('Scale')
