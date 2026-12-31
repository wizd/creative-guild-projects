"""Lay out the annotated assembly and cutaway plates using studio.py."""
from studio import *
ink='#142e43';accent='#086d71';orange='#b74828';white='#ffffff';page='#eef2f2'
fontdir=Path(os.environ.get('ARC_FONT_DIR','/usr/share/fonts/opentype/noto'))
def font(pt,b=False):return ImageFont.truetype(str(fontdir/('NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')),pt,index=2)
def txt(d,xy,t,sz=30,col=ink,b=False):d.text(xy,t,font=font(sz,b),fill=col,anchor='lt')
def canvas(title,en,n):
    sheet=Image.new('RGB',(2160,2340),page);d=ImageDraw.Draw(sheet);txt(d,(74,67),'ARCANABOX    /    48      •      '+en,27,accent,True);txt(d,(72,120),title,55,ink,True);txt(d,(1975,85),n,52,accent,True);return sheet

def arrow(draw,a,b,col):
    a=np.float64(a);b=np.float64(b);v=b-a;v=v/np.linalg.norm(v);u=np.array([-v[1],v[0]])
    for width,c,extent in [(10,'#ffffff',22),(5,col,17)]:
        draw.line((tuple(a),tuple(b-v*8)),fill=c,width=width)
        draw.polygon([tuple(x) for x in [b+v*(width/2),b-v*extent+u*(extent*.55),b-v*extent-u*(extent*.55)]],fill=c)

def tile(sheet,i,heading,lines,items,direction,center,span,ghost=(),arrows=(),color=None):
    x=64+(i%2)*1032;y=210+(i//2)*1038;w=1000;h=1012
    dr=ImageDraw.Draw(sheet);dr.rounded_rectangle((x,y,x+w,y+h),22,white);txt(dr,(x+35,y+32),heading,38,accent,True)
    view,project=scene(items,direction,center,span,(1920,1392),ghost=ghost,color=color,ao=not ghost)
    # Depth peeling uses premultiplied colour over the white background.
    im=Image.new('RGB',view.size,'white');im.paste(view,(0,0),view.getchannel('A'))
    im=im.resize((960,696),Image.Resampling.LANCZOS);sheet.paste(im,(x+20,y+94))
    def point(pt):return np.array(project(pt))*.5+[x+20,y+94]
    for a,b in arrows:arrow(dr,point(a),point(b),orange)
    dr.line((x+35,y+799,x+965,y+799),fill='#d4dede',width=2)
    for r,line in enumerate(lines):txt(dr,(x+35,y+825+r*54),line,30,orange if r==0 else ink,r==0)

def select(names,delta={},src=base):return {n:src[n].translate(delta.get(n,(0,0,0))) for n in names.split()}
s=states(); iso=(.62,-1,.85);rear=(-.58,1,.91);top=(.12,-.24,1)
if __name__=='__main__':
    a=canvas('从底座到锁架','ASSEMBLY    /    LOWER HOUSING','01')
    tile(a,0,'A    偏心底片与杯体',['plinth  +  foot  +  cup','斜坡低端朝左，底钮向下，从前方送入底座。','杯体的窄槽对准前面，平放在底座上。'],select('foot plinth cup',{'foot':(0,-16,0),'cup':(0,0,19)}),iso,(0,-4,42),151,arrows=[((30,-60,8),(30,-38,8)),((-49,4,49),(-49,4,31))])
    tile(a,1,'B    从框底装入叉架',['frame  +  fork     /     从下方观察','把框翻过来，让细长弹片进入浅槽。','叉架宽脚放入方窝，保持活动，切勿焊住。'],select('frame fork',{'fork':(0,0,-28)}),(.56,-.65,-1.25),(0,0,54),158,arrows=[((39,-27,46),(39,-27,62)),((-39,33,47),(-39,33,62))])
    tile(a,2,'C    扣框、封板、落闩',['cup  +  frame  +  deck  +  gravity','托住叉架把框落在杯体上，再对齐青色封板。','红闩小齿朝上，靠宝舱一侧，从后方长孔落入。'],select('cup frame fork deck gravity',{'deck':(0,0,12),'gravity':(0,0,36)}),(-.55,.77,1.12),(0,4,72),152,arrows=[((-19,32,112),(-19,32,96))])
    tile(a,3,'D    封住前槽，装回钥匙',['blade  +  mask  +  tracery  +  key','长键顶齿朝上，两枚方钮穿过前罩。金饰居中。','右侧插入钥匙，圆销向上，平整端向外。'],select('plinth cup frame deck blade key mask tracery',{'blade':(0,-14,0),'mask':(0,-33,0),'tracery':(0,-43,0),'key':(21,0,0)}),(.92,-.78,.6),(0,-17,44),174,arrows=[((71,0,68),(49,0,68)),((29,-69,83),(29,-43,83))])
    a.save(dst/'assembly-1.png')
    a=canvas('组合星盘与双侧导轨','ASSEMBLY    /    CARRIAGE','02')
    tile(a,0,'E    从上方穿入 D 轴',['rose  +  dial  +  lid  +  cam','盘的平边向右，凸轮弧槽向下，直出口朝后。','四芒星在右，圆点在前。只焊固定接缝。'],select('rose dial lid cam',{'rose':(0,0,38),'dial':(0,0,18),'cam':(0,0,-22)}),(.51,-1,.58),(0,0,97),137,arrows=[((36,0,108),(36,0,94)),((36,0,63),(36,0,79))])
    tile(a,1,'F    合盖前核对三个位置',['前长键  /  右圆销  /  后红闩','看向盒顶，前面朝下。长键与红闩都在锁定位。','右圆销进弧槽起点，后红闩进滑盖的后缘缺口。'],select('frame deck blade key mask gravity fork tracery'),(0,0,1),(0,0,81),116,arrows=[((-14,-38,82),(-3,-34,82)),((40,12,82),(32,2,82)),((-10,40,82),(-20,34,82))],color={'blade':'#ff7939','key':'#ffbd3c'})
    tile(a,2,'G    先落盖，再横向套轨',['stop  +  north  +  south','短挡条从左侧装入，带闩孔的长轨从后方装。','前轨挡齿对准盖舌的长缺口，从正面平套。'],select('plinth cup frame deck mask tracery lid cam dial rose key blade gravity north south stop',{'stop':(-16,0,0),'north':(0,22,0),'south':(0,-22,0)}),(.48,-1,1.35),(0,0,56),192,arrows=[((-65,0,96),(-47,0,96)),((25,-67,96),(25,-47,96)),((30,67,96),(30,47,96))])
    tile(a,3,'H    先试装，再固定',['95 × 95 × 95 mm     /     18 件','先用夹具定位，空盒走完全程再点焊静件。','导槽、叉架、钥匙、盖舌与重力闩不得熔连。'],base,iso,(0,0,47),180)
    a.save(dst/'assembly-2.png')
    a=canvas('底键、凸轮与出钥路径','SPOILERS    /    CUTAWAY','03')
    g={'cup':.13,'plinth':.13,'frame':.12,'deck':.14,'mask':.12,'lid':.12}
    tile(a,0,'01    推移底片',['向右 16 mm     /     +X','金色长键原先压在斜面高端，偏心推片向右撤走。','半透明外壳内可见长键下方的空位。'],select('plinth cup blade foot mask',src=s[1]),(.35,-1,-.32),(9,-32,28),86,g,[((-2,-46,9),(13,-46,9))],{'foot':'#0ba292'})
    tile(a,1,'02    沿双槽降键',['下 1  →  右 5 同时下 4.5  →  下 1.5 mm','两方钮连在同一根长键上，任选一枚拨动。','长键顶齿降到红色凸轮下方，转盘可转动。'],select('blade cam key mask cup plinth foot',src=s[2]),(.52,-1,.28),(5,-16,48),132,g,[((-4,-48,59),(3,-48,51))],{'cam':'#d65a37'})
    tile(a,2,'03    对准四芒星',['从顶面看顺时针 90°    /    图中从下方看','圆销沿红盘底面的四分之一圆弧到达径向出口。','正面三角指针应对准小四芒星。'],select('cam key lid blade',src=s[3]),(.15,-.37,-1.4),(0,0,80),99,{'lid':.12,'blade':.15},[((32,-11,72),(32,-3,77))])
    tile(a,3,'04    拔出机械钥匙',['向右抽离  /  圆销仍朝上','下翅离开薄荷绿叉架的挡臂，叉架才能右移。','保持钥匙方向，将整片平移到盒子左侧。'],select('cam lid deck key fork frame',src=s[4]),(.9,-1,-.64),(20,0,73),109,{'frame':.07,'deck':.1,'lid':.07},[((47,0,65),(68,0,65))])
    a.save(dst/'section-1.png')
    a=canvas('双联插销、重力闩与回程','SPOILERS    /    CUTAWAY','04')
    tile(a,0,'05    顶开双联插销',['空行程 4.5 mm，再推 8 mm   /   保持按压','左后推槽朝右送入钥匙。叉架的上下两指退开。','从后面观察，图中向左就是盒子的 +X。'],select('frame gravity fork key deck',src=s[5]),(-.26,1,.65),(-9,23,69),74,{'frame':.09,'deck':.12},[((-54,40,78),(-40,40,78))])
    # Real section of the fixed rail and sliding cover through the bolt centre.
    xx=p['boltX']+p['boltW']/2
    obs=select('gravity lid north frame deck fork',src=s[6]);obs={k:(o.trim_by_plane((-1,0,0),-xx) if k not in ('gravity','fork') else o) for k,o in obs.items()}
    tile(a,1,'06    后面朝下，主闩后退',['沿 +Y 移动 6.5 mm   /   沿闩中心纵剖','红齿进入固定后轨。保持这个姿势及钥匙压力。','红齿已离开青色滑盖，盖舌仍由深蓝导轨约束。'],obs,(1,-.42,.30),(xx,36,78),40,{'frame':.2,'deck':.18},[((xx+4,29,88),(xx+4,38,88))])
    tile(a,2,'07    向右推开滑盖',['滑出 73.5 mm   /   净空 58 × 58 × 48 mm','稳住伸出的盖板和左侧钥匙，再把盒子放平。','前轨带防脱挡齿，轻触即停，勿撞击。'],s[7],(.36,-1,1.32),(33,0,49),188,{},[((40,-46,100),(94,-46,100))])
    obj=pose(p,base,foot=7.064,dx=2.5,down=3.25)
    tile(a,3,'R    斜坡联动复位',['合盖、回闩、还钥匙、转回圆点后再操作','底片一次向左推到底，斜面将长键抬回双槽起点。','若有阻力请辅助拨钮，勿强推或敲击。'],select('blade foot plinth',src=obj),(.19,-1,.15),(7,-35,15),39,{'plinth':.14},[((34,-43,8),(19,-43,8)),((-4,-43,18),(-4,-43,26))],{'foot':'#00a995'})
    a.save(dst/'section-2.png')
    pages=[Image.open(dst/(nm+'.png')).convert('RGB') for nm in ['assembly-1','assembly-2','section-1','section-2']]
    pages[0].save(root/'Assembly-and-cutaways.pdf',save_all=True,append_images=pages[1:],resolution=260)
    for i,im in enumerate(pages):im.resize((640,693)).save(Path(sys.argv[2])/('proof%d.png'%i))
