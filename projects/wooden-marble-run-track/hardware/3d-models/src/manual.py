"""Chinese A4 assembly booklet and plan drawing. Pillow + Noto CJK."""
from pathlib import Path
import sys,math
from PIL import Image,ImageDraw,ImageFont
out=Path(sys.argv[1]);dest=out/'assembly';pages=[]
ink='#173940';sea='#106F6A';rust='#B7431A';paper='#F5F5F2';sand='#F2CB8B';muted='#45666C';line='#B7C9C6'
def f(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/'+('NotoSerifCJK-Bold.ttc' if b else 'NotoSansCJK-Regular.ttc'),n,index=2)
def txt(x,y,t,n=35,c=ink,at='la',b=False):
    box=d.textbbox((x,y),t,font=f(n,b),anchor=at);assert box[2]<1654 and box[0]>=0,(t,box)
    d.text((x,y),t,font=f(n,b),fill=c,anchor=at)
def page(k,title,sub):
    global im,d
    im=Image.new('RGB',(1654,2339),paper);d=ImageDraw.Draw(im);pages.append(im)
    txt(92,73,'创客公会    /    TWIN CIRCUIT                                      16 mm     •     3 mm     •     MIT',30,sea)
    txt(1560,72,f'{k:02}   /   06',30,rust,'ra');d.line((94,139,1558,139),fill=ink,width=3)
    txt(88,174,title,82,ink,b=True);txt(94,314,sub,36,muted)
    d.line((94,2194,1558,2194),fill=line,width=2);txt(94,2219,'双圈木质弹珠轨道     /     开源制作手册                                        01   •   2026',28,muted)
    txt(1560,2219,'尺寸单位   mm',28,sea,'ra')
def section(y,title,lines):
    txt(94,y,title,44,sea,b=True)
    for j,s in enumerate(lines):txt(95,y+83+59*j,s,36)
def pic(name,x,y,w,h):
    obj=Image.open(out/name).convert('RGB');obj.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(obj,(x+(w-obj.width)//2,y+(h-obj.height)//2))
def arrow(x,y,u,v,col):
    a=math.atan2(v-y,u-x);d.line((x,y,u,v),fill=col,width=8);d.polygon([(u+22*math.cos(a),v+22*math.sin(a)),(u+16*math.sin(a),v-16*math.cos(a)),(u-16*math.sin(a),v+16*math.cos(a))],fill=col)
page(1,'双圈木质弹珠轨道','从左前方释放一颗钢珠，绕塔两圈，经过摇板和阶梯漏斗落入收集盘。')
pic('renders/overview.png',90,370,1474,1405)
section(1770,'制作前先确认',['外形 392.9 × 302.45 × 348。准备至少 410 × 315 的平整固定面。','两张 A3 椴木板，52 件 PLA，另备 M3 × 45 轴、垫片、防松螺母及胶。','图纸已做几何检查，尚未实物试滚。先试装一段坡道和一个弯，再批量加工。','小钢珠有吞咽危险。由成人制作、看护和收存，勿让儿童接近激光设备。'])
page(2,'定位与绕行方向','从正上方看。前侧在下，坐标原点取图中左下角。橙色箭头沿两圈共用的中心线。')
X=lambda x:146+3.4*x;Y=lambda y:1530-3.4*y
for r,color in [(59,sand),(56,'#FFF7E9'),(36,sand),(33,paper)]:
    d.rounded_rectangle((X(65-r),Y(241+r),X(335+r),Y(74-r)),radius=round(r*3.4),fill=color)
for a,b,title,zz in [(65,74,'A','206  /  80'),(335,74,'B','294  /  168'),(335,241,'C','269  /  143'),(65,241,'D','231  /  105')]:
    x,y=X(a),Y(b);d.rounded_rectangle((x-48,y-48,x+48,y+48),9,fill=sea);txt(x,y,title,46,'white','mm');txt(x,y+(-85 if b<100 else 80),zz,29,ink,'mm')
for u,v,x,y in [(150,28,246,28),(381,127,381,183),(245,287,145,287),(19,183,19,127)]:arrow(X(u),Y(v),X(x),Y(y),rust)
for x,y,t in [(200,264,'③   向左    −38'),(200,52,'①   向右    −38'),(79,157,'④   向前    −25'),(320,157,'②   向后    −25')]:txt(X(x),Y(y),t,32,ink,'mm')
txt(X(200),Y(190),'270  ×  167',48,sea,'mm',True);txt(X(200),Y(162),'柱心距',30,muted,'mm');txt(X(200),Y(119),'每圈下降 126',34,rust,'mm')
txt(104,1498,'O',26);txt(244,1500,'A 上方起点 332',29,rust);txt(1266,1500,'前侧   /   +X →',30)
section(1610,'四柱定位  ·  括号内为 X、Y',['A (65, 74)       B (335, 74)       C (335, 241)       D (65, 241)。','两条对角线均为 317.47。图中每柱两数为上、下两层转台的轨面标高。','每个黄色方托的顶面比轨面低 3。托座伸出部分指向对应柱的外角。'])
section(1915,'末段在第一段正下方',['第八弯回到 A 的 80 高度，再向右进入摇板。轴心 (122, 28, 64.3)。','漏斗中心 (198, 28)，盘中心 (214, 28)。图为定位示意，请按数字划线。'])
im.save(dest/'layout.png')
page(3,'01    分拣与预装','只切 A3_A.dxf 和 A3_B.dxf 各一次。单件 DXF 留作补切，以下图片只供认件。')
pic('laser_cut/key_A.png',60,420,760,610);pic('laser_cut/key_B.png',835,420,760,610)
section(1070,'激光与木轨',['用可激光加工的 3 mm 椴木板。按毫米原大导入，先切内孔，再切外轮廓。','试切余料测切缝，按半切缝补偿。3 mm 弧条较细，分区跳切，防止焦化。','01 配两条 03，02 配两条 04。立边粘在底板上表面两侧，外缘齐平。','用 20 宽垫块定距。立边下端沿底板，上边向高端错开，装斜后端面垂直。'])
section(1462,'转角与层叠',['每个 05 平放，外圈贴五层 06，内圈贴五层 07。两弧以同一柱心定位。','外挡半径 56–59，内挡半径 33–36。保留中间 20 宽的通道。','胶干前用直尺靠齐两端，清掉溢胶，细磨入口。先做一组并用实球检查。'])
section(1825,'打印与试配',['A1_full.3mf 已排 52 件。建议 PLA、0.4 喷嘴、0.20 层高、3 道外墙。','高柱竖打，建议单独给柱加 3 mm 裙边。检查轴孔顶桥与首层膨胀。','先试 Post050、Perch、Splice 和一对接头。槽宽 26.5，方套孔 14.5。'])
page(4,'02    立柱与接头','以下标高从固定面量起。先干装定方、再从最低层向上固定。')
pic('renders/joint.png',70,407,740,720);pic('renders/rear.png',824,407,740,720)
section(1130,'装四根塔柱',['每只 Foot 底厚 2。依次立 150、100、50，用两枚 Splice 各插入两端 12。','把两个 Perch 从顶端套下，先低后高。方孔贴柱，宽面在转台下方。','依 A、B、C、D 顺序，托顶低层为 77、165、140、102。','同样顺序，高层为 203、291、266、228。柱直立后点胶，复测再固化。'])
section(1532,'接入直坡',['一段用一枚 Start 和一枚 End。L 配 01，S 配 02。带耳的一半朝直坡。','Start 承高端，坡面向外降低。End 承低端，坡面向外升高。平舌粘在转台下。','长坡两端投影各留 0.58，短坡相同。下游面低约 0.16，接缝不能反向顶球。'])
section(1872,'封顶与固定',['A 顶插 Crown，顶面 329。贴 08 后轨面 332，Gate 开口朝右，槽心 Y=28。','木木用白胶，PLA 接口打毛后用适配胶。四脚固定到台面后才能放球。'])
page(5,'03    摇板、漏斗和收集盘','先调整摇板的空载复位，再把漏斗定位到出口。小间隙处请用实球复查。')
pic('renders/finish.png',114,380,1426,912)
section(1264,'摇板',['09 两侧贴 10，09 上面到轴心 9.5，侧板上沿高出轨面 15。长臂 56 在左。','摇架高止挡朝左。M3 × 45 光杆段穿过两侧耳和摇架，配垫片和防松螺母。','留少量轴向游隙，勿夹紧木片。空载约 3°，右端压下约 6°，松手应复位。'])
section(1606,'漏斗与落球',['同心叠粘 11、12、13、14，孔径从底向上依次为 24、29、34、39。','再叠 7 张 15，24 宽的开口全部朝左，最顶面高 87。内台阶打磨去毛刺。','圈底跨在收集盘两条长边上，左端与盘左边对齐。粘牢后从右侧开口取球。'])
section(1946,'检查转接',['入口轨面约 76.7–79.6，出口约 68.9–71.4，漏斗入口 66。','摇板抬到最高处也不能顶弯道。若遇反弹，在漏斗后壁贴薄软垫后复试。'])
page(6,'04    分段试滚','每次只放一颗。下游先行，出现停球或飞出就停下来查明原因。')
section(452,'先试终点，再接全程',['从第八弯前的短坡释放，检查入弯、摇动、落盘及复位。至少重复 10 次。','继续从上一段释放，逐段向起点移动。观察有无擦边、接缝跳动或出界。','全程试验将球放在第一段斜面上，离起点约 15，不加推力。发球台本身水平。','记录每次失败的位置。连续 20 次完整入盘且摇板能复位，作为建议验收条件。'])
section(876,'按现象调校',['弯前停球    检查底板翘曲和逆台阶，清除胶珠，检查是否有侧挡突出。','出弯飞球    核对 15 高护栏，修顺端面。在上游直轨少量增加毛毡阻尼。','摇板不动    清孔、松螺母，检查长臂朝向。高速通过时摇板可能只有小幅动作。','漏斗滞留    检查各层同心、内孔无溢胶。收集盘及时清空，避免堵住出口。'])
section(1314,'坡度计算的边界',['长坡 7.98°，短坡 8.46°。平弯中心半径 46，弧长 72.26，依靠入弯速度通过。','取等效阻力系数 0.03，单独由静止滚下两种整坡，末速约 0.64 和 0.53 m/s。','同一假设下，单个平弯仅抵消滚阻需要约 0.17 m/s，未计碰壁和接缝损失。','这些数值用于选择坡度和安排试验。真实木材、胶缝和钢珠需要实物验证。'])
section(1744,'安全与维护',['固定四脚和摇架，接球区外加挡板。钢珠可能跃出，试滚时保护眼睛。','切割需专人值守、排烟防火。钢珠及五金有误吞风险，用后清点十颗并收好。','材料估算与可改参数详见 REPORT.md。开源文件按 MIT 许可分发。'])
pages[0].save(dest/'Guide_CN.pdf',save_all=True,append_images=pages[1:],resolution=200,quality=93,subsampling=0)
proof=Image.new('RGB',(1242,1170),'white')
for k,pg in enumerate(pages):proof.paste(pg.resize((414,585),Image.Resampling.LANCZOS),(k%3*414,k//3*585))
proof.save(dest/'guide-preview.png')
