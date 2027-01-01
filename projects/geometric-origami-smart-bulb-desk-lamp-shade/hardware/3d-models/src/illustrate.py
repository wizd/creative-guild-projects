"""Typeset the product contact sheet and the exploded fold guide. MIT."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from printkit import *
from PIL import ImageColor, ImageFilter, ImageOps

def develop(name):
    im=Image.open(base/(name+'.png')).convert('RGB'); w,h=im.size
    hot=im.convert('L').point(lambda i:min(255,max(0,(i-140)*2.2)))
    soft=ImageOps.colorize(hot,'black','#ffb275');light=soft.filter(ImageFilter.GaussianBlur(w*.025));glow=soft.filter(ImageFilter.GaussianBlur(w*.09))
    a=np.array(im,dtype=np.float32);x=np.linspace(-.5,.5,w)[None,:];y=np.linspace(-.5,.5,h)[:,None];field=np.exp(-(x**2+(y+.2)**2)*5.5)
    a+=np.array(light)*.085+np.array(glow)*.105+field[:,:,None]*np.array([7,16,25])*(1.-a/255)**4
    a+=np.random.default_rng(114).normal(0,.60,(h,w,1));return Image.fromarray(np.clip(a,0,255).astype('uint8'))
night='#11232b';white='#faf8f2';muted='#50676c';brick='#a74528';teal='#186d69';gold='#feb983'
colors=['#408d88','#72b7a5','#e7b658','#ec8b57','#be5850','#b98763']
def txt(x,y,s,sz,col=night,b=True,anchor='lm'):
    f=font(sz,b,any(ord(c)>255 for c in s));d.text((x,y),s,fill=col,anchor=anchor,font=f)
def ln(ps,ink=night,w=3):d.line([tuple(np.round(q).astype(int)) for q in ps],fill=ink,width=w,joint='curve')
def poly(ps,ink,edge=None,w=2):
    q=[tuple(np.round(x).astype(int)) for x in ps];d.polygon(q,fill=ink)
    if edge:ln(q+[q[0]],edge,w)
def dot(x,y,r,c):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def dash(a,b,pat,c,w):
    a=np.array(a);b=np.array(b);u=unit(b-a);l=np.linalg.norm(b-a);i=0;t=0
    while t<l:
        if i%2==0:ln([a+t*u,a+min(t+pat[i],l)*u],c,w)
        t+=pat[i];i=(i+1)%len(pat)
def tint(col,v):return tuple(np.clip(np.array(ImageColor.getrgb(col))*v+np.array([12,10,8]),0,255).astype(int))
def panel(x,y,n,t,sub):
    txt(x,y,n,42,brick);txt(x+80,y,t,40);txt(x+80,y+52,sub,26,muted,False)
def preview():
    global d
    out=Image.new('RGB',(2400,1600),night);d=ImageDraw.Draw(out)
    im=develop('hero');im.save('thumbnail.png');out.paste(ImageOps.fit(im,(1480,1310)),(0,192))
    for i,name in enumerate(['crown','side']):out.paste(ImageOps.fit(develop(name),(885,642)),(1515,192+668*i))
    txt(65,97,'OrigamiGlow',85,white);txt(660,105,'折光  /  螺旋菱面纸灯罩',38,gold,False);txt(2336,85,'CREATIVE GUILD     /     PAPERCRAFT     114',31,gold,True,'rm');txt(2336,136,'Ø185 × 235 mm      •      12 sectors      •      5 bands',29,white,False,'rm')
    for x,y,s in [(55,1450,'01   /   正面    THREE-QUARTER'),(1560,786,'02   /   顶部开口    OPEN CROWN'),(1560,1450,'03   /   走线缺口    CABLE EXIT')]:txt(x,y,s,26,white)
    txt(65,1551,'灯光为渲染示意，实际颜色随纸张和光源变化。',28,white,False);txt(2338,1551,'LOW-HEAT LED ONLY     /     ≤9 W BULB   OR   5 V USB',29,gold,True,'rm');out.save('preview_sheet.png')

def project(pt3,center,scale,az=-67,elev=12):
    a,b=radians(az),radians(elev);x,y,z=pt3;h=x*cos(a)+y*sin(a)
    return np.array(center)+scale*np.array([-x*sin(a)+y*cos(a),h*sin(b)-z*cos(b)])
def band(k,x,y,scale,el=12,az=-67):
    mid=(Z[k]+Z[k+1])/2 if k>=0 else 10
    cam=pt(cos(radians(el)),az,sin(radians(el)));shapes=[]
    for i in range(N):
        for j,t in enumerate(cell(k,i)):
            v=norm(t)@cam;face=[project(q-[0,0,mid],(x,y),scale,az,el) for q in t]
            bright=(.9 if j==0 else 1.12) if k>=0 else .92
            color=tint(colors[k],(bright*(.72+.27*v) if v>0 else .47))
            shapes.append((v>0,np.mean(t,axis=0)@cam,face,color))
    for _,__,points,c in sorted(shapes,key=lambda r:r[:2]):poly(points,c,white,2 if k>=0 else 1)
    if k==-1:
        for i in range(12):
            if cam@pt(1,30*i)<0:continue
            contour=[vert(-1,i)]
            if i==0:contour.extend([np.array([D,u,z]) for u,z in [(-7,0),(-7,8),(7,8),(7,0)]])
            contour.extend([vert(-1,i+1),vert(0,i+1),vert(0,i)])
            poly([project(q-[0,0,10],(x,y),scale,az,el) for q in contour],tint(colors[-1],.68+.31*cam@pt(1,30*i)),white,2)
        notch=[project((D,u,z-10),(x,y),scale,az,el) for u,z in [(-7,0),(-7,8),(7,8),(7,0)]]
        poly(notch,night);ln([notch[0],(notch[0][0]+18,notch[0][1]+21),(notch[0][0]+120,notch[0][1]+21)],brick,5)

def deckshape(shape,x,y,scale,col):
    for i in [5,0]:
        for j,path in enumerate([shape.exterior,*shape.interiors]):
            pts=[project((a,b,0),(x,y+i),scale,-32,26) for a,b in path.coords];poly(pts,white if j else (col if not i else muted),night if not i else None,2)

def guide():
    global d
    arrange();out=Image.new('RGB',(2400,2490),white);d=ImageDraw.Draw(out)
    txt(82,98,'OrigamiGlow',83);txt(662,107,'折叠与组装',54,teal);txt(2315,83,'ASSEMBLY     /     114',36,brick,True,'rm');txt(2315,139,'A4   •   100%    /    8 sheets    /    28 parts',30,muted,False,'rm');ln([(80,194),(2320,194)],night,4)
    panel(82,265,'01','先压痕，再剪下','Score before cutting   /   P1');panel(1230,265,'02','四片围成一圈','Close each band   /   P1 → P2 → P3 → P4')
    p=parts[0];a,b,c,h=p.poly.bounds
    def loc(q,origin=(a,h)):return (np.array(q)-origin)*[5.6,-5.6]+[136,388]
    for j,face in enumerate(p.faces+p.tabs):poly([loc(q) for q in face.exterior.coords],('#d2ebe4' if j%2 else '#aad7cb') if j<6 else '#f4d9b9')
    for a,b,s in p.lines:
        if s=='C':ln([loc(a),loc(b)],night,3)
        else:dash(loc(a),loc(b),[13,7] if s=='M' else [16,6,3,6],teal if s=='M' else brick,4)
    for q,n,u,dp in p.labels:txt(*loc(q),str(n),18,night,True,'mm')
    for x,col,s,pat in [(84,night,'剪开  CUT',[99]),(389,teal,'山折  M',[16,6]),(706,brick,'谷折  V',[16,6,3,6])]:
        dash((x,799),(x+78,799),pat,col,4);txt(x+95,799,s,30,col)
    txt(84,861,'印刷面朝外。山折凸向自己，谷折向里凹。',32);txt(84,912,'先在背面写下片号，保留全部浅色舌片。',30,muted,False)
    band(0,1585,555,3.75,17,-40)
    txt(1964,456,'49    P1 → P2',34,teal);txt(1964,523,'50    P2 → P3',34,teal);txt(1964,590,'51    P3 → P4',34,teal);txt(1964,657,'52    P4 → P1',34,teal)
    txt(1230,807,'把右舌片粘在下一片同号边的背面。',32);txt(1230,861,'前五页每页一圈，按 1–48 对号向上叠。',30,muted,False);txt(1230,913,'顶圈上沿保持敞开，切勿另加封盖。',30,brick)
    ln([(80,979),(2320,979)],night,3)
    panel(82,1055,'03','依次叠合五圈','Stack from the bottom   /   Match 1–48');panel(1230,1055,'04','加厚底座与走线','Laminate the base   /   Align the cable path')
    for i,k in enumerate([4,3,2,1,0]):
        yy=1285+i*207;band(k,435,yy,3.07,6)
        dot(806,yy-13,14,colors[k]);txt(838,yy-14,'P%d – P%d'%(k*4+1,k*4+4),36)
        txt(838,yy+34,['F01–F12  →  P26','1–12  ↔  下圈','13–24  ↔  下圈','25–36  ↔  下圈','37–48  ↔  下圈'][k],27,muted,False)
    for y in [1388,1595,1802,2009]:
        ln([(118,y+22),(118,y-18)],teal,4);poly([(104,y-11),(118,y-29),(132,y-11)],teal)
    bx=1495
    for shape,cy,c in [(ring,1255,'#edb15e'),(deck,1430,'#f0c894'),(deck,1610,'#d7a578'),(foot,1980,'#e4c39d')]:deckshape(shape,bx,cy,2.8,c)
    band(-1,bx,1794,2.8,20,-32)
    for cy,s,t in [(1255,'P27 + P28    /    USB','夹 2 mm 芯板，缺口朝线孔'),(1430,'P26    /    F01–F12','印面朝上，承接灯罩底舌'),(1610,'P25    /    T01–T12','与 P26 叠粘，双孔对齐'),(1794,'P21 – P23    /    69–71','上下舌内折，缺口留在后方'),(1980,'P24    /    B1a – B12','B1a、B1b 分居线槽两侧')]:
        ln([(1712,cy),(1772,cy)],muted,2);dot(1712,cy,5,muted);txt(1796,cy-18,s,32);txt(1796,cy+32,t,28,muted,False)
    txt(1230,2122,'先穿线再合罩。用可移胶点固定 F 舌，留出检修口。',29,teal);txt(1230,2175,'Ø40 仅给独立灯座让位，纸件不能承重或绝缘。',29,muted,False)
    d.rectangle((0,2260,2400,2490),fill=night);txt(84,2331,'仅限低热 LED 灯泡 ≤9 W 或 5 V USB LED。严禁白炽灯、卤素灯和明火。',38,gold);txt(84,2406,'成人断电安装，光源与纸张留空。保持通风，异常发热立即断电，离人关灯。',32,white,False);txt(2315,2407,'LED ONLY',37,gold,True,'rm');out.save('assembly_guide.png')
if __name__=='__main__':preview();guide()
