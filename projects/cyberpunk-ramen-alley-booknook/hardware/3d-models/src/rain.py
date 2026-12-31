# Six seconds of synthetic rain, nearby droplets, relay and shop hum. No samples.
from pathlib import Path
import wave,math,numpy as np
R=48000;N=R*6;g=np.random.default_rng(36);W=Path(__file__).resolve().parents[2]/'work';W.mkdir(exist_ok=True)
audio=np.zeros((N,2));time=np.arange(N)/R
for c in range(2):
 noise=g.normal(size=N);spectrum=np.fft.rfft(noise);freq=np.fft.rfftfreq(N,1/R);filt=(1-np.exp(-(freq/115)**2))*(1/(1+(freq/1100)**1.35)+.15*np.exp(-((freq-4000)/3500)**2))
 audio[:,c]=np.fft.irfft(spectrum*filt)*.23*(.88+.09*np.sin(2.7*time+c*.25))
 for t in (.818,.874,1.137):
  j=int(R*t);a=np.arange(3800)/R;audio[j:j+len(a),c]+=(.17*g.standard_normal(len(a))+.17*np.sin(a*4800))*np.exp(-a*210)
 audio[:,c]+=.012*np.sin(2*math.pi*100*time)*np.minimum(1,np.maximum(time-1.13,0)*15)
for i in range(1850):
 pos=int(g.uniform(0,N-2401));a=np.arange(2400)/R;fq=g.uniform(570,5200);pan=g.uniform(.07,.93);drop=(np.sin(2*math.pi*(fq*a+fq*3*a*a))+.32*g.standard_normal(len(a)))*np.exp(-a*g.uniform(92,365))*g.uniform(.008,.105);audio[pos:pos+len(a)]+=drop[:,None]*np.array([pan,1-pan])
audio*=np.minimum(1,np.minimum(time/.14,(6-time)/.27))[:,None];audio*=.65/np.abs(audio).max()
with wave.open(str(W/'rain.wav'),'wb') as w:w.setparams((2,2,R,0,'NONE',''));w.writeframes((audio*32767).astype('<i2').tobytes())
