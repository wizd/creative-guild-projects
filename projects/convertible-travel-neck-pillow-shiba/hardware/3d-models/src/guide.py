"""Operator's marked cutting overview and seam drawings. Run at release root."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import json,sys,numpy as np
from functools import lru_cache
from math import *
sys.path.insert(0,str(Path(__file__).resolve().parent))
from export import lines
root=Path('renders');root.mkdir(exist_ok=True);m=json.load(open('patterns/pattern_manifest.json'));P={p['id']:p for p in m['pieces']}
ink='#153845';teal='#08776F';pink='#AA2348';note='#395965';paper='#FFFEF9';sand='#F2EEE3';skin={'C':'#FFF1CB','G':'#FFD099','T':'#83D3C5','L':'#C5E2F1'}
@lru_cache(maxsize=70)
def font(sz,strong):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if strong else 'Regular')+'.ttc',sz,index=2)
def label(x,y,s,sz=24,fill=ink,bold=False,anchor='lm'):
    d.text((x,y),s,fill,font(sz,bold),anchor=anchor)
def stroke(ps,c,w=3):d.line([tuple(p) for p in ps],fill=c,width=w,joint='curve')
def tag(x,y,s,c=teal,sz=20):
    w=d.textlength(s,font(sz,True))+20;d.rounded_rectangle((x-w/2,y-sz*.82,x+w/2,y+sz*.86),8,c);label(x,y-1,s,sz,'white',True,'mm')
def setup(w,h,n,title,subtitle):
    global im,d
    im=Image.new('RGB',(w,h),paper);d=ImageDraw.Draw(im);d.rectangle((0,0,w,148),ink);label(62,54,title,45,'white',True);label(63,111,subtitle,23,'#C6E4DE');label(w-61,61,'SHIBAFLIP    /    '+n,30,'#FFCF8F',True,'rm')
def draw(i,x,y,k,mir=False,qa=False):
    p=P[i];bb=p['cut_bbox'];trans=lambda a:np.array(a)*[k,-k]+[x,y+bb['h']*k];conv=lambda a:trans(np.array(a)*([-1,1] if mir else [1,1])+[bb['xmax'] if mir else -bb['xmin'],-bb['ymin']])
    for layer,path,c in lines(p,mir,label=False):
        v=trans(path)
        if layer==1:
            shade=skin[p['fabric']];dist=p['distortion'];good=dist['min_stretch']>=.8 and dist['max_stretch']<=1.25 and dist['max_angle_deg']<=22
            if qa:shade='#D7F3E7' if good else '#FFBAB1'
            d.polygon([tuple(a) for a in v],fill=shade,outline=ink,width=2)
        elif layer!=11:
            if c:v=np.vstack([v,v[0]])
            stroke(v,{7:'#765591',4:teal,8:'#416B89'}[layer],4 if layer==4 else 2)
    for z in p['marks']:
        n=z['kind'];v=conv(z['points']);
        if n in ['Eye','Nose','Glint','Brow','Blush','PAW']:d.polygon([tuple(a) for a in v],fill={'Eye':ink,'Nose':ink,'Glint':'white','Brow':'white','Blush':'#EA897D','PAW':'white'}[n]);continue
        stroke(v,pink if n not in ['MILK','Smile'] else (ink if n=='Smile' else '#BD6814'),7 if n in ['ZIP','FILL','EAR','LOOP','TAIL','TAB','TURN'] else 3)
    px,py=conv(p['label']);label(px,py,i,21 if qa else 25,ink,True,'mm');return conv
setup(2230,2270,'01','分料排版与净线复核','按实裁数量展开  /  全部向下顺毛  /  绿底为畸变门禁内  /  紫箭头为毛向  /  红线标出开口、夹缝或绣印位置')
k=1.26;nest=m['nesting'];h=nest['used_length_mm'];left=103;top=204
for mat,use in nest['by_material'].items():
    yy=top+(h-use['origin_y_mm']-use['length_mm'])*k;stroke([(left,yy),(2124,yy)],'#96A7A6',2);tag(53,yy+34,mat);label(2106,yy+38,{'G':'蜜糖橙','T':'湖绿','L':'防漏胆布','C':'奶白'}[mat],22,note,True,'rm')
for pl in nest['placements']:
    draw(pl['piece_id'],left+pl['x']*k,top+(h-pl['y']-pl['h'])*k,k,pl['mirrored'],True)
y=top+h*k+25;stroke([(left,y),(2124,y)],ink);label(left,y+48,'幅宽 1600 mm     /     21 款模板     /     32 片实裁     /     7 mm 缝份     /     T1 左右各一，双胆 L1 每袋两片',29,ink,True)
label(left,y+104,'同色分床，拼图仅供定位。刀路用 cut_only，眉眼、色界、牙口与折线均不得贯穿切割。',25,note)
im.save(root/'qa_sheet.png')
setup(2280,2440,'02','车缝地图  /  按片号对缝','净缝沿内线走。红色粗线标出夹入件、拉链或留口。面片按正面朝上读图，裁剪时跟随紫色毛向。尺寸单位为 mm。')
def head(y,n,s):
    tag(94,y,n,ink,23);label(154,y,s,32,ink,True);stroke([(64,y+40),(2214,y+40)],'#D2D8D4',2)
head(203,'01','先绣 B4，再从正面向后拼球罩')
for j in range(7):
    i='B'+str(j+1);k=1.71;w=P[i]['cut_bbox']['w'];x=205+j*251;tr=draw(i,x-w*k/2,281,k)
    if j<6:tag(x+125,600,'G'+str(j+1),teal)
    if j in [0,6]:tag(x,649,'ZL' if j==0 else 'ZR',pink)
    label(x,928,['后左','左侧','左颊','脸中','右颊','右侧','后右'][j],23,note,True,'mm')
for x,ss in [(792,'耳根 62'),(1124,'耳根 62'),(1331,'尾根 34')]:tag(x,458 if x<1200 else 681,ss,pink,19)
draw('E1',1877,293,1.85);draw('E2',2054,293,1.85);label(1884,476,'E1 + E2 各裁 2 片',22,ink,True);label(1884,517,'根部留空，翻好轻填。',21,note)
draw('T1',1920,561,2.0);label(1884,836,'T1 正反各裁 1 片',22,ink,True);label(1884,877,'从白尾尖向尾根分次填。',21,note)
label(70,992,'B1、B7 直边留中段 270 装链，上段夹 15 宽挂环带。B3 至 B5 橘线以下套印奶白。耳朵夹在 G3、G4，尾巴夹在 G5。',25,ink)
head(1071,'02','枕套先合两端，再接上下面。内胆单独制作两套')
for i,x in [('A1',80),('A2',563)]:
    tr=draw(i,x,1154,1.36);tag(x+212,1144,'U1' if i=='A1' else 'U2');tag(x+212,1293,'U3' if i=='A1' else 'U4');
for i,y,s,t in [('A3',1155,'U1','ZL'),('A4',1308,'ZR','U2'),('A5',1466,'U3','U4')]:
    tr=draw(i,1080,y,1.29);x=1080+P[i]['cut_bbox']['w']*.645;tag(x,y+9,s,pink if s.startswith('Z') else teal);tag(x,y+P[i]['cut_bbox']['h']*1.29-9,t,pink if t.startswith('Z') else teal)
label(1870,1490,'A5 两端分上、下半',22,ink,True);label(1870,1531,'分别接 A3 和 A4。',22,note);label(1870,1573,'同侧 L、R 对齐。',22,note)
draw('L1',81,1652,1.01);draw('L2',490,1666,1.02);draw('L3',490,1833,1.02);draw('S1',1385,1661,2.3);draw('S2',1710,1661,2.3);draw('F1',1390,1821,2.01)
label(495,1801,'L2 上边中段留 120，里外袋封口错层。',23,note);label(1387,1795,'每带两片，只在搭接内层装扣。',22,note);label(1387,1951,'F1 一面一条，折后外露 18。',22,note)
label(79,2010,'每层胆用 L1 × 2、L2 × 1、L3 × 1。L2 走外弧，L3 走内弧。两条收紧带分别夹在 A1 与 A5 的 32 长红线处。',25,ink)
head(2094,'03','装双面双头拉链，定位后先试翻')
for y,code,a,b in [(2207,'ZL','A3 下边','B1 直边'),(2280,'ZR','A4 上边','B7 直边')]:
    tag(95,y,code,pink,23);label(157,y,a,24,ink,True);stroke([(302,y),(1030,y)],pink,6);label(275,y,'Z1',20,ink,True,'mm');label(1058,y,'Z2',20,ink,True,'mm');label(1110,y,b,24,ink,True)
    for x in [304,666,1029]:stroke([(x,y-11),(x,y+11)],pink,4)
label(1270,2205,'每侧链带夹住对应的 A、B 两片。两端止口同向。',24,note);label(1270,2269,'先疏缝，确认两面都能拉合，再压线、加固。',24,note)
label(65,2368,'装胆前查漏。变形时先取下金属挂扣、松开前带，将另一层外皮翻出后逐臂收纳，手指隔开胆布再拉链。',25,ink,True)
im.save(root/'assembly_guide.png')
