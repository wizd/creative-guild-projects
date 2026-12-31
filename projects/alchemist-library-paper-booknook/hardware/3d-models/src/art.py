"""Original illustrations. All dimensions in millimetres, no external artwork."""
from parts import *
from PIL import Image, ImageDraw, ImageFont, ImageColor
from functools import lru_cache
import random,math
S=300/25.4
ink='#221932';night='#18253b';indigo='#2e3554';blue='#354963';teal='#155359';jade='#198074';green='#5bc49c';aqua='#a4f3c6';scarlet='#943f39';rust='#b95f37';wood='#743732';bark='#462638';copper='#b07543';gold='#e5aa55';light='#ffdf8d';ivory='#fff1c0';paper='#edc58a';rose='#ca6661';white='#ffffff'
@lru_cache(None)
def font(size,f):
    path='/usr/share/fonts/truetype/liberation/Liberation'+{'s':'Serif-Bold','i':'Serif-Italic','a':'Sans-Regular','b':'Sans-Bold','m':'Mono-Regular'}.get(f,'Serif-Regular')+'.ttf'
    if f=='c':path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    return ImageFont.truetype(path,size,index=2 if f=='c' else 0)
def rgb(c):return ImageColor.getrgb(c)
def mix(c1,c2,s):return '#%02x%02x%02x'%tuple(round(a+(b-a)*s) for a,b in zip(rgb(c1),rgb(c2)))
def polar(x,y,r,a):return (x+r*cos(a),y+r*sin(a))
class Pen:
    def __init__(self,img,offset=(0,0),bw=False,scale=S):self.img=img;self.dr=ImageDraw.Draw(img);self.o=offset;self.bw=bw;self.s=scale
    def pt(self,x,y):return (round((x+self.o[0])*self.s),round((y+self.o[1])*self.s))
    def w(self,w):return max(1,round(self.s*w))
    def line(self,points,c=ink,w=.3,detail=False):
        if self.bw and detail:return
        self.dr.line([self.pt(x,y) for x,y in points],fill='#404040' if self.bw else c,width=self.w(min(w,.19) if self.bw else w),joint='curve')
    def l(self,x,y,u,v,c=ink,w=.3,detail=False):self.line([(x,y),(u,v)],c,w,detail)
    def poly(self,p,c,edge=ink,w=.28):
        if c:self.dr.polygon([self.pt(*a) for a in p],fill=white if self.bw else c)
        if edge:self.line(p+[p[0]],edge,w)
    def rect(self,x,y,u,v,c,edge=ink,w=.28,r=0):
        if u<x:x,u=u,x
        if v<y:y,v=v,y
        self.dr.rounded_rectangle([self.pt(x,y),self.pt(u,v)],self.w(r) if r else 0,fill=(white if self.bw else c) if c else None,outline=('#383838' if self.bw else edge) if edge else None,width=self.w(min(.19,w) if self.bw else w))
    def dot(self,x,y,r,c,edge=None,w=.24,ry=None):
        b=r if ry==None else ry
        self.dr.ellipse([self.pt(x-r,y-b),self.pt(x+r,y+b)],fill=(white if self.bw else c) if c else None,outline=('#373737' if self.bw else edge) if edge else None,width=self.w(min(.19,w) if self.bw else w))
    def text(self,x,y,t,size,c=ink,f='s',anchor='mm'):
        self.dr.text(self.pt(x,y),t,font=font(self.w(size),f),fill='#262626' if self.bw else c,anchor=anchor)
    def star(self,x,y,r,c=light,n=4,edge=None):self.poly([polar(x,y,r*(.31 if i%2 else 1),i*pi/n-pi/2) for i in range(n*2)],c,ink if self.bw and r>1.45 else edge,.15)
    def rim(self,x,y,r,c=gold,w=.3,ry=None):self.dot(x,y,r,None,c,w,ry)
    def cutout(self,p,c,edge=ink,w=.28):self.poly(list(p.exterior.coords)[:-1],c,edge,w)
    def diamond(self,x,y,r,c,edge=ink,h=1.45):self.poly([(x-r,y),(x,y-r*h),(x+r,y),(x,y+r*h)],c,edge)
    def specks(self,x,y,u,v,n):
        if self.bw:return
        for i in range(n):
            a,b=random.uniform(x,u),random.uniform(y,v);self.dot(a,b,random.uniform(.07,.22),random.choice([gold,paper,light]))
            if i%13==0:self.star(a,b,random.uniform(.6,1.55))
    def leaf(self,x,y,a,L,c):
        u,v=polar(x,y,L,a);m,n=polar(x,y,L*.49,a);p=[(x,y),polar(m,n,.21*L,a+pi/2),(u,v),polar(m,n,.24*L,a-pi/2)];self.poly(p,c,ink,.18);self.l(x,y,u,v,light,.13,True)
    def sprig(self,x,y,a,L,n=6):
        p=[polar(x,y,L*i/n,a+.13*sin(i*.75)) for i in range(n+1)];self.line(p,gold,.4)
        for i,(u,v) in enumerate(p[1:]):self.leaf(u,v,a+(-1)**i*.94,L*(.29-.09*i/n),[green,teal,jade][i%3])
    def dial(self,x,y,r):
        for s,w in [(1,.6),(.94,.2),(.81,.4),(.56,.2)]:self.rim(x,y,r*s,gold,w)
        for j in range(48):
            a=j*pi/24;self.line([polar(x,y,r*.935,a),polar(x,y,r*(.81 if j%3==0 else .88),a)],light,.27)
            if j%6==0:
                self.line([polar(x,y,r*.8,a),polar(x,y,r*.8,a+pi*.75)],copper,.23);self.dot(*polar(x,y,r*.81,a),.72,light)
        self.star(x,y,.67*r,gold,8,ink);self.star(x,y,.45*r,ivory,4,ink);self.dot(x,y,.158*r,teal,gold,.4);self.diamond(x,y,.072*r,green,light)
    def arch(self):
        self.rect(0,0,108,195,night);self.specks(1,1,107,60,130)
        for side in range(2):
            x=side*97
            for j in range(10):
                y=61+11.7*j;c=random.choice(['#995645','#804446','#8e5150','#a35f4b']);self.rect(x,y,x+11,y+11.7,c,ink,.32,.6)
                self.poly([(x+.5,y+.55),(x+10.5,y+.55),(x+9,y+2),(x+2,y+2),(x+1.1,y+10)],copper,None)
                self.l(x+2,y+10.4,x+9,y+10.4,bark,.6,True)
            for j in [0,1]:
                z=x+(1 if j else 8.5);self.rect(z,60,z+1.6,178,gold,ink,.24);self.l(z+.45,60,z+.45,178,light,.28,True)
            self.rect(x+2.8,61,x+8.2,177,bark,ink);self.rect(x+3.45,65,x+7.55,169,teal,gold,.3,1.4)
            for k in range(5):
                oy=77+k*20;self.diamond(x+5.5,oy,2.25,gold,ink,2.2);self.diamond(x+5.5,oy,1.1,jade,ink,2.1)
            for y in [57,62,166,171,175]:self.rect(x,y,x+11,y+3.3,copper,ink,.3,.6);self.l(x+.6,y+.72,x+10.4,y+.72,light,.38)
            self.sprig(x+4.8,173,-1.6,27,10)
        for i in range(21):
            a=pi+i*pi/21;b=a+pi/21;c=random.choice(['#b67250','#bd8058','#cc9261','#a86046'])
            self.poly(arc(54,61,43,a,b,3)+arc(54,61,53,b,a,3),c,ink,.4)
            self.poly([polar(54,61,r,t) for r,t in [(51.9,a+.012),(51.9,b-.018),(50.8,b-.04),(50.8,a+.032),(46.5,a+.012)]],paper,None)
            self.dot(*polar(54,61,48,(a+b)/2),.62,bark,gold,.15)
        for r,w,c in [(43.6,1.25,gold),(44.6,.45,ink),(45.2,.56,light),(52.7,.55,ink),(53.4,.62,gold)]:self.line(arc(54,61,r,pi,2*pi,80),c,w)
        for s in [-1,1]:
            self.sprig(54+s*49,30,-pi/2-s*.55,22,9);self.sprig(54+s*33,13,-pi/2-s*1.26,20,7)
            x=54+s*40;self.dot(x,12,5,light,ink);self.dot(x+1.8,10.7,4.45,night,None);self.star(x+1,11,1.8);self.star(54+s*46,6,2.4)
            self.line([(54+s*2,1.5),(54+s*52,1.5),(54+s*52,55)],gold,.48)
        self.dot(54,10,9.2,night,ink,.6);self.dial(54,10,8.6)
        self.rect(0,178,108,195,bark);self.rect(1.3,179,106.7,193.6,teal,gold,.52,.8)
        for z in [5,103]:self.diamond(z,186.3,2.85,gold,ink);self.diamond(z,186.3,1.4,jade,light)
        self.poly([(10,186.5),(15,180.4),(93,180.4),(98,186.5),(93,192.2),(15,192.2)],night,gold,.45)
        self.text(54,186.4,"ALCHEMIST’S  LIBRARY",5.25,light)
        for x in [16,92]:self.star(x,186.3,1.65)
    def stacks(self):
        self.rect(0,0,108,195,night);self.specks(0,0,108,195,230)
        for x in range(4,108,10):self.star(x,5,2.7,gold);self.dot(x+5,5,.5,light)
        self.l(0,9,108,9,gold,.4)
        for i in range(2):
            def P(x,y):return ((108-x if i else x),y)
            def shape(a,b,c,d,col,edge=ink,w=.3):self.poly([P(a,b),P(c,b),P(c,d),P(a,d)],col,edge,w)
            def book(a,b,wd,ht,col,lean):
                def pt(m,n):return P(a+wd*m+lean*n,b-ht*n)
                self.poly([pt(0,0),pt(1,0),pt(1,1),pt(0,1)],col,ink,.33)
                self.line([pt(.17,.04),pt(.17,.96)],mix(col,light,.48),.38,True)
                for y in (.1,.18,.84,.91):self.line([pt(.07,y),pt(.93,y)],gold,.43)
                self.poly([pt(.15,.45),pt(.85,.45),pt(.85,.75),pt(.15,.75)],bark,gold,.21)
                self.star(*pt(.5,.6),wd*.3,light);self.dot(*pt(.5,.31),wd*.15,gold)
            for j,(y,b) in enumerate([(29,34),(69,31),(117,27),(160,22),(186,22)]):
                top=(10,36,75,122,164)[j];shape(0,top,b-3,y,bark)
                for yy in [top+2,top+4]:self.line([P(0,yy),P(b-3,yy)],wood,.36,True)
                a=1
                while b-3-a>2.5:
                    wd=min(random.uniform(3,5.4),b-3-a);ht=(y-top)*random.uniform(.56,.95);lean=1.8 if j in (1,2,3) else 0
                    book(a,y,wd,ht,random.choice([teal,jade,rust,scarlet,blue,'#703550',copper]),lean);a+=wd+.15
                shape(0,y,b,y+5.5,wood);shape(0,y+.25,b,y+1.65,gold);shape(0,y+4,b,y+5.55,copper)
                self.dot(*P(b-3,y+2.8),1.2,gold,ink);self.dot(*P(b-3,y+2.8),.54,green)
            for x,y,l in [(29,33,15),(24,74,18),(20,122,17),(16,163,14)]:self.sprig(*P(x,y),pi/2+(-.18 if i else .18),l,7)
        self.rect(0,186,108,195,wood);self.l(0,188,108,188,gold,.65)
        for x in range(4,108,8):self.diamond(x,191.3,1.6,gold)
    def vial(self,x,b,w,h,col,kind):
        r=w/2;top=b-h;cy=b-r*.98
        self.rect(x-r*.37,top,x+r*.37,cy,col,ink,.4)
        self.rect(x-.42*r,top-1,x+.42*r,top+2,copper,ink,.26,.3)
        self.rect(x-.51*r,top+1.4,x+.51*r,top+3,light,ink,.37,.4)
        if kind==0:self.dot(x,cy,r,teal,ink,.48);self.dot(x,cy+.4,r*.82,col,None,ry=r*.8)
        else:self.poly([(x-r*.35,cy-r),(x-r,cy+.4),(x-r*.88,b),(x+r*.88,b),(x+r,cy+.4),(x+r*.35,cy-r)],col,ink,.45)
        self.dot(x,cy,.78*r,mix(col,ivory,.5),ink,.17,ry=r*.19)
        for i in range(3):self.dot(x+(i-1)*r*.39,cy+.45*r+sin(i*4)*.15*r,.27,ivory)
        self.l(x-r*.22,top+3,x-r*.22,cy-r*.72,ivory,.46,True);self.dot(x-r*.51,cy-r*.36,.46,ivory,None,ry=.94);self.diamond(x,cy+r*.36,r*.32,light,ink,1.1);self.dot(x,cy+r*.36,.5,teal)
    def table(self):
        self.rect(0,0,108,195,bark);self.rect(0,0,108,8,teal);self.l(0,5,108,5,gold,.6)
        for x in [3,105]:self.rect(x-1,0,x+1,146,teal,gold,.32)
        self.vial(30,142,16,26,'#2cce98',0);self.vial(45.4,142,11.7,18,'#e57b31',1);self.vial(87,142,12.2,20,'#359ca3',0)
        self.rect(62,128,69,143,copper,ink,.35);self.rect(57,139,74,143,gold,ink,.44,1)
        x,y=65.5,119.7;self.dot(x,y,14.6,night,gold,.72);self.dot(x,y,11.85,teal,ink,.46);self.specks(58,111,73,128,46)
        for w in [4,8,11.4]:self.rim(x,y,w,gold,.24,11.4)
        for h in [-6,0,6]:self.rim(x,y+h,sqrt(125-h*h),light,.22,2.2)
        self.l(x-8,y-12,x+8,y+12,gold,.8);self.l(x-12,y+8,x+12,y-8,ink,2.4);self.l(x-12,y+8,x+12,y-8,gold,1.45);self.l(x-12,y+7.6,x+12,y-8.4,ivory,.32)
        self.star(x+4,y-6,2.9);self.star(x-6,y-2,1.85);self.star(x+2,y+6,1.63)
        self.rect(0,142,108,149,wood,ink,.5);self.rect(0,142.4,108,144.3,gold);self.l(0,147,108,147,copper,.65)
        for a,b in [(3,26),(27,53),(54,81),(82,105)]:
            self.rect(a,149,b,161,rust,ink,.38,.8);self.rect(a+1.5,150.4,b-1.5,159.5,wood,gold,.31,.6);x=(a+b)/2;self.rim(x,156.6,2,gold,.55);self.dot(x,154.4,1.24,gold,ink)
        for x in [30,78]:
            self.rect(x-4,163,x+4,185,wood,ink,.36);self.rect(x-2.6,164,x+2.6,184,teal,gold,.46);self.diamond(x,174,2.1,gold,ink,2.6)
            for y in [163,181]:self.rect(x-5,y,x+5,y+2.6,copper)
        for x in [12,95]:self.dial(x,173,9)
        self.rect(0,185,108,195,night);self.l(0,187,108,187,gold,.6)
        for x in range(5,108,7):self.star(x,191,1.5)
    def observatory(self):
        self.rect(0,0,108,195,indigo)
        for y in range(0,195,9):
            for x in range(-10 if y%2 else 0,108,20):
                self.rect(x,y,x+20,y+9,random.choice([indigo,blue,'#28324c','#313755']),ink,.26,1)
                self.l(x+1,y+1,x+19,y+1,'#58607a',.3,True)
        for t,r,b,c in [(5,39,92,bark),(7,37,91,gold),(8.5,36,89,night),(12,33,88,copper),(14,31.5,87,night),(17,29.3,86,light)]:self.poly(lancet(54,t,r,b),c,ink,.36)
        self.cutout(window,night)
        for x in (14,94):
            self.rect(x-3,65,x+3,183,bark,gold,.47);self.sprig(x,86,-pi/2,31,9);self.sprig(x,117,-pi/2,26,9)
        for i in range(3):self.rect(16-i*2,84+i*2,92+i*2,86+i*2,[gold,wood,copper][i])
        self.rect(50,89,58,188,wood,ink,.55);self.rect(51,89,53,188,gold,None)
        def spiral(i,r):
            a=i*pi/11;return 54+r*cos(a),89+i*2.25+6.4*sin(a)
        for k in range(3):
            for side in (1,0):
                for j in range(11):
                    i=k*22+side*11+j
                    if i>41:continue
                    a,b=spiral(i,31),spiral(i+1,31);c,d=spiral(i+1,4),spiral(i,4)
                    self.poly([a,b,c,d],paper if side==0 else copper,ink,.32);self.poly([a,d,(d[0],d[1]+2.9),(a[0],a[1]+2.9)],wood if side==0 else bark,ink,.26)
                    self.line([a,d],gold,.55)
            for i in range(22*k,min(22*k+22,42)):
                x,y=spiral(i,31);u,v=spiral(i+1,31);self.l(x,y,x,y-7,ink,1);self.l(x,y,x,y-7,gold,.44);self.l(x,y-7,u,v-7,ink,1.35);self.l(x,y-7,u,v-7,gold,.66);self.dot(x,y-7,.82,light,ink,.15)
        self.rect(0,183,108,195,wood);self.l(0,186,108,186,gold,.6)
    def glass(self):
        self.rect(0,0,68,78,night);x,y=34,32
        for j in range(24):
            a=pi*j/12;b=a+pi/12;self.poly([(x,y),polar(x,y,59,a),polar(x,y,59,b)],['#d95934','#ffad43','#fec956','#28898a','#66c5ae','#ef9542'][j%6],ink,.48)
        for i in range(3):
            xx=18+i*16;self.poly(lancet(xx,42 if i!=1 else 45,7.9,73),night,gold,.52)
            for j in range(3):
                z=54+8*j;self.diamond(xx,z,6.9,[jade,rust,teal][(i+j)%3],ink,.66);self.diamond(xx,z,3.3,light,ink,1.3)
        self.dot(x,y,17.2,night,gold,.6);self.rim(x,y,16,light,.37)
        for i in range(12):
            a=i*pi/6;self.poly([polar(x,y,5,a-.47),polar(x,y,15.7,a),polar(x,y,5,a+.47)],'#ffac31' if i%2 else '#ffe877',ink,.36);self.dot(*polar(x,y,12.7,a+pi/12),1.43,green,gold,.3)
        self.dot(x,y,6.65,ivory,ink,.53);self.star(x,y,6.4,rust,8,ink);self.dot(x,y,2.44,light,ink,.36)
        self.poly(lancet(34,6.9,27.1,70.25),None,ink,1.15);self.poly(lancet(34,8.4,26.1,69.35),None,gold,.65)
    def binding(self,n):
        dark=teal if n==10 else '#143f45';self.rect(0,0,160,195,dark);self.specks(3,4,157,191,480)
        for a,w in [(3,.68),(5,.25),(11,.46),(13,.22)]:self.rect(a,a,160-a,195-a,None,gold,w,1.3)
        for x in range(20,145,10):
            for y in [8,187]:self.diamond(x,y,1.25,gold,None)
        for x in [8,152]:
            for y in range(18,183,10):self.star(x,y,1.84,gold)
        for x,s in [(16,1),(144,-1)]:
            for y,t in [(16,1),(179,-1)]:
                self.sprig(x,y,pi/2*t,36,11);self.sprig(x,y,0 if s==1 else pi,30,10);self.diamond(x,y,3.25,gold);self.diamond(x,y,1.7,jade)
                self.line(arc(x,y,25,0 if s==1 else pi,pi/2*t if s==1 or t==1 else 3*pi/2),gold,.5)
        self.text(80,32,'THE   CELESTIAL   ARCHIVE',4.1,light);self.text(80,160,'Alchemist’s Library',9.8,light,'i');self.text(80,171,'•    M M X X V I    •',3.55,gold)
        self.dot(80,93,51,night,gold,.55);self.specks(45,58,115,128,190);self.dial(80,93,48)
        for x in (21,139):self.star(x,93,5.3,gold,8);self.l(x,76,x,85,gold);self.l(x,101,x,110,gold)
        for i in [0,1]:self.sprig(80,151,-2.8 if i==0 else -.34,49,13)
    def draw(self,n):
        random.seed(n+143)
        if n==4:self.arch()
        if n==5:self.stacks()
        if n==6:self.table()
        if n==7:self.observatory()
        if n==12:self.glass()
        if n in (10,11):self.binding(n)
        if n in (2,3):
            self.rect(0,-8,160,203,night);self.specks(0,0,160,195,290)
            for a,b in zip([0,3,36,72,116],[3,36,72,116,160]):
                if b==3:continue
                if n==3:a,b=160-b,160-a
                x=(a+b)/2;r=(b-a)*.42
                self.rect(a+1,4,b-1,191,None,copper,.46)
                self.poly(lancet(x,14,r,157),indigo,gold,.45);self.poly(lancet(x,19,r-2,154),teal,copper,.38);self.specks(a+6,40,b-6,149,50)
                self.dial(x,64,r-3);self.l(x,26,x,47,gold);self.star(x,38,3.8);self.l(x,81,x,117,gold);self.diamond(x,98,4,gold);self.star(x,118,3)
                for i in (1,-1):self.sprig(x,151,-1.57+.35*i,29,9)
                self.rect(a+4,162,b-4,187,wood,gold,.4);self.rect(a+6,164,b-6,185,bark,copper,.32);self.star(x,174.5,5,gold,8)
        if n in (1,8):
            self.rect(0,0,110,160,night)
            if n==1:
                for y in range(0,160,10):
                    for x in range(0,110,10):self.rect(x,y,x+10,y+10,[bark,wood][(x//10+y//10)%2],ink,.38)
                self.rect(14,48,96,154,scarlet,gold,.68);self.rect(17,51,93,151,bark,gold,.45);self.dial(55,101,31)
            else:self.specks(6,3,104,158,270);self.dial(55,70,39)
            for x in [0,102]:self.rect(x,0,x+8,160,paper,None)
        if n==9:
            self.rect(-23,-23,129,214,night);self.rect(4,4,102,187,None,gold,.48);self.rect(6,6,100,185,None,gold,.23);self.specks(9,16,97,179,240);self.dial(53,84,39)
            self.text(53,141,'LANTERN   CHAMBER',5.1,light);self.text(53,151,'LOW-HEAT LED ONLY',3.6,ivory,'b');self.text(53,157,'NO FLAME    /    3 V',3.4,gold,'b')

def texture(p,bw=False):
    im=Image.new('RGB',(round((p.w+48)*S),round((p.h+48)*S)),white);a=Pen(im,(24,24),bw);a.draw(p.id)
    if not bw:
        rng=np.random.default_rng(p.id);data=np.array(im);h,w=data.shape[:2]
        coarse=np.asarray(Image.fromarray(rng.integers(107,149,(h//28,w//28),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC),np.float32)-128
        noise=rng.standard_normal((h,w),dtype=np.float32)*4.1+coarse*.36
        for i in range(3):data[:,:,i]=np.clip(data[:,:,i].astype(np.float32)+noise,0,255).astype('uint8')
        im=Image.fromarray(data)
    return im
if __name__=='__main__':
    for p in parts:
        im=texture(p);im.resize((round((p.w+48)*7),round((p.h+48)*7)),Image.Resampling.LANCZOS).save(W/('print%02d.png'%p.id))
