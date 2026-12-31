# Compose a service illustration from the original exploded Cycles view.
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
D=Path(__file__).resolve().parent.parent
im=Image.open(D/'renders/exploded.png').convert('RGB');pic=Image.new('RGB',(2220,1800),'#08131e');pic.paste(im,(390,0));d=ImageDraw.Draw(pic)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold=font.replace('Regular','Bold');a='#f0c182';b='#f1eee2';c='#a1bfcc';line='#98b3bb'
def txt(x,y,text,size,col,weight=False):d.text((x,y),text,font=ImageFont.truetype(bold if weight else font,size,index=2),fill=col,anchor='lm')
txt(56,68,'HelioOrrery',45,b,1);txt(58,131,'47   /   机械装配索引',25,a,1);txt(58,177,'ASSEMBLY   •   MILLIMETRES',19,c)
for right,rows in [(0,[(331,'50 – 54','太阳与子午环','Sun and meridian',606,415),(642,'26 · 28 · 38 – 39','太阳轮与套筒','Solar wheel and drum',668,732),(834,'22','固定轮   72 齿','Stationary wheel',602,922),(1010,'13 – 16','悬臂与年指针','Carrier and index',500,1060),(1199,'04 · 06 – 09','手摇输入级','Hand crank',239,1281),(1460,'H1','608 轴承','608 bearing',333,1535)]),(1,[(253,'43 – 45','倾斜地球仪','Earth on 23.5° axis',1114,348),(420,'46 – 49','月臂与月球','Lunar hand and sphere',1219,494),(570,'31 · 36 – 37','月轮与轴套','Lunar wheel and sleeve',1068,691),(698,'20 – 21 · 25 · 27 · 41 – 42','地轴与弯导管','Earth drive and guide',1074,784),(1048,'17x – 19x · 23 – 24','复合轮轴 A 与 B','Arbors A and B',995,914),(821,'29 – 30 · 32 – 35*','上层传动组','Upper train',894,836),(1215,'11x · 12 · H2x','节气盘与支柱','Dial and pillars',1002,1199),(1392,'03 · 05 · 10','年轮与立筒','Annual drive',947,1406),(1559,'01 – 02','底座与固定轴','Plinth and kingpost',911,1544)])]:
 for yy,num,cn,en,xx,y in rows:
  xx+=390;tx=1878 if right else 56;x0=1850 if right else 360;x1=1774 if right else 440
  if num=='29 – 30 · 32 – 35*':num='29 · 30 · 32 · 33x · 34x · 35'
  d.line([(x0,yy),(x1,yy),(xx,y)],fill=line,width=2);d.ellipse((xx-6,y-6,xx+6,y+6),fill=a,outline='#05111a',width=2)
  txt(tx,yy-36,num,19,a,1);txt(tx,yy+1,cn,25,b,1);txt(tx,yy+42,en,20,c)
txt(56,1714,'x  =  同组序号  /  instance suffix',19,c);txt(56,1750,'H  =  标准件  /  hardware',19,c);txt(1878,1744,'CREATIVE GUILD   /   2026',19,a)
pic.save(D/'assembly.png')
