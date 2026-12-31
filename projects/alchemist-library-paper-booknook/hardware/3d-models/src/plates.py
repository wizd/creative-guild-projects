"""Preview and axonometric assembly plate, projected directly from the cut panels."""
from art import *
import shutil
C='#f8f2e3';D='#122d37';G='#99532d';M='#365c5c';B='#d8c9ac'
def board(h):
    im=Image.new('RGB',(2400,round(8*h)),C);return im,Pen(im,scale=8)
def title(d,name,sub,cn):
    d.text(10,9,'CREATIVE   GUILD      •      PAPER   THEATRE      /      043',3.2,G,'b','lm');d.text(290,9,sub,3.25,G,'b','rm');d.text(10,20,name,9,D,'s','lm');d.text(290,20,cn,5.2,M,'c','rm');d.l(10,28,290,28,B,.26)
def image(d,name,x,y,w,h):
    im=Image.open(W/(name+'.png')).convert('RGB');im=im.resize((round(w*8),round(h*8)),Image.Resampling.LANCZOS);d.img.paste(im,d.pt(x,y))
def preview():
    im,d=board(180);title(d,'Alchemist’s Library','110 × 160 × 195 mm    /    W × D × H','炼金术士古书房   ·   四层纸剧场')
    for i,(photo,x,w,label,caption) in enumerate([('front',10,76,'The sun gate','正视   /   迎光彩窗'),('side',90,98,'The celestial binding','侧视   /   书脊星盘'),('back',192,98,'Lantern access','后视   /   移开灯仓盖')]):
        image(d,photo,x,35,w,99);d.text(x,142,str(i+1).zfill(2),4,G,'b','lm');d.text(x+8,142,label,5.45,D,'s','lm');d.text(x+8,150,caption,3.7,M,'c','lm')
    d.l(10,159,290,159,B,.26);d.text(10,168,'P4     3 mm           P5     36 mm           P6     72 mm           P7     116 mm',3.6,D,'b','lm');d.text(290,168,'景深自前沿量起    /    Blender 3D render    •    Simulated light',3.5,M,'c','rm');im.save(O/'preview_sheet.png');shutil.copy(W/'hero.png',O/'thumbnail.png')

def guide():
    im,d=board(229);title(d,'Build the little library','ASSEMBLY    /    FRONT TO BACK','拼装图   ·   先试插，再上胶')
    colors=['#b65a40','#217970','#466296','#815980'];xs=[13,61,109,157]
    def badge(x,y,t,c):d.rect(x,y-3.1,x+11,y+3.1,c,None,r=1.55);d.text(x+5.5,y,t,3.75,white,'b')
    def proj(u,v,x,y):return x+.33*u,y+.356*v+.098*u
    def flat(poly,x,y,color,below=False):
        def draw(g,c):d.poly([proj(u,v,x,y) for u,v in list(g.coords)[:-1]],c,D,.27)
        draw(poly.exterior,color)
        for g in poly.interiors:draw(g,C)
    for i,(x,color,cn,en,pr) in enumerate(zip(xs,colors,['石门','书架','工作台','螺梯窗'],['Gate','Stacks','Desk','Window'],['05 · 06    /    07 · 08','09 · 10    /    11 · 12','13 · 14    /    15 · 16','17 · 18    /    19 · 20'])):
        n=4+i;y=51-i*3
        badge(x,y-9.4,'P%d'%n,color);d.text(x+13,y-9.4,'%d mm'%depths[i],3.75,D,'b','lm');p=parts[n-1]
        flat(p.net(),x+.75,y+.65,D);flat(p.net(),x,y,color)
        for a,b,k,num,cent in p.folds:d.line([proj(*a,x,y),proj(*b,x,y)],ivory,.34)
        if i==3:
            d.poly([proj(u,v,x,y) for u,v in list(window.exterior.coords)[:-1]],gold,D,.32);d.star(*proj(54,45,x,y),4.2,ivory,8,D)
            d.text(*proj(54,70,x,y),'P12',3.3,D,'b');d.line([proj(22,126,x,y),proj(83,104,x,y),proj(22,146,x,y),proj(83,170,x,y)],light,.6)
        if i==1:
            for v in [33,72,120,162]:
                for a in [2,91]:d.line([proj(a,v,x,y),proj(a+15,v,x,y)],ivory,.54)
        if i==2:
            d.rim(*proj(65,120,x,y),4,ivory,.45);d.line([proj(18,145,x,y),proj(90,145,x,y)],light,.5)
        if i==0:
            for u in [5,103]:d.line([proj(u,65,x,y),proj(u,171,x,y)],light,.5)
            d.star(*proj(54,10,x,y),2.55,light,8)
        if i<3:
            ax=x+38;ay=y+43;d.l(ax,ay,ax+7,ay-1.5,M,.47);d.poly([(ax+7,ay-1.5),(ax+4.6,ay-2.3),(ax+5.3,ay)],M,None)
        d.text(x+18,138,cn+'   /   '+en,3.6,D,'c');d.text(x+18,144,pr,3.35,color,'b')
    d.l(205,34,205,149,B,.32);d.text(213,37,'The shell',5.7,D,'s','lm');d.text(290,37,'箱体方向',3.6,M,'c','rm')
    def iso(x,y,z):return (227+.244*x+.135*y,129+.068*x-.09*y-.306*z)
    for z,num,c in [(0,'P1','#e5b372'),(195,'P8','#9bccba')]:
        d.poly([iso(x,y,z) for x,y in [(0,0),(110,0),(110,160),(0,160)]],c,D,.38)
        for j,v in enumerate(depths):
            for u in centers:d.line([iso(u-11,v,z),iso(u+11,v,z)],colors[j],.8)
        d.text(*iso(55,80,z),num,3.8,D,'b')
    for x,n,a in [(-47,'P2','P10'),(157,'P3','P11')]:
        p=[iso(x,y,z) for y,z in [(0,0),(160,0),(160,195),(0,195)]];d.poly(p,'#377177',D,.33);d.text(*iso(x,80,108),n,4.25,white,'b');d.text(*iso(x,80,88),'+ '+a,3.4,ivory,'b')
    d.text(253,47,'P9   /   REAR',3.25,G,'b');d.l(254,50,254,55,G,.32);d.text(242,143,'FRONT   /   门',3.3,D,'c')
    d.l(10,153,290,153,B,.3)
    steps=[('01','P1 + P8','开槽  /  Open slots','每板 8 槽，先切内孔。','Cut eight slots per plate.'),('02','P7 + P12','贴窗  /  Glaze','日轮朝前，贴在背面。','Sun faces the door.'),('03','P4 → P7','插景  /  Insert','先穿底，再套顶，向后折。','Base first, then ceiling.'),('04','P2 + P3','封边  /  Bind','谷折向内，外贴 P10、P11。','Fold in. Add outer covers.'),('05','P9','合盖  /  Light','低温灯串，电池盒留外。','3 V LED only. No flame.')]
    for i,(num,ids,cmd,zh,en) in enumerate(steps):
        x=10+56.7*i;d.text(x,163,num,5.3,G,'s','lm');d.text(x+9,163,ids,4.25,M,'b','lm');d.text(x,172,cmd,3.85,D,'c','lm');d.text(x,180,zh,3.22,D,'c','lm');d.text(x,186,en,3.42,M,'a','lm')
    d.rect(10,195,290,220,D,None,r=2);d.text(16,202,'SLOT KEY    /    槽号说明',3.45,light,'c','lm');d.text(16,212,'下舌 / 上舌     •     Bottom pair / top pair',3.5,white,'c','lm');d.text(115,202,'M   山折向背面     /     V   谷折向印面',3.35,light,'c','lm');d.text(115,212,'Fold away (M) or toward the print (V).',3.55,white,'a','lm');d.text(283,202,'P9   免胶，留出线口',3.46,light,'c','rm');d.text(283,212,'Keep hatch removable.',3.46,white,'a','rm');im.save(O/'assembly_guide.png')
if __name__=='__main__':preview();guide()
