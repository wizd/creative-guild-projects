# MIT 2026 Creative Guild Contributors | Python 3 + Pillow + numpy
import os,sys,json,wave
from pathlib import Path
from PIL import Image
import numpy as np
src=Path(__file__).resolve().parent;sys.path.insert(0,str(src));import sand
out=src.parent;work=out.parent/'work';L=work/'layers';F=work/'frames';F.mkdir(exist_ok=True);hero=Image.open(out/'renders/hero.png').convert('RGB');draft='draft' in sys.argv
blank=np.asarray(Image.open(L/'0000.png').convert('RGB'),dtype='f');done=np.asarray(Image.open(L/'-001.png').convert('RGB'),dtype='f');x,y,w,h=json.load(open(L/'0000.json'));corners=json.load(open(L/'corners.json'))
M=[];b=[]
for (u,v),(X,Y) in zip(corners,[(-40,-40),(40,-40),(40,40),(-40,40)]):
    M.extend([[u,v,1,0,0,0,-X*u,-X*v],[0,0,0,u,v,1,-Y*u,-Y*v]]);b.extend([X,Y])
A=np.append(np.linalg.solve(M,b),1).reshape(3,3);yy,xx=np.mgrid[y:y+h,x:x+w];X,Y,Z=np.einsum('ij,jkl->ikl',A,np.array([xx,yy,np.ones_like(xx)]));X/=Z;Y/=Z;R=np.hypot(X,Y);angle=np.arctan2(Y,X);d,ts=sand.spiral(R,angle);ts=ts.astype('f');R=R.astype('f');smooth=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1));mask=Image.fromarray((255*smooth((46-R)/5)).astype('uint8'));sheet=Image.new('RGB',(1440,720));ix=0
for f in range(1,145):
    path=L/('%04d.png'%f)
    if not path.exists() and draft:continue
    u=sand.timecurve(f);draw=smooth((u-ts)*np.maximum(R,4)*sand.travel/3+.5)[:,:,None];patch=Image.fromarray((blank+(done-blank)*draw).astype('uint8'));im=hero.copy();im.paste(patch,(x,y),mask)
    x0,y0,w0,h0=json.load(open(path.with_suffix('.json')));motion=Image.open(path).convert('RGB');j,i=np.mgrid[:h0,:w0];alpha=smooth((1-np.hypot((i-100)/96,(j-87)/84))*2.65);im.paste(motion,(x0,y0),Image.fromarray((alpha*255).astype('uint8')))
    t=(f-1)/143;ease=smooth((t-.14)/.86);size=665+1495*(.11*smooth(t)+.89*ease**1.6);cx=1080;cy=673+137*ease;rect=(cx-size/2,cy-size*.375,cx+size/2,cy+size*.375)
    im=im.resize((1440,1080),Image.Resampling.LANCZOS,box=rect)
    if draft:
        sheet.paste(im.resize((360,270)),((ix%4)*360,(ix//4)*270));ix+=1
    else:im.save(F/('frame_%04d.png'%f),compress_level=2)
if draft:sheet.crop((0,0,1440,540)).save(work/'draft.jpg',quality=95)
# Original non-musical foley: fine, dry grains over a low mechanical rolling texture.
rate=48000;n=rate*6;rng=np.random.default_rng(60);tm=np.arange(n)/rate;ur=1-(1-np.minimum(tm/5.75,1))**1.48;rr=sand.r0+ur*sand.pitch*sand.turns;xx=rr*np.cos(sand.start+ur*sand.travel);vel=(rr/24)*(1-np.minimum(tm/5.75,1))**.48;gate=smooth(tm/.21)*smooth((5.9-tm)/.4);white=rng.normal(size=n)
def band(a,l,h):
    freq=np.fft.rfftfreq(n,1/rate);b=np.fft.irfft(np.fft.rfft(a)*np.exp(-(freq/h)**4)*(1-np.exp(-(freq/l)**4)));return b/b.std()
env=1+.21*band(rng.normal(size=n),4,22);coarse=band(white,120,540);fizz=band(white,1400,6100);bits=band((rng.random(n)<.031)*rng.normal(size=n),650,4400);sound=gate*(.018+.055*vel)*(.32*coarse+.33*fizz*env+.24*bits)+.0055*gate*band(white,55,153);pan=xx/74;data=np.column_stack((sound*np.sqrt(1-pan),sound*np.sqrt(1+pan)));data=.44*data/np.max(np.abs(data))
with wave.open(str(work/'grains.wav'),'wb') as a:a.setparams((2,2,rate,0,'NONE','NONE'));a.writeframes((data*32767).astype('<i2').tobytes())
