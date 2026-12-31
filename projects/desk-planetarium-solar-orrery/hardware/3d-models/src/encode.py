# Synthetic mechanical foley. Four crank turns, 28 tooth contacts per turn.
from pathlib import Path
import numpy as np,wave,subprocess,math
D=Path(__file__).resolve().parent;out=D.parent;work=out.parent/'work';rate=48000;L=rate*6;rg=np.random.default_rng(47);t=np.arange(L)/rate
x=np.zeros(L)
for count,amp,mode in [(112,.55,0),(72,.18,1),(4,.9,2)]:
 for k in range(count):
  start=int(L*(.5-math.sin(math.asin(1-2*(k+.22)/count)/3))+rg.normal()*28);q=np.arange(4400)/rate
  tap=rg.normal(size=len(q))*np.exp(-q*710)
  for hz,g,tau in [(374,1.0,120),(1263,.48,182),(3430,.14,145),(5060,.09,65)]:
   tap+=np.sin(2*np.pi*hz*(1+.024*rg.normal())*[1,1.7,.52][mode]*q)*g*np.exp(-q*tau)
  tap*=amp*(.85+.20*rg.random()+.2*math.cos(2*math.pi*start*4/L))
  np.add.at(x,(np.arange(len(q))+start)%L,tap)
noise=rg.normal(size=L);x+=np.convolve(noise,np.ones(12)/12,'same')*.12*(.85+.3*np.cos(2*np.pi*4*t/6));x*=np.minimum(1,np.minimum(t,6-t)*8);x*=.60/np.max(abs(x))
with wave.open(str(work/'escapement.wav'),'wb') as f:f.setparams((1,2,rate,L,'NONE','NONE'));f.writeframes((x*32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','24','-start_number','1','-i',str(work/'frames'/'frame_%04d.png'),'-i',str(work/'escapement.wav'),'-c:v','libx264','-crf','16','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-t','6',str(out/'final.mp4')],check=True)
