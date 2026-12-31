"""A small deterministic ink landscape, 'Evening ferry'. No external imagery."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

out=Path(sys.argv[1]); rng=np.random.default_rng(610)
W,H=2000,1200
Y,X=np.mgrid[0:H,0:W].astype('f'); X/=W;Y/=H

def field(n,m):
    return np.array(Image.fromarray(rng.normal(size=(m,n)).astype('f')).resize((W,H),Image.Resampling.BICUBIC))

fibres=field(W,H); wash=sum(field(8*i,5*i)/i**.55 for i in (1,2,4,8,16,32,64,128))
striations=field(380,20)+field(130,9)+field(900,40)*.4
cloud=field(4,20)+field(5,44)*.4
paper=np.array([244.,233.,204.],dtype='f')+(wash*2+fibres*3+cloud*2)[:,:,None]
img=paper.copy()

def glaze(col,alpha):
    alpha=np.clip(alpha,0,1)[:,:,None]; img[:]=img*(1-alpha)+alpha*np.asarray(col,dtype='f')

sun=((X-.69)**2+((Y-.279)*.60)**2)**.5
glaze([212,60,30],(sun<.084+fibres*.00018)*(.93+wash*.024+fibres*.027))

def ridge(points,col,alpha,fade,noise,edge=0):
    xp,yp=np.array(points).T; profile=np.interp(X[0],xp,yp)
    for n in (10,20,40,80,160,320,640,1280,2000):
        profile+=np.interp(X[0],np.linspace(0,1,n),rng.normal(size=n))*noise*(10/n)**.69
    y=Y-profile.astype('f')[None,:]+wash*.003+striations*.003*noise/.02
    ink=np.clip(1-y/fade,0,1)**1.55
    pigment=np.clip(.94+.12*wash+.055*striations+.05*cloud+.06*fibres,0,1.12)
    glaze(col,alpha*np.clip(y*750,0,1)*(ink*pigment+edge*np.exp(-np.maximum(y,0)*110)))

ridge([(0,.29),(.14,.38),(.21,.31),(.33,.40),(.43,.24),(.48,.32),(.51,.276),(.61,.415),(.7,.384),(.85,.31),(1,.225)],[92,128,138],.36,.38,.021)
ridge([(0,.21),(.09,.26),(.135,.18),(.2,.35),(.26,.275),(.38,.47),(.46,.40),(.52,.48),(.6,.425),(.69,.48),(.78,.32),(.822,.37),(.908,.195),(1,.30)],[47,102,115],.53,.36,.025,.05)
ridge([(0,.16),(.063,.30),(.123,.32),(.24,.51),(.31,.45),(.4,.58),(.63,.64),(.75,.56),(.825,.455),(.86,.491),(.965,.315),(1,.327)],[28,79,93],.74,.28,.018,.045)
ridge([(0,.41),(.1,.52),(.14,.5),(.31,.68),(.58,.71),(.68,.63),(.785,.56),(.87,.539),(1,.396)],[19,64,76],.85,.22,.012)
glaze([243,228,196],np.clip((Y-.635)*14,0,1)*.87)
glaze([67,127,135],np.clip((Y-.705)*2.4,0,.7)*(.45+.09*cloud+.035*wash))
base=Image.fromarray(img.clip(0,255).astype('uint8')); d=ImageDraw.Draw(base,'RGBA')
for j in range(2350):
    x=rng.uniform(0,W); y=rng.uniform(838,H); k=(y-820)/380
    if abs(x-W*.69)<rng.exponential(80)*(k+.35): col=(218,84,37,int(rng.integers(25,106)))
    else: col=(*[(48,98,106),(255,244,219)][int(rng.integers(2))],int(rng.integers(9,66)))
    d.line([x,y,x+rng.exponential(52)*(k+.1),y+rng.random()*1.3],col,1+int(k*3*rng.random()))

# A broken line of evergreens, ink pools and dry-brush tips.
def tree(x,y,h,c):
    tilt=rng.normal()*.07*h
    d.line((x,y,x+tilt,y-h),c,max(1,int(h/55)))
    for j in range(int(h*.37)+4):
        t=rng.uniform(.05,.94); start=x+tilt*(1-t); z=y-h+t*h
        length=h*(.09+.16*t)*rng.uniform(.25,1)*rng.choice([-1,1]); drop=abs(length)*.39
        d.line((start,z,start+length,z+drop),c,max(1,int(h/95)))
        for i in range(int(h*.04)+1):
            r=rng.random(); px=start+r*length; pz=z+drop*r
            a=rng.uniform(.012,.046)*h
            d.line((px,pz,px+length*.14,pz-a),c,max(1,int(a*.64)))

def shore(xs,ys,baseheight,c,count,size):
    xx=np.arange(xs[0],xs[-1]+1); yy=np.interp(xx,xs,ys)
    for n in [15,35,90,200]: yy+=np.interp(xx,np.linspace(xx[0],xx[-1],n),rng.normal(size=n))*size*1.3/n
    d.polygon([*zip(xx,yy),(xx[-1],baseheight),(xx[0],baseheight)],c)
    for _ in range(count):
        i=rng.integers(len(yy)); scale=min(1,max(.08,(baseheight-yy[i])/size))
        tree(xx[i],yy[i]+3,rng.uniform(.12,1)*scale*size,c)
    for j in range(count*2):
        i=rng.integers(len(yy)); x=xx[i]; y=rng.uniform(yy[i],max(yy[i]+1,baseheight))
        d.line((x,y,x+rng.normal()*5,y+5), (219,212,180,int(rng.uniform(5,31))),int(rng.integers(1,4)))
    for j in range(70):
        x=rng.uniform(xx[0],xx[-1]); y=baseheight+rng.exponential(8)
        d.line((x,y,x+rng.normal()*68,y),(*c,80),int(rng.integers(1,4)))

shore([1390,1510,1590,1730,1810,1920,2000],[846,833,816,781,796,728,702],850,(62,103,105),200,46)
shore([0,175,255,332,485,544,670,843],[697,760,794,778,855,838,891,917],921,(34,68,77),270,76)
shore([1600,1720,1840,2000],[1050,1030,983,875],1056,(30,62,68),150,82)
shore([0,115,211,284,432,583,751],[903,889,1009,1027,1052,1141,1200],1204,(17,43,51),130,105)
for x,y,h in [(43,935,355),(164,982,260),(247,1034,182),(376,1068,134),(1905,960,174),(1977,948,254)]: tree(x,y,h,(17,43,51))
# Lone skiff and rower.
ink=(29,48,51); x=1150; y=956
d.polygon([(x-85,y-12),(x-57,y-4),(x+57,y-4),(x+91,y-19),(x+66,y+4),(x-54,y+7)],ink)
d.line((x-16,y-6,x-12,y-31,x-2,y-38),ink,7);d.ellipse((x-9,y-48,x+1,y-36),ink)
d.polygon([(x-23,y-42),(x-4,y-56),(x+14,y-43)],(165,65,34));d.line((x-7,y-31,x+10,y-23,x+17,y-27),ink,4)
d.line((x-5,y-47,x+58,y+14),ink,3)
for i in range(60):
    u=x+rng.normal()*33; v=y+10+rng.exponential(14);d.line((u,v,u+rng.uniform(-28,28),v),(*ink,95),2)
for x,y,r in [(865,296,19),(917,276,26),(1000,226,14),(936,341,11),(1030,255,12),(795,333,10),(1091,221,8)]:
    d.line([(x-r,y-r*.37),(x-r*.35,y-r*.29),(x,y),(x+r*.36,y-r*.55),(x+r,y-r*.69)],ink,max(2,int(r*.145)))
art=np.array(base).astype('f'); art+=((fibres*3.2+wash*1.6)[:,:,None]); art=Image.fromarray(art.clip(0,255).astype('uint8'))
art.save(out/'evening-ferry.png')
# An optional 800 x 480 preview asset quantized to six pigments with error diffusion.
pal=Image.new('P',(1,1)); pal.putpalette([v for rgb in [(20,29,33),(246,239,217),(195,42,26),(224,181,34),(31,69,143),(35,114,74)] for v in rgb])
art.resize((800,480),Image.Resampling.LANCZOS).quantize(palette=pal,dither=Image.Dither.FLOYDSTEINBERG).save(out/'six-ink.png')
