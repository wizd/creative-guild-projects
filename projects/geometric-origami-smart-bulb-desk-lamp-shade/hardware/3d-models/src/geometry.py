"""OrigamiGlow 114 • geometry in mm, right handed Z up. MIT."""
import numpy as np
from math import radians, cos, sin, pi, sqrt, degrees, acos
N=12
R=[68,82,92.5,92.5,78,52]
Z=[20,60,104,148,193,235]
TW=[0,21,43,65,86,104]
slug='geometric-origami-smart-bulb-desk-lamp-shade'
def pt(r,a,z=0):
    return np.array([r*cos(radians(a)),r*sin(radians(a)),float(z)])
def vert(k,i):
    return pt(R[k] if k>=0 else 68,30*(i%12)-15+(TW[k] if k>=0 else 0),Z[k] if k>=0 else 0)
def cell(k,i):
    a,b,c,d=vert(k,i),vert(k,i+1),vert(k+1,i+1),vert(k+1,i)
    return [[a,b,c],[a,c,d]]
def norm(t):
    a,b,c=t
    n=np.cross(b-a,c-a)
    return n/np.linalg.norm(n)
def angle(t,s):
    return degrees(acos(np.clip(norm(t)@norm(s),-1,1)))*(1 if (np.mean(s,axis=0)-t[0])@norm(t)<0 else -1)
def side(k):
    a,b=cell(k,0)
    return [angle(a,b),angle(a,cell(k,1)[1]),angle(b,cell(k+1,0)[0]) if k<4 else None]
def unit(v): return v/np.linalg.norm(v)
def left(u): return np.array([-u[1],u[0]])
def flat(k,n=4):
    # Locate the next vertex from two known distances. Do not reflect a face.
    def third(a,b,p,q,r):
        u=unit(b-a); d=(r-p)@unit(q-p)
        return a+u*d+left(u)*sqrt((r-p)@(r-p)-d*d)
    A=[np.zeros(2)]; B=[np.array([0.,np.linalg.norm(vert(k+1,0)-vert(k,0))])]
    for i in range(n):
        (a,b,c),(_,_,d)=cell(k,i)
        B.append(third(B[-1],A[-1],d,a,c))
        A.append(third(B[-1],A[-1],c,a,b))
    return np.array(A),np.array(B)
if __name__=='__main__':
    for k in range(5):
        print(k,side(k))
        for n in (3,4):
            A,B=flat(k,n);p=np.vstack((A,B));u=unit(A[-1]-A[0]);q=p@np.array([u,left(u)]).T
            print(n,np.ptp(q,axis=0),q.round(1))
