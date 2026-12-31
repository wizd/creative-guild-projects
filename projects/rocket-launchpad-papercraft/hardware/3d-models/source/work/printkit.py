from net import *
from PIL import Image,ImageDraw,ImageFont,ImageOps
from functools import lru_cache
import zlib,shutil,sys
@lru_cache(None)
def font(sz,k='b'):
 if k in ['c','C']:return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if k=='C' else 'Regular')+'.ttc',sz,index=2)
 return ImageFont.truetype('/usr/share/fonts/truetype/liberation/Liberation'+{'b':'Sans-Bold','r':'Sans-Regular','m':'Mono-Bold','n':'SansNarrow-Bold'}[k]+'.ttf',sz)
S=300/25.4;size=round(210*S),round(297*S)
navy='#102b45';blue='#15486c';cyan='#40c4e2';red='#e94128';orange='#ff842d';gold='#ffca36';grey='#9dabb7';ink='#152638';light='#dde8ee';white='#ffffff';paper='#f1f6f7';midblue='#536b7f'
def pdf(path,images,mm=(210,297),mono=False):
 w,h=[v*72/25.4 for v in mm];ob=[b'<< /Type /Catalog /Pages 2 0 R >>',('<< /Type /Pages /Count %s /Kids [%s] >>'%(len(images),' '.join('%d 0 R'%(3+3*j) for j in range(len(images))))).encode()]
 def stream(s,b):return ('<< %s /Length %d >>\nstream\n'%(s,len(b))).encode()+b+b'\nendstream'
 for j,n in enumerate(images):
  im=Image.open(n).convert('L' if mono else 'RGB');N=3+3*j;ob.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.7f %.7f] /Resources << /XObject << /Im %d 0 R >> >> /Contents %d 0 R >>'%(w,h,N+1,N+2)).encode());ob.append(stream('/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /Device%s /BitsPerComponent 8 /Filter /FlateDecode'%(im.width,im.height,'Gray' if mono else 'RGB'),zlib.compress(im.tobytes(),6)));ob.append(stream('',('q %.7f 0 0 %.7f 0 0 cm /Im Do Q'%(w,h)).encode()))
 with open(path,'wb') as f:
  f.write(b'%PDF-1.5\n%\xe2\xe3\xcf\xd3\n');pos=[]
  for j,b in enumerate(ob,1):pos.append(f.tell());f.write(('%d 0 obj\n'%j).encode()+b+b'\nendobj\n')
  x=f.tell();f.write(('xref\n0 %d\n0000000000 65535 f \n'%(len(ob)+1)).encode());f.writelines(('%010d 00000 n \n'%p).encode() for p in pos);f.write(('trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%(len(ob)+1,x)).encode())
def pt(v):return tuple(round(k*S) for k in v+O)
def ln(points,c=ink,w=.25):draw.line([pt(v) for v in points],fill=c,width=max(1,round(w*S)),joint='curve')
def line(x,y,u,v,c=ink,w=.25):ln([(x,y),(u,v)],c,w)
def poly(f,c,edge=None,w=.18):
 draw.polygon([pt(v) for v in f],fill=c)
 if edge:ln([*f,f[0]],edge,w)
def rec(x,y,w,h,c,edge=None,t=.18):poly(rect(x,y,w,h),c,edge,t)
def dot(x,y,r,c,edge=None,t=.18):draw.ellipse([pt((x-r,y-r)),pt((x+r,y+r))],fill=c,outline=edge,width=max(1,round(t*S)))
def txt(x,y,t,sz=3,c=ink,style='b',a='mm'):
 F=font(round(sz*S),style);u,v=pt((x,y));bb=F.getbbox(str(t));draw.text((u-({'l':bb[0],'m':(bb[0]+bb[2])/2,'r':bb[2]}[a[0]]),v-(bb[1]+bb[3])/2),str(t),font=F,fill=c)
def dash(a,b,k):
 d=dist(a,b);u=(b-a)/d;seq=[2.1,1.05] if k=='M' else [2.3,.8,.38,.8];t=0;j=0
 while t<d:
  e=min(d,t+seq[j%len(seq)])
  if j%2==0:
   ln([a+t*u,a+e*u],white,.46);ln([a+t*u,a+e*u],('#152536' if k=='M' else '#a11642') if not bw else '#111111',.24)
  t=e;j+=1
def art(p):
 i=p.i
 def paint(c):return white if bw else c
 def block(x,y,w,h,c):rec(x,y,w,h,paint(c),'#697078' if bw else None,.16)
 def shape(f,c):poly(f,paint(c),'#646a74' if bw else None,.16)
 def circ(x,y,r,c):dot(x,y,r,paint(c),'#596471' if bw else None,.16)
 def type_(x,y,t,z,c=navy,k='b'):
  if bw and z>=5:
   F=font(round(z*S),k);u,v=pt((x,y));bb=F.getbbox(t);draw.text((u-(bb[0]+bb[2])/2,v-(bb[1]+bb[3])/2),t,font=F,fill='white',stroke_width=2,stroke_fill=ink)
  else:txt(x,y,t,z,ink if bw else c,k)
 if i==1:
  rec(0,0,168,170,paint('#f5f8fc'))
  for x in range(12):
   if not bw:rec(x*14,0,1,170,'#e6eef4')
  for y,h,c in [(0,4,navy),(5.5,9,red),(15,3,orange),(19,1,navy),(57,1,grey),(109,2,orange),(113,5,red),(152,2,orange),(155,10,red),(165,5,navy)]:block(0,y,168,h,c)
  for x in range(0,168,14):
   for y in [22,55,120,150]:
    for u in (2,12):dot(x+u,y,.37,midblue)
   if x//14%3==1:
    block(x+1,120,12,48,'#c8d6e0');line(x+7,120,x+7,168,midblue,.24)
   else:
    for j in range(4):block(x+3,127+2*j,8,1.1,midblue)
    block(x+5,140,4,5,orange)
   if (x//14)%2==1:block(x,158,14,7,paint(navy))
  for x in (0,42,84,126,168):
   for r,c in [(15,navy),(13.7,'#acbdc8'),(11.5,white),(10.8,blue),(9.2,'#168ccc'),(7.3,cyan)]:circ(x,38.5,r,c)
   for t in range(0,360,45):dot(x+12.5*sin(radians(t)),38.5+12.5*cos(radians(t)),.55,navy)
   shape([(x-6,38),(x-3,34),(x+2,32),(x+4,33.5),(x-5,40.5)],white)
  for x in (42,126):
   for a in range(3):shape([(x-8,72+7*a),(x,67+7*a),(x+8,72+7*a),(x+8,76+7*a),(x,71+7*a),(x-8,76+7*a)],(red,orange,navy)[a])
   type_(x,98,'CG',8,navy)
  for x in (84,):
   type_(x,65,'C R E A T I V E',3.1);type_(x,70,'G U I L D',3.4);type_(x,86,'11',31,navy,'n');shape([(x-15,99),(x+14,93),(x+11,97),(x-13,101)],red);type_(x,104,'O R B I T A L',2.5)
  for x in (14,154):
   block(x-3,64,6,38,red);block(x-3,78,6,5,white);block(x-3,85,6,2,orange)
  type_(77,147,'CG',4.6);type_(91,147,'11',4.6)
 elif i==2:
  for a,b in zip(fan,fan[1:]):
   shape([tip,a,b],red)
   for u,v,c in [(.72,.83,orange),(.83,.87,white),(.94,1,navy)]:shape([a*u,b*u,b*v,a*v],c)
 elif i==3:
  for j in range(12):
   def q(u,v):return (1-v)*fr(j,T*(1-u*2/7))+v*fr(j+1,T*(1-u*2/7))
   for u,v,c in [(0,1,navy),(.02,.18,grey),(.76,.84,orange),(.92,1,grey)]:shape([q(u,0),q(u,1),q(v,1),q(v,0)],c)
   shape([q(.23,.22),q(.23,.78),q(.68,.66),q(.68,.34)],midblue)
 elif 4<=i<=7:
  for s in [-1,1]:
   def fin(f,c):shape([(s*x,y) for x,y in f],c)
   fin([(D,0),(0,48),(0,74),(14,74),(D,52)],red)
   fin([(D,0),(0,48),(0,57),(D,19)],orange);fin([(D,22),(0,60),(0,64),(D,28)],white);fin([(0,68),(18,68),(14,74),(0,74)],navy)
   cx=s*20;cy=49;shape([(cx+4*sin(k*pi/5)*(1 if k%2==0 else .45),cy-4*cos(k*pi/5)*(1 if k%2==0 else .45)) for k in range(10)],white)
 elif i==8:
  rec(-12,-12,174,174,paint('#485e72'))
  for j in range(4):
   def rot(x,y):
    for z in range(j):x,y=150-y,x
    return xy(x,y)
   def bar(x,y,w,h,c):shape([rot(*a) for a in rect(x,y,w,h)],c)
   bar(0,-12,150,12,navy);bar(0,-11,150,1,grey);bar(0,-2,150,2,gold)
   for k in list(range(9,50,9))+list(range(96,138,9)):shape([rot(k,-9),rot(k+4,-9),rot(k+9,-3),rot(k+5,-3)],gold)
   bar(0,0,150,5,midblue)
   for k in range(0,150,15):bar(k,1,8,2,gold)
  type_(75,156,'PAD   /   11',5,white,'m');type_(75,-6,'C G   •   1 1',4,white)
  block(5,5,140,140,'#7e909e')
  for j in range(6,145,6):
   for k in range(6,145,6):
    if bw:rec(j,k,5,5,None,'#a2a2a2',.12)
    else:rec(j,k,5,5,'#435566');rec(j+.4,k+.6,4.6,4.4,'#536778')
  for r,c in [(59,navy),(57,white),(56,midblue),(51,gold),(49,navy),(46,'#708394'),(28,navy),(26,'#506275'),(23,gold),(21,navy)]:circ(75,75,r,c)
  for j in range(36):
   t=j*pi/18;u=xy(sin(t),cos(t));ln([xy(75,75)+u*52,xy(75,75)+u*55],paint('white') if not bw else midblue,.65)
  for j in range(4):
   
   for a in range(3):
    t=pi/2*j+pi/4;u=xy(sin(t),cos(t));v=xy(u[1],-u[0]);m=xy(75,75)+u*(33+a*5);shape([m+v*4,m+v*4+u*2,m-v*4+u*2,m-v*4],white)
  block(66,66,18,18,'#a8b7c2');line(66,66,84,84,midblue);line(66,84,84,66,midblue)
  for x,y in [(3,5),(125,24),(125,114),(3,114)]:block(x,y,22,8,'#8595a1')
  shape([(127,18),(138,18),(132.5,18-11*sqrt(3)/2)],gold)
  for j,w in enumerate([142,130,112]):block(75-w/2,128+6*j,w,5,'#adbec8')
 elif 9<=i<=12:
  for j in range(4):
   x=j*20;block(x,0,20,36,navy);block(x+1,1,18,34,midblue);block(x+3,4,14,24,'#344858')
   for a,b in [(3,17),(17,3)]:shape([(x+a-1,4),(x+a+1,4),(x+b+1,28),(x+b-1,28)],grey)
   block(x,29,20,4,gold);block(x,34,20,2,navy)
 elif i==13:
  block(0,0,72,10,navy);block(0,1,72,3,gold)
 elif i==14:
  rec(0,0,151,33,paint('#99b3c2'))
  for j in range(3):
   y=j*11;block(40,y,110,11,blue);block(40,y+1,110,9,'#a5bcc7')
   for k in range(47,141,12):
    shape([(k,y+2),(k+10,y+2),(k+5,y+6)],navy);shape([(k+6,y+9),(k+11,y+4),(k+16,y+9)],navy)
   for x,w,c in [(40,5,red),(68,6,red),(102,6,red),(139,11,gold)]:block(x,y,w,11,c)
  block(0,11,12,11,red);block(29,11,4,11,red)
 else:
  rec(-75,-30,150,30,white)
  if not bw:
   for k in range(321):
    a=(k/320)**1.8;line(-75,-27+27*k/320,75,-27+27*k/320,tuple(round(255-a*m) for m in (63-(i-15)*11,45-(i-15)*8,32-(i-15)*6)),.22)
  for x,y in [(-46,-4),(-37,-3),(-18,-3),(22,-3),(35,-4),(47,-3)]:
   ln([xy(x+4*cos(k*pi/22),y-2.1*sin(k*pi/22)) for k in range(3,21)],'#8eabbf' if not bw else '#777777',.34)

def mark(n,pos,kind):
 x,y=pos;tab=kind=='tab';c=ink if bw else navy
 if tab:dot(x,y,2.02,white,c,.17)
 else:dot(x,y,2.07,c,white,.18)
 txt(x,y,str(n),2.42,c if tab else white,'b')
def page(s,b):
 global O,bw,draw
 bw=b;O=xy(0,0);im=Image.new('RGB',size,white)
 for p in parts:
  if p.s!=s:continue
  O=p.o;layer=Image.new('RGB',size,white);draw=ImageDraw.Draw(layer);art(p);mask=Image.new('L',size,0);md=ImageDraw.Draw(mask)
  for f,q in p.faces:md.polygon([pt(v) for v in f],255)
  im.paste(layer,mask=mask)
 if not b:im.save('work/art%d.png'%s)
 draw=ImageDraw.Draw(im)
 for p in parts:
  if p.s!=s:continue
  O=p.o
  for f in p.tabs:poly(f,white if b else '#e8f0f2')
  for a,e,k in p.folds:dash(a,e,k)
  for n,v,k in p.ids:mark(n,v,k)
  loop=list(p.border().exterior.coords);ln(loop,white,.55);ln(loop,'#0a1421',.3)
 O=xy(0,0);accent=navy if b else red
 def tag(i,x,y):
  rec(x,y-2.8,11,5.6,navy);txt(x+5.5,y,'P'+str(i),3.35,white);txt(x+12.5,y,parts[i-1].name,3.05,navy,'C','lm')
 rec(14,17.4,11,9.2,accent);txt(19.5,22,'11',6.5,white,'n');txt(28,19.1,'CREATIVE GUILD     /     SPACE SERIES',2.75,navy,'m','lm');txt(28,24.5,['箭身与定位框','整流罩与四片尾翼','格栅甲板与避雷针','喷口、支柱与三层烟雾'][s-1],4.65,navy,'C','lm');txt(179,22,'自由涂色版' if b else '全彩直印版',3.3,navy,'C','rm');txt(196,22,'%02d/04'%s,4.65,accent,'n','rm');line(14,29,196,29,navy,.3)
 if s==1:
  tag(1,19,32.8);tag(13,18,227);txt(108,230,'先压折痕，再剪外轮廓。',3.6,navy,'C','lm');txt(108,238,'空心号配同号实心点，粘贴面见指南。',3.05,navy,'c','lm');txt(108,244,'定位框固定在台上，喷口内侧不涂胶。',3.05,navy,'c','lm');txt(108,250,'细浅线是装饰，不要剪开。',3.05,navy,'c','lm')
 if s==2:
  tag(2,15,39);txt(194,63,'箭头分 12 面',3.15,navy,'C','rm');txt(194,69,'轻折成锥形',3.05,navy,'c','rm')
  for i in range(4):tag(4+i,49+90*(i%2),122+80*(i//2))
  txt(105,263,'尾翼沿中线山折，白背相贴。两侧带号的长舌片向外谷折。',3.1,navy,'c')
 if s==3:
  tag(8,15,31.5);tag(14,19,224);txt(105,212.5,'支柱粘在四角背面。台面中央装定位框，前沿三个长条供烟雾定位。',3.1,navy,'c');txt(103,262,'避雷针保留细长尖端。58、59、60 三片展开，粘到右后角三角形周围。',3.1,navy,'c')
 if s==4:
  tag(3,15,39);txt(104,74,'窄口朝下',3.15,navy,'C')
  for j in range(2):
   tag(9+j,17+92*j,88);rec(39+92*j,135.7,14,4.8,navy);txt(46+92*j,138.1,'P'+str(11+j),3.25,white)
  for i,y in enumerate([190,221,249]):tag(15+i,12,y)
 line(14,267,196,267,navy,.25)
 for j,(label,k) in enumerate([('剪切','C'),('山折','M'),('谷折','V')]):
  x=14+24*j;a=xy(x,272);e=a+xy(11,0)
  if k=='C':ln([a,e],ink,.32)
  else:dash(a,e,k)
  txt(x+12.5,272,label,3.05,ink,'C','lm')
 txt(14,278,'100%   /   实际大小       单面打印       160–200 g/m²',2.85,ink,'c','lm')
 for x,length,lab,steps in [(93,50,'50 mm',10),(149,50.8,'2 in',8)]:
  x-=4;line(x,277,x+length,277,navy,.27)
  for j in range(steps+1):line(x+j*length/steps,277,x+j*length/steps,277-(3 if j in [0,steps] else 1.5),navy,.24)
  txt(x+length/2,272,lab,3.1,navy,'m')
 if b:im=im.convert('L')
 name='work/'+('bw' if b else 'full')+str(s);im.save(name+'.png',dpi=(300,300));im.resize((620,877),Image.Resampling.LANCZOS).save(name+'-tn.png');lt=Image.new(im.mode,(2550,3300),'white');lt.paste(im,((2550-im.width)//2,(3300-im.height)//2));lt.save(name+'-us.png',dpi=(300,300));return name
if __name__=='__main__':
 for b in [False,True]:
  names=[page(s,b) for s in range(1,5)];k='coloring' if b else 'color';path='output/rocket_launchpad_'+k
  pdf(path+'.pdf',[a+'.png' for a in names],mono=b);shutil.copyfile(path+'.pdf','output/papercraft_a4_'+k+'.pdf');pdf(path+'_letter.pdf',[a+'-us.png' for a in names],(215.9,279.4),b)
