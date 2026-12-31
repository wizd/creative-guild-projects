"""Annotate the three default views. Coordinates correspond to the supplied 328 build."""
from pathlib import Path
import sys,os
from PIL import Image,ImageDraw,ImageFont
O=Path(sys.argv[1]);D=O/'renders'
fontdir=Path(os.environ.get('CJK_FONTS','/usr/share/fonts/opentype/noto'))
def font(sz,bold=False):return ImageFont.truetype(str(fontdir/('NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc')),sz,index=2)
ink='#183638';rust='#B73F17';muted='#386063';bg='#F5F3EE';white='#FFFFFF';line='#AABBB6'
frames=[]
def page(k,file,head,english,labels,steps):
    img=Image.new('RGB',(2480,1754),bg);d=ImageDraw.Draw(img)
    art=Image.open(D/(file+'.png')).convert('RGB').resize((1744,1308),Image.Resampling.LANCZOS)
    img.paste(art,(0,217));c=art.getpixel((0,0))
    d.rectangle((0,0,2480,197),ink)
    d.text((78,41),'SPLIT / 03',font=font(65,True),fill=white);d.text((545,39),head,font=font(58,True),fill=white)
    d.text((550,122),english,font=font(27),fill='#BBCFCA');d.text((2388,94),f'{k:02d}    /    03',font=font(42,True),anchor='rm',fill='#FFC380')
    d.line((1745,262,1745,1480),line,3)
    for j,(tag,tx,x,y,u,v) in enumerate(labels):
        x=int(2.18*x);y=217+int(2.18*y);u=int(2.18*u);v=217+int(2.18*v)
        d.line((u,v,x,y),muted,3);d.ellipse((x-8,y-8,x+8,y+8),rust,white,2)
        d.ellipse((u-29,v-29,u+29,v+29),ink);d.text((u,v-2),str(j+1),font=font(31,True),anchor='mm',fill=white)
        yy=285+j*127;d.text((1807,yy),f'{j+1:02d}',font=font(31,True),fill=rust);d.text((1886,yy-6),tag,font=font(36,True),fill=ink);d.text((1886,yy+49),tx,font=font(27),fill=muted)
    d.line((76,1515,2404,1515),line,3)
    d.text((84,1547),steps[0],font=font(36,True),fill=ink);d.text((84,1617),steps[1],font=font(29),fill=muted)
    d.text((2390,1700),'CREATIVE GUILD     /     050      •      MIT     /     2026',font=font(22,True),anchor='rs',fill=muted)
    img.save(D/('guide_%02d.png'%k));frames.append(img)
page(1,'exploded','总成拆解','ASSEMBLY  /  Front face and horizontal shaft • Exploded distances are illustrative',[
 ('上罩与轴承孔','hood   /   1',450,125,664,74),('后定位弹片','H · T · U_click   /   3',396,249,610,230),('三组独立滚筒','H · T · U   /   10 cards each',290,307,132,251),('空心毂内的通轴','spine   /   Ø6.4 × 164.4',516,354,647,294),('右手拨杆总成','paddle  +  pushcap  +  stop_pin',550,352,663,384),('三窗前框和挡唇','fascia   /   1',183,341,83,395),('开孔底盖','floor   /   1',487,508,676,505)],
 ('滚筒穿轴前先装后弹片。把止销放入右壁弧槽，最后合前框、底盖。','Fit the rear springs first. Seat the lever pin in the arc slot, align the drums and pass the shaft through. Close after testing.'))
page(2,'drum','个位轮与手拨机构','UNITS DRUM  /  Left oblique view • Numbers follow the part key, not insertion order',[
 ('后托架与复合轮','tower_1  +  transfer_1',118,286,48,204),('定位弹片','U_click',148,214,206,94),('隔套与拨销','U_collar  +  U_stud',165,393,72,483),('定位轮及 D 形毂','U_index',203,369,217,515),('双面刻字卡','U_leaf_0 … U_leaf_9',390,267,378,102),('十齿棘轮与限摆柱','U_wheel',505,308,512,478),('挠性拨臂','paddle',604,245,567,111),('外侧止销','stop_pin',647,254,712,179),('按帽','pushcap',694,292,695,416)],
 ('卡片上面刻 n，翻到背面显示 n + 1 的下半字。只粘 D 形接头和固定销，保持卡轴自由。','Each card pairs the top of n with the bottom of the next digit. Keep both trunnions clear of glue. Press, then lift the lever.'))
page(3,'open','进位与底盖','CARRY AND BASE  /  Rear view with the hood and front frame removed • Units appear on the left',[
 ('个位驱动棘轮','U_wheel   /   10 teeth',166,355,72,414),('个位至十位','transfer_1   /   5 slots',365,357,329,512),('十位至百位','transfer_0   /   5 slots',530,313,622,477),('十位大齿轮','T_wheel   /   32 teeth',328,232,235,94),('百位大齿轮','H_wheel   /   32 teeth',485,193,408,61),('后壁弹片安装端','click   /   fixed end',682,208,739,114),('电改安装孔','Ø11 port   /   35 mm lug pitch',291,483,208,554)],
 ('从右侧看，读数为 9 时，低位拨销应位于正后方向下 18°。先慢试 009 到 010，再试 099 到 100。','Seen from the right, the driver pin sits 18° below the rear horizontal at nine. Set the star between slots. Check both carries slowly.'))
frames[0].save(O/'Assembly-guide.pdf',save_all=True,append_images=frames[1:],resolution=150,quality=95)
