from PIL import Image,ImageDraw,ImageFont
import numpy as np,math,json,shutil
from pathlib import Path
from shapely.geometry import LineString
from scipy.interpolate import CubicSpline
W=Path('work');R=Path('output/renders');P=json.load(open('output/patterns/pattern_manifest.json'))['pieces'];S=2
ink='#1B2641';muted='#4D6078';bg='#F4F4EF';white='#ffffff';rose='#C23360';iris='#6344A9';mint='#00746D';red='#BD3B18';honey='#9B5706';soft=['#FCE3E9','#EDE7FC'];dark=[rose,iris];font='/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc'
def start(w,h):
    global im,d;im=Image.new('RGB',(w*S,h*S),bg);d=ImageDraw.Draw(im)
def text(x,y,t,sz=24,c=ink,b=False,a='lm'):
    d.text((x*S,y*S),t,fill=c,font=ImageFont.truetype(font.format('Bold' if b else 'Regular'),sz*S,index=2),anchor=a)
def path(v,c=ink,w=2,close=False,fill=None):
    ls=[tuple(x) for x in np.rint(np.array(v)*S).astype(int)];
    if fill:d.polygon(ls,fill)
    if close:ls+=[ls[0]]
    d.line(ls,fill=c,width=round(w*S),joint='curve')
def circle(x,y,r,co):d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),co)
def panel(x,y,w,h,c=white,r=22):d.rounded_rectangle((x*S,y*S,(x+w)*S,(y+h)*S),r*S,c)
def end(n):
    a=im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS);a.save(W/n);shutil.copy2(W/n,R/n)
def tag(x,y,t,c=ink,w=55):
    panel(x-w/2,y-15,w,30,c,8);text(x,y-1,t,18,white,True,'mm')
def arr(x,y,v,z,c=ink):
    a=np.array([x,y]);b=np.array([v,z]);s=(b-a)/np.linalg.norm(b-a);n=np.array([-s[1],s[0]]);path([a,b],c,4);path([b-s*13+n*7,b,b-s*13-n*7],c,4)
def img(x,y,w,source):
    a=Image.open(source).convert('RGB');a=a.resize((w*S,round(w*S*a.height/a.width)),Image.Resampling.LANCZOS);im.paste(a,(x*S,y*S))
def guidepiece(i,x,y,k,qa=False):
    p=P[i];b=p['cut_bbox'];f=i%6>=4;o=np.array([x,y])+np.array([-(b['xmin']+b['xmax'])/2,(b['ymin']+b['ymax'])/2])*k
    def tx(q):return o+np.array(q)*[k,-k]
    path(tx(p['cut_poly']),ink,1.6,True,'#DAF3E9' if qa else soft[i//6]);path(tx(p['sew_poly']),mint if qa else muted,1.3,True)
    for n in p['notches']:path(tx([n['p_in'],n['p_out']]),mint,2.6)
    if i in (0,6):
        for r in p['plot_geometry']:
            if r['layer'] in (11,18):
                a=tx(r['points']);col=ink if r['layer']==11 else rose
                if r['closed'] and np.ptp(a[:,0])<6*k:col=white
                path(a,col,1.7*k,r['closed'],col if r['closed'] else None)
    if not qa:
        for seg in p['seam_segments']:
            t=seg['seam_id'];c={'A':rose,'B':iris,'T':mint,'J':honey,'M':'#2455AA'}[t[0]];q=tx(seg['points']);path(q,c,3.6);l=LineString(q);r={'A':.28,'B':.28,'M':.27,'J':.48,'T':.5}[t[0]];a,b=l.interpolate(r,normalized=True).coords[0];
            if t[0]=='J':b+=18
            if t[0]=='T':b+=(-13 if not f else 6)
            if t[0]=='M':b+=15
            tag(a,b,t,c,45 if len(t)==2 else 52)
    if p['turning_slot']:
        path(tx(p['turning_slot']['points']),red,6);a,b=tx(p['turning_slot']['points'][len(p['turning_slot']['points'])//2]);text(a+(-12 if i==8 else 12),b,'65',18,red,True,'rm' if i==8 else 'lm')
    if not f:
        text(x,y-k*40,p['id'],19,ink,True,'mm')
        if qa:arr(x,y-k*22,x,y-k*3,iris)
    else:text(x,y-k*50,p['id'],20,ink,True,'mm')
start(1820,1440);text(65,68,'潮汐八爪   /   纸格校核',42,ink,True);text(1750,70,'MOOD TIDE      •      01     /     150 mm      +      SA 7 mm',23,muted,True,'rm');panel(58,130,1704,555);img(82,158,1220,R/'moods.png');text(1350,205,'套叠外观设计',29,ink,True);text(1350,270,'A   樱粉   /   圆眼笑嘴',23,rose,True);text(1350,315,'B   深紫   /   倒 V 眉怒眼',23,iris,True)
for j,t in enumerate(['同一只玩具的两个状态。','八足外缘共用一圈缝线。','紫壳后侧仅留一个制作返口。','本图为设计渲染，实样待校准。']):text(1350,405+45*j,t,21,muted)
text(65,746,'展平与对缝检查',30,ink,True);text(1750,748,'浅绿为展平合格片    /    红段为同一处 65 mm 返口    /    非等比展示',21,muted,False,'rm');panel(58,798,1704,494)
for row in range(2):
    y=924+row*232;tag(109,y,'AB'[row],dark[row],40)
    for i,xx in enumerate([250,450,650,850,1180,1550]):guidepiece(i+6*row,xx,y,1 if i<4 else 1.22,True)
text(64,1344,'26 组净缝最大差 < 0.001 mm     /     最窄足带 31.84 mm     /     展平伸展比 0.955 – 1.080     /     R12 仅 POLYLINE',24,ink,True);text(64,1398,'1.5 mm 水晶超柔    ·    P01 – P06 裁粉色，P07 – P12 裁深紫色    ·    车缝请使用 1:1 PDF 或 CAD 文件',21,muted);end('qa_sheet.png')
start(1920,1810);text(64,70,'潮汐八爪   /   车缝与翻转',43,ink,True);text(1850,73,'MOOD TIDE     •     同号相合，按纸格箭头车缝',23,muted,True,'rm')
for row in range(2):
    y=135+row*432;panel(55,y,1810,413);text(92,y+47,('01    樱粉开心面    /    P01 – P06','02    深紫生气面    /    P07 – P12')[row],27,dark[row],True);text(1818,y+47,('A1 – A4 从顶向下拼头，J1 / J2 拼足圈，T1 – T6 接头足。','B1 – B4 同法，B3 红段留 65 mm，J3 / J4 拼足圈，T7 – T12 接头足。')[row],21,muted,False,'rm')
    for k,x in enumerate([211,456,701,946,1284,1655]):guidepiece(k+6*row,x,y+239,1.42 if k<4 else 1.29)
panel(55,1003,891,632);panel(969,1003,896,632);text(90,1057,'03    正面对合，沿八足外缘车一圈',28,ink,True);text(1006,1057,'04    翻正后轻填，沿足根分仓',28,ink,True)
# Symbolic plan view with eight lobes and a central well
th=np.linspace(0,math.tau,721);rad=153-29*np.cos(8*th);X=301;Y=1320;v=np.c_[X+rad*np.sin(th),Y+rad*np.cos(th)];path(v,ink,2,True,'#FAE2E8');path(v[:361],'#2455AA',5);path(v[360:],'#2455AA',5);circle(X,Y,91,mint);circle(X,Y,86,white);text(X,Y-14,'T  足根',20,mint,True,'mm');text(X,Y+17,'中央留空',20,ink,True,'mm')
for k in range(8):
    a=math.pi*(k+.5)/4;text(X+137*math.sin(a),Y+137*math.cos(a),str(k+1),19,rose,True,'mm')
tag(301,1120,'M2','#2455AA');tag(301,1520,'M1','#2455AA');text(520,1183,'前半    P05 ↔ P11',24,ink,True);text(520,1235,'后半    P06 ↔ P12',24,ink,True)
for k,t in enumerate(['先对两面脸中和后中。','J1 对 J4，J2 对 J3。','对齐足尖和谷底后车缝。','谷底剪口距车线至少 2 mm。']):text(520,1312+k*44,t,21,muted)
text(92,1590,'从 B3 翻出八足，每足先填 2 g。',23,red,True)
def curve(v,c,w):path(CubicSpline(np.arange(len(v)),v)(np.linspace(0,len(v)-1,181)),c,w)
for sign in [-1,1]:
    def frommid(ls):return [(1417+sign*x,y) for x,y in ls]
    curve(frommid([(0,1130),(102,1146),(177,1216),(170,1336),(239,1320),(305,1362)]),rose,9);curve(frommid([(0,1196),(81,1210),(124,1260),(170,1350),(241,1397),(305,1362)]),iris,9);circle(1417+sign*305,1362,9,'#2455AA');circle(1417+sign*170,1342,10,mint)
text(1417,1163,'薄铺棉层',19,ink,True,'mm');text(1417,1253,'内壳',19,iris,True,'mm');text(1417,1352,'底部凹腔',20,ink,True,'mm');arr(1417,1388,1417,1462,mint);text(1417,1491,'按下冠顶，另一色翻到外侧',22,mint,True,'mm');text(1236,1307,'T',22,mint,True,'mm');text(1748,1350,'M',22,'#2455AA',True,'mm');text(1064,1165,'粉色外壳',20,rose,True);text(1009,1553,'沿两色 T 缝槽贴合压一圈，中央不封底。',21,muted);text(1009,1593,'头壳间薄铺 24 g 棉，经 B3 调匀后藏针封口。',21,muted)
text(65,1700,'05    轻推冠顶穿过底圈，再把足缘向上翻。两色来回试翻，确认无卡滞、无露棉、五官居中。',27,ink,True);text(65,1760,'图为缝号索引与剖面示意，比例以纸格为准。T 为环形缝，M 为双色共缝，B3 红段仅用于制作。',22,muted);end('assembly_guide.png')
