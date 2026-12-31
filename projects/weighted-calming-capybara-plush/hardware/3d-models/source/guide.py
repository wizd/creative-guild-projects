"""Legible bilingual key and studio contact print for the 19 cutting templates."""
from PIL import Image,ImageDraw,ImageFont,ImageOps
import json,math,shutil
import numpy as np
from pathlib import Path
from shapely.geometry import LineString
m=json.load(open('output/patterns/pattern_manifest.json'));P=m['pieces'];qa=json.load(open('output/check_report.json'))
for f in ['qa_sheet','assembly_guide']:
    if Path('work/'+f+'.png').exists():shutil.copy('work/'+f+'.png','work/engine_'+f+'.png')
ink='#263b39';accent='#90512f';muted='#496460';paper='#faf8f1';pink='#b33061';teal='#127166';S=2
names='头背 侧颊 侧胁 半腹 半腹 侧胁 侧颊 前脸 臀片 吻垫 圆耳 胖爪 柚瓣 绿叶 袋翼 袋底 三仓胆 护套 扣衬'.split();colors=['#eac29d','#faf1d9','#dec1ab','#dda980','#fdd67e','#bed99c','#e4ebe4'];fab=dict(zip(['Caramel','Oat','Chestnut','Toffee','Citrus','Leaf','Cotton'],colors))
def canvas(w,h):
    global im,d
    im=Image.new('RGB',(w*S,h*S),paper);d=ImageDraw.Draw(im)
def font(size,bold):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',round(size*S),index=2)
def text(x,y,msg,size=19,color=ink,bold=False,align='lm'):
    d.text((x*S,y*S),msg,font=font(size,bold),fill=color,anchor=align)
def line(pts,c=ink,w=2):d.line([(int(x*S),int(y*S)) for x,y in pts],fill=c,width=round(w*S),joint='curve')
def box(x,y,w,h,c):d.rounded_rectangle((x*S,y*S,(x+w)*S,(y+h)*S),12*S,fill=c)
def save(key):
    im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS).save('work/'+key+'.png');shutil.copy('work/'+key+'.png','output/renders/'+key+'.png')
def photo(file,x,y,w,h,clr='#e3eee9'):
    a=Image.open('output/'+file).convert('RGBA');bg=Image.new('RGBA',a.size,clr);bg.alpha_composite(a);a=ImageOps.fit(bg.convert('RGB'),(w*S,h*S));im.paste(a,(x*S,y*S))
def title(t,r):
    text(55,43,'CALMCAPY   /   CC40                                      CREATIVE GUILD     +     039',17,teal,True);text(54,101,t,42,ink,True);text(1946,103,r,22,muted,False,'rm');line([(54,149),(1946,149)],'#a7b5a9',1)
def part(i,x,y,s,qa_mode=False):
    p=P[i-1];b=p['cut_bbox'];c=np.array([b['xmin']+b['w']/2,b['ymin']+b['h']/2]);
    def xy(v):return (np.array(v)-c)*[s,-s]+[x,y]
    def path(v,col,w=1.6,close=False):
        arr=xy(v).tolist();line(arr+[arr[0]] if close else arr,col,w)
    pts=xy(p['cut_poly']);d.polygon([tuple(v*S) for v in pts],fill=('#d4e8d9' if qa_mode and p['distortion_source'].startswith('constrained') else '#e6e8e1') if qa_mode else fab[p['fabric']]);path(p['cut_poly'],ink,1.4,True);path(p['sew_poly'],muted,1,True)
    if qa_mode:
        text(x,y,p['id'],16,teal,True,'mm');return
    for n in p['notches']:path([n['p_in'],n['p_out']],ink,2.7)
    for f in p['details']:path(f['points'],pink if f['name'] in ['ZIP 200','CELL'] else teal,3 if f['name']=='ZIP 200' else 1.8)
    for seg in p['seam_segments']:
        k=seg['seam_id'];r=LineString(seg['points']);a=xy(r.interpolate(.5,normalized=True).coords[0]);col=['#476b99','#a55438','#227263','#806084','#975c16','#236376','#743851'][int(k[-1])-1] if k[-1].isdigit() else muted
        if i<=9 or i in (15,16):
            path(seg['points'],col,3);u,v=a
            if k.startswith('B'):v+=130
            if k=='W':v+=42
            box(u-15,v-11,30,22,col);text(u,v,k,14,'white',True,'mm')
    for f in p['details']:
        if f['name']=='ZIP 200':
            path(f['points'],pink,4)
            if i in [4,5]:text(x,y-90,'Z 200',18,pink,True,'mm')
    if p['turning_slot']:path(p['turning_slot']['path'],pink,4)
    a,b=[xy(p['nap_arrow'][key]) for key in ['start','end']];line([a,b],ink,1.8);line([b+[-4,-7],b,b+[4,-7]],ink,1.7)
    text(x,y+bboxheight(i)*s/2+22,f"{p['id']} {names[i-1]} ×{p['cut_qty']}",16,ink,True,'mm')
def bboxheight(i):return P[i-1]['cut_bbox']['h']
canvas(2000,1550);title('纸格与车缝顺序','背面朝上   /   缝份 7 mm   /   同号相接   /   图示不作裁剪')
text(54,187,'01     主体围合     SHELL',25,accent,True);text(530,187,'F 接前脸     R 接臀片     B 自鼻向尾     桃红标返口、拉链或分仓线     深绿标绣位与装配点',19,muted)
for i,x in enumerate([175,404,606,785,984,1164,1365],1):part(i,x,570,1.75)
part(8,1715,394,2.13);part(9,1715,765,2.13)
line([(54,957),(1946,957)],'#a7b5a9',1);text(55,994,'02     面部与配饰     DETAILS',24,accent,True);text(1010,994,'03     隐形袋与双层胆     INSERT',24,accent,True)
for i,x,s in [(10,196,1.76),(11,414,1.84),(12,587,1.72),(13,759,1.68),(14,900,1.9),(15,1100,1.28),(16,1324,1.28),(17,1547,1.28),(18,1750,1.28),(19,1915,1.52)]:part(i,x,1188,s)
for j,txt in enumerate(['先绣 P02 / P07 眯眼。P10 仅绣一面，P11 绣两片，P12 四掌四背。','四瓣 P13 合球，最后一缝留口。P14 根部夹入顶缝，叶脉明缉。','P19 两片分别加固头顶和果底，暗扣分装。翻面后藏针固定耳、爪和吻。']):text(55,1415+j*39,txt,19,muted)
for j,txt in enumerate(['P15 镜像一对。两翼夹拉链，外周 W 接 P16，袋腔隔开填棉。','P17 先翻正再分三仓，装料后双道封边。P18 套住内胆再封口。','B6 留 80 mm 返口。空壳试拉后再填棉封合，最后装胆、扣柚子。']):text(1010,1415+j*39,txt,19,muted)
save('assembly_guide')
canvas(2000,1420);title('样版视觉复核','成品目标 400 × 220 × 180 mm    /    柚子另计    /    充棉趋势预览')
photo('thumbnail.png',54,181,800,600);photo('renders/side.png',869,181,540,398);photo('renders/bottom.png',1424,181,522,398)
text(873,627,'背腹与配重袋',25,ink,True);text(873,675,'主壳 9 片经 SLIM 展平和缝长约束修正。浅灰为直接平裁件，不参与三维畸变统计。',20,muted)
text(873,716,'检查肩背弧线、四爪对称和腹袋居中。高度以含耳实样复测，装胆后复查底部鼓包。',20,muted)
text(54,833,'裁片复核    /    每个版号展示一次',25,accent,True);text(1945,833,'数字门禁    '+str(qa['error_count'])+' 错误    '+str(qa['warning_count'])+' 提醒     ·     32 组配对     ·     38 片',20,muted,False,'rm')
for i,x in enumerate([126,272,394,507,632,747,863],1):part(i,x,1096,1.11,True)
for i,x,y in [(8,1043,979),(9,1043,1198),(10,1235,979),(11,1201,1173),(12,1310,1173),(13,1395,979),(14,1430,1173),(15,1531,1026),(16,1713,1026),(17,1872,1026),(18,1643,1240),(19,1803,1240)]:part(i,x,y,.76 if i==18 else 1.01,True)
line([(54,1345),(1946,1345)],'#a7b5a9',1);text(55,1381,'重点核对 P19 平缝扣衬与 P14 叶片翻口。按 100% 打印 A4 稿，量准 100 mm 后试缝。',20,muted);text(1945,1381,'CC40    /    01',18,teal,True,'rm');save('qa_sheet')
