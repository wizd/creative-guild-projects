# MIT · deterministic surface maps, Python 3 + NumPy + Pillow
import numpy as np, random as R,math as M
from PIL import Image, ImageDraw,ImageFilter,ImageColor
from pathlib import Path
W=Path('work');W.mkdir(exist_ok=True);np.random.seed(43);R.seed(792)
def noise(w,h,size):return np.asarray(Image.fromarray(np.random.randn(h,w).astype('f')).resize(size,Image.Resampling.BICUBIC))
def grain():
    S=(2304,1280);y,x=np.indices(S[::-1],dtype='f');x/=S[0];y/=S[1]
    t=y*83+noise(4,11,S)*.62+noise(7,25,S)*.125+noise(9,110,S)*.057+.34*np.sin(6*x+5*y)+.034*noise(30,180,S)
    t+=3.0*np.exp(-((x-.34)/.24)**2-((y-.74)/.075)**2)+1.36*np.exp(-((x-.7)/.22)**2-((y-.26)/.045)**2)
    lines=(.5+.5*np.cos(t*6.28))**8
    q=noise(80,820,S);pore=np.maximum(0,q-.85)*(.2+lines)
    d=5*noise(4,27,S)+3.1*noise(9,94,S)+4*noise(15,460,S)+3.2*noise(75,930,S)-14*lines-17*pore+2.1*np.random.randn(*t.shape)+np.sin(t*6.28+2)*3.2
    rgb=np.stack([185+d*1.16,129+d*1.26,77+d*1.12],-1);Image.fromarray(rgb.clip(0,255).astype('uint8')).save(W/'ash.jpg',quality=96,subsampling=0)
grain()
# A lakeside walk • screen print in a 154:86 aperture
w,h=2156,1204;s=w/1540
im=Image.new('RGB',(w,h));D=ImageDraw.Draw(im)
def rgb(c):return ImageColor.getrgb('#'+c) if isinstance(c,str) else c
def mix(a,b,u):return tuple(int(j+(k-j)*u) for j,k in zip(rgb(a),rgb(b)))
def poly(p,c):D.polygon([(round(x*s),round(y*s)) for x,y in p],rgb(c))
def line(p,c,width=2):D.line([(round(x*s),round(y*s)) for x,y in p],rgb(c),max(1,round(width*s)),joint='curve')
def oval(x,y,a,b,c):D.ellipse(((x-a)*s,(y-b)*s,(x+a)*s,(y+b)*s),rgb(c))
def grad(a,b,y,z):
    for i in range(int(y*s),int(z*s)+1):D.line((0,i,w,i),mix(a,b,(i-y*s)/(z*s-y*s)))
def jitter(points,dev):
    p=points
    for _ in range(5):
        q=[]
        for a,b in zip(p,p[1:]):q.extend([a,((a[0]+b[0])/2,(a[1]+b[1])/2+R.uniform(-dev,dev))])
        p=q+p[-1:];dev*=.59
    return p
def hills(p,c,k=5):poly(jitter(p,k)+[(1600,900),(-20,900)],c)
grad('5098a5','f9dfb4',0,370);oval(954,206,91,91,'fff1bd')
for x,y,r in [(185,143,1.1),(1085,223,.7),(1471,114,1.1),(583,255,.44),(765,124,.38),(389,206,.45)]:
    for i in range(48):
        a=R.gauss(0,78)*r;b=max(5,57-abs(a)/3)*r*R.random();oval(x+a,y-b/2,18*r+R.random()*62*r,b*.66,'fff0d2')
    for j in range(9):oval(x+R.gauss(0,90)*r,y+R.random()*16,r*R.randrange(18,160),R.random()*2,'fff0d2')
for x,y,r in [(624,142,1),(681,119,.8),(715,147,.53),(591,176,.42)]:
    line([(x+u*r,y+v*r) for u,v in [(-22,-8),(-10,-6),(0,1),(7,-7),(17,-11)]],'253f43',3*r)
hills([(-5,320),(113,220),(250,307),(388,247),(470,291),(573,219),(643,252),(730,195),(840,298),(980,335),(1187,210),(1264,249),(1430,154),(1560,245)],'829b9a',13)
for x,y,a in [(730,195,1.2),(573,219,.8),(1430,154,1.35),(1187,210,.65)]:poly([(x+u*a,y+v*a) for u,v in [(0,0),(55,54),(19,36),(24,55),(-3,23),(-19,37),(-13,22),(-57,40)]],'ffe4c3')
hills([(-5,241),(170,305),(274,270),(490,333),(680,287),(901,366),(1040,349),(1195,288),(1335,325),(1430,272),(1560,265)],'50777a',9)
hills([(-5,292),(140,320),(231,300),(392,359),(462,340),(618,378),(800,403),(1000,377),(1180,349),(1400,311),(1550,269)],'305d63',6)
grad('78b8b3','20767e',399,650)
for i in range(780):
    x=R.uniform(0,1540);y=R.randint(400,618);oval(x,y,R.uniform(2,51),R.uniform(.2,1.5),R.choice(['9dcbc1','548f90','4d9597','b6d6c4']))
for i in range(160):oval(R.gauss(946,50),R.uniform(400,597),R.uniform(3,38),R.uniform(.2,1.9),'ffdf9f')
for x,y,r in [(821,469,.95),(655,435,.48),(886,445,.34)]:
    poly([(x-17*r,y),(x+15*r,y),(x+11*r,y+6*r),(x-11*r,y+6*r)],'773f32');poly([(x,y-44*r),(x,y-3*r),(x-16*r,y-3*r)],'fffae2');poly([(x+3*r,y-35*r),(x+4*r,y-3*r),(x+11*r,y-3*r)],'ffe9ad')
def pine(x,y,l,c):
    f=l*R.uniform(.085,.17);line([(x,y),(x,y-l)],'493b29',l*.028)
    for i in range(18):
        z=i/18;oval(x+R.uniform(-.2,.2)*f,y-l*.98+z*l*.82,f*(.18+z**.55*.7),l*.071,c)
poly(jitter([(-10,346),(200,395),(360,437),(576,471),(687,491)],4)+[(-10,507)],'244c47')
for i in range(90):
    x=R.uniform(0,620);pine(x,359+x*.209,R.uniform(16,81)*(1-x/720),'244c47')
hills([(-20,605),(426,591),(780,567),(982,511),(1112,462),(1378,384),(1550,342)],'a6ae64',5)
hills([(-20,665),(369,645),(671,610),(866,560),(1247,486),(1550,450)],'e7b95c',3)
for x,y,l in [(1400,438,226),(1452,430,154),(1341,452,136),(1130,492,126),(1088,500,84),(1023,521,74),(1532,420,286)]:pine(x,y,l,'1c4b45')
def cottage(x,y,k):
    def P(p,c):poly([(x+a*k,y+b*k) for a,b in p],c)
    P([(0,0),(0,-56),(33,-89),(62,-54),(62,0)],'ffe5b3');P([(62,0),(62,-55),(154,-55),(154,-6)],'da9964');P([(-6,-53),(31,-95),(41,-90),(4,-51)],'73382e');P([(30,-95),(127,-95),(163,-53),(60,-53)],'bb4926');P([(109,-88),(109,-111),(121,-111),(121,-86)],'f9ce91');P([(22,0),(22,-33),(36,-33),(36,0)],'354545');P([(26,-54),(26,-65),(33,-65),(33,-54)],'463c30')
    for a in (79,102,126):P([(a,-35),(a,-16),(a+9,-16),(a+9,-35)],'393c2d')
cottage(1210,456,.58);cottage(1144,491,1.04)
for i in range(40):
    x=R.uniform(1035,1550);oval(x,504-.127*(x-1035),R.uniform(8,49),R.uniform(4,21),R.choice(['435c36','476941','768240']))
hills([(-10,439),(166,464),(429,525),(576,589),(827,628),(1094,631),(1550,509)],'84913f',5)
hills([(-15,541),(210,552),(381,605),(602,655),(814,659),(1160,580),(1560,538)],'ca8e35',6)
for x,y,k in [(43,520,460),(122,532,321),(218,552,231),(262,553,177),(390,579,120)]:pine(x,y,k,'153f3c')
for i in range(4200):
    x=R.randrange(1540);y=R.randrange(545,860)
    if y>647-.000165*(x-780)**2:oval(x,y,R.random()*9,R.random()*2,R.choice(['e9b64d','f2cd76','8b782b','d87823']))
poly([(1134,501),(1041,536),(900,570),(845,584),(862,598),(950,615),(967,625),(930,647),(734,673),(630,707),(619,740),(755,860),(1142,860),(1001,819),(806,750),(798,726),(1043,649),(1033,611),(907,585),(1051,544)],'f2cc89')
for i in range(450):
    x=R.randint(633,1066);y=R.randrange(626,860);oval(x,y,R.uniform(.5,10),R.uniform(.5,1.8),R.choice(['d59455','ffd99b']))
# Three walkers with windblown coats and a dog
for x,y,k,coat,hair in [(753,705,1.09,'bf4826','412b24'),(849,701,1.2,'164757','2d302b'),(801,705,.68,'e89317','5e3926')]:
    def P(p,c):poly([(x+u*k,y+v*k) for u,v in p],c)
    def L(p,c,b):line([(x+u*k,y+v*k) for u,v in p],c,b*k)
    L([(0,0),(-59,21),(-73,24)],'ba753c',6)
    L([(-6,-45),(-4,-23),(-10,0)],'26343a',8);L([(7,-43),(4,-21),(13,-4)],'3d4241',8)
    L([(-12,0),(-4,0)],'382f28',5);L([(9,-4),(16,-4)],'382f28',5)
    P([(-10,-92),(9,-92),(18,-82),(16,-62),(22,-33),(-22,-34),(-14,-63),(-18,-81)],coat)
    for a in (-1,1):L([(a*13,-83),(a*20,-65),(a*(26 if k>.9 else 34),-58 if k>.9 else -86)],coat,9)
    oval(x,y-97*k,9*k,12*k,'b06f4d');oval(x,y-104*k,11*k,12*k,hair)
    if k<1.15:
        oval(x,y-107*k,21*k,4*k,'ffd384');oval(x,y-113*k,12*k,8*k,'e9a74b');L([(-10,-110),(11,-110)],'8d4827',3)
        if k>1:P([(-9,-105),(8,-105),(15,-86),(1,-80),(-13,-88)],hair)
    else:L([(-11,-89),(11,-89)],'fcba55',5)
oval(916,699,17,11,'823c22');oval(909,687,10,10,'924829');line([(928,698),(936,693),(938,686)],'854222',5)
for a in (905,923):line([(a,704),(a-3,718)],'643321',5)
for side in (0,1):
    for i in range(850):
        u=R.random();x=u*655 if not side else 1540-u*525;y=562+u*181+R.gauss(0,24);r=R.uniform(8,51);oval(x,y+r,r,r,R.choice(['354f30','546324','7d7b28','193f37']))
    for i in range(2600):
        u=R.random();x=u*686 if not side else 1540-u*572;y=R.uniform(572+u*169,945);k=(y-460)/290
        c=R.choice(['173f37','113a38','235442','455e2b','213e2d']);oval(x,y,17*k,19*k,c)
        a=R.uniform(-17,17);t=R.uniform(18,80)*k;line([(x,y),(x+a,y-t)],R.choice(['8c9c45','687335','bb8c30','35512a']),1.7*k)
        if R.random()<.4:
            j=R.uniform(1,7)*k;oval(x+a,y-t,j*1.3,j,R.choice(['ffefd1','f39b2a','ffd05e','ff7e36','ec4821','ffda63']));oval(x+a,y-t+j*.3,j*.38,j*.41,'a84d19')
arr=np.array(im).astype('f');texture=noise(370,230,im.size)*3.1+noise(110,67,im.size)*1.6+np.random.randn(h,w)*4.6;Image.fromarray(np.clip(arr+texture[:,:,None],0,255).astype('uint8')).save(W/'walk.png')
