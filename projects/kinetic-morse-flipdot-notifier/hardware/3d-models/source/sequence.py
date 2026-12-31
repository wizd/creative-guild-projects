# SPDX-License-Identifier: MIT. Locked framing permits reuse of the static areas of each Cycles shot.
import sys,json,wave,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
base=Path('work');p=base/sys.argv[1];dst=base/('rough' if sys.argv[1]=='workprint' else 'frames');dst.mkdir(exist_ok=True)
rects=json.loads((p/'rects.json').read_text());sheet=Image.new('RGB',(4*360,4*203));k=0
for f in range(1,121):
 if str(f) in rects:
  im=Image.open(p/f'{f:04}.png').convert('RGB');l,t,r,b=rects[str(f)];assert im.size==(r-l,b-t),(im.size,rects[str(f)])
  if f in [1,39]:canvas=im
  else:
   mask=Image.new('L',im.size);dr=ImageDraw.Draw(mask);dr.rectangle((4,4,r-l-4,b-t-4),fill=255);canvas.paste(im,(l,t),mask.filter(ImageFilter.GaussianBlur(1.65)))
 canvas.save(dst/f'frame_{f:04}.png',compress_level=2)
 if f in (1,4,6,14,22,24,30,38,39,54,64,76,84,96,104,120):sheet.paste(canvas.resize((360,203)),(k%4*360,k//4*203));k+=1
sheet.save(p/'sheet.jpg',quality=92)
# Sound design: short damped plastic impact, gear noise and a quiet CW sidetone.
sr=48000;rng=np.random.default_rng(57);sig=np.zeros((5*sr,2));pi=np.pi
def add(t,w,pan):
 i=round(t*sr);sig[i:i+len(w)]+=w[:,None]*np.sqrt([[1-pan,1+pan]])
def click(time,amp,pan,ratio):
 t=np.arange(6500)/sr;w=rng.normal(0,1,len(t))*.28*np.exp(-t*400)
 for f,a,tau in [(389,.35,.029),(810,.3,.015),(1750,.41,.009),(3110,.28,.012),(5350,.12,.007)]:w+=a*np.sin(2*pi*f*ratio*t)*np.exp(-t/tau)
 add(time,w*amp,pan)
for j,(start,s) in enumerate(zip([1,11,21,51,61,81,101],'..-.--.')):
 p=(j-3)*.10;a=(start-1)/24;d=(5 if s=='.' else 15)/24;t=np.arange(round(sr*d))/sr;env=np.minimum(1,np.minimum(t,d-t)/.008);add(a,env*(.105*np.sin(2*pi*690*t)+.012*np.sin(2*pi*1380*t)),0)
 t=np.arange(10000)/sr;add(a,.044*np.sin(2*pi*(265*t+2370*t*t-7400*t*t*t)+.12*np.sin(t*400))*np.sin(pi*t*4.8)**.75,p)
 click(a+.002,.2,p,1.15);click(a+.207,.58,p,1+rng.uniform(-.05,.05));click(a+.218,.19,p,.85)
 if s=='-':click(a+d,.14,p,1.33)
for offset,amt in [(883,.09),(1630,.055),(2539,.036),(4209,.022)]:sig[offset:]+=sig[:-offset,::-1]*amt
sig*=.81/np.max(abs(sig));print('peak',np.max(abs(sig)),'RMS',np.sqrt(np.mean(sig**2)))
with wave.open(str(base/'clicks.wav'),'wb') as w:w.setparams((2,2,sr,0,'NONE',''));w.writeframes((sig*32767).astype('<i2').tobytes())
