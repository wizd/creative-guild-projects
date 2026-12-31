"""Drums on the River. All design coordinates in mm. Run from project root."""
import math as m, json, zlib, functools, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from shapely.geometry import Polygon
from shapely.ops import unary_union
import numpy as np
W=Path('work'); O=Path('output');W.mkdir(exist_ok=True);O.mkdir(exist_ok=True)
Q=300/25.4
R='#c31f29'; S='#94152b'; D='#601633'; F='#ed4830'; G='#ffca54'; Y='#ffeb9a'; B='#db8428'; T='#007c7b'; L='#45c4aa'; N='#12333f'; K='#39172a'; I='#fff6d8'; A='#ffffff'; H='#151d27'; GR='#657174'
@functools.lru_cache(200)
def font(sz,b='b'):
 return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+('Serif' if b=='s' else 'Sans')+'CJK-'+('Regular' if b=='r' else 'Bold')+'.ttc',max(1,int(sz)),index=2)
def pdf(path,imgs,mm):
 # Lossless RGB or gray images, exact metric MediaBox
 objs=[]; w,h=[x*72/25.4 for x in mm]; add=lambda x:objs.append(x.encode() if type(x)==str else x)
 add('<< /Type /Catalog /Pages 2 0 R >>');add('<< /Type /Pages /Count %s /Kids [%s] >>'%(len(imgs),' '.join(f'{3+3*i} 0 R' for i in range(len(imgs)))))
 for i,im in enumerate(imgs):
  n=3+3*i;add(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w:.5f} {h:.5f}] /Resources << /XObject << /X {n+2} 0 R >> >> /Contents {n+1} 0 R >>')
  s=f'q {w:.5f} 0 0 {h:.5f} 0 0 cm /X Do Q';add(f'<< /Length {len(s)} >>\nstream\n{s}\nendstream')
  dat=zlib.compress(im.tobytes(),6);cs='RGB' if im.mode=='RGB' else 'Gray'; add(f'<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /Device{cs} /BitsPerComponent 8 /Filter /FlateDecode /Length {len(dat)} >>\nstream\n'.encode()+dat+b'\nendstream')
 with open(path,'wb') as out:
  out.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');idx=[]
  for n,ob in enumerate(objs):
   idx.append(out.tell());out.write(f'{n+1} 0 obj\n'.encode()+ob+b'\nendobj\n')
  off=out.tell();out.write((f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'+''.join(f'{j:010d} 00000 n \n' for j in idx)+f'trailer << /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{off}\n%%EOF\n').encode())
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def ler(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def unit(a):return m.cos(a),m.sin(a)
def pol(x,y,r,n=8,angle=m.pi/8):return [add((x,y),tuple(t*r for t in unit(angle+2*m.pi*i/n))) for i in range(n)]
def pix(p):return tuple(round(Q*t) for t in p)
def label(x,y,txt,size=3,c=N,b='b',rot=0):
 f=font(round(Q*size),b); box=f.getbbox(txt);w=box[2]-box[0]+8;h=box[3]-box[1]+8
 mask=Image.new('L',(w,h));ImageDraw.Draw(mask).text((4-box[0],4-box[1]),txt,font=f,fill=255)
 if rot:mask=mask.rotate(rot,expand=True,resample=Image.Resampling.BICUBIC)
 a,d=pix((x,y));im.paste((H if bw else c),(a-mask.width//2,d-mask.height//2,a-mask.width//2+mask.width,d-mask.height//2+mask.height),mask)
def rawline(ps,c,w=.22):draw.line([pix(p) for p in ps],fill=c,width=max(1,round(w*Q)),joint='curve')
def dash(a,b,kind):
 dist=m.dist(a,b);v=kind=='V';pat=[2.4,.7,.48,.7] if v else [1.75,1.02];x=0;i=0
 rawline([a,b],A,.46)
 while x<dist:
  end=min(x+pat[i],dist)
  if i%2==0:rawline([ler(a,b,x/dist),ler(a,b,end/dist)],H if bw else ('#006361' if v else '#7d1534'),.23)
  i=(i+1)%len(pat);x=end
class Art:
 def __init__(self,fn):self.f=fn
 def line(self,p,c=K,w=.35):rawline(list(map(self.f,p)),('#444444' if bw else c),max(.16,min(w,.23)) if bw else w)
 def poly(self,p,c,edge=None,w=.32,outline=True):
  ps=list(map(self.f,p));draw.polygon([pix(t) for t in ps],fill=A if bw else c)
  if edge or (bw and outline):self.line(p+[p[0]],edge or K,w)
 def box(self,x,y,w,h,c,edge=None):self.poly(rect(x,y,w,h),c,edge)
 def oval(self,x,y,r,c,edge=None,w=.32,ry=None):
  ry=ry or r;self.poly([(x+r*m.cos(i*m.pi/24),y+ry*m.sin(i*m.pi/24)) for i in range(48)],c,edge,w)
 def arc(self,x,y,r,s,e,c,w=.36,ry=None):self.line([(x+r*m.cos(a),y+(ry or r)*m.sin(a)) for a in np.linspace(s*m.pi/180,e*m.pi/180,30)],c,w)
 def diamond(self,x,y,r,c,sy=1):self.poly([(x-r,y),(x,y-r*sy),(x+r,y),(x,y+r*sy)],c)
 def bloom(self,x,y,r):
  for j in range(8):
   a=j*m.pi/4
   self.poly([(x+r*f*m.cos(a+d),y+r*f*m.sin(a+d)) for d,f in [(-.4,.28),(-.24,.68),(0,1),(.24,.68),(.4,.28)]],Y if j%2 else G)
  self.oval(x,y,r*.37,S,G);self.oval(x,y,r*.16,Y)
 def coin(self,x,y,r):
  self.oval(x,y,r,G,D,.3);self.oval(x,y,r*.83,T,Y,.3);self.bloom(x,y,.72*r)
 def cloud(self,x,y,k,c=G):
  p=[(0,0),(3,-.1),(4,-2),(6,-2.6),(8,-2),(9,0),(8,1.4),(6.3,1.7),(5.6,.6),(6.5,.1)]
  self.line([(x+a*k,y+b*abs(k)) for a,b in p],c,.54);self.line([(x+a*k,y+b*abs(k)) for a,b in [(-1,1.6),(2,1.5),(4,3),(10,3),(12,1.7),(15,1.7)]],c,.43)
 def band(self,x,y,w,h=3):
  self.box(x,y,w,h,S); self.line([(x,y),(x+w,y)],G,.53);self.line([(x,y+h),(x+w,y+h)],G,.53)
  n=max(1,int(w/6));
  for j in range(n):self.diamond(x+(j+.5)*w/n,y+h/2,1.55,Y,.52)
 def scales(self,x,y,n,rows,r):
  for j in range(rows):
   for i in range(n-j%2):
    a=x+(i*2+1+j%2)*r;b=y+j*r*.82;self.arc(a,b,r,0,180,G,.4,ry=r*.8);self.arc(a,b,r*.67,17,163,F if j%2 else Y,.26,ry=r*.5)
class Part(Art):
 def __init__(self,name,x,y,rot=False):
  self.name=name;self.shapes=[];self.nfaces=0;self.tabs=[];self.folds=[];self.rot=rot;self.f=(lambda p:(x-p[1],y+p[0])) if rot else (lambda p:(x+p[0],y+p[1]));parts.append(self)
 def face(self,p,world,c,holes=[]):
  shape=Polygon(list(map(self.f,p)),[list(map(self.f,h)) for h in holes]);assert shape.is_valid,(self.name,shape);self.shapes.append(shape);self.poly(p,c,outline=False);self.nfaces+=1
  if world is not None and not bw:
   uv=list(map(self.f,p));vs=list(map(world,p));
   for i in range(len(vs)):
    assert abs(m.dist(vs[i-1],vs[i])-m.dist(p[i-1],p[i]))<.001,(self.name,i)
   faces.append(dict(part=self.name,page=page,uv=uv,v=vs,col=c))
 def fold(self,a,b,kind='M'):self.folds.append((self.f(a),self.f(b),kind))
 def tag(self,p,s,typ='mark'):
  s=f'{s:02d}' if isinstance(s,int) else s;marks.append((self.f(p),s,typ))
 def tab(self,a,b,d,num,kind='M',trim=2):
  dx,dy=[(v-u)*d/m.dist(a,b) for u,v in zip(a,b)];ta,tb=trim if type(trim)==tuple else (trim,trim);u,v=[add(ler(a,b,r),(-dy,dx)) for r in (ta/m.dist(a,b),1-tb/m.dist(a,b))];pp=[a,b,v,u];self.shapes.append(Polygon(list(map(self.f,pp))));self.poly(pp,'#f7ebd3',outline=False);self.fold(a,b,kind);self.tabs.append(num);self.tag(ler(ler(a,b,.5),ler(u,v,.5),.51),num,'tab')
 def finish(self):
  self.shape=unary_union(self.shapes);assert self.shape.geom_type=='Polygon',(self.name,self.shape.geom_type);assert abs(self.shape.area-sum(x.area for x in self.shapes))<1e-5,(self.name,'overlap')
  for ring in [self.shape.exterior,*self.shape.interiors]:
   p=list(ring.coords);rawline(p,A,.48);rawline(p,H,.22)
  for a,b,k in self.folds:dash(a,b,k)
  b=self.shape.bounds;assert b[0]>8 and b[1]>15 and b[2]<202 and b[3]<264,(self.name,b)
  islands.append(dict(id=self.name,page=page,face_count=self.nfaces,glue_tabs=len(self.tabs),fold_lines=len(self.folds),bounds_mm=[round(x,3) for x in b]))
def note(x,y,s,sz=2.75,rot=0):label(x,y,s,sz,N,'b',rot)
def hull():
 t=Part('P1',105,139.7-108,True);h=m.hypot(30,23);t.face(rect(23,-30,170,60),lambda p:(*p,0),S)
 for s in (-1,1):
  t.face([(23,30*s),(193,30*s),(216,60*s),(0,60*s)],lambda p:(p[0],30*s,abs(p[1])-30),R);t.fold((23,30*s),(193,30*s))
  v=Art(lambda p:t.f((p[0],s*(60-p[1]))));v.box(4,1,208,2.6,T);v.line([(3,1),(213,1)],Y,.72);v.line([(4,3.6),(212,3.6)],G,.6)
  for i in range(35):v.diamond(6+6*i,2.25,1.6,Y,.48)
  v.scales(16,5.2,20,3,4.6)
  for j in (13,203):v.coin(j,8,4.5)
  v.box(20,21,176,7,D)
  for i in range(16):
   x=25.5+11*i
   for r,c in [(5.45,T),(4.3,L),(3.1,T),(1.7,G)]:v.arc(x,27.4,r,180,360,c,.87)
  v.line([(21,28),(195,28)],G,.88)
  for j in range(5):
   x=24+32*j;v.oval(x+10,3,2.3,G,D);v.oval(x+10,3,1.4,S); t.tag((x+10,s*57),('A' if s<0 else 'B')+str(j+1))
  for x,num in [(0,5 if s<0 else 6),(216,8 if s<0 else 9)]:t.tag((45 if not x else 198,s*54),num)
 for i,x in enumerate([23,193]):
  e=1 if i else -1;y=x+e*h;t.face(rect(min(x,y),-30,h,60),lambda p:(x+(p[0]-x)*23/h,p[1],abs(p[0]-x)*30/h),S);t.fold((x,-30),(x,30));t.coin((x+y)/2,0,12)
  for s in [-1,1]:
   num=i*2+(1 if s<0 else 2);t.tab((x,30*s),(y,30*s),s*e*5.5,num,trim=5.6);t.tag((x+e*8,46*s),num)
  t.tag((y-e*3,0),7+3*i)
 for a in [28,188]:t.line([(a,-26),(a,26)],G,.7)
 for b in [-26,26]:t.line([(28,b),(188,b)],G,.7)
 for x in (58,158):t.bloom(x,0,16)
 t.coin(108,0,21)
 for x in [37,74,127,164]:
  for y in [-18,18]:t.cloud(x,y,1.1)
 label(22,133,'P1   船底与两舷     /     船首朝上',4.2,N,'s',90);label(33,138,'先压折线，再剪外轮廓。01–04 粘在两舷背面。',3.05,N,'r',90)
 label(181,139,'A、B 各五支桨     ·     编号小圆点只定位，不挖孔',3.3,N,'b',-90);label(190,139,'05–10 为甲板粘位，隔纸对准后粘在内侧。',2.9,N,'r',-90)
def deck():
 for i,(x,w) in enumerate([(21,82),(138,34)]):
  a=182*i;t=Part('P2'+('B' if i else 'A'),x,34);num=5+3*i;fn=lambda p:(a+p[0],30-p[1],30)
  if i:t.face(rect(0,0,w,60),fn,R)
  else:
   # Real aperture, four coplanar mesh patches
   t.face(rect(0,0,w,60),None,R,[rect(11.2,19.7,15.6,20.6)])
   if not bw:
    for u,v,dx,dy in [(0,0,w,19.7),(0,40.3,w,19.7),(0,19.7,11.2,20.6),(26.8,19.7,55.2,20.6)]:
     p=rect(u,v,dx,dy);faces.append(dict(part=t.name,page=page,uv=list(map(t.f,p)),v=list(map(fn,p)),col=R))
  t.tab((0,60),(w,60),5,num,trim=4.5);t.tab((0,0),(w,0),-5,num+1);k=w*i;t.tab((k,0),(k,60),(-1 if i else 1)*5,num+2,trim=4.5)
  for y in [2,55]:t.band(1,y,w-2)
  if i:
   t.coin(17,30,14);t.tag((18,30),58)
  else:
   for a1 in (7,9):t.line([(a1,15.5),(30,15.5),(30,44.5),(a1,44.5),(a1,15.5)],G,.45)
   t.coin(46,44,11.6);t.coin(46,16,9);t.tag((46,44),'鼓');t.tag((46,37),70);t.tag((46,51),71)
   for j in range(2):t.box(67,7+j*30,6,16,S,G);t.tag((70,15+j*30),60-j)
   draw.rectangle([pix(t.f((11.2,19.7))),pix(t.f((26.8,40.3)))],fill=A);note(40,64,'挖空',3)
  note(x+w/2,24,('P2B   后甲板' if i else 'P2A   前甲板  ·  先挖孔'),3.4)
 t=Part('P3',17,126);t.face(rect(0,1,108,58),lambda p:(78+p[0],30-p[1],30.35),S)
 for s in (-1,1):
  y=1 if s<0 else 59;t.face(rect(6,min(y,y+10*s),96,10),lambda p:(78+p[0],-s*29,30.35-abs(p[1]-y)),T);t.fold((6,y),(102,y));t.band(3,3 if s<0 else 54,102)
 for j in [0,1]:
  a=Art(lambda p:t.f((108-p[0] if j else p[0],p[1])));a.coin(26,30,17);a.arc(26,30,19,42,318,G,.47);a.cloud(8,11,.85);a.cloud(8,49,.85);a.cloud(30,11,1);a.cloud(30,49,1)
  for x in (6,46):a.diamond(x,30,2.2,G,2.5)
 t.box(50,9,8,42,R,G)
 for i,y in enumerate((16,44)):t.tag((54,y),11+i)
 note(71,110,'P3   提盖  ·  两侧长翼只折不粘',3.5)
 # strap 6+9+22+9+6, x centered, spans 22 mm in y
 a=Part('P3H',152,127);f=[0,6,15,37,46,52];pos=[(17,30.55),(11,30.55),(11,39.55),(-11,39.55),(-11,30.55),(-17,30.55)]
 for i in range(5):
  a.face(rect(0,f[i],8,f[i+1]-f[i]),lambda p:(128+p[0],*ler(pos[i],pos[i+1],(p[1]-f[i])/(f[i+1]-f[i]))),G if i%2 else T)
  if i:a.fold((0,f[i]),(8,f[i]),'V' if i in [1,4] else 'M')
 for i,y in enumerate([3,49]):a.tag((4,y),11+i,'tab');a.tabs.append(11+i)
 for y in [18,22,26,30,34]:a.diamond(4,y,2.6,Y,.6)
 note(156,118,'P3H  提手',3.2);label(173,153,'两脚向外折',3.1,N,'r',-90)
 t=Part('P4S',30,226);p=[(12,-9.5),(26,-9.5),(26,9.5),(12,9.5),(12,-9.5)];a=0
 for i in range(4):
  b=a+m.dist(p[i],p[i+1]);t.face(rect(a,0,b-a,14),lambda v:(*ler(p[i],p[i+1],(v[0]-a)/(b-a)),30-v[1]),S);t.tab((a,0),(b,0),-4.5,14+i,'V',1.6)
  if i:t.fold((a,0),(a,14))
  else:t.tag((2.6,7),13)
  a=b
 t.tab((a,0),(a,14),-5,13);note(66,214,'P4S   插脚  ·  14–17 向外翻，粘龙头底面',3.1)
 for j,s in enumerate(['先把插脚卷成方筒。','插入 P2A 试配，再粘头底。','孔边和筒身请保持无胶。']):label(152,220+9*j,s,3.05,N,'r')
head=[(1,30),(31,30),(31,67),(17,82),(-9,82),(-15,68),(-36,65),(-36,43),(-9,43)]
tail=[(186,30),(231,30),(252,43),(264,67),(263,87),(249,69),(236,61),(214,53),(186,47)]
def dragon(a):
 # cheek decoration in x, z coordinates
 a.poly([(-36,43),(-36,65),(-15,68),(-5,77),(20,78),(31,65),(31,30),(1,30),(-9,43)],R)
 a.poly([(-9,43),(7,48),(20,58),(31,46),(31,30),(1,30)],S)
 for i in range(3):
  y=32+4*i;a.line([(3-i*2,y),(11,y+1),(16+i*2,y+4)],G,1)
 a.poly([(-36,48),(-36,54),(-12,54),(1,57),(-4,50),(-12,47)],K,D)
 for x in [-33,-26,-19,-12]:a.poly([(x,54),(x+5,54),(x+2.4,50 if x!=-26 else 47.2)],I,G)
 a.poly([(-36,43),(-36,47),(-17,47),(-7,49),(-12,44)],G);a.line([(-36,55),(-23,55),(-13,55.5),(-5,58)],Y,1.4)
 a.poly([(-36,56),(-36,65),(-23,66.85),(-20,63),(-22,59),(-28,56)],T,G,.85);a.oval(-29.5,61.5,3.5,N,Y,.6,2.2)
 a.poly([(-19,61),(-11,60),(-4,54),(6,52),(13,55),(8,55),(1,58),(-7,64)],G,D,.35)
 a.arc(6,54,4.7,-85,150,Y,1.35);a.oval(6,54,1.9,T)
 a.poly([(-13,67),(-9,77),(4,80),(17,78),(11,72),(16,69),(8,64),(1,59),(-6,59)],D)
 a.oval(-1.4,68.5,9.3,I,N,.8,8.7);a.oval(-3,68.5,6.4,G,S,.46);a.oval(-4.6,68.4,4.9,N,K);a.oval(-6.35,70.4,1.95,A);a.oval(-2.6,66.3,.9,A)
 a.poly([(-14,69),(-9,78),(-4,81),(4,81),(17,80),(10,76),(19,76),(8,72),(2,75),(-5,76)],G,D,.5);a.line([(-8,78),(0,79),(7,77)],Y,1.1)
 for i in range(3):
  z=46+i*7;a.poly([(11,z),(17,z+3),(28,z+1),(20,z-3),(17,z-1)],T,G,.48)
 a.coin(23,39,6.4)
def flame(a):
 a.poly([(186,30),(231,30),(252,43),(264,67),(263,87),(256,62),(243,48),(225,40),(186,37)],S)
 a.poly([(186,47),(214,53),(236,61),(249,69),(263,87),(256,64),(236,51),(216,46),(186,40)],G)
 a.poly([(190,39),(216,45),(238,52),(252,62),(261,79),(257,59),(242,46),(221,39)],T,Y,.53)
 a.line([(202,40),(225,44),(242,51),(251,59)],L,1.15)
 a.poly([(218,32),(235,36),(249,45),(259,60),(250,51),(235,41)],G);a.line([(189,32.8),(213,32.8),(225,35)],G,.75)
 a.coin(205,40,7.2);a.cloud(216,48,.86,Y)
def profile(which):
 p,w,num,base=(tail,22,39,'P6') if which else (head,34,18,'P4');q=p[1:]+p[:1];x=27;top=21.5 if which else 24
 t=Part(base+'C',x,top);z=0
 for i,(a,b) in enumerate(zip(p,q)):
  l=m.dist(a,b);t.face(rect(0,z,w,l),lambda v:(ler(a,b,(v[1]-z)/l)[0],w/2-v[0],ler(a,b,(v[1]-z)/l)[1]),[S,R,T,R,G,R,T,R,S][i]);
  if i:
   u=p[i-1];cross=(a[0]-u[0])*(b[1]-a[1])-(a[1]-u[1])*(b[0]-a[0]);t.fold((0,z),(w,z),'M' if cross>0 else 'V')
  tr=[4.8,1.6,1.6,1.6,12.45,1.6,1.6,1.6,4.1] if which else [2.55,4.8,2.1,2.3,3.3,2.2,4.2,4.8,2.2]
  for j,c in enumerate([w,0]):t.tab((c,z),(c,z+l),4.5 if j else -4.5,num+i+9*j,trim=(tr[i],tr[(i+1)%9]))
  if i==0:
   t.tag((w/2,2.6),num+18)
   if not which:
    t.box(7.5,11,19,14,T,G)
    for k,v in enumerate([(28.75,18),(17,27.35),(5.25,18),(17,8.75)]):t.tag(v,14+k)
   else:t.box(1,5,20,24,R,G);t.tag((11,17),58,'tab');t.tabs.append(58)
  elif not which and i==6:
   for xx in [9,25]:t.oval(xx,z+5,4.9,N,G,.6,2.5)
   t.box(0,z+11,w,6,K);t.box(0,z+17,w,5,G)
   for xx in [3,10,17,24]:t.poly([(xx,z+11),(xx+6,z+11),(xx+3,z+15.5)],I)
   t.line([(0,z+10),(w,z+10)],G,1.2)
  elif i in [2,3,4,5]:
   t.bloom(w/2,z+l/2,min(l*.41,w*.4));
   for k in [2,w-2]:t.line([(k,z+1),(k,z+l-1)],Y,.7)
  else:
   for y in np.arange(z+4,z+l-1,5):t.line([(1,y-2),(w/2,y),(w-1,y-2)],G,.85)
  z+=l
 t.tab((0,z),(w,z),5,num+18);label(14,133,base+'C     '+('翘尾' if which else '龙首')+'围带     /     沿编号依次合拢',3.55,N,'b',90)
 for j,s in enumerate([-1,1]):
  ox=134 if not which else 132;oy=[84,161][j] if not which else [94,180][j];mid=225 if which else -2
  f=lambda v:(ox-s*(v[0]-mid),oy-(v[1]-30));u=Part(base+'AB'[j],0,0);u.f=f;u.face(p,lambda a:(a[0],s*w/2,a[1]),R);(flame if which else dragon)(u)
  for i,(a,b) in enumerate(zip(p,q)):
   dx,dy=np.subtract(b,a);l=m.dist(a,b);u.tag(add(ler(a,b,(.35 if i==3 else .65) if which and i in (3,4) else .5),(-dy*2.25/l,dx*2.25/l)),num+i+9*j)
  if not which:u.tag((21,63),37+j)
  note(ox,oy+5,base+'AB'[j]+'    '+('左舷' if j==0 else '右舷')+'侧片',3.1)
 if which:
  note(133,206,'P6    翘尾  /  只粘 58 区',4.7)
  for i,st in enumerate(['从平底 39 开始，依次贴到 47。','尾尖先试折，内弯处按点划线反折。','用 57 收口，再封另一面 48–56。','尾尖伸出船尾，底面 58 对准后甲板。']):label(133,218+i*9,st,3.05,N,'r')
 else:
  note(134,20,'P4   龙首    /    P5   双角',4.4)
  horn=[(13,57),(18,69),(15,83),(7,93),(7,100),(20,90),(24,95),(31,102),(30,91),(24,81),(29,77),(43,83),(39,73),(32,67),(45,68),(37,57),(28,54),(33.5,46),(25,48)]
  for j,s in enumerate([-1,1]):
   x=101+j*56;v=Part('P5'+'AB'[j],0,0);v.f=lambda a:(x-s*(a[0]-26),233-(a[1]-46));v.face(horn,lambda a:(a[0],17.32*s,a[1]),G)
   v.poly([(13,57),(18,69),(15,83),(24,81),(29,77),(43,83),(39,73),(32,67),(45,68),(37,57),(28,54),(33.5,46),(25,48)],T,D,.4)
   v.poly([(17,67),(26,73),(39,79),(32,71),(22,66)],L,Y,.58);v.poly([(18,62),(31,64),(41,66),(31,59),(21,58)],R,G,.57);v.poly([(18,57),(26,55),(32,49),(25,51)],L,Y,.45);v.coin(21,63,5.2)
   v.line([(10,95),(20,85),(27,96)],B,.85);v.tag((21,63),37+j,'tab');v.tabs.append(37+j);note(x,239,'P5'+'AB'[j]+'   角鬃',3)
  note(133,251,'只粘 37、38 圆心背面，双角向上。',3)
def paddles():
 # two rows of five, blade elevated from tabletop
 for j,s in enumerate([-1,1]):
  for i in range(5):
   x=27+i*38;y=29+j*69;id='AB'[j]+str(i+1);t=Part('P8'+id,x,y)
   vs=[(-3,0),(3,0),(3,4),(2.15,5),(2.15,28),(5.2,34),(5.2,49),(0,52),(-5.2,49),(-5.2,34),(-2.15,28),(-2.15,5),(-3,4)]
   t.face(vs,lambda p:(24+i*32+p[1]*.8+p[0]*.6*s,30.32*s,34-p[1]*.6+p[0]*.8*s),G)
   t.box(-1,5,2,24,B);t.poly([(-2.15,28),(2.15,28),(5.2,34),(5.2,49),(0,52),(-5.2,49),(-5.2,34)],T,D)
   t.line([(-4.5,34),(4.5,34)],G,.92);t.poly([(-3.6,39),(0,35.5),(3.6,39),(0,48)],G);t.diamond(0,40,1.7,S,1.9);t.box(-2.8,.6,5.6,2.3,R);t.tag((0,12.5),id,'tab');t.tabs.append(id);note(x,y+56,'P8 · '+id,2.9)
 note(105,22,'P8    十支装饰桨    /    A 排贴左舷，B 排贴右舷',3.65)
 note(105,164,'把桨柄上的编号对准同号圆点，桨叶斜向船尾。',3.05)
def people():
 for j in [0,1]:
  x=33+44*j;y=232;v=Part('P7'+'AB'[j],x,y);s=59+j;cloth=R if not j else T
  p=[(-8,0),(8,0),(8,-10),(13,-14),(13,-24),(9,-25),(11,-30),(10,-38),(6,-42),(-6,-42),(-10,-38),(-11,-30),(-9,-24),(-13,-24),(-13,-14),(-8,-10)]
  v.face(p,lambda p:(67,(15 if j else -15)-p[0],30-p[1]),cloth);v.tab((-8,0),(8,0),6,s,'M')
  for u in [-4,4]:v.box(u-3.9,-5,7.8,5,N);v.line([(u-3.6,-1.3),(u+3.55,-1.3)],G,.58)
  v.box(-8,-10,16,3,G);v.diamond(0,-8.5,2.4,S);v.line([(-6,-23),(2,-14),(-1,-10)],G,1.1);v.line([(5,-23),(0,-16)],Y,1)
  v.oval(0,-31,10.8,N,D,.4,11);v.oval(0,-29,9.2,'#ffce98',K,.35,8.1);v.box(-10,-36,20,4,F if j else T,G);v.diamond(0,-34,3,Y,.82)
  for u in [-1,1]:
   v.oval(u*4,-28.9,1.03,N,K,.36,1.45);v.oval(u*6.1,-26.5,1.44,'#f68a62',ry=.7);v.line([(u*2.5,-31),(u*5,-31.5)],K,.47)
  v.arc(0,-27.2,2.4,12,168,D,.56,1.8)
  for u in [-1,1]:
   v.oval(9*u,-15.9,3.6,G,D);v.oval(8*u,-16.2,2.6,'#ffce98',K);v.line([(8*u,-13),(10.9*u,-22)],B,1.3);v.oval(10.9*u,-22,1.77,S,Y)
  if j:v.oval(-2,-14.5,7.45,G,D,.54);v.oval(-2,-14.5,5.6,B,Y);v.oval(-2,-14.5,2.7,G,D)
  note(x,244,'P7'+'AB'[j]+'    '+('锣手' if j else '鼓手'),3.2)
 # octagonal drum, 8 closure tabs plus side seam, open base with 2 attachment tabs
 r=11.7;p=pol(0,0,r);l=m.dist(*p[:2]);v=Part('P7C',104,200);a=0
 for i in range(8):
  b=a+l;v.face(rect(a,0,l,19),lambda v:(*add((46,-14),ler(p[i],p[(i+1)%8],(v[0]-a)/l)),49-v[1]),R);v.tab((a,0),(b,0),-4,62+i,trim=1.88)
  if i:v.fold((a,0),(a,19))
  if i in (1,5):v.tab((a,19),(b,19),4,70+(i==5),trim=1.8)
  for yy in [2,17]:v.box(a,yy-1.85,l,3.7,S);v.oval(a+l*.5,yy,1,G)
  v.diamond(a+l/2,9.5,4,G,1.22);v.diamond(a+l/2,9.5,2.55,T,1.16);a=b
 v.tab((a,0),(a,19),-5,61);v.tag((2.6,5.1),61);note(140,188,'P7C   鼓身  ·  61 合圈',3.1)
 v=Part('P7D',119,242);v.face(p,lambda a:(46+a[0],-14-a[1],49),G);v.oval(0,0,9.9,I,S,.52);v.bloom(0,0,6.4);v.oval(0,0,2.75,R,B)
 for i in range(8):v.tag(tuple(k*t for k,t in zip(ler(p[i],p[(i+1)%8],.5),(.79,-.79))),62+i)
 note(161,236,'P7D   鼓面',3.4);note(161,244,'70、71 向内折',2.85);note(161,251,'粘在甲板鼓位内',2.85)
def render():
 global im,draw,bw,marks,parts,page,islands,faces
 faces=[];gaps=[]
 for bw in [False,True]:
  islands=[];images=[];tabs=[];names=[];folds=[]
  for page,make in enumerate([hull,deck,lambda:profile(False),lambda:profile(True),lambda:(paddles(),people())],1):
   im=Image.new('RGB',pix((210,279.4)),A);draw=ImageDraw.Draw(im);marks=[];parts=[];make()
   if not bw:im.save(W/f'page{page}.png')
   for i,u in enumerate(parts):
    u.finish();tabs+=u.tabs;folds+=u.folds
    for v in parts[:i]:
     gap=u.shape.distance(v.shape);gaps.append(gap);assert gap>1.99,(u.name,v.name,gap)
   for (x,y),s,t in marks:
    if t=='tab' or t=='mark':
     r=1.8;draw.ellipse([pix((x-r,y-r)),pix((x+r,y+r))],fill=A if bw else '#fff4dc',outline=H if bw else B,width=2);label(x,y,s,2.08,H)
    names.append(s)
   title=['船身','甲板与活盖','龙首与角鬃','翘尾','船桨与锣鼓'][page-1]
   label(36,11.6,'锦 鳞 龙 舟    /    '+title,3.65,R,'s');label(111,11.6,('涂色版' if bw else '彩印版')+'   ·   100%   /   300 DPI',2.9,N);label(185,11.6,f'0{page}   /   05',3.55,N)
   rawline([(12,15.2),(198,15.2)],H if bw else B,.29)
   for i in range(6):rawline([(13+i*10,267.8),(13+i*10,270.6 if i in (0,5) else 269.3)],H,.23)
   rawline([(13,267.8),(63,267.8)],H,.29);note(73,268.6,'50 mm',2.83)
   for i,txt in enumerate(['剪开','山折','谷折','对号粘']):
    x=88+i*28
    if i==0:rawline([(x,268.6),(x+11,268.6)],H,.24)
    elif i<3:dash((x,268.6),(x+11,268.6),'V' if i==2 else 'M')
    else:draw.ellipse([pix((x+3.4,266.6)),pix((x+7.4,270.6))],outline=H,width=2);note(x+5.4,268.6,'01',2)
    note(x+17,268.6,txt,2.83)
   im=im.convert('L') if bw else im;images.append(im);im.resize((630,838),Image.Resampling.LANCZOS).save(W/('sheet%d_%d.png'%(bw,page)))
  assert len(set(tabs))==len(tabs)==81,(len(tabs),tabs)
  for k in tabs:
   name=f'{k:02d}' if isinstance(k,int) else k;assert names.count(name)==2,(k,names.count(name))
  dest='coloring' if bw else 'color';a4=[];letter=[]
  for data in images:
   for lst,mm in [(a4,(210,297)),(letter,(215.9,279.4))]:
    target=Image.new(data.mode,pix(mm),A);target.paste(data,((target.width-data.width)//2,(target.height-data.height)//2));lst.append(target)
  pdf(O/('dragon_boat_'+dest+'.pdf'),a4,(210,297));pdf(O/('dragon_boat_'+dest+'_letter.pdf'),letter,(215.9,279.4));print(dest,len(islands),len(tabs),min(gaps))
 (W/'faces.json').write_text(json.dumps(faces));(W/'metrics.json').write_text(json.dumps(dict(islands=islands,clearance=min(gaps),pairs=len(tabs),folds={k:sum(a[2]==k for a in folds) for k in ['M','V']})))
if __name__=='__main__':render()
