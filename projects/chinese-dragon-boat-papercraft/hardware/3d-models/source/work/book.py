from pathlib import Path
import sys,runpy,json,math
from PIL import Image,ImageDraw,ImageFilter,ImageFont
W=Path('work');O=Path('output');p=runpy.run_path(str(W/'pattern.py'));pdf=p['pdf'];font=p['font'];pix=p['pix']
bg='#fffaf0';ink='#15343b';red='#ad2227';gold='#b48238';aqua='#05736c';sep='#dfcfae';sub='#3b555b';white='#ffffff';mint='#e3f0ea'
def canvas(w,h,bg=bg):
 global im,d
 im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
def txt(x,y,s,z,col=ink,b='b',anchor='lm'):
 f=font(z,b);x1,y1,x2,y2=d.textbbox((x,y),s,font=f,anchor=anchor);assert x1>=0 and y1>=0 and x2<=im.width and y2<im.height,(s,(x1,y1,x2,y2));d.text((x,y),s,font=f,fill=col,anchor=anchor)
def line(ps,c=sep,n=2):d.line(ps,c,width=n,joint='curve')
def pic(n,box,shade=False):
 v=Image.open(W/(n+'.png')).convert('RGBA') if type(n)==str else n.convert('RGBA');x,y,x2,y2=box;k=min((x2-x)/v.width,(y2-y)/v.height);ww=round(v.width*k);hh=round(v.height*k);x=round((x+x2-ww)/2);y=round((y+y2-hh)/2);v=v.resize((ww,hh),Image.Resampling.LANCZOS)
 if shade:
  mask=Image.new('L',im.size);mask.paste(v.getchannel('A'),(x+5,y+20));mask=mask.filter(ImageFilter.GaussianBlur(21)).point(lambda t:int(t*.17));im.paste('#855022',(0,0,*im.size),mask)
 im.paste(v,(x,y),v);return x,y,k
def seal(x,y,z):
 d.rounded_rectangle((x,y,x+z,y+z),radius=z*.13,fill=red)
 for j,k in enumerate('端午'):txt(x+z*.5,y+z*(.25+j*.46),k,int(z*.41),bg,'s','mm')
def banner(title,subt,tag):
 seal(74,62,90);txt(194,106,title,73,ink,'s');txt(im.width-78,83,tag,24,red,'b','rm');txt(im.width-78,132,subt,26,sub,'r','rm');line([(75,189),(im.width-75,189)],gold,3)
def preview():
 canvas(1850,1660);banner('锦鳞龙舟','全长 300 mm    /    中等偏上    /    5 张卡纸','创客公会     ·     DRAGON BOAT     /     01')
 for r in [138,165,192,219,246,273]:d.arc((395-r,574-r,395+r,574+r),193,335,fill='#f6e7ca',width=3)
 pic('hero',(66,182,1784,1150),True);line([(75,1174),(1775,1174)]);line([(939,1210),(939,1542)])
 txt(82,1227,'01    船侧  ·  单侧五桨',30,aqua);txt(985,1227,'02    提盖  ·  中舱收纳',30,aqua)
 pic('side',(62,1255,906,1540));pic('open',(968,1231,1790,1579));line([(75,1574),(1775,1574)])
 txt(78,1613,'创客公会    /    MIT LICENSE',23,red);txt(1775,1613,'3D 示意图省略折线及编号，单面打印的纸背留白。',23,sub,'r','rm');im.save(O/'preview_sheet.png')
def overview():
 canvas(2070,1420);banner('龙舟拆解图','按 P1 至 P8 组装，分色仅用于辨认部件。','装配索引     /     ASSEMBLY MAP')
 x,y,k=pic('map',(90,225,1980,1270));pal=['#921c31','#965300','#02766b','#bf3b19','#936105','#116268','#764665','#485b79']
 data=[(1,'船身',255,876,796,858),(2,'前后甲板',175,698,558,697),(3,'提盖',1120,117,1100,324),(4,'插接龙首',132,155,233,386),(5,'双角鬃',449,64,391,303),(6,'翘尾',1687,592,1606,303),(7,'锣鼓组',676,99,705,352),(8,'十支桨',1541,930,1352,877)]
 for i,t,u,v,m,n in data:
  a=x+u*k;b=y+v*k;g=x+m*k;h=y+n*k;c=pal[i-1];line([(a,b),(g,h)],c,3);d.ellipse((g-10,h-10,g+10,h+10),fill=c,outline=white,width=3);w=102+len(t)*32;d.rounded_rectangle((a-w/2,b-34,a+w/2,b+34),radius=12,fill=c);txt(a,b-2,'P%d  '%i+t,30,white,'b','mm')
 line([(75,1298),(1995,1298)]);txt(79,1350,'船首在左    /    插脚筒壁、开孔、舱盖导向翼均不涂胶',29,ink);txt(1995,1350,'纸样页码    01 船身    02 甲板与插脚    03 龙头    04 尾    05 锣鼓与桨',26,sub,'r','rm');im.save(O/'assembly_guide.png')
steps=[
('校准打印','选同一纸幅和版本，先以 100% 单面打印第 1 页。用直尺量页脚两端刻线，应为 50 mm。','关闭“适合页面”和无边距放大。确认尺寸正确，再印第 2–5 页。'),
('分好工具与零件','准备 160–200 g/m² 卡纸、剪刀、直尺、空圆珠笔、白胶与小夹子。涂色版先上色。','孩子负责涂色和找同号。成人用垫板和刻刀处理插孔，剪下的小件按 P 号分袋。'),
('看懂线型','沿实线剪外轮廓，只有 P2A 标“挖空”的内框要剪掉。装饰线与编号圆点都要保留。','用空笔沿尺轻压折线。印面朝自己，虚线折成凸脊，点划线折成凹槽。同号先试合再粘。'),
('P1  折起船身','第 1 页上端是船首。让花纹朝外，两片长舷立起，短端斜向外展开。','将 01–04 的印面薄涂白胶，贴到同号长舷的纸背。用手夹住四角，等到船口定形。'),
('P2A  装前甲板','先挖 15.6 × 20.6 mm 的长方孔。甲板平放，开孔端朝船首，圆形鼓位朝 A 舷。','05、06 贴船舷内壁，07 顺着船首斜壁折入。先粘短边，再粘两侧，板面与舷顶齐平。'),
('P2B  留出舱口','将短甲板 08、09 贴后段内壁，10 贴船尾斜壁。中间保留约 100 × 60 mm 的开口。','等胶干再量。若船舷内凹，可用直尺撑开至 60 mm，再调整两端甲板。'),
('P3  做活动舱盖','将两片长翼向下折约 90°，不涂胶。把翼放进中舱，两端各搭在固定甲板上约 4 mm。','两翼相距 58 mm，若滑动偏紧可略向内收。盖子要能竖直取出。'),
('P3H  做拱形提手','沿四线折成桥形，中间两折为山折，两头用谷折翻出短脚。只把脚背粘到 11、12。','干后试提，另一只手扶船身。提手只能提盖子，不能提整艘龙舟。'),
('P4S  卷好插脚','从第 2 页取插脚，用 13 合成截面 14 × 19 mm 的方筒。14–17 向外翻成四个粘脚。','先把筒身插入 P2A，试好后抽出。只在四个粘脚背面涂胶，对号粘在 P4C 底部方框外。'),
('P4A  围出龙首','沿 P4C 的横向折线预折，嘴上方和下颌内凹处按点划线反折。沿边的小舌片都折向内。','从平底 18 起，逐段将 18–26 粘在 P4A 同号背面。先贴一侧，留出手指压缝的空间。'),
('P4B  封住另一侧','把 36 藏到围带起点背面合圈。将 27–35 先干排一遍，再从底向上逐段粘上 P4B。','最后封龙吻。用钝笔杆轻压接缝，等胶干，检查方筒是否仍然垂直。'),
('P5  贴双角鬃','将 P5A、P5B 与两侧 37、38 圆心对齐，仅在圆心附近的背面点胶。金角向上，鬃毛向后。','捏住龙颈，把方筒竖直插入船首。拆时扶住甲板直拔，不拉角鬃。需要操作甲板时可先取下。'),
('P6  翘起龙尾','P6C 的 39–47 先沿 P6A 贴一圈，57 合拢，再用 48–56 封 P6B。尾尖先压折再对齐。','只给围带底面的 58 金框内涂胶，贴在 P2B 尾端。让尾尖越过船尾，别压住活动盖。'),
('P7A、P7B  放好纸偶','把脚片向人物背后折。红衣鼓手贴前甲板 59，青衣锣手贴 60，面朝船首。','把脚片印面粘在同号长框里，轻扶到站稳。人物靠近舱盖，脚片不能伸到盖子下面。'),
('P7C、P7D  装八角鼓','先折八个鼓壁，用 61 合圈。上沿 62–69 向内平折，按号码粘住八角鼓面的背面。','下沿两脚 70、71 内折，粘在 P2A 鼓位同号处。鼓放在红衣鼓手与龙首之间。'),
('P8  两舷各贴五桨','船首向前，左舷配 A1–A5，右舷配 B1–B5。先贴两端，再对齐中间三支。','把桨柄编号覆在船舷同号上。沿贴船部分的背面涂胶，桨叶朝后下方，桨尖略高于船底。'),
('试开舱、试插接','待胶干，放入一张小纸条或轻薄贴纸，再合上提盖。若插脚偏松，可在筒外贴一层纸试配。','偏紧时由成人逐边微修孔口。插脚侧面与孔壁之间不能上胶，否则龙头无法再拆下。'),
('合龙验收','数一数两边各有五支桨，龙角朝上，尾尖向后。把船放在平桌上，确认桨尖没有把船撑歪。','成品约长 30 cm、高 10.2 cm。只作干燥桌面摆件，避免浸水、承重和幼儿误吞小件。')]
def row(y,n):
 title,a,b=steps[n-1];line([(167,y),(2313,y)],sep,3);d.ellipse((169,y+44,287,y+162),fill=aqua if n%2==0 else red);txt(228,y+97,'%02d'%n,49,white,'b','mm');txt(340,y+86,title,57,ink,'s')
 for j,ss in enumerate([a,b]):
  z=43
  while d.textlength(ss,font=font(z,'r'))>1965:z-=1
  assert z>=38;txt(340,y+182+j*69,ss,z,sub,'r')
def book():
 pages=[]
 for i,(title,idx,seq) in enumerate([('一起做一艘锦鳞龙舟','准备与分工',range(1,4)),('船身与活动舱盖','P1 — P3',range(4,9)),('插接龙首与翘尾','P4 — P6',range(9,14)),('锣鼓齐鸣，十桨就位','P7 — P8',range(14,19))]):
  canvas(*pix((210,297)),white);seal(166,166,110);txt(327,218,title,91,ink,'s');txt(2310,206,idx,44,red,'b','rm');line([(165,333),(2315,333)],gold,4)
  if i==0:
   pic(Image.open(O/'assembly_guide.png'),(140,378,2340,1900));txt(170,2000,'中等偏上    /    约 3–4 小时    /    28 个裁片    /    5 张卡纸',49,aqua);start=2110
  else:
   start=1490;d.rounded_rectangle((164,390,2316,1390),28,fill=bg)
   if i==1:
    pic('boat',(179,431,1525,1264));pic('open',(1520,575,2290,1080));txt(851,1305,'开孔端在前，两块甲板之间保持畅通。',41,aqua,'b','mm');txt(1900,1160,'双翼入舱，提盖可取下。',39,red,'b','mm')
   if i==2:
    pic('heads',(230,410,1090,1245));txt(621,1305,'P4S 插脚朝下，四个粘脚朝外。',40,aqua,'b','mm');pic('side',(1080,613,2280,1090));txt(1670,1160,'嘴朝船首，翘尾底面贴 58。',42,red,'b','mm')
   if i==3:
    pic('folk',(205,450,965,1200));txt(585,1280,'从船首看向两位纸偶',40,aqua,'b','mm');pic('hero',(971,454,2267,1200));txt(1625,1280,'桨叶斜向后下方，保持船底平稳。',40,red,'b','mm')
  for j,n in enumerate(seq):row(start+338*j,n)
  line([(165,3226),(2315,3226)],gold,3);txt(170,3300,'创客公会    /    锦鳞龙舟     ·     MIT LICENSE     /     3D 拼装示意',32,sub);txt(2310,3300,f'0{i+1}    /    04',37,red,'b','rm');pages.append(im);im.resize((744,1052),Image.Resampling.LANCZOS).save(W/f'guide{i}.png')
 pdf(O/'assembly_guide.pdf',pages,(210,297));pdf(O/'assembly_guide_letter.pdf',[letter(im) for im in pages],(215.9,279.4))
def letter(im):
 v=Image.new('RGB',pix((215.9,279.4)),white);v.paste(im.resize((2380,3366),Image.Resampling.LANCZOS),(85,-33));return v
if __name__=='__main__':
 preview();overview();book();(W/'steps.json').write_text(json.dumps(steps,ensure_ascii=False))
