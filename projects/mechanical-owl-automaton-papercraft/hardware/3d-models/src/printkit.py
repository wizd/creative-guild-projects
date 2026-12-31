"""Print and texture plates share the same affine maps. No network or external assets."""
from pathlib import Path
import runpy
vars().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('layout.py'))).items() if not k.startswith('__')})
D=300/25.4; W,H=2480,3508
@functools.lru_cache(None)
def font(size,style='Sans-Bold'):
    src='/usr/share/fonts/truetype/liberation/Liberation'+style+'.ttf' if style!='cn' else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    return ImageFont.truetype(src,size,index=2 if style=='cn' else 0)
def pix(v):return (round(v[0]*D),round((297-v[1])*D))
def drawface(img,F,p,mono):
    q=F['local']; kind,i,*rest=F['art'];outer=F['xy']@p['rot']+p['off']; lower=A([min(outer[:,0]),297-max(outer[:,1])]); origin=np.floor(lower*D).astype(int)-3
    size=tuple(np.ceil(np.ptp(outer,axis=0)*D).astype(int)+8);base=F['base']; patch=Image.new('RGB',size,white if mono else base);d=ImageDraw.Draw(patch)
    m=F['mat']@p['rot']*[D,-D]; shift=(F['d']@p['rot']+p['off'])*[D,-D]+[0,297*D]-origin
    def xy(z):return tuple(np.rint(A(z)@m+shift).astype(int))
    def line(z,c=gold,w=.38):d.line([xy(v) for v in z],fill='#727272' if mono else c,width=max(2,round(D*(min(.18,w) if mono else w))),joint='curve')
    def shape(z,c,edge=None,w=.32):
        d.polygon([xy(v) for v in z],fill=white if mono else c)
        if edge or mono:line([*z,z[0]],edge or ink,w)
    def disc(x,y,r,c,edge=None,w=.35):
        a,b=xy([x,y]);R=round(r*D);d.ellipse((a-R,b-R,a+R,b+R),white if mono else c,outline='#6b6b6b' if mono else edge,width=max(2,round(D*(.16 if mono else w))))
    def bolt(x,y,r=1.05):
        disc(x,y,r*1.13,dark);disc(x,y,r*.83,gold);line([(x-r*.45,y-r*.3),(x+r*.45,y+r*.3)],rust,.26)
    def gear(x,y,r,n,c=gold,core=navy):
        def at(a,t):return [x+cos(a)*r*t,y+sin(a)*r*t]
        z=[at(tau*(k+v)/n,t) for k in range(n) for v,t in [(-.45,.83),(-.25,1),(.25,1),(.45,.83)]]
        shape(z,c,dark,.34);disc(x,y,r*.73,c,honey,.4);disc(x,y,r*.65,core,dark,.36)
        for k in range(6):
            a=k*pi/3;shape([at(a-.23,.18),at(a-.085,.69),at(a+.085,.69),at(a+.23,.18)],c)
        disc(x,y,.29*r,c,dark,.28);bolt(x,y,.165*r)
    def diamond(x,y,w,h,c):shape([(x-w,y),(x,y+h),(x+w,y),(x,y-h)],c)
    def feather(a,b,w,c,trim=gold):
        a=A(a);b=A(b);e=b-a;t=rot90(unit(e))*w
        shape([a,a+.22*e+t,a+.63*e+.8*t,b,a+.63*e-.8*t,a+.22*e-t],c,dark,.42)
        shape([a+.16*e,a+.54*e+t*.63,b,a+.54*e-.28*t],teal if c in (navy,blue) else blue)
        line([a+.19*e,a+.80*e],trim,.46);line([a+.53*e+.65*t,a+.73*e,a+.53*e-.65*t],trim,.54)
    def ringlines(x,y,r,n,c,length,phase=0):
        for j in range(n):
            a=phase+tau*j/n;u=A([cos(a),sin(a)]);line([A([x,y])+u*r,A([x,y])+u*(r+length*(1.4 if j%5==0 else 1))],c,.39)
    def trim(c=gold):
        inset=Polygon(q).buffer(-1.35,join_style='mitre');
        if not inset.is_empty:line(list(inset.exterior.coords),c,.38)
    x0,y0=q.min(axis=0);x1,y1=q.max(axis=0);cx,cy=(q.min(axis=0)+q.max(axis=0))/2;w=x1-x0;h=y1-y0
    if kind=='lens':
        x=i*24;y=174
        for r,c in [(21.6,rust),(20.75,honey),(20.15,gold),(18.45,copper),(17.9,dark),(17.25,honey),(16.7,navy),(15.8,teal),(14.75,ice),(14.2,blue)]:disc(x,y,r,c)
        for a in np.arange(12)*pi/6+pi/12:bolt(x+19.37*cos(a),y+19.37*sin(a),.89)
        ringlines(x,y,12.05,48,ice,1.75)
        x-=1.15*i;y+=.25
        for r,c in [(12,dark),(11.45,gold),(10.2,rust),(9.6,'#f5a32d'),(8.4,honey),(7.9,dark)]:disc(x,y,r,c)
        ringlines(x,y,8.65,30,rust,1.31);disc(x-2.95,y+3.6,2.65,white);disc(x+3.9,y-2.3,1.14,ice);disc(x+.5,y+5.2,.77,white)
    elif kind=='rim':
        for y in (.5,h-.58):line([(0,y),(w,y)],honey,.9)
        bolt(cx,cy,1.25)
    elif kind=='ear':
        def Z(seq):return [(a*i,b) for a,b in seq]
        shape(Z([(5,186),(16,197),(40,206),(59,220),(39,201),(16,191)]),gold)
        shape(Z([(5,186),(31,197),(55,204),(42,194),(17,186)]),blue)
        line(Z([(9,187),(23,191),(48,198),(61,205)]),ice,.84);line(Z([(19,196),(40,204),(54,214)]),honey,.73)
        for x,y in [(19,191),(32,196),(45,201)]:bolt(i*x,y,1.32)
    elif kind=='plumes':
        layer=rest[0]; tips=[[(102,67),(91,52),(75,38),(51,32)],[(91,88),(79,75),(62,65),(42,60)]][layer]
        for j,(x,y) in enumerate(tips):
            start=[i*(58-8*j),112-j*4];feather(start,[x*i,y],10.3 if not layer else 8.7,[navy,blue,teal,navy][j],gold if j in (0,2) else ice)
        def Z(seq):return [(a*i,b) for a,b in seq]
        shape(Z([(26,111),(36,125-layer*2),(54,121),(73,110),(62,109),(59,102),(43,99),(37,92),(26,94)]),copper if layer else teal,navy,.49)
        shape(Z([(26,111),(36,124-layer*2),(55,119),(72,110),(53,114),(46,107),(29,101)]),gold if layer else aqua)
        line(Z([(29,97),(38,96),(46,102),(58,105),(66,110)]),honey,.63)
        gear(40*i,110,10.65,12,navy if layer else gold,teal);bolt(40*i,110,2.45);bolt(54*i,111,1.53)
        for j in range(3):bolt(i*(29.5+j*4.2),99-j*.26,.8)
    elif kind=='root':
        for y in [97,103,109]:bolt(cx,y,1.6)
        line([(cx-3,95),(cx-3,111),(cx+3,111),(cx+3,95)],gold,.46)
    elif kind=='chest' and i in [0,4]:
        trim();x=w/2
        disc(x,19,18,dark,gold,.65);ringlines(x,19,15.4,36,copper,1.55)
        gear(x,19,14.6,16,gold,blue);disc(x,19,4.1,teal,honey,.58);diamond(x,19,2.35,3.26,ice)
        if not i:
            for u in [x-22,x+22]:
                shape([(u-4,20),(u+4,20),(u+4,38),(u-4,38)],navy,copper,.32);bolt(u,28,1.3)
                gear(u,10,6.5,9,copper,navy)
        else:
            for u in [x-20,x+20]:gear(u,27,7,10,copper,navy)
    elif kind in ['ruff','chin','skirt','crown','chest','mask']:
        if kind=='mask' and not i:
            for x in [24.8,72.8]:disc(x,22,20.3,blue,copper,.5);disc(x,22,16,navy,gold,.55)
            diamond(cx,6,6,8,gold);line([(cx-7,43),(cx,33),(cx+7,43)],gold,1.25)
        else:
            if not mono:shape([q[0],q[1],q[2]],(teal if base in (blue,navy) else blue))
            n=max(1,int(w/13));span=min(q[1][0]-q[0][0],q[2][0]-q[3][0]); x=(q[0][0]+q[1][0]+q[2][0]+q[3][0])/4
            for j in range(n):
                a=x+(j-(n-1)/2)*span/n; feather((a,h*.94),(a,h*.065),span/n*.47,[navy,teal,blue][(j+i)%3],gold if j%2==0 else ice)
            if kind in ['mask','chest'] and w>22:gear(x,h/2,min(13,w*.36),12,gold,blue)
            if kind in ['ruff','chin','crown']:line([q[3]*.14+q[0]*.86,q[2]*.14+q[1]*.86],gold,.86)
            if kind=='skirt' and not i:
                diamond(x,h*.52,10.4,16,gold);diamond(x,h*.52,9,14,navy);gear(x,h*.57,8.4,11,gold,teal);diamond(x,10,2.2,3.5,ice)
    elif kind=='wood':
        for j in range(max(2,round(h/2.3))):
            line([(k,h*(j+.5)/max(2,round(h/2.3))+.8*sin(k*.23+j)+.5*cos(j*k*.061)) for k in range(0,140,2)],['#482722','#de955b','#5a332b'][j%3],.32 if j%2 else .56)
        if i==6:
            for x in [24,98]:
                for r in [6,4,2]:line([(x+r*1.9*cos(a),7+r*.66*sin(a)) for a in np.linspace(0,6.3,42)],'#e79858',.43)
            for x in [53,85]:
                for dx in [-5.5,0,5.5]:
                    a=x+dx;shape([(a-2.65,h),(a+2.65,h),(a+2.2,7),(a,3-1.5*(dx==0)),(a-2.2,7)],gold,dark,.48);line([(a-1,13),(a-1,8)],honey,.82)
        if i==4:line([(43,1),(43,25.6),(95,25.6),(95,1),(43,1)],copper,.45)
    elif kind=='grain':
        for r in [1,3,5,7,9,11]:line([((r*1.38+sin(3*a))*cos(a),r*sin(a)) for a in np.linspace(0,6.3,55)],'#663429',.42)
        line([(-15,-6),(-9,-3),(-10,-1),(-4,1)],navy,.57)
    elif kind=='deck':
        trim();line(list(Polygon(q).buffer(-3.6,join_style='mitre').exterior.coords),copper,.53)
        if i==0:
            for x in (-56,56):
                for y in (-27,27):gear(x,y,9,12,copper,navy)
            for y in (-28,28):
                line([(-43,y),(43,y)],gold,.44)
                for x in range(-32,33,8):diamond(x,y,1.4,2.1,gold)
            line([(-69,-13.32),(69,-13.32),(69,13.32),(-69,13.32),(-69,-13.32)],aqua,.32)
    elif kind=='rail':
        trim();
        for x in (4,w-4):bolt(x,8,1.29)
        if w>50:
            for x in np.arange(10,w-8,4):line([(x,4),(x,6)],gold,.45)
            if w>90:
                for x in [19,w-19]:gear(x,8,5.8,9,gold,blue)
                for x in [cx-29,cx+29]:diamond(x,8,4,3,gold)
                if not mono:
                    tx=Image.new('RGBA',(520,100));dt=ImageDraw.Draw(tx);dt.text((260,50),'C L O C K W O R K   O W L',font=font(36,'Serif-Bold'),fill=honey,anchor='mm');tx=tx.rotate(90,expand=True);a,b=xy([cx,8.45]);patch.paste(tx,(a-tx.width//2,b-tx.height//2),tx)
    elif kind in ['washer','socket','pivot']:
        trim(copper);disc(0,0,14 if kind!='pivot' else 11.25,blue,honey,.58);ringlines(0,0,14.6,32,honey,1.25)
        if kind=='socket':line(oval((0,0),18.5,8,-5*pi/8)+[collar[0]],gold,.39)
    elif kind=='lid':
        trim();gear(0,0,17,18,gold,blue)
        for s in (-1,1):gear(23*s,7*s,9.5,12,copper,navy);gear(26*s,-8*s,7.5,10,gold,teal)
    elif kind=='key':
        for x in [45,59]:
            disc(x,44,8.55,gold,rust,.5);disc(x,44,6.45,copper,honey,.61);ringlines(x,44,6.85,16,rust,1.12)
        line([(49,18),(49,36),(55,36),(55,18)],honey,.9);bolt(52,32,2.32)
    elif kind=='brass':bolt(cx,cy,1.7)
    elif kind=='pin':line([(0,18),(w,18)],gold,.48)
    elif kind=='belly':trim()
    mask=Image.new('L',size,0);md=ImageDraw.Draw(mask);md.polygon([xy(t) for t in q],255)
    for hole in F['holes']:md.polygon([xy(t) for t in hole],0)
    img.paste(patch,tuple(origin),mask)

def paint(page,mono):
    img=Image.new('RGB',(W,H),white)
    for index,*_ in plan[page-1]:
        p=parts[index-1]
        for fi in p['faces']:drawface(img,faces[fi],p,mono)
    return img
if 'art' in sys.argv:
    for page in range(1,8):paint(page,False).resize((1488,2105),Image.Resampling.LANCZOS).save(work/f'art{page}.png')
    sys.exit(0)
