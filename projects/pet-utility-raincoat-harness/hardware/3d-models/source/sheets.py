"""Illustrated sewing references, at reduced scale. Requires Noto CJK or equivalent."""
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import sys,json,os,math
root=Path(sys.argv[1]);work=Path(sys.argv[2]);dest=root/'renders';dest.mkdir(exist_ok=True)
fontpath=os.getenv('RAINPAWS_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');boldpath=os.getenv('RAINPAWS_BOLD','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
ink='#103440';muted='#425e68';sea='#056463';aqua='#c4e9df';sun='#ffbe48';red='#A82E49';gray='#dee7e4';snow='#f6f8f5';white='#ffffff';gold='#9c5200'
def txt(x,y,t,sz,c=ink,b=False,anchor='lm'):
    f=ImageFont.truetype(boldpath if b else fontpath,sz);d.text((x,y),t,fill=c,font=f,anchor=anchor)
def line(xy,c,w=4):d.line(xy,fill=c,width=w,joint='curve')
def card(x,y,X,Y):d.rounded_rectangle((x,y,X,Y),22,fill=white,outline=gray,width=2)
def dotted(pts,col,w=4):
    turn=0
    for (x,y),(u,v) in zip(pts,pts[1:]):
        l=math.hypot(u-x,v-y);n=max(1,math.ceil(l/2))
        for i in range(n):
            if turn%17<10:line([(x+(u-x)*j/n,y+(v-y)*j/n) for j in [i,i+1]],col,w)
            turn+=1

def head(k,title,sub):
    global im,d
    im=Image.new('RGB',(2160,1632),snow);d=ImageDraw.Draw(im);d.rectangle((0,0,2160,16),fill=sea);txt(70,82,'RainPaws',56,ink,True);txt(425,85,title,39,ink,True);txt(2084,87,k,29,sea,True,'rm');txt(72,155,sub,28,muted)
def foot(label):
    line([(70,1530),(2090,1530)],gray,2);txt(72,1578,label,26,ink,True);txt(2085,1578,'CREATIVE GUILD    /    42        •        MIT    2026',23,muted,False,'rm')

def poly(code,x,y,scale,color,marks=True,seams=False):
    p=P[code];bb=p['cut_bbox'];X=bb['xmin'];Y=bb['ymax'];tx=lambda a:[(round(x+(u-X)*scale),round(y+(Y-v)*scale)) for u,v in a]
    a=tx(p['cut_poly']);d.polygon(a,fill=color);line(a+[a[0]],ink,4);b=tx(p['sew_poly']);dotted(b+[b[0]],sea,3)
    if marks:
        for m in sorted(p['landmarks'],key=lambda m:len(m['points']),reverse=True):
            k=m['name'];pts=tx(m['points']);
            if 'ALT' in k:dotted(pts,red,6)
            elif 'RING' in k:line(pts,red,7)
            elif 'HINGE' in k:line(pts,sea,7)
            elif len(pts)>3:d.polygon(pts,fill='#F6EAD3');line(pts,gold,3)
            else:line(pts,gold,3)
    if seams:
        segs=list(p['seam_segments'])
        if code=='E':segs.append({'seam_id':'9','points':next(v['paths'][0] for v in data['seam_pairs'] if v['seam_id']==s+'-9')})
        for a in segs:
            pts=tx(a['points']);i=int(a['seam_id']);
            if i==6 and code=='A':pts=[(x,y-32) for x,y in pts]
            col=[ink,'#ac3f1e','#9e2858','#2a6279','#16458b','#1e6e52','#ac5400','#843c97','#aa2749','#00645f','#784600','#8f253e'][i];line(pts,col,7);u,v=pts[len(pts)//2];
            if i==6 and code=='A':v-=2
            if i==9:v+=14
            d.ellipse((u-19,v-19,u+19,v+19),fill=col);txt(u,v-1,str(i),20,white,True,'mm')
    return tx

for s in 'SM':
    data=json.loads((root/'patterns'/s/'pattern_manifest.json').read_text());P={p['id'][-1]:p for p in data['pieces']};size=data['specs'][s];a=1 if s=='S' else .8
    head('02    /    '+s+'     •     ASSEMBLY','配对车缝图    /    '+s+' 码','同号相接，先做盖片与热封，后装网里。图中深线为裁边，青色虚线为净边。左右以图面标号为准。')
    card(64,215,1260,1500);card(1284,215,2095,1500);txt(105,273,'01    主体与肩口',32,sea,True);txt(1325,273,'02    帽身与辅件',32,sea,True)
    poly('A',116,360,1.92*a,'#ffe1a2',False,True);poly('B',718,360,1.87*a,aqua,False,True);txt(390,715,'A   背片',30,ink,True,'mm');txt(965,610,'B   护腹',28,ink,True,'mm');poly('D',122,1020,1.96*a,aqua,False,True);txt(617,1067,'D    领口抽绳通道',25,ink,True);poly('G',962,1000,2.56*a,aqua,False,True);txt(1054,1145,'G   挡毛片',24,ink,True,'mm')
    for i,t in enumerate(['1   A 左接 B 右，面、里分车。另一肩用 2 号挡片搭接。','4 + 5   帽底合 A 领线，帽顶中心缝对 A 中心牙口。','6   D 与 4、5 共用领线。两端内折，抽绳只走背领。','10 + 11   盖片上缘在开口前方 30 mm，见定位图。']):txt(112,1220+67*i,t,28,ink,i==0)
    poly('K',1350,360,2.28*a,'#ffe1a2',False,True);poly('C',1720,360,2.28*a,'#ffe1a2',False,True);txt(1485,585,'K   左帽',26,ink,True,'mm');txt(1865,585,'C   右帽',26,ink,True,'mm');poly('V',1505,809,3.1*a,'#d9f2f7',False,True);txt(1677,871,'V   透明檐',25,ink,True,'mm');poly('E',1390,1003,2.55*a,'#ffe1a2',False,True);poly('F',1785,1030,2.95*a,aqua,False,True);txt(1504,1262,'E   雨盖 × 2',26,ink,True,'mm');txt(1876,1212,'F   补强',26,ink,True,'mm')
    for i,t in enumerate(['3   帽顶弧缝。7、8 分接透明檐两半。','9   车雨盖两侧和下边，由 10 号边翻出。','11   补强贴反面。试穿后才开穿环口。']):txt(1324,1320+i*62,t,28,ink,i==1)
    foot('示意图不可量裁    /    Print the tiled PDF at 100%');im.save(dest/('assembly_'+s+'.png'))
    if s=='M':im.save(dest/'assembly_guide.png')
    head('03    /    '+s+'     •     MARKS','功能定位图    /    '+s+' 码','单位 mm。先用转印笔标位，不剪牙口。背片钩面朝里，护腹毛面朝外。高弧与长弧只选一条，面里同步。')
    card(65,215,795,1500);card(819,215,1510,1500);card(1533,215,2092,1500)
    for x,t in [(112,'A    背部开孔与腰带'),(860,'B    胸腹避让'),(1573,'E + F    雨盖节点')]:txt(x,274,t,30,sea,True)
    poly('A',117,362,2.18*a,'#ffebbd');poly('B',862,362,2.22*a,aqua);poly('E',1600,374,4.35*a,'#ffebbd');poly('F',1640,852,4.81*a,aqua)
    txt(1807,525,'E    翻出后向尾盖',25,ink,True,'mm');txt(1807,785,'上缘留整口翻面',26,sea,True,'mm');txt(1807,903,'F   胶贴',25,ink,True,'mm')
    for x,y,ls in [(110,1090,[f'背领净线至环口中心   {size["port"]}',f'腰带中心距背领   {size["belt"]}', '两侧织带   68 × 32，各一', '末端钩面   24 × 32，退边 2','领下双小方框为卷帽带根部']),(855,1005,[f'腋下最窄处   {size["throat"]}',f'毛面区   {size["keep"]} × 32，退边 2',f'酒红虚线   高弧，中心长 {size["back_length_mm"]*.6:g}',f'外实线   长弧，中心长 {size["back_length_mm"]*.75:g}','高弧从两侧翼尖之间改剪。','先试穿确认排泄路径，再包边。']),(1574,1162,[f'穿环口净长   {size["slot"]}',f'翻口宽   {size["flap"]}', '红线为试穿后手工开孔位。','先补强，再开孔包缝。'])]:
        for i,t in enumerate(ls):txt(x,y+76*i,t,26,red if '高弧，' in t else ink,i==0)
    foot('示意图不可量裁    /    Leash attaches to the independent harness only');im.save(dest/('placement_'+s+'.png'))
# Keep the geometry from the native QA renderer and replace its fixed-width roll caption.
if not (work/'qa_sheet.png').is_file():sys.exit(0)
raw=Image.open(work/'qa_sheet.png').convert('RGB');d=ImageDraw.Draw(raw);d.rectangle((0,0,raw.width,48),fill=white);txt(raw.width//2,25,'RAINPAWS    /    S + M      •      18 templates     /     24 cuts      •      0 / 8 / 10 mm      •      Template layout only',24,ink,True,'mm');raw.save(dest/'qa_sheet.png')
