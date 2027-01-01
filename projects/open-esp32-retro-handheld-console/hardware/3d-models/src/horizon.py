"""PocketBit / Last Light. Original indexed-pixel splash. Run with Pillow."""
from PIL import Image,ImageDraw
import random,math,pathlib
random.seed(84)
r=random.randint
im=Image.new('RGB',(320,240)); d=ImageDraw.Draw(im)
def band(y0,y1,a,b):
 for y in range(y0,y1):
  t=((y-y0)//4*4)/(y1-y0); c=tuple(int(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (0,2,4)); d.line((0,y,319,y),c)
def rect(x,y,w,h,c):d.rectangle((x,y,x+w-1,y+h-1),'#'+c)
def poly(p,c):d.polygon(p,'#'+c)
band(0,68,'34246b','d95b83');band(68,142,'d95b83','ffb451')
for _ in range(94):
 x,y=r(0,319),r(0,56);rect(x,y,1,1,'ffdfbc')
for x,y in [(66,28),(147,42),(253,16),(283,46),(110,10),(184,22)]:
 rect(x-2,y,5,1,'fffac8');rect(x,y-2,1,5,'fffac8')
for rad,col in [(41,'ff9970'),(38,'ffd37a'),(36,'fff2ae')]:d.ellipse((191-rad,94-rad,191+rad,94+rad),'#'+col)
for y in (102,108,115,120,124):rect(151,y,80,1+(y-100)//10,'ff9955')
for x,y,l in [(-20,72,115),(64,83,71),(115,62,33),(213,88,92),(230,59,100),(260,35,80),(-10,44,90),(68,49,29)]:
 for i in range(l//3):
  h=int((math.sin(i*9/l)**2*.7+.25)*l*.15);rect(x+i*3,y-h,3,h+1,'fa807b');rect(x+i*3,y-h,3,2,'ffb07c')
 rect(x-9,y+3,l*2//3,1,'ffbd86');rect(x+20,y+6,l//2,1,'f99079')
for x,y in [(162,69),(141,74),(151,81),(237,49)]:
 for i in range(-4,5): rect(x+i,y-abs(i)//2,1,1,'532354')
for layer,(c,hi,pts) in enumerate([('b55073','f78964',[(0,95),(68,109),(112,88),(142,111),(157,101),(184,126),(223,108),(239,114),(290,82),(320,102)]),('663e78','cc6176',[(0,97),(45,87),(76,108),(91,93),(141,129),(165,119),(185,139),(232,114),(250,119),(302,87),(320,90)]),('373473','825384',[(0,70),(70,130),(95,119),(140,142),(180,147),(223,136),(272,102),(288,117),(320,86)])]):
 for (x0,y0),(x1,y1) in zip(pts,pts[1:]):
  a=0
  for x in range(x0,x1):
   a=max(-3,min(3,a+r(-1,1)));y=round(y0+(y1-y0)*(x-x0)/(x1-x0))+a
   rect(x,y,1,160-y,c)
   if (y1>y0)==(x0<191):rect(x,y,1,r(2,5)+int(9*(1-(x-x0)/(x1-x0))),hi)
band(148,240,'ff9b65','473684')
for _ in range(800):
 x,y=r(0,320),r(149,239);rect(x,y,r(1,13),1,random.choice(['c96383','ed8581','724488']))
for y in range(149,226,2):
 for _ in range(3):rect(188+r(-14,12)-(y-149)//4,y,r(3,18),1,'ffe696' if y<181 else 'ff9a80')
def pine(x,y,h,c):
 rect(x,y-h,max(1,h//20),h,c)
 for j in range(1,h-2,2):
  k=max(1,int(j*.22*random.uniform(.55,1.1)));poly([(x,y-h+j-3),(x-k,y-h+j+2),(x+k,y-h+j+2)],c)
for x0,x1,base,slope,c in [(0,123,165,-.28,'282764'),(213,320,163,.32,'29265d'),(0,89,179,-.36,'191d4d'),(236,320,192,.45,'191d4d'),(269,320,214,.68,'101637')]:
 for x in range(x0,x1,2):
  h=round(abs((x-(x1 if x0==0 else x0))*slope));rect(x,base-h,2,h+1,c);pine(x,base-h+1,r(3,6+h//2),c)
 rect(x0,base+3,x1-x0,1,c)
poly([(0,178),(36,181),(54,198),(95,189),(111,181),(151,181),(154,186),(139,191),(133,203),(121,208),(130,235),(153,240),(0,240)],'111434')
poly([(60,199),(112,179),(150,179),(154,184),(117,184)],'ee7559')
for x,y,h in [(0,218,148),(16,215,111),(40,215,88),(61,214,56),(316,258,180),(293,247,120),(270,258,88),(248,259,57)]:pine(x,y,h,'101433')
for i in range(100):
 x=r(0,319);pine(x,246,r(4,26) if x<122 or x>218 else r(3,9),'101433')
# A traveler, windblown scarf and copper visor
for x,y,w,h,c in [(124,160,9,16,'151638'),(125,153,9,9,'161539'),(127,151,6,2,'171836'),(131,156,4,4,'ffc189'),(122,165,4,7,'613654'),(124,175,3,6,'151638'),(131,174,3,7,'151638'),(124,161,11,3,'ff492d'),(118,160,7,3,'ff492d'),(109,157,10,3,'ff492d'),(103,159,7,2,'ff492d'),(134,164,1,6,'ffac53')]:rect(x,y,w,h,c)
im.save(pathlib.Path(__file__).with_name('LastLight.png'))
