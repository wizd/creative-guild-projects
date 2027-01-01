"""Shop floor diagram, not to scale. Noto CJK Regular and Bold installed locally."""
from pathlib import Path
import sys,os,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draft import *
from PIL import Image,ImageDraw,ImageFont
R=2;im=Image.new('RGB',(1560*R,1280*R),'#faf9f4');g=ImageDraw.Draw(im)
ink='#122d3a';gray='#415965';blue='#2a78d6';orange='#eb6834';aqua='#1baf7a';cream='#fffdfa';mist='#e5f1ed';sand='#f6e6cc'
def txt(x,y,s,sz=18,b=False,an='lt',co=ink):
    path=Path(os.environ.get('CB_FONTS','/usr/share/fonts/opentype/noto'))/('NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc');f=ImageFont.truetype(str(path),sz*R,index=2);g.text((x*R,y*R),s,font=f,fill=co,anchor=an)
def rect(x,y,w,h,r,c,stroke=ink,l=1.2):g.rounded_rectangle((x*R,y*R,(x+w)*R,(y+h)*R),radius=r*R,fill=c,outline=stroke,width=int(R*l))
def line(ps,c=ink,w=1.5):g.line([(x*R,y*R) for x,y in ps],fill=c,width=round(w*R),joint='curve')
def dash(x,y,w):
    for k in range(0,w,12):line([(x+k,y),(x+min(k+6,w),y)],blue,1.8)
def cap(x,y,n,t):txt(x,y,n+'   /   '+t,24,True)
txt(50,37,'CableBuddy Roll',38,True);txt(1510,47,'创客公会    /    112     +     车缝定位图    A     ·     mm',21,True,'rt');line([(50,104),(1510,104)],ink,2)
cap(50,132,'01','里布正面  P02');txt(50,177,'内面左上角 (0,0)  ·  向右 X，向下 Y  ·  虚线为折檐下沿示意',17,False,co=gray)
X=63;Y=247;F=2.47
p=lambda x,y:(X+x*F,Y+y*F)
def tag(x,y,s,sz=17):txt(*p(x,y),s,sz,True,'mm')
rect(X,Y,320*F,210*F,14*F,cream,ink,3);rect(X+10,Y+10,320*F-20,210*F-20,25,None,blue,1.5)
for x in [0,42,114,128,214,224,294,320]:
    a,b=p(x,0);line([(a,b-8),(a,b-3)]);txt(a+(-5 if x in (114,214) else 5 if x in (128,224) else 0),b-13,str(x),14,False,'mb')
for y in [0,45,98,133,145,170,194,210]:
    a,b=p(0,y);txt(a-9,b,str(y),14,False,'rm')
for i,(x,y,w,h,d) in enumerate(bays):
    rect(*p(x,y),w*F,h*F,20,mist,None);line([p(a,b) for a,b in shift(U(w,h),x,y)],blue,3);line([p(x,y),p(x+w,y)],aqua,6)
    tag(x+w/2,y+16,['P06 + P07','P08 + P09'][i]);tag(x+w/2,y+30,['72 × 149 × 24','70 × 88 × 36'][i],16);tag(x+w/2,y+h-13,['S06','S08'][i])
rect(*p(128,45),86*F,100*F,3,sand,blue,2);tag(171,56,'P10  /  S09');rect(*p(128,67),86*F,12*F,4,ink,None);txt(*p(171,73),'#3   ZIP    Y 73',14,True,'mm',cream);tag(171,113,'P11  /  S10');tag(171,129,'86 × 66',16)
for i,(x,y,w,h,l) in enumerate(loops,1):
    rect(*p(x,y-h/2),w*F,h*F,3,'#ffe4d2',None)
    for a in [x,x+w]:line([p(a,y-h/2),p(a,y+h/2)],orange,4)
    tag(x+w/2,y,'E'+str(i),14)
line([p(14,4),p(306,4)],aqua,5);tag(160,20,'S04   /   P04 + P05    ·    292 × 98');dash(*p(14,98),721)
for j,(col,t) in enumerate([(blue,'车缝线'),(orange,'弹力环枣位'),(aqua,'袋口 / 檐根')]):
    a=67+j*192;line([(a,798),(a+33,798)],col,5);txt(a+44,798,t,16,False,'lm')
cap(914,132,'02','风琴围条  P07 / P09');txt(914,178,'从袋口左端起量，牙口依次对齐四个圆角切点和底中。',17,False,co=gray)
for j,(x,y,w,h,d) in enumerate(bays):
    a,b=922,245+j*133;ll=length(U(w,h));txt(a,b-26,['P07    361.41 × 36','P09    237.41 × 48'][j],18,True)
    rect(a,b,566,67,3,mist,ink,1);line([(a,b+10),(a+566,b+10)],blue,2);line([(a,b+57),(a+566,b+57)],blue,2);dash(a,b+33,566)
    for t in [h-10,h-10+5*pi,ll/2,ll-h+10-5*pi,ll-h+10]:
        xx=a+566*t/ll
        for yy in [b,b+57]:line([(xx,yy),(xx,yy+10)],orange,3)
    txt(a+10,b+13,['S05   接袋面','S07   接袋面'][j],14,True);txt(a+10,b+37,['S06   接里布','S08   接里布'][j],14,True);txt(a+566,b+79,'两长边各含 6  ·  虚线向内折',15,False,'rt',gray)
cap(914,505,'03','弹力环  E1 – E6');txt(914,548,'两端各加 6 回折，先烫样或冷切锁边。平放时带面留拱。',17,False,co=gray)
for k,row in enumerate([['编号','左枣 X','中心 Y','跨距','带宽','净带','裁长']]+[[f'E{j}',x,y,w,h,l,l+12] for j,(x,y,w,h,l) in enumerate(loops,1)]):
    yy=584+k*31
    if k%2==0:rect(914,yy,590,31,1,'#e6eeeb',None)
    for j,col in enumerate(row):txt(954+j*85,yy+15,str(col),16,k==0,'mm')
line([(50,837),(1510,837)],ink,1.5)
cap(50,866,'04','壳面、铺棉与束带');cap(559,866,'05','叠层顺序');cap(1034,866,'06','翻檐与收卷')
rect(55,927,416,273,18,mist,ink,2)
for i in range(5):line([(55+1.3*x,927+1.3*wave(x,i)) for x in range(5,316)],blue,2)
rect(55+232*1.3,927+85*1.3,56*1.3,40*1.3,3,sand,ink,1.3);rect(55+244*1.3,927+97*1.3,32*1.3,16*1.3,0,None,orange,2)
for a,b in [(97,113),(113,97)]:line([(55+244*1.3,927+a*1.3),(55+276*1.3,927+b*1.3)],orange,2)
txt(67,971,'P01 + P03',17,True);txt(75,1029,'P12  中心 (260,105)   →',16,True);txt(52,1217,'背面透视定位  ·  从外侧看中心距左边 60',16,False,co=gray)
for j,(h,t) in enumerate([('A   绗 5 道波纹','先绗面布和铺棉，复核外轮廓。'),('B   缝网袋与弹力环','装拉链，压四边，回针封两端。'),('C   上围条与袋面','先 S05 / S07，再 S06 / S08。'),('D   翻檐后合层','S03 翻正，S04 固定，S01 / 02 同车。')]):
    y=930+80*j;txt(559,y,h,19,True);txt(559,y+32,t,17,False,co=gray)
for j,s in enumerate(['上口整段 292 留作翻口，弧边剪牙。','檐根夹入包边，顺下盖住袋口。','织带 20 × 430，方框交叉缝 32 × 16。','固定端折 42，尾折 20，余量回穿调节。','从笔环侧向右卷，扣件留在外层。','遇硬阻力立即松带，减载后再扣。']):txt(1034,935+j*45,s,17,j in [0,2,4],co=ink if j%2==0 else gray)
txt(1034,1215,'工艺示意  ·  实裁请用 1∶1 纸格',16,True)
im.save('renders/assembly_guide.png');im.resize((1560,1280),Image.Resampling.LANCZOS).save('renders/guide_small.png')
