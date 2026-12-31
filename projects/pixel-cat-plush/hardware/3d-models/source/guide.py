from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,json,shutil
from art import *
W=Path('work');O=Path('output/renders');m=json.loads((W/'patterns/pattern_manifest.json').read_text());P=[None]+m['pieces'];S=2
ink='#153744';paper='#f6f4eb';orange='#f8a253';rust='#b94c26';light='#ffdeb6';teal='#08766d';mint='#d7eee5';red='#bb2853';blue='#2556a2';pink='#ef9090';muted='#45606b';white='#ffffff';purple='#7c51a9'
def begin(w,h):
 global im,d
 im=Image.new('RGB',(w*S,h*S),paper);d=ImageDraw.Draw(im)
def sc(q):return tuple(round(x*S) for x in q)
def box(q,c,r=0):d.rounded_rectangle(sc(q),r*S,fill=c)
def text(x,y,s,n=22,c=ink,b=False,a='lm'):
 f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n*S,index=2);d.text(sc((x,y)),s,font=f,fill=c,anchor=a)
def ln(q,c=ink,w=2):d.line([sc(p) for p in q],fill=c,width=round(w*S),joint='curve')
def poly(q,c,outline=None):
 d.polygon([sc(p) for p in q],fill=c)
 if outline:ln(q+q[:1],outline,2)
def arr(a,b,c=teal,w=3):
 x,y=b;th=math.atan2(y-a[1],x-a[0]);ln([a,b],c,w);poly([b,(x-12*cos(th-.46),y-12*sin(th-.46)),(x-12*cos(th+.46),y-12*sin(th+.46))],c)
def dash(a,b,c=blue):
 n=math.ceil(math.dist(a,b)/10);q=[(a[0]+i*(b[0]-a[0])/(2*n),a[1]+i*(b[1]-a[1])/(2*n))for i in range(2*n)]
 for i in range(n):ln(q[i*2:i*2+2],c,2)
def photo(name,x,y,w):im.paste(Image.open(O/(name+'.png')).resize((S*w,)*2,Image.Resampling.LANCZOS),sc((x,y)))
def top(h1,h2):
 box((0,0,1600,164),ink);text(55,41,'CREATIVE GUILD      /      07     OF     32                                     TANGERINE  CAT    +    8 BIT',21,'#ffbd78',True);text(53,105,h1,46,white,True);text(1540,108,h2,21,'#d5e7e1',False,'rm')
def shape(i,x,y,z,mode=0,mirror=False):
 p=P[i];b=p['cut_bbox'];
 def tr(q,b=b):return [(x+z*((b['xmax']-u) if mirror else u-b['xmin']),y+(b['ymax']-v)*z) for u,v in q]
 poly(tr(p['cut_poly']),mint if mode==0 else (light if i<=11 else '#fffaf1'),ink)
 if i<12:
  q=tr(p['sew_poly']);ln(q+q[:1],blue,1.6)
 if i==1:
  for k,c,q in art:poly(tr(q),{'ink':ink,'rose':pink,'white':white,'cream':'#fffdf6','rust':rust}[c])
 if i==7:poly(tr(inner),pink)
 if i==13:poly(tr(eye),ink)
 for k,q,cl,fill in p['drawing_mm']:
  if k in [4,7,9,10,11,14] and not cl:ln(tr(q),{4:teal,7:purple,9:red,10:teal,11:purple,14:rust}[k],3 if k==9 else 1.7)
 if mode==2 and i<7:
  for seg in p['seam_segments']:
   a,b=tr(seg['points']);sx,sy=(a[0]+b[0])/2,(a[1]+b[1])/2;cc=[rust,teal,blue,purple][(int(seg['seam_id'][1:])-1)%4];box((sx-21,sy-12,sx+21,sy+12),cc,5);text(sx,sy-1,seg['seam_id'],15,white,True,'mm')
def save(name):im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS).save(W/name);shutil.copy(W/name,O/name)
begin(1600,1590);top('橘子方猫    /    纸格复核','01    •    首版     /     单位 mm     /     设计图与生产纸格')
photo('front',52,199,396);photo('back',462,199,396);text(908,225,'足底至耳顶约 200 mm',33,ink,True)
for j,s in enumerate([f"主箱 144 × 88 × {P[1]['cut_bbox']['h']-14:g}   ·   耳高 28   ·   脚高 24",'13 个编号，实裁 17 片。每个轮廓裁一次。','主箱 ABF++ 展平伸长比 1.000，角差 0.0°。','16 组缝线等长，最大差 0.00 mm。','最窄耳顶 22，主返口 44，尾根开口 32。','R12 主图 17 条闭合刀线，无 SPLINE。']):text(908,286+j*46,s,23,muted)
text(908,565,'左图是设计示意。填棉后方角会变圆。',22,rust,True)
text(52,655,'01   主箱六面',30,ink,True);text(1545,655,'外框为裁线   ·   蓝为净缝   ·   红为留口   ·   紫为毛向或折线',21,muted,False,'rm')
for j in range(6):
 i=j+1;p=P[i];b=p['cut_bbox'];cx=172+250*j;z=1.34;shape(i,cx-b['w']*z/2,826-b['h']*z/2,z);text(cx,968,p['id']+'   '+p['name_cn'],23,ink,True,'mm');text(cx,1001,'%g × %g'%(b['w'],b['h']),20,muted,False,'mm')
ln([(52,1047),(1548,1047)],'#ced6d3');text(52,1092,'02   折片、弯尾与平贴',30,ink,True);text(1545,1092,'每个编号示一片，数量见下方。两耳绣位互为镜像。',21,muted,False,'rm')
for j in range(7):
 i=j+7;p=P[i];b=p['cut_bbox'];cx=150+j*216;z=1.84;shape(i,cx-b['w']*z/2,1264-b['h']*z/2,z);text(cx,1412,p['id']+'  '+p['name_cn']+' ×'+str(p['cut_qty']),21,ink,True,'mm')
box((52,1477,1548,1554),ink,12);text(800,1514,'可翻面结构按 7 mm 缝份裁。P12、P13 净裁贴绣。此图只供核对，裁剪用 1:1 PDF 或分色刀线。',23,white,True,'mm');save('qa_sheet.png')
begin(1600,2150);top('从一张猫脸开始    /    手缝八步','02    •    组装顺序     /     左右按正视图     /     图示不等比')
notes=[('先校尺，再裁布','按实际大小打印 5 页，量准 100 mm。','每个轮廓裁一次。按紫箭头顺毛排布。'),('趁正片平放，完成像素脸','P12 锁边贴上 P01。两只 P13 眼心相距 60 mm。','绣白高光、粉鼻和腮红，再绣黑嘴、胡须和橘红额纹。'),('耳、臂、脚各做一对','P07 先绣耳心。正面朝里，沿紫线对折。','合 S13–15，留红边。翻正，耳薄填，四肢轻填。'),('顺着弯尾走一圈','P10 与 P11 正面相对，沿 S16 缝。尾根留 32 mm。','内弧剪口停在缝线前 2 mm。翻正，从尾尖开始填。'),('先缝侧围，再夹住双耳','按 S1、S2、S5、S6 围成一圈。各缝止于净角。','两耳尖朝脸内，粉面贴脸，根部疏缝在 A1、A2。'),('盖顶封底，后面留口','先合 S3 夹耳，再合 S7、S9、S11。底片照图配对。','S8 中间留 44 mm。角位削去多余缝份，再翻正。'),('轻填方角，藏针收口','先塞四周，再补中心。边填边量，避免中间过鼓。','沿 S8 两边各折入 7 mm，交替挑布，分段收紧。'),('最后固定手脚和尾巴','根部内折 7 mm。臂对 B，脚对 C，尾对 D。','沿根部两面藏针加固，尾尖另点缝，梳出夹毛。')]
for j,(title,a,b) in enumerate(notes):
 x=50+j%2*758;y=201+j//2*463;box((x,y,x+741,y+442),white,16);text(x+26,y+43,'%02d'%(j+1),27,rust,True);text(x+92,y+43,title,29,ink,True);text(x+27,y+357,a,21,ink);text(x+27,y+398,b,21,muted)
 if j==0:
  shape(3,x+83,y+98,1.22,1);shape(4,x+226,y+98,1.22,1);text(x+525,y+136,'100 mm',29,ink,True,'mm');ln([(x+394,y+199),(x+659,y+199)],ink,4)
  for r in range(11):ln([(x+394+26.5*r,y+199),(x+394+26.5*r,y+199-(24 if r%5==0 else 13))],ink,3)
  text(x+525,y+244,'正面朝上   /   7 mm 已含',19,teal,True,'mm')
 if j==1:
  shape(12,x+54,y+151,1.44,1);shape(13,x+97,y+97,1.36,1);shape(13,x+152,y+97,1.36,1);arr((x+241,y+197),(x+332,y+197));shape(1,x+399,y+79,1.49,1)
 if j==2:
  shape(7,x+36,y+95,1.73,1);shape(8,x+283,y+95,1.75,1);shape(9,x+507,y+95,1.76,1)
  for u,v in [(125,'P07  /  S13'),(350,'P08  /  S14'),(599,'P09  /  S15')]:arr((x+u-44,y+242),(x+u+41,y+242),purple);text(x+u,y+286,v,20,ink,True,'mm')
 if j==3:
  shape(10,x+67,y+85,1.98,1);shape(11,x+264,y+85,1.98,1);arr((x+451,y+195),(x+512,y+195));poly([(x+571+u*1.75,y+287-1.75*v)for u,v in tail],orange,ink);ln([(x+543,y+287),(x+599,y+287)],red,5)
 if j==4:
  for i,u in [(3,38),(1,199),(4,447),(2,593)]:
   z=.8 if i==2 else (1.16 if i==1 else 1.03);shape(i,x+u,y+120,z,2);text(x+u+P[i]['cut_bbox']['w']*z/2,y+93,'P0'+str(i),19,ink,True,'mm')
  for u in [220,320]:poly([(x+u,y+134),(x+u+44,y+134),(x+u+31,y+164),(x+u+12,y+164)],orange,ink)
 if j==5:
  for k,u in [(5,74),(6,402)]:shape(k,x+u,y+119,1.62,2);text(x+u+128,y+94,'P0'+str(k),20,ink,True,'mm')
  text(x+530,y+314,'S8    /    44 mm',18,red,True,'mm')
 if j==6:
  box((x+68,y+110,x+670,y+173),light);box((x+68,y+225,x+670,y+288),light);ln([(x+68,y+173),(x+670,y+173)],rust);ln([(x+68,y+225),(x+670,y+225)],rust)
  for r in range(7):
   u=x+94+77*r;ln([(u,y+170),(u+33,y+170),(u+34,y+228),(u+76,y+228),(u+77,y+170)],teal,3)
  arr((x+367,y+96),(x+367,y+154));arr((x+367,y+308),(x+367,y+244))
 if j==7:
  photo('front',x+63,y+76,242);photo('back',x+319,y+76,242);text(x+584,y+146,'B   双臂',22,teal,True);text(x+584,y+197,'C   双脚',22,teal,True);text(x+584,y+248,'D   弯尾',22,teal,True)
text(800,2087,'同号 S 线相合，绿短线对齐。红线暂不缝，紫色中线只折不剪。针距约 2–2.5 mm，起止处回针。',24,ink,True,'mm');save('assembly_guide.png')
