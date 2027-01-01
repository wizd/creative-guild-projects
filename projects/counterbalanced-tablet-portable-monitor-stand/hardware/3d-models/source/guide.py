# MIT • Optional. Requires Pillow and system Noto Sans CJK Regular/Bold.
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
N=3;ink='#192D40';slate='#455E72';grey='#E8EDF0';faint='#A6B5BF';red='#CA4319';org='#FF682D';white='#FFFFFF';fog='#F6F8F9'
def font(size,b):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',round(N*size),index=2)
def tx(x,y,t,size=14,color=ink,b=False,anchor='lm'):d.text((x*N,y*N),t,font=font(size,b),fill=color,anchor=anchor)
def line(pts,c=ink,w=1.5):d.line([(round(x*N),round(y*N)) for x,y in pts],c,round(w*N),joint='curve')
def rect(x,y,w,h,c,r=0,out=None):d.rounded_rectangle((x*N,y*N,(x+w)*N,(y+h)*N),r*N,c,outline=out,width=N)
def dot(x,y,r,c):d.ellipse(((x-r)*N,(y-r)*N,(x+r)*N,(y+r)*N),fill=c)
def start(title,sub,page):
 global im,d
 im=Image.new('RGB',(840*N,1080*N),white);d=ImageDraw.Draw(im);rect(44,41,9,16,org,2);tx(63,49,'VESATILT    /    ARM     108',13,ink,True);tx(795,49,'CREATIVE GUILD     •     MECHANICAL      /      0'+str(page),11,slate,True,'rm');line([(44,73),(795,73)],faint,.75);tx(44,114,title,29,ink,True);tx(45,152,sub,14,slate);line([(44,1012),(795,1012)],faint,.75);tx(44,1035,'VT108      /      MIT      /      2026',11,slate,True);tx(795,1035,'原型装配参考    •    非加工比例图      /      PROTOTYPE    ·    NOT TO SCALE',11,slate,False,'rm')
def step(x,y,n,title,body):
 dot(x+14,y,13,ink);tx(x+14,y-1,str(n),12,white,True,'mm');tx(x+39,y,title,16,ink,True)
 for i,t in enumerate(body):tx(x+39,y+30+i*22,t,13,slate)
start('01    底座与连杆','先安装塔座，再封闭配重仓。图中方向与主图一致，屏幕在右，手轮在观察侧。',1)
rect(44,185,752,434,fog,14)
# Side elevation from build datums
p=lambda x,z:(205+x*1.15,576-z*1.15)
for z,h,w,c in [(2,4,206,ink),(6,24,210,slate),(30,10,209,faint)]:rect(*p(-96,z+h),w*1.15,h*1.15,c,3)
for x in [-72,101]:rect(*p(x-8,2),18,3,ink,1)
A,B,C,D,E=[p(*q) for q in [(-69,113),(-17,80),(27,247),(79,214),(101,264)]]
def poly(pts,color):d.polygon([(x*N,y*N) for x,y in pts],fill=color)
poly([p(-87,40),p(-87,110),A,B,p(1,78),p(1,40)],slate);poly([C,D,E],slate);line([C,D,E,C],slate,27);line([E,p(145,264)],faint,42);rect(*p(140,296),13,73,slate,3);rect(*p(150,297),14,76,org,4);rect(*p(162,312),10,110,ink,3)
for u,v,c in [(A,C,'#B5C3CE'),(B,D,ink)]:
 line([u,v],c,37);pt=lambda a:tuple(i+(j-i)*a for i,j in zip(u,v));line([pt(.25),pt(.76)],fog,11)
for i,(x,y) in enumerate([A,B,C,D,E]):
 dot(x,y,24 if i in (0,4) else 19,org if i in (0,4) else slate);dot(x,y,16,ink);tx(x,y-1,'ABCDE'[i],15,white,True,'mm')
line([(447,213),(447,593)],'#D5DFE5',1)
for j,(t,u) in enumerate([('A  /  升降手轮','P05 塔座  ×  P07 上杆'),('B  /  下支点','P05 塔座  ×  P08 下杆'),('C  /  上随动轴','P06 三角板  ×  P07 上杆'),('D  /  下随动轴','P06 三角板  ×  P08 下杆'),('E  /  俯仰手轮','P06 三角板  ×  P09 叉架')]):
 y=233+j*76;tx(478,y,t,17,red if j in [0,4] else ink,True);tx(478,y+28,u,14,slate)
step(44,661,1,'嵌件与塔座',['P03 背面植入 6 个 M4 嵌件。','P05 底面植入 4 个 M5 嵌件。','从 P03 沉孔向上锁紧塔座。'])
step(431,661,2,'装入钢板',['翻转面板，依次放衬片、P02 和配重。','盖上 P01，用 6 枚 M4×35 对角收紧。','贴脚垫并确认螺帽不会接触桌面。'])
step(44,815,3,'两侧成对安装',['A–C 和 B–D 孔距均为 164.84 mm。','每一侧的连杆与中心件之间夹一片摩擦环。','先装 B、C、D，再按次页组装 A、E。'])
step(431,815,4,'检查闭环',['空载托住叉架，试升降与俯仰。','如单侧先动，复查轴距、垫圈与预紧。','夹具及设备的重心须左右居中。'])
rect(44,937,752,53,grey,7);tx(62,963,'配重钢板    120 × 104 × 22 mm     /     约 2.15 kg                 底座外廓    210 × 206 mm',14,ink,True)
pg=im;start('02    离合器与快装头','A、E 的装配方向相同。主轴负责压紧摩擦片，波簧只给手轮提供回程力。',2)
rect(44,184,752,315,fog,14);tx(65,211,'A  /  E       轴向剖面示意',15,ink,True);tx(774,211,'背面   +Y      →      −Y   操作侧',13,slate,True,'rm')
# Section through primary shaft. Labels refer to axial stacks.
rect(80,337,515,14,faint,2);rect(66,320,34,48,slate,4)
for x,w,r,c in [(105,16,63,slate),(125,54,80,'#BACAD4'),(183,9,72,red),(196,141,83,ink),(341,9,72,red),(354,54,80,'#BACAD4'),(413,16,63,slate),(457,10,44,slate),(471,147,21,'#AD742C')]:
 for j in [-1,1]:rect(x,344-r if j<0 else 353,w,r-9,c,2)
for sign in [-1,1]:
 def prof(pts,c):poly([(x,344+sign*y) for x,y in pts],c)
 prof([(431,39),(442,39),(455,12),(445,12)],ink);prof([(471,23),(515,23),(515,43),(542,43),(523,53),(542,53),(523,63),(542,63),(523,73),(510,85),(471,85)],org)
 prof([(551,43),(532,53),(551,53),(532,63),(551,63),(532,73),(558,73),(558,95),(606,95),(606,76),(578,76),(578,25),(551,25)],ink)
 line([(583,344+sign*29),(593,344+sign*38),(604,344+sign*29),(615,344+sign*38)],red,3);prof([(622,10),(632,10),(632,43),(622,43)],slate)
rect(581,337,65,14,faint);rect(636,319,28,50,slate,3)
for x,label in [(146,'外臂'),(266,'中心件'),(380,'外臂'),(446,'碟簧'),(502,'P11'),(582,'P12'),(644,'防脱')]:tx(x,456,label,12,ink,True,'mm')
tx(730,309,'M6',18,red,True,'mm');tx(730,336,'× 75',15,slate,True,'mm');tx(730,370,'24 齿',14,ink,True,'mm')
step(44,542,5,'从背面穿入长轴',['大垫片 → 外臂 → 摩擦环 → 中心件 → 摩擦环 → 外臂 → 大垫片 → 碟簧 → 压力垫。','将对边 10 mm 的长螺母装入橙色 P11。先用工具标定，避免把塑料手轮当扭力扳手。'])
step(44,655,6,'装回程手轮',['P12 齿面向内，波簧置于外侧沉槽。装防脱垫及 M6×8，确认两端螺钉不会顶死。','手轮需能轴向退让至少 1.65 mm。若不回位、跳齿或松脱，请卸载排查。'])
step(44,768,7,'分度与挂装',['P09 攻 M6×1，装可全缩定位珠。依次装止推片、P10 和中心轴，调到四个窝均能就位。','挂钉头下留 8.3 mm。将 P13 或 P14 的大孔套入，下移 10 mm，拧上 M4 保险再加载。'])
step(44,881,8,'装夹具与试验',['P14 每根导柱依次装 6 mm 隔套、7.4 mm 导套、带槽滑爪、平垫和 M4 螺钉。','成对连接侧簧，粘贴软垫。只用防坠假载试验，检查夹持力、缓降、倾覆与蠕变。'])
pg.save(Path(__file__).resolve().parents[1]/'assembly.pdf',save_all=True,append_images=[im],resolution=216,quality=95)
# Preview sheet
sheet=Image.new('RGB',(1680,1080));sheet.paste(pg.resize((840,1080)),(0,0));sheet.paste(im.resize((840,1080)),(840,0));sheet.save(Path(__file__).resolve().parents[1]/'checks'/'guide.png')
