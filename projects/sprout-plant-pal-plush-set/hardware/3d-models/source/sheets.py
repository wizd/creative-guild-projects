"""Make legible sewing sheets and an illustrated workshop sequence. Noto CJK font, TTC index 2."""
from PIL import Image,ImageDraw,ImageFont,ImageOps
import math,json,numpy as np,shutil,os
from pathlib import Path
from functools import lru_cache
from shapely.geometry import LineString
O=Path(__file__).resolve().parent.parent;R=O/'renders';W=Path('work');R.mkdir(exist_ok=True);W.mkdir(exist_ok=True)
M=json.loads((O/'patterns/pattern_manifest.json').read_text());D={p['id']:p for p in M['pieces']}
root=Path(os.getenv('NOTO_CJK','/usr/share/fonts/opentype/noto'))
@lru_cache(None)
def font(size,b):return ImageFont.truetype(str(root/('NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc')),size,index=2)
ink='#183e34';gray='#536762';cream='#fcfaf4';white='#ffffff';pink='#ce2963';green='#28754e';peach='#c65934';slate='#396487';brown='#633e2e';purple='#71559c'
def txt(x,y,s,n=26,c=ink,b=False,a='lm'):d.text((x,y),s,font=font(n,b),anchor=a,fill=c)
def line(pts,co=ink,w=3):d.line(list(map(tuple,pts)),fill=co,width=w,joint='curve')
def disk(x,y,rx,ry,col,outline=None,w=3):d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=col,outline=outline,width=w)
def arrow(a,b,col=purple,w=4,size=12):
    v=np.subtract(a,b);v=v/np.linalg.norm(v);n=np.array([-v[1],v[0]]);line([a,b],col,w);line([b+size*(v-.5*n),b,b+size*(v+.5*n)],col,w)
def dash(x,co,w=2,step=16):
    l=LineString(x)
    for i in np.arange(0,l.length,step):line([l.interpolate(i).coords[0],l.interpolate(i+step*.55).coords[0]],co,w)
colors=['#1e6590','#a44127','#6c4895','#267646','#ab621a','#497544','#147877','#aa405d','#8c4e2d','#8e547f','#196277','#44762e','#b64f1b','#4c5697','#0d7267','#a84f2d','#734994']
mapc={s['seam_id']:c for s,c in zip(M['seam_pairs'],colors)}
for join in (False,True):
    fname='assembly_guide.png' if join else 'qa_sheet.png';im=Image.new('RGB',(2460,2260),cream);d=ImageDraw.Draw(im)
    txt(68,72,'SproutPal    /    '+('配色对缝图' if join else '纸格检查图'),55,ink,True);txt(2380,75,'GUILD     /     40      •      '+('SEAM MAP' if join else 'PATTERN QA'),29,peach,True,'rm')
    txt(70,148,'按相同编号拼合。R1、R2、R3 叠成同一圈。粉色段暂不车缝。' if join else '红线裁剪    /    蓝虚线车缝    /    绿短线对位    /    紫箭头顺毛    /    粉色返口    /    十字转印',30)
    line([(70,197),(2380,197)],'#bfcec3');scale=2.72
    for pl in M['nesting']['placements']:
        k=pl['piece_id'];p=D[k];b=p['cut_bbox'];off=np.array([70+scale*(pl['x']-b['xmin']),2130-scale*(pl['y']-b['ymin'])]);fun=lambda pts:np.array(pts)*[scale,-scale]+off
        face={'A':'#e1efbe','B':'#cfe9cd','C':'#f9e9c2','D':'#f6d6c5','E':'#e7dfcf','F':'#f4c6ae','G':'#e2cdbd','H':'#e9e5ef','J':'#dde6eb'}[k[0]] if join else '#e1f3e8'
        d.polygon(list(map(tuple,fun(p['cut_poly']))),face,outline=peach,width=3)
        if p['seam_allowance_mm']:dash(fun(p['sew_poly']+[p['sew_poly'][0]]),slate,3,14)
        for m in p['detail']:
            if m['layer'] in (9,10):dash(fun(m['points']),brown if m['layer']==9 else slate,2,22 if m['layer']==9 else 8)
            elif not join:line(fun(m['points']),'#a55360',2)
        for n in p['notches']:line(fun([n['p_out'],n['p_in']]),green,4)
        arrow(*fun([p['nap_arrow']['start'],p['nap_arrow']['end']]),w=3,size=10)
        labs=[]
        if join:
            for ss in p['seam_segments']:
                co=mapc[ss['seam_id']];l=fun(ss['points']);line(l,co,6);v=LineString(l);f=.5
                if k[0]=='A':f=.36
                if k[0]=='E' and ss['seam_id']=='S12':f=.28
                if k[0]=='D' and ss['seam_id']=='S10':f=.33
                if k in ('F','G') and ss['seam_id'].startswith('R'):f=.68
                labs.append((*v.interpolate(f,normalized=True).coords[0],ss['seam_id'],co))
        ts=p['turning_slot']
        if ts:line(fun(ts['path']),pink,8)
        for x,y,l,co in labs:
            ww=22 if len(l)==2 else 28;d.rounded_rectangle((x-ww,y-16,x+ww,y+16),6,co);txt(x,y-1,l,21,white,True,'mm')
        cx,cy=fun([(b['xmax']+b['xmin'])/2,(b['ymax']+b['ymin'])/2]);code=k[0];lab=k
        if code=='A':cy+=49
        if code=='B':cy+=68;cx-=22
        if code=='C':cx-=21;cy+=3
        if code in 'DEHJ':
            if k[1]=='1':cx+=215;cy-=16
            else:cy+=25
        if code in 'FG':cx+=255;cy+=32
        if code not in 'BC':lab+=('   '+p['name'] if join else '   +'+str(p['seam_allowance_mm']))
        txt(cx,cy,lab,22 if code in 'BC' else 25,ink,True,'mm')
    x=1390;y=1180
    if join:notes=['组装顺序  /  SEQUENCE','01    A1 先绣脸。A1 → A2 → A4 → A3 → A1。','02    S3 留 42 mm。B、C 各自翻面，再缝到球茎。','03    H / J 固定在 D 反面，S9–S12 缝合两个杯体。','04    F 翻边向外，G 松紧口向内，后缝及四等分对齐。','05    经 E1 / E2 的 90 mm 返口翻出，藏针封口。']
    else:notes=['首版复核  /  SAMPLE','A    6 mm 缝份，后侧留 42 mm。','B    5 mm 缝份，叶基留 22 mm。','C    5 mm 缝份，脚口留 24 mm。','D / E / F / G    7 mm 缝份。H / J 净裁。','印刷比例以 PDF 每页 100 mm 尺为准。']
    for i,t in enumerate(notes):txt(x,y+i*54,t,32 if not i else 25,ink if not i else gray,not i)
    txt(70,2190,'01  /  180 mm      •      22 PCS      •      1 SET',26,green,True);txt(2370,2190,'示意图不可量裁     /     Use the full-scale PDF or DXF',25,gray,False,'rm')
    im.save(W/fname);shutil.copy(W/fname,R/fname)
# Illustrated workbench sequence.
im=Image.new('RGB',(2100,2020),cream);d=ImageDraw.Draw(im)
txt(72,77,'SproutPal    /    从裁片到入盆',56,ink,True);txt(2025,77,'SEWING NOTES     /     40',29,peach,True,'rm');txt(76,151,'先绣后缝，顺毛裁剪。图示为正面观察，全部尺寸单位为 mm。',29,gray)

def card(i,title,notes):
    x=68+((i-1)%3)*664;y=212+((i-1)//3)*575;d.rounded_rectangle((x,y,x+634,y+546),28,white,outline='#dfdfd4',width=2)
    txt(x+32,y+49,f'{i:02}',28,peach,True);txt(x+95,y+48,title,33,ink,True)
    for j,n in enumerate(notes):txt(x+32,y+389+42*j,n,24,gray)
    return x+317,y+221

def points(k,x,y,r):return np.array(D[k]['sew_poly'])*[r,-r]+[x,y]
def shape(k,x,y,r,c):
    path=points(k,x,y,r);d.polygon(list(map(tuple,path)),c,outline=ink,width=3);return path
pear='#cfe28c';clay='#df8862';van='#ffdea3';basil='#70ae74'
x,y=card(1,'转印并平绣',['先绣 A1 与 D1，底垫防缩衬，面铺水溶膜。','眼心距 36 ± 1。十字只转印，不打穿。','B1 / B3 绣叶脉，C1 / C3 绣脚趾。']);shape('A1',x-135,y,1.54,pear)
for i in [-1,1]:disk(x-135+i*27,y-19,6,8,brown);disk(x-135+i*42,y-6,9,5,'#ed9185')
d.arc((x-146,y-21,x-124,y-6),0,180,brown,3);arrow((x-20,y),(x+45,y));disk(x+145,y,82,82,clay);line([(x+145,y),(x+145,y+54)],green,5)
for i in range(7):disk(x+145+26*math.sin(i*math.tau/7),y-16+26*math.cos(i*math.tau/7),13,14,cream)
disk(x+145,y-16,15,15,van)
x,y=card(2,'合四瓣球茎',['相邻两片正面相对，先对顶点和腰线。','按 S1 至 S4 合围，S3 留 42 翻口。','翻出后分次填 38 g，藏针封口。'])
for i,k in enumerate(['A1','A2','A4','A3']):
    X=x-201+134*i;shape(k,X,y,1.43,pear);txt(X,y,k,25,ink,True,'mm')
    if i<3:txt(X+67,y-84,'S'+str(i+1),20,peach,True,'mm')
    if k=='A4':line(np.array(D[k]['turning_slot']['path'])*[1.43,-1.43]+[X,y],pink,8)
x,y=card(3,'叶片与短根脚',['两色叶片各配一对，沿弧缝，留平口。','叶基 22，脚口 24。翻出后少量塞棉。','叶背沿主脉抽短 4–6，回针锁住卷度。'])
for i,k in enumerate(['B1','B3','C1','C3']):
    X=x-201+134*i;r=2.7;Y=y+(95 if i<2 else 49);shape(k,X,Y,r,[basil,pear,van,van][i]);line(np.array(D[k]['turning_slot']['path'])*[r,-r]+[X,Y],pink,8)
    if i<2:dash([(X,Y-18),(X,Y-158)],green,4);arrow((X+28,Y-132),(X+28,Y-62),cream)
    txt(X,y+125,'22' if i<2 else '24',22,pink,True,'mm')
x,y=card(4,'固定叶基与脚口',['对准 A2 / A3 上下十字，开口缝份折入。','叶向两侧张开，脚尖朝前，双圈暗缝。','先疏缝试摆，检查眼位与脚底平齐。'])
for i in [-1,1]:
    disk(x+48*i,y+99,27,35,van,ink);disk(x+63*i,y-93,55,31,basil if i<0 else pear,ink);line([(x+12*i,y-66),(x+74*i,y-101)],green,4)
disk(x,y+13,115,94,pear,ink)
for i in [-1,1]:disk(x+39*i,y,8,11,brown);disk(x+58*i,y+19,13,7,'#f79380');arrow((x+i*188,y-100),(x+i*42,y-75),pink);arrow((x+i*188,y+105),(x+i*60,y+88),pink)
d.arc((x-16,y,x+16,y+23),0,180,brown,4)
x,y=card(5,'外盆定型',['D 反面先贴 J 硬衬，再疏缝 H 铺棉。','衬层距净线 2，缝份内不叠衬。','合 S9 后缝，按八等分对位装底 S10。'])
for j,(k,c) in enumerate([('D1',clay),('J1','#c9dbdf'),('H1','#f9ebc7')]):
    Y=y+88-j*67;shape(k,x-32,Y,1.15,c);txt(x+218,Y-10,k,25,ink,True)
x,y=card(6,'内杯与翻口',['合 S11。E2 后记号对后缝，再合 S12。','粉色弧段留 90。下弧按需剪减压口，','剪至距车线 2 即停，避开返口两端。'])
shape('E1',x-72,y,1.03,'#edd2ac');line(np.array(D['E1']['turning_slot']['path'])*[1.03,-1.03]+[x-72,y],pink,7);shape('E2',x+187,y,1.65,'#edd2ac');line(np.array(D['E2']['turning_slot']['path'])*[1.65,-1.65]+[x+187,y],pink,7);txt(x+188,y,'90',24,pink,True,'mm')
x,y=card(7,'做翻边和松紧套',['F、G 各自合短边，沿中线反面对折。','G 距折边 8 压线，留穿带口。穿 5 宽带，','裁 300，叠 12，回缝锁牢再封口。'])
for j,c in enumerate([clay,brown]):
    Y=y-91+j*113;d.rounded_rectangle((x-205,Y,x+228,Y+72),6,c);dash([(x-197,Y+18 if j==0 else Y+32),(x+219,Y+18 if j==0 else Y+32)],cream,4);txt(x-246,Y+32,'FG'[j],28,ink,True,'mm')
line([(x-190,y+38),(x+188,y+38),(x+265,y+90)],van,13);txt(x,y+125,'G    288  →  360',24,green,True,'mm')
x,y=card(8,'盆口一次合圈',['从外盆正面起依次叠 F、G、内杯正面。','毛边齐口，折边朝袋内，四等分固定。','距边 7 环缝，从 E 底翻出，再封底。'])
for j,(t,c) in enumerate([('E',van),('G',brown),('F',clay),('D','#bc5c39')]):
    Y=y-92+j*56;d.rounded_rectangle((x-136,Y,x+174,Y+30),12,c);txt(x-166,Y+14,t,23,ink,True,'mm')
    if j in (1,2):line([(x-121,Y+15),(x+174,Y+15)],white,3)
dash([(x+125,y-120),(x+125,y+131)],pink,5,14);txt(x+153,y-121,'7',23,pink,True,'mm');arrow((x+258,y),(x+190,y),green)
x,y=card(9,'入盆试配',['翻边向外，土口向内。先放脚再托住球茎。','入口无卡脚、取出能回弹。勿提叶片。','空盆仅装轻小干物，禁止盛水。'])
thumb=Image.open(O/'renders/lift.png').convert('RGB');thumb=ImageOps.fit(thumb,(448,280));mask=Image.new('L',thumb.size);ImageDraw.Draw(mask).rounded_rectangle((0,0,447,279),20,255);im.paste(thumb,(x-224,y-140),mask)
txt(75,1960,'首样按 100% 打印。量准标尺后再裁。',26,ink,True);txt(2020,1960,'SPROUTPAL   /   MIT    •    2026',24,peach,True,'rm');im.save(R/'sewing_steps.png');im.resize((1260,1212),Image.Resampling.LANCZOS).save(W/'steps.png')
