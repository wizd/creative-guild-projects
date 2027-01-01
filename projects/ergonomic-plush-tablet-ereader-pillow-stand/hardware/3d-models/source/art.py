"""Original landscape for the unbranded display prop."""
from PIL import Image,ImageDraw
import numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import W
rng=np.random.default_rng(110);w,h=1800,1200
im=Image.new('RGB',(w,h));d=ImageDraw.Draw(im)
def gradient(a,b,c1,c2):
 for i in range(a,b):d.line((0,i,w,i),tuple(map(int,np.array(c1)+(np.array(c2)-c1)*(i-a)/(b-a))))
gradient(0,705,[99,164,176],[254,221,167]);gradient(705,1200,[226,182,139],[55,122,143]);d.ellipse((954,202,1360,608),'#ffedbd')
for x,y,l in [(167,312,446),(431,245,220),(1290,373,415),(820,405,205)]:
 d.rounded_rectangle((x,y,x+l,y+6),3,'#ffefce');d.rounded_rectangle((x+l*.18,y-12,x+l*.76,y-8),2,'#ffefce')
for j,(c,ys,end) in enumerate([('#d79f79',[390,340,510,430,520,630,527,482,553,423,320],710),('#bd7355',[460,566,527,531,607,622,662,610,565,475,395],718),('#527d80',[550,629,588,610,662,697,765,748,703,592,537],751),('#225668',[610,698,693,755,840,863,842,820,773,704,680],832)]):
 x=np.arange(w);y=np.interp(x,np.linspace(0,w,len(ys)),ys)
 for n in [8,22,60,160,500]:y+=np.interp(x,np.linspace(0,w,n),rng.normal(0,29/n**.36,n))
 d.polygon([(0,end)]+[(i,min(end,t)) for i,t in enumerate(y)]+[(w,end)],c)
gradient(752,1200,[238,198,151],[55,122,143])
for i in range(345):
 y=int(rng.uniform(753,1178));x=int(rng.uniform(0,w));l=int(rng.uniform(12,92));d.line((x,y,x+l,y),"#fbe0a2" if abs(x-1150)<200 else "#e7c79e",2)
for _ in range(350):
 y=int(rng.uniform(831,h));x=int(rng.uniform(0,w));l=int(rng.uniform(5,88));d.rounded_rectangle((x,y,x+l,y+int(rng.integers(1,5))),2,'#fce0a3' if abs(x-1150)<rng.uniform(30,270) else '#91acaa')
def pine(x,y,l,c):
 d.rectangle((x-l*.014,y-l,x+l*.014,y),c)
 for j in range(18):
  t=(j+1)/18;z=y-l+l*t*.84
  for s in [-1,1]:d.polygon([(x,z-l*.12),(x+s*l*t*rng.uniform(.08,.21),z+l*.08),(x,z)],c)
for x in range(0,w,9):
 y=int(962+190*np.sin((x-200)/460)+x*.12);l=rng.uniform(40,150);pine(x,y,l,'#174b52');d.line((x,y-15,x,h),'#174b52',12)
for x in [36,106,185,292,375,536,1534,1630,1733,1772]:pine(x,1250,rng.uniform(270,674),'#103847')
for x,y,s in [(630,308,26),(718,342,16),(795,262,12)]:d.line([(x-s,y-7),(x-9,y-6),(x,y),(x+9,y-9),(x+s,y-13)],'#123945',4)
Image.fromarray(np.clip(np.asarray(im)+rng.normal(0,3.2,(h,w,1)),0,255).astype('uint8')).save(W/'vista.png')
