# Continuation of pattern.py. Uses the same drawing primitives and units.
def wrap(i,x,y,n,s,h,center,top,c,pair,label,cap=False):
    start(i,x,y,label,x,y-11 if cap==False else y-s-5);r=s/(2*math.tan(pi/n));cx,cy=center
    for j in range(n):
        a=j*2*pi/n;u=A([cos(a),sin(a),0]);o=A([cx+r*sin(a),cy-r*cos(a),top])-s/2*u
        panel(j*s,0,s,h,o,u,dn,c)
        if j:fold((j*s,0),(j*s,h))
        if i==11:
            rect(j*s,0,s,h,['#dc2722','#fa4930','#bd2117'][j%3],ink,.16)
            for k in range(1,9):line([(s*j,h*k/9),(s*(j+1),h*k/9)],'#93201c',.18)
            dot(s*j+s/2,h/2,3.65,'#ffe4aa');text(s*j+s/2,h/2-.4,'茶',5,ink,'mm',True)
            for sign in [-1,1]:
                starty=0 if sign==-1 else h;l=hypot(4,2*sqrt(3));mid=s*j+s/2;yy=starty+sign*l
                p=[(mid-s/2,starty),(mid+s/2,starty),(mid+3,yy),(mid-3,yy)]
                v=A([-sin(a)*2*sqrt(3)/l,cos(a)*2*sqrt(3)/l,-sign*4/l]);face(p,o+[0,0,-starty]-j*s*u-sign*starty*v,u,sign*v,red)
                line([(mid-2.95,yy-sign*.72),(mid+2.95,yy-sign*.72)],ink,1.45);fold(*p[:2]);
                if j:cut((mid-s/2,starty),(mid-3,yy));cut((mid-s/2,starty),(mid-s+3,yy))
                if sign==-1 and j in (0,3):cut((mid-.85,-3),(mid+.85,-3))
        if i==16:
            rect(j*s+.8,1,s-1.6,h-2,'#a89e8c','#574e4e',.3);diamond(j*s+s/2,h/2,2.6,'#706962')
            tab(38+j,(j*s,0),((j+1)*s,0),3.7,trim=1);tab(42+j,((j+1)*s,h),(j*s,h),3.7,trim=1)
        if i==18:window(j*s+3,3,s-6,h-6,2,2)
        if i==18:tab(46+j,(j*s,0),((j+1)*s,0),4.4)
    tab(pair,(n*s,0),(n*s,h),4.4);mark(pair,2.3,h-.0-2.2)
    if cap:
        panel(0,h,s,s,[cx-s/2,cy-s/2,top-h],ex,[0,1,0],c);fold((0,h),(s,h))
        for j,(a,b,xx,yy) in enumerate([((s,h),(s,h+s),1.5*s,h-2.3),((s,h+s),(0,h+s),2.5*s,h-2.3),((0,h+s),(0,h),3.5*s,h-2.3)]):
            tab(54+j,a,b,3.8);mark(54+j,xx,yy)
        for j,(xx,yy) in enumerate([(0,-2.5),(2.5,0),(0,2.5),(-2.5,0)]):mark(38+j,s/2+xx*1.4,h+s/2+yy*1.4)
def small():
    start(10,26,40,'蓝染暖帘  /  Noren',26,28)
    panel(0,0,38,32,[-19,-36,74.8],ex,dn,navy);tab(31,(0,0),(38,0),4.35)
    rect(.7,1.1,36.6,.5,cream);rect(.7,30.3,36.6,.5,cream)
    for x in [4,34]:
        for y in [10,17.5,25]:diamond(x,y,2,gold);diamond(x,y,1.2,navy)
    dot(19,18.2,10.4,navy,cream);text(19,17.2,'茶',16,cream,'mm',True)
    for x in [7.4,30.6]:cut((x,32),(x,2.5))
    wrap(11,98,41,6,10,17,(-31,-34),60,red,36,'吊灯  /  Pendant')
    note(24,77,'31  帘舌贴瓦檐底。36  红灯围合，收拢两端，顶端两孔对穿棉线。')
    note(24,83,'Glue P10 under P9. Close P11, taper both ends and thread the two opposite slits.')
    wrap(16,26,110,4,9,19,(-60,-46),35,'#857e75',37,'石柱  /  Post')
    base(17,106,109,16,20,20,8,'#b2aa9b',57,98,95,'石脚  /  Plinth')
    for j,(x,y) in enumerate([(10,12.5),(12.5,10),(10,7.5),(7.5,10)]):mark(42+j,x,y)
    wrap(18,26,166,4,16,16,(-60,-46),51,'#91897d',50,'灯室  /  Light box',True)
    start(19,138,170,'笠顶  /  Cap',115,141);l=hypot(14,10);angle=2*math.asin(14/hypot(l,14));r=hypot(l,14)
    # Four true triangles fanned around their common apex.
    for j in range(4):
        a=(j-2)*angle;b=a+angle;u=A([cos(j*pi/2),sin(j*pi/2),0]);v=A([sin(j*pi/2)*14,-cos(j*pi/2)*14,-10])/l
        q=A([sin(a),-cos(a)])*r;t=A([sin(b),-cos(b)])*r;mid=(a+b)/2
        face([(0,0),tuple(q),tuple(t)],[-60,-46,56.714285714],u*cos(mid)+v*sin(mid),u*sin(mid)-v*cos(mid),['#50525a','#706e6a','#89867b','#69645d'][j]);line([q*.9,t*.9],gold,.45)
        if j:fold((0,0),q)
        if j==0:tab(53,q*.32,q,3.8,trim=1.7)
        if j==3:mark(53,*(t*.55+q*.14))
        mark(46+j,*((q+t)*.224))
    note(24,214,'先粘 P17，再接 P16。把 P18 底板的编号转抄到背面，贴石柱上端。')
    note(24,221,'Attach P16 to P17. Copy 38–41 to the underside of P18 before closing the box.')
    note(24,230,'P19 先粘 53，四斜面内侧对准 46–49。石灯只作装饰。')
    note(24,237,'Close seam 53. Fit the four sloping faces over tabs 46–49. The stone lantern is decorative.')
    note(24,253,'安全提示    仅用低温电池 LED 茶蜡，勿用真蜡烛。电池由成人保管。',3.35)
    note(24,261,'Battery LED only. No flames. Adults handle batteries, blade cuts and small parts.',3.2)
    note(24,276,'P1 → P2 → P3–4    /    P5–8 → P9–11 → P12–15    /    P16–19 → P20–21',3.7)
def tree(i,x):
    start(i,x,114,'枫树 A  /  Maple A' if i==20 else '枫树 B  /  Maple B',x-32,30)
    # Two layers turn at the flat crown, all branches are joined to the trunk.
    w=.78 if i==20 else .55
    p=[(-4,60),(-3,52),(-14,43),(-23,45),(-21,41),(-31,40),(-28,35),(-34,32),(-28,27),(-30,23),(-22,21),(-26,14),(-17,15),(-19,9),(-11,10),(-10,4),(-5,6),(-4,0),(4,0),(8,7),(14,4),(14,11),(23,10),(20,16),(30,17),(25,23),(34,27),(30,31),(34,36),(25,37),(27,42),(18,41),(15,45),(10,43),(3,52),(4,60)]
    p=[(x*w if y<50 else x,y) for x,y in p];u=A(ex if i==20 else [0,1,0]); origin=A([48,-45,68]);f=A([0,1,0]) if i==20 else A([-1,0,0]);
    for sign in [1,-1]:
        pp=[(x,sign*y) for x,y in p];face(pp,origin+(0 if sign==1 else .25)*f,u,[0,0,-sign],wood)
        poly([(x,sign*y) for x,y in p[3:32]]+[(0,39)],'#b6371f')
        for a,b in [(-19,31),(15,26),(1,18),(-10,36),(21,35)]:
            line([(0,sign*54),(a*w,sign*b)],ink,1.8)
        for a,b,r in [(0,13,11),(-12,22,11),(14,23,10),(-22,32,8),(0,28,10),(22,32,8),(-15,35,6),(11,36,7)]:
            for k in range(10 if not bw else 2):
                x1,y1=(a+rng.uniform(-.6,.6)*r)*w,b+rng.uniform(-.55,.55)*r;rr=rng.uniform(.36,.85)*r*w
                if Polygon(p).buffer(-rr).covers(__import__('shapely').Point(x1,y1)):maple(x1,sign*y1,rr,rng.choice([red,'#ffad36','#eb571b','#f78a1e','#931f23']),rng.random()*6)
        line([(-2,sign*59),(-1,sign*51),(3*w,sign*38)],light,.5)
    fold((-4,0),(4,0));tab(51 if i==20 else 52,(4,60) if i==20 else (0,60),(-4,60),7,True,.45)
    if i==20:
        for sign in [-1,1]:cut((0,0),(0,30*sign))
    else:
        for sign in [-1,1]:cut((0,60 if sign==1 else -60),(0,30*sign))
    note(x-32,212,'从树顶切到中点  /  Slot from top' if i==20 else '从树脚切到中点  /  Slot from base',2.9)
def trees():
    tree(20,60);tree(21,151)
    for i,x,wx,length in [(22,17.5,-39,116),(23,183,39,116),(24,106,0,49)]:
        y=61 if i!=24 else 88
        start(i,x,y,'撑脚',x-7.4,y-6)
        o=A([wx-2.5,(17 if i==24 else 0)+length/2,7.8]);v=A(south);down=A(dn)
        panel(0,0,5,length,o,ex,v,'#d8c7a4');panel(-7.5,0,7.5,length,o+down*7.5,-down,v,'#786654');panel(5,0,7.5,length,o+A(ex)*5,down,v,'#786654')
        fold((0,0),(0,length),True);fold((5,0),(5,length),True)
        for j,ch in enumerate('背面上胶'):text(2.5,length/2-6+j*4,ch,2.8,ink)
    note(22,196,'P22–24  可选加固，折成倒 U 形。长条贴底盖两侧台底，短条贴底盖中央，勿跨切缝。',3.1)
    note(22,203,'Optional supports. Glue long channels beside the hatch and the short one under its centre.',2.95)
    note(23,227,'先沿树顶短虚线对折，背靠背粘牢。树脚不粘合，沿点划线外翻。')
    note(23,234,'Fold the crown line and glue the blank sides together. Keep each foot free.')
    note(23,244,'等胶干透再切槽，先试插。逐次修宽至双层纸厚，十字插入，脚贴 51 / 52。')
    note(23,251,'After drying, widen both slots to the doubled card thickness. Interlock and glue feet 51 / 52.')
    note(23,265,'成人负责刀刻和灯具。少儿可以先涂色、找编号，再协助压折。')
    note(23,272,'Adults cut slots and install the LED. Children can colour, match numbers and crease.')
