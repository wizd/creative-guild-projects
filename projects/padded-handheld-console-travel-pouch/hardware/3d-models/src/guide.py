"""Illustrated sewing key and QA contact sheet. Requires Noto Sans CJK SC."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,math,functools
from textwrap import wrap
m=json.loads(Path('patterns/pattern_manifest.json').read_text());parts={p['id']:p for p in m['pieces']};report=json.loads(Path('qa/check.json').read_text());checks={p['id']:p for p in report['pieces']}
ink='#142f3d';teal='#146960';amber='#b54815';sand='#f5f3ec';faded='#445e65';rule='#c5d6d3';white='#ffffff';tide='#deeee9';salmon='#fce6d4';blue='#3c6087';pink='#992f6c'
@functools.lru_cache(None)
def font(s,b):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',s,index=2)
def text(x,y,s,size=23,c=ink,b=False,anc='lm'):
    draw.text((x,y),s,font=font(size,b),fill=c,anchor=anc)
def rect(x,y,w,h,c):draw.rectangle((x,y,x+w,y+h),fill=c)
def line(pts,c=rule,t=2):draw.line(pts,c,width=t,joint='curve')
def pic(fn,x,y,w,h):
    img=Image.open('renders/'+fn+'.png').convert('RGB');img.thumbnail((w,h),Image.Resampling.LANCZOS);im.paste(img,(x,y))
def begin(h,title,sub):
    global im,draw
    im=Image.new('RGB',(1920,h),sand);draw=ImageDraw.Draw(im);rect(0,0,1920,170,ink);text(65,54,'CREATIVE GUILD      /      111      +      DECKCOZY',23,'#93d5c8',True);text(65,116,title,43,white,True);text(1855,112,sub,23,white,False,'rm')
def shape(p,x,y,scale,fill,stroke,mode=0):
    def tr(pts):return [(round(x+a*scale),round(y-b*scale)) for a,b in pts]
    draw.polygon(tr(p['cut_poly']),fill=fill,outline=stroke,width=2)
    if p['seam_allowance_mm']!=0:line(tr(p['sew_poly']+[p['sew_poly'][0]]),blue,2)
    for q in p['marks']:line(tr(q['points']),{11:pink,10:amber,8:blue,9:'#75a9a2'}[q['layer']],2 if q['layer']!=9 else 1)
    for n in p['notches']:line(tr([n['p_out'],n['p_in']]),teal,3)
    if mode:
        for s in p['seam_segments']:
            sid=s['seam_id'][1:]
            if sid=='C' and p['id'].endswith('B'):continue
            col={'1':teal,'2':teal,'3':amber,'4':amber,'5L':pink,'5R':pink,'6L':pink,'6R':pink,'7':blue,'8':pink,'9':pink,'X':amber,'Y':amber,'C':teal}[sid];line(tr(s['points']),col,5)
def qa():
    begin(1770,'裁片核对表   /   Pattern inspection','毫米 mm     ·     示意图请勿放样    /    NOT TO SCALE')
    for j,k in enumerate('SML'):
        x=62+606*j;par=m['parameters'][k];rect(x,205,581,1410,white);rect(x,205,581,80,teal)
        text(x+20,244,k,36,white,True);text(x+90,244,' × '.join(map(str,par['net_mm']))+' mm',27,white,True);text(x+560,244,'15 版 / 22 件',20,white,False,'rm')
        for i,code in enumerate('ABCDEFGHIJKLNQT'):
            p=parts[k+code];a=p['cut_bbox']['xmax'];b=p['cut_bbox']['ymax'];y=336+77*i
            assert not checks[k+code]['errors'];s=min(163/a,60/b)
            shape(p,x+95-a*s/2,y+b*s/2,s,tide,teal);text(x+196,y,p['id'],22,ink,True);text(x+254,y,p['name'],21,faded)
            text(x+547,y,f'{a:.2f}'.rstrip('0').rstrip('.')+' × '+f'{b:g}   /  '+str(p['cut_qty']),20,ink,False,'rm');line([(x+20,y+38),(x+560,y+38)],rule,1)
        text(x+20,1510,f"U  {par['U_mm']:.2f} mm     ·     后脊  {par['spine_mm']} mm",22,teal,True)
        text(x+20,1567,f"拉链翻口  ≥ {par['turn_gap_mm']:.1f} mm     ·     14 组对位",21,faded)
    text(65,1666,'每行显示裁片外框宽 × 高 / 裁数。各片独立缩放，绿色表示通过几何检查。N、Q 为成品织带，直接平缝。',24,ink,True)
    text(65,1721,'切前核对纸格的 100 mm 标尺。门禁只覆盖数字几何，需另做装机、压键、掉色和拉力试验。',22,faded)
    im.save('renders/qa_sheet.png')
def guide():
    begin(1980,'从绗缝到合包   /   Sewing sequence','三尺码同工序    ·    以 M 码示意    /    NOT TO SCALE')
    pic('hero',60,207,885,498);pic('interior',975,207,885,498)
    def block(j,title,labels,desc):
        x=60+j%2*915;y=743+j//2*358;rect(x,y,885,333,white);text(x+26,y+44,'%02d'%(j+1),32,amber,True);text(x+95,y+44,title,28,ink,True)
        for cd,xx,yy,scale in labels:shape(parts['M'+cd],x+xx,y+yy,scale,tide if cd in 'ABEH' else salmon,ink,1)
        for i,tx in enumerate(desc):text(x+27,y+244+i*47,tx,23,ink if i==0 else faded)
    block(0,'绗面   A + D / B + D    →    衬里 C',[('A',35,214,.88),('D',340,207,.88),('C',625,207,.8)],['从中心向外车菱格。D 离净缝线 2 mm，绗后复套纸格。','先在 A 装网兜，最后覆上 C，屏幕接触面不留绗线。'])
    block(1,'快取网兜   G    →    A',[('G',139,214,1.18),('A',430,213,.88)],['橙线包弹力带，另三边内折 6 mm，对齐盖片右侧紫框。','沿 U 形明车，袋口朝后脊。两端打枣，勿缝死上口。'])
    block(2,'卡槽隔板   J    →    H + I + H',[('J',65,165,2.05),('H',462,213,1.18)],['先车底边与七条竖线，中心距 22 mm，形成六格。','只车背面绒布，夹 I 后包边。无卡槽面朝屏幕。'])
    block(3,'拉链护唇   K    →    E',[('K',60,140,1.22),('E',60,214,1.22)],['K 沿中线折成双层，毛边并入下围，折边朝内遮牙。','两条 E 各用面里夹链带。蓝线对齐，成品露链宽 8 mm。'])
    block(4,'接脊与五金   E + F / N + T / L',[('F',55,211,1.5),('N',465,168,2),('L',684,192,1.9)],['F 左端外侧垫 T 固定折过 D 扣的 N，框内交叉回针。','L 接 F 内侧与 H，留 24 mm 活动段。紫色短边接 E。'])
    block(5,'闭环与翻面   A / B    →    E + F',[('A',61,210,.85),('B',365,210,.85),('F',657,186,.94)],['青色长弧接围条，橙色短边接后脊。角位分段对刀口。','拉开双头链，包净内缝再翻正。Q 穿旋转钩，叠 25 mm 加固。'])
    text(62,1869,'同色连线按本步配对。实线外框含适用缝份，A / B / C / E / F 均为 7 mm。详见 REPORT.md。',24,ink,True)
    text(62,1930,'试装时先用等尺寸软模，装卡后再测摇杆净空。禁止加压拉合，禁止包内充电。',24,amber)
    im.save('renders/assembly_guide.png')
qa();guide()
