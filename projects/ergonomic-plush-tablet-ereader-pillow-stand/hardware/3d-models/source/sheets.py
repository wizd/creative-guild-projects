"""Print-room illustrations drawn from the cutting manifest. These images are not to scale."""
from pathlib import Path
import json,sys,os,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from textwrap import wrap
from math import hypot
root=Path('renders');root.mkdir(exist_ok=True);m=json.loads(Path('patterns/pattern_manifest.json').read_text());P={p['id']:p for p in m['pieces']};g=json.loads(Path('qa/geometry.json').read_text())
ink='#173a43';sea='#176965';mint='#cce5da';navy='#21517a';paper='#f4f3ed';dim='#496268';orange='#bb4f2c';gold='#f1995b';pink='#b53362';white='white';linec='#c9d7d3';S=2
@lru_cache(None)
def font(sz,bold):return ImageFont.truetype(os.getenv('PT_FONT_B' if bold else 'PT_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc'),sz*S,index=2)
def txt(x,y,t,size=22,c=ink,b=False,anchor='lm'):d.text((x*S,y*S),t,font=font(size,b),fill=c,anchor=anchor)
def box(x,y,u,v,col=white,r=16):d.rounded_rectangle((x*S,y*S,u*S,v*S),r*S,col)
def line(pts,c=ink,w=2):d.line([(x*S,y*S) for x,y in pts],c,width=round(w*S),joint='curve')
def poly(pts,fill=mint,stroke=sea,w=2):
 d.polygon([(x*S,y*S) for x,y in pts],fill);line(pts+[pts[0]],stroke,w)
def dot(x,y,r,c):d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=c)
def start(title,slug,subtitle,h):
 global im,d
 im=Image.new('RGB',(2000*S,h*S),paper);d=ImageDraw.Draw(im);txt(58,49,'PILLOWTAB     /     110      +      CREATIVE GUILD',22,sea,True);txt(1940,49,slug,22,sea,True,'rm');txt(55,118,title,46,ink,True);txt(1940,121,subtitle,23,dim,False,'rm');line([(60,175),(1940,175)],linec)
def save(name):
 a=im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS);a.save(root/name);a.save(W/name)
def arrows(x,y,h):line([(x,y),(x,y+h)],navy,2.5);line([(x-6,y+h-10),(x,y+h),(x+6,y+h-10)],navy,2.5)
def part(pid,cx,cy,w,h,seams=False):
 p=P[pid];bb=p['cut_bbox'];sc=min(w/bb['w'],h/bb['h']);x0=cx-sc*(bb['xmin']+bb['xmax'])/2;y0=cy+sc*(bb['ymin']+bb['ymax'])/2
 def pt(v):return (x0+v[0]*sc,y0-v[1]*sc)
 col={'V':mint,'K':'#fee0c1','L':'#dce7f4'}[p['fabric']];poly(list(map(pt,p['cut_poly'])),col,ink,1.7);v=list(map(pt,p['sew_poly']));line(v+[v[0]],sea,1.2)
 for n in p['notches']:line([pt(n['p_in']),pt(n['p_out'])],orange,3)
 for mk in p['marks']:line(list(map(pt,mk['points'])),pink if mk['kind']=='zip' else '#73968e',1.6)
 if p['turning_slot']:line([pt(p['turning_slot'][k]) for k in ['start','end']],pink,4)
 if not seams:
  x,y=pt(p['nap_arrow']['start']);arrows(x,y,max(16,sc*(p['nap_arrow']['start'][1]-p['nap_arrow']['end'][1])))
 if seams:
  for seg in p['seam_segments']:
   k=seg['seam_id'];c=[sea,orange,navy,'#875582','#956911','#376e8b'][int(k[1:])%6];line(list(map(pt,seg['points'])),c,4);x,y=pt(seg['points'][1]);box(x-21,y-14,x+21,y+14,c,6);txt(x,y,k,17,white,True,'mm')
 if (seams or pid not in ['P05','P06','L01','L02','L03']) and pid not in ['P08','P07']:
  tx,ty=(cx,cy) if pid not in ['P05','P06','L02','L03'] else (sum(e[0] for e in v)/3,sum(e[1] for e in v)/3)
  box(tx-32,ty-16,tx+32,ty+16,white,6);txt(tx,ty,pid,19,ink,True,'mm')
start('裁片核对单','01    /    CUTTING ROOM','成品宽 280 mm    ·    缝份已含 8 mm    ·    图示非原大，请用 PDF 放样',1460)
for j,(pid,name) in enumerate(zip(P,['桌面承托面','沙发承托面','阅读面 · B 端','阅读面 · C 端','左端 · 双笔环','右端 · 双格袋位','大贴袋','小贴袋','双开口弹力套','内胆围片','内胆左端','内胆右端'])):
 x=56+(j%4)*476;y=206+(j//4)*355;p=P[pid];bb=p['cut_bbox'];box(x,y,x+460,y+337);txt(x+22,y+35,pid+'   '+name,23,ink,True);txt(x+438,y+35,p['fabric']+'   × '+str(p['cut_qty']),21,sea,True,'rm');part(pid,x+230,y+169,354,191);txt(x+230,y+300,'%.2f × %.2f mm'%(bb['w'],bb['h']),20,dim,False,'mm')
txt(58,1311,'外接裁幅    /    V  水晶超柔 6 片      K  高弹防滑针织 8 片      L  可选防绒里布 3 片       ·       箭头为顺毛或布向，橙色短线为对位口，红线为开口',23,dim)
box(56,1350,1944,1423,ink,12);txt(86,1386,f"ABF++  1.000–1.000      /      19 组结构缝最大差 {g['seam_delta_max_mm']:.2f} mm      /      最小套口线距 24 mm      /      DXF  R12    ·    17 个闭合裁切环    ·    0 SPLINE",24,white,True);save('qa_sheet.png')
start('按编号配缝','02    /    SEAM MAP','对准相同的 S 或 T 编号    ·    同色可能重复，以编号为准    ·    右侧正面朝上',1420)
for x,y,w,h,pid in [(335,423,467,373,'P05'),(900,369,478,291,'P01'),(1550,423,467,373,'P06'),(335,750,465,230,'P03'),(900,753,480,394,'P02'),(1550,750,465,230,'P04'),(335,1130,378,267,'L02'),(900,1130,300,280,'L01'),(1550,1130,378,267,'L03')]:part(pid,x,y,w,h,True)
txt(345,631,'左端片   /   两道 E 位固定笔环',20,dim,False,'mm');txt(1540,631,'右端片   /   P07、P08 开口向上',20,dim,False,'mm')
txt(330,885,'S8  ↔  S8    拉链跨两片，共用一个开口',19,pink,True,'mm');txt(1550,885,'缝两端各 10，净开 260 mm',19,pink,True,'mm');line([(60,956),(1940,956)],linec);txt(62,984,'仅 PP 棉版',21,sea,True);txt(1000,1322,'L01 的两条 T1 对合，居中留 120 mm 返口。两条横线分别折出 C、A 棱，侧边依次接端片。',23,ink,True,'mm');save('seams.png')
start('从平片到支架','03    /    ASSEMBLY','先完成平缝附件，再合围、封端、装芯    ·    详细尺寸见 REPORT.md',1790)
blocks=[('预洗、校尺、裁剪','A4 原大 100% 打印，先量足 100 mm。','按十字拼接，红裁蓝缝，刀口深 3 mm。'),('缝六个弹力套','P09 四边折 8，先收短边。居中对长边，','贴线相距 24 mm，短边必须保持畅通。'),('安装侧袋与织带','P06 贴两只三边袋，P05 固定两道笔环。','P02 贴补强，提带两端车方框交叉线。'),('装拉链，合成围圈','S8 两端各封 10，试拉后保持半开。','按 S1、S5、S2 合围，依次对准 A、B、C。'),('封端、翻正、入芯','按配缝图的八组侧缝装两端片。','修薄角位，翻正，装海绵或封好的 PP 内胆。'),('插入两根圆芯','同一前棱的斜面插挡唇，底面插底撑。','另四套压平，取下设备后才能换档。')]
for i,(title,s1,s2) in enumerate(blocks):
 x=56+i%3*636;y=212+i//3*515;box(x,y,x+610,y+491);txt(x+28,y+47,'0'+str(i+1),26,orange,True);txt(x+93,y+46,title,28,ink,True);X=x+305;Y0=y+217
 if i==0:
  part('P01',X,Y0-12,336,197);line([(X-99,Y0+109),(X+101,Y0+109)],ink,2)
  for j in range(11):line([(X-99+20*j,Y0+109),(X-99+20*j,Y0+109-(12 if j%5==0 else 6))])
  txt(X,Y0+130,'100 mm',18,dim,True,'mm')
 if i==1:
  box(X-224,Y0-104,X+224,Y0-10,mint,8);box(X-196,Y0-86,X+196,Y0-28,'#78afa2',5)
  for v in [-80,-34]:
   for j in range(29):line([(X-190+j*13,Y0+v),(X-182+j*13,Y0+v)],ink,2)
  txt(X,Y0-57,'P09    /    240 × 36',19,ink,True,'mm');line([(X-159,Y0+106),(X+159,Y0+106)],ink,5);dot(X,Y0+62,43,gold);line([(X-49,Y0+106),(X-42,Y0+50)],sea,4);line([(X+49,Y0+106),(X+42,Y0+50)],sea,4);txt(X,Y0+64,'21',20,ink,True,'mm');txt(X+84,Y0+57,'截面',19,dim)
 if i==2:
  part('P05',X-141,Y0-27,256,199);part('P06',X+141,Y0-27,256,199);box(X-150,Y0+96,X+150,Y0+128,gold,4)
  for xx in [X-149,X+118]:line([(xx,Y0+96),(xx+31,Y0+128),(xx+31,Y0+96),(xx,Y0+128),(xx,Y0+96)],ink)
 if i==3:
  for k,pid in enumerate(('P04','P03')):part(pid,X,Y0+(k-.5)*113,287,108)
  line([(X-126,Y0),(X+126,Y0)],pink,5);txt(X,Y0+140,'S8   /   260 mm',19,pink,True,'mm')
 if i==4:
  for sh in [-140,84]:
   pts=[(X+sh-50,Y0+76),(X+sh-7,Y0-84),(X+sh+116,Y0+76)];poly(pts,mint,sea,3)
   if sh<0:
    for pt in pts:line([pt,(pt[0]+124,pt[1]-30)],sea,2)
    poly([pts[1],(pts[1][0]+124,pts[1][1]-30),(pts[2][0]+124,pts[2][1]-30),pts[2]],'#87b9ae',sea)
  txt(X,Y0+131,'P05    /    P01–04    /    P06',19,dim,True,'mm')
 if i==5:
  a=Image.open(root/'stand.png').convert('RGB');a.thumbnail((760,552));im.paste(a,(X*S-a.width//2,(Y0-127)*S))
 txt(x+26,y+395,s1,21,ink);txt(x+26,y+439,s2,21,ink)
txt(60,1286,'换档时，先找同一字母的两个套口',30,ink,True);txt(1940,1287,'左侧为使用者方向    ·    橙色为挡唇    ·    深色为底撑',21,dim,False,'rm')
for j,(i,desc,lip,foot) in enumerate([(1,'躺姿阅读','P03','P02'),(0,'沙发追剧','P02','P01'),(2,'桌面使用','P01','P04')]):
 x=56+636*j;y=1344;box(x,y,x+610,y+378);t=g['positions'][i];a=radians(t['angle']);b=radians(t['lift']);sc=1.29;cx=x+76;cy=y+312;v=cy-sc*t['base']*sin(b);ap=(cx+sc*t['face']*cos(a),v-sc*t['face']*sin(a));rb=(cx+sc*t['base']*cos(b),cy)
 line([(x+25,cy),(x+382,cy)],dim,2);poly([(cx,v),ap,rb],mint,sea,3)
 dot(cx+sc*(23*cos(b)-r*sin(b)),cy-r*sc,r*sc,ink);dot(cx+sc*(23*cos(a)-r*sin(a)),v-sc*(23*sin(a)+r*cos(a)),r*sc,gold)
 line([(cx+sc*(l*cos(a)-6*sin(a)),v-sc*(l*sin(a)+6*cos(a))) for l in (34,190)],navy,10)
 txt(x+407,y+68,str(int(t['angle']))+'°',46,ink,True);txt(x+408,y+127,desc,24,sea,True);txt(x+408,y+198,t['corner']+' 棱向前',21,ink,True);txt(x+407,y+244,'挡唇   '+lip,21,orange,True);txt(x+407,y+287,'底撑   '+foot,21,ink,True)
save('assembly_guide.png')
