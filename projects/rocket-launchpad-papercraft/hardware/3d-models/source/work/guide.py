from printkit import *
from PIL import ImageFilter
from random import Random
teal='#087975';sky='#cee8f1';fog='#edf3f5';rust='#c13a1d';text='#1d3c52'
def canvas(w,h,c=white):
 global im,d
 im=Image.new('RGB',(w,h),c);d=ImageDraw.Draw(im)
def label(x,y,s,z,c=navy,f='C',align='l'):
 F=font(z,f);a,b,u,v=F.getbbox(s);left=x-{'l':a,'m':(a+u)/2,'r':u}[align];d.text((left,y-(v+b)/2),s,c,font=F);return u-a
def pic(k,x,y,w,h,crop=False,shade=False):
 a=Image.open('work/'+k+'.png').convert('RGBA')
 if crop:a=a.crop(a.getbbox())
 a.thumbnail((w,h),Image.Resampling.LANCZOS);l=round(x-a.width/2);t=round(y-a.height/2)
 if shade:
  shadow=Image.new('L',im.size);ImageDraw.Draw(shadow).ellipse((l,t+a.height*.87,l+a.width,t+a.height*1.03),fill=100);im.paste('#061628',(0,0,*im.size),shadow.filter(ImageFilter.GaussianBlur(24)))
 im.paste(a,(l,t),a);return l,t,a.size
def rule(x,y,w,c=sky,t=2):d.line((x,y,x+w,y),fill=c,width=t)
def arrow(x,y,x2,y2,w=7,c=red):
 t=atan2(y2-y,x2-x);u=np.array([cos(t),sin(t)]);v=xy(-u[1],u[0]);a=xy(x2,y2);b=a-3*w*u;d.line([(x,y),tuple(b)],fill=c,width=w);d.polygon([tuple(a),tuple(b+1.5*w*v),tuple(b-1.5*w*v)],fill=c)
def preview():
 canvas(1820,1440,'#f1f4f3');d.rectangle((0,0,1090,1440),'#102a43');r=Random(11)
 for y in range(0,1440):
  a=y/1440;rule(0,y,1090,tuple(round(k+a*v) for k,v in zip((12,31,53),(13,35,37))),1)
 for rad in [344,475,605,805]:d.arc((548-rad,746-rad,548+rad,746+rad),0,360,'#284c66',2)
 for j in range(85):
  x=r.randint(28,1060);y=r.randint(225,1370);s=r.choice([1,1,2,3]);d.ellipse((x-s,y-s,x+s,y+s),'#97c2d0')
 for x,y in [(160,422),(878,360),(260,725),(670,255),(996,960)]:rule(x-10,y,21,'#d7eafa',3);d.line((x,y-11,x,y+11),'#d7eafa',3)
 d.rectangle((64,58,148,138),red);label(106,98,'11',57,white,'n','m');label(175,75,'CREATIVE GUILD',31,white,'b');label(175,120,'PAPER ENGINEERING    /    11 OF 32',21,'#9dcbdb','m');label(65,204,'火箭发射台',59,white);label(67,272,'ROCKET LAUNCHPAD',25,'#a9dae9','m');label(1032,86,'CG–11',27,white,'m','r');label(1032,129,'MIT LICENSE',20,'#a4cedb','m','r')
 pic('hero',574,754,905,1225,True,True);label(68,1381,'01    /    点火前',26,white);label(1030,1381,'250 mm   +   36 mm',24,'#c6e6ef','m','r')
 d.rectangle((1091,0,1820,1440),'#f1f4f3');label(1150,83,'02',31,rust,'m');label(1210,83,'背面视角',32);label(1760,83,'REAR',22,midblue,'m','r');rule(1150,129,610,'#bed0d7');pic('reverse',1455,420,515,507,True,True)
 label(1150,767,'03',31,rust,'m');label(1210,767,'取下火箭',32);label(1760,767,'LAUNCH DECK',22,midblue,'m','r');rule(1150,812,610,'#bed0d7');pic('deck',1455,1088,590,480,True,True);label(1455,1380,'150 × 150 mm    /    中央方框定位',25,midblue,'C','m');im.save('output/preview_sheet.png')
def mapview():
 canvas(1520,1990);d.rectangle((0,0,1520,218),navy);d.rectangle((70,54,157,141),red);label(113,97,'11',59,white,'n','m');label(191,73,'CREATIVE GUILD    /    ROCKET LAUNCHPAD',23,sky,'m');label(189,138,'火箭发射台  ·  零件定位图',53,white);label(1450,75,'01 / 03',31,white,'m','r');label(1450,143,'17 个裁片    /    4 张卡纸',25,sky,'C','r')
 d.rectangle((64,267,1456,1733),'#f0f5f6');label(102,315,'按 P 编号找零件，按圆圈内的数字找粘接位置。',26,midblue,'c');label(1414,315,'分色示意',24,teal,'C','r')
 a=Image.open('work/exploded.png');a=a.resize((1088,1496),Image.Resampling.LANCZOS);im.paste(a,(216,283),a)
 def ptr(pt):return (216+round(pt[0]*.87),283+round(pt[1]*.87))
 def key(left,y,tag,name,sub,c,pt):
  x=100 if left else 1164;u,v=ptr(pt);sx=x+241 if left else x-14;midpoint=(sx+u)//2;d.line([(sx,y),(midpoint,y),(u,v)],fill='#728d9d',width=3);d.ellipse((u-7,v-7,u+7,v+7),c,white,2);d.rounded_rectangle((x,y-40,x+123,y+4),8,c);label(x+61,y-18,tag,25,white,'m','m');label(x,y+34,name,30,navy);label(x,y+77,sub,21,midblue,'c')
 key(1,460,'P2','整流罩','第 2 张  ·  先合 14',rust,(617,273));key(0,658,'P1','箭身','第 1 张  ·  接缝 1',blue,(674,500));key(1,981,'P4–P7','尾翼 × 4','第 2 张  ·  28–35','#ad5917',(375,997));key(0,946,'P14','避雷针','第 3 张  ·  57–60','#b5366b',(988,820));key(1,1175,'P3','喷口','第 4 张  ·  先合 27','#49597a',(602,1079));key(0,1203,'P13','定位框','第 1 张  ·  52–56','#82477c',(632,1228));key(1,1360,'P8','格栅甲板','第 3 张  ·  36–39',teal,(487,1247));key(0,1516,'P9–P12','支柱 × 4','第 4 张  ·  40–51','#556581',(772,1553));key(1,1551,'P15–P17','烟雾 × 3','第 4 张  ·  61–63','#3276a2',(485,1398))
 label(72,1798,'先备好工具',32);label(72,1858,'160–200 g/m² 卡纸、儿童剪刀、直尺、钝头压线笔和少量白胶。成人协助压线、剪尖角。',27,navy,'c');label(72,1910,'8–12 岁亲子制作  ·  中等  ·  约 90–120 分钟  ·  另留晾干时间',24,teal,'C');im.save('output/assembly_guide.png')
info=[('校准后再动剪刀','准备','全彩或涂色版选一套，单面原尺寸打印。','量两端刻线，50 mm 与 2 in 分别核对。','先涂色、压线，再沿最外侧实线剪下。'),('把箭身围成筒','P1','蓝窗朝上，沿 11 条长虚线轻折。','把 1 号舌片的印刷面薄涂胶，再塞入','另一端 1 号点背面，压住等它定形。'),('合拢锥形头部','P2','把 12 个面向内收，用 14 号封侧缝。','把箭身上沿 2–13 号舌片稍向内折，','涂印刷面，逐一对号粘到锥口内壁。'),('宽口朝上装喷口','P3','先用 27 号封缝，宽口对准箭身下沿。','箭身 15–26 号舌片略向内折，涂印刷面，','依次贴到喷口内壁。窄口朝下并留空。'),('折出双层尾翼','P4–P7','沿中间短虚线山折，两个白背对粘。','两条长舌片沿点划线向外谷折成直角，','从上方看像 T 字。先别粘住这两条。'),('让四片翼脚落地','P1 + P4–P7','将喷口立在平桌上，翼根对准箭身长框。','把 28–35 号舌片的白背粘在同号正面。','每片翼脚都要碰到桌面，再让胶干透。'),('折出平台侧边','P8','格栅朝上，把四条侧边向下折成直角。','36–39 号舌片涂印刷面，贴到相邻侧边','内壁。格栅和中央方框都不用挖孔。'),('把四根支柱粘在背面','P9–P12','分别以 40、43、46、49 封成方柱。','顶端两舌向内折，涂印刷面，贴在甲板','背面对应角内，距两侧各约 1 mm。'),('固定中央定位框','P13','用 52 号合成方框，四块底舌向内折。','53–56 号的印刷面涂胶，贴在甲板正面','中心方框内。上沿开口，外壁保持无胶。'),('立起纸避雷针','P14','用 57 号封成三角柱，细长尖端向上。','将 58–60 号底舌向外谷折，白背涂胶，','贴在甲板右后角三角形外侧的同号处。'),('把烟雾排成三层','P15–P17','把底舌向后山折，印刷面朝下涂胶。','从高到低，把 61、62、63 分别贴到前沿','三个长条上。折痕对准各条靠前的边。'),('倒数，垂直起飞','P3 + P13','等胶干透，让箭身的 11 朝向前沿。','将喷口套在定位框外，轻放至翼脚落地。','握住箭身竖直提起，接口始终不涂胶。')]
def inset(n,x,y):
 def note(u,v,s):label(x+u,y+v,s,33,blue,'C','m')
 def ar(a,b,u,v):arrow(x+a,y+b,x+u,y+v,9,rust)
 def seg(pts,col=navy,t=8):d.line([(x+u,y+v) for u,v in pts],col,t)
 if n==1:
  for j,(title,typ) in enumerate([('剪切外轮廓',[300]),('山折 · 凸起',[43,21]),('谷折 · 凹下',[46,17,8,17])]):
   v=100+140*j;u=89;k=0
   while u<390:
    r=min(u+typ[k%len(typ)],390)
    if not k%2:seg([(u,v),(r,v)],navy if j<2 else rust,7)
    u=r;k+=1
   if j:seg([(465,v+31*(3-2*j)),(537,v-31*(3-2*j)),(609,v+31*(3-2*j))],blue,9)
   else:seg([(465,v),(609,v)],blue,9)
   note(817,v,title)
 if n==2:
  note(199,207,'印刷面朝外');ar(247,274,417,274);note(829,282,'侧缝 1');ar(783,221,642,221)
 if n==3:note(154,297,'14 封口');ar(142,348,283,348);note(894,252,'2–13');ar(890,413,890,302)
 if n==4:note(117,126,'宽');ar(112,173,234,173);note(927,338,'窄');ar(885,390,761,390)
 if n==5:
  note(181,111,'俯视翼根');seg([(68,205),(295,205)],teal,13);seg([(181,205),(181,393)],rust,14);note(828,142,'两舌分开');ar(822,211,712,211);ar(835,211,945,211)
 if n==6:ar(65,241,197,241);ar(985,241,855,241);seg([(142,456),(913,456)],teal,5)
 if n==7:ar(129,66,129,219);ar(933,251,933,398)
 if n==8:ar(167,339,167,226);ar(873,443,873,335);note(544,418,'从下方看')
 if n==9:
  d.rounded_rectangle((x+29,y+26,x+319,y+98),12,white);note(175,62,'上口留空');ar(305,77,510,207)
 if n==10:
  note(175,190,'底舌外翻');ar(460,434,300,434);ar(590,434,750,434);note(853,227,'三角柱');seg([(767,172),(856,36),(945,172),(767,172)],teal)
 if n==11:ar(126,116,126,217);ar(843,115,843,225)
 if n==12:ar(222,105,222,246);ar(765,229,765,92)
def steps(pg):
 canvas(*size);label(155,238,'CREATIVE GUILD     /     CG–11     +     BUILD MANUAL',32,teal,'m');label(2325,238,'0%d / 03'%pg,36,navy,'m','r');label(155,365,'组装火箭' if pg==2 else '搭建发射台',88);label(2325,379,'箭身  ·  整流罩  ·  喷口  ·  尾翼' if pg==2 else '甲板  ·  支柱  ·  定位框  ·  避雷针  ·  烟雾',38,midblue,'C','r');rule(155,457,2170,navy,5)
 for k in range(6):
  x=155+(k%2)*1120;y=525+915*(k//2);n=1+k+6*(pg-2);title,tag,*lines=info[n-1];d.rounded_rectangle((x,y,x+83,y+73),13,rust if pg==2 else teal);label(x+42,y+36,str(n).zfill(2),43,white,'m','m');tw=label(x+108,y+36,title,51);w=label(x+1049,y+36,tag,35,midblue,'m' if n>1 else 'C','r');assert tw+w+123<1050
  v=y+118;d.rectangle((x,v,x+1049,v+489),fog)
  if n>1:pic('step%d'%n,x+525,v+245,1050,490)
  inset(n,x,v)
  for j,t in enumerate(lines):assert label(x+2,y+673+64*j,t,43,text,'c')<1049
 rule(155,3242,2170,'#b6cbd4',4);label(155,3303,'空心号是舌片，实心号是粘接位置。先试拼，再涂少量胶。' if pg==2 else '支柱位置按甲板正面看，从左后角顺时针依次装 P9、P10、P11、P12。',35,teal,'C');im.save('work/manual%d.png'%pg,dpi=(300,300));im.resize((750,1061),Image.Resampling.LANCZOS).save('work/m%d.png'%pg)
if __name__=='__main__':
 preview();mapview();a=im;canvas(*size);a=a.resize((2200,2880),Image.Resampling.LANCZOS);im.paste(a,(140,290));im.save('work/manual1.png');steps(2);steps(3);pdf('output/assembly_guide.pdf',['work/manual%d.png'%i for i in [1,2,3]])
