# ZenSand Mini | MIT 2026 Creative Guild Contributors
import numpy as np
pi=np.pi
start=-1.16
turns=3.25
travel=2*pi*turns
pitch=9.25
r0=3.5

def path(t):
    a=start+t*travel
    r=r0+pitch*turns*t
    return r*np.cos(a),r*np.sin(a)

def timecurve(f):
    x=min(1,max(0,(f-1)/138))
    return 1-(1-x)**1.48

def trench(d):
    return -1.12*np.exp(-(d/1.66)**2)+.55*np.exp(-((d-2.78)/.86)**2)

def spiral(r,a):
    phase=(a-start)/(2*pi)
    t=np.clip(phase+np.rint((r-r0)/pitch-phase),0,turns)
    theta=2*pi*t+start
    dd=np.hypot(r*np.cos(a)-(r0+pitch*t)*np.cos(theta),r*np.sin(a)-(r0+pitch*t)*np.sin(theta))
    return trench(dd)*np.clip((38-r)*1.3,0,1), t/turns

def art(r,a):
    # Nested fluted petals with an interleaved second crown and a fine border
    z=r*0+0*a
    for k in range(7):
        b=12*a+0.26*k+0.6
        u=(1+np.cos(b))*.5
        rad=39.8+4.95*k+(13+.96*k)*u
        dist=np.abs(r-rad)/np.sqrt(1+((13+.96*k)*6*np.sin(b)/rad)**2)
        z+=-.87*np.exp(-(dist/.86)**2)+.29*np.exp(-((dist-1.32)/.59)**2)
    for k in range(3):
        b=12*a+2.16
        rad=83.5+3.4*k+6.15*np.cos(b)
        d=np.abs(r-rad)/np.sqrt(1+(.96*np.sin(b))**2)
        z+=-.8*np.exp(-(d/1.05)**2)+.29*np.exp(-((d-1.56)/.54)**2)
    for edge in [36.85,98.95]:
        d=np.abs(r-edge)
        z+=-.72*np.exp(-(d/1.05)**2)+.29*np.exp(-((d-1.56)/.54)**2)
    return z

if __name__=='__main__':
    from PIL import Image
    y,x=np.mgrid[105:-105:-.25,-105:105:.25]; a=np.arctan2(y,x); r=np.hypot(x,y)
    z=art(r,a)+spiral(r,a)[0]; v,u=np.gradient(z,.25)
    col=(.64+.45*(u+v*.56)/np.sqrt(.45+u*u+v*v)+z*.086)[:,:,None]*np.array([255,211,157]); col[r>102.5]=[42,46,46]
    Image.fromarray(np.clip(col,0,255).astype('uint8')).save('work/test.png')
