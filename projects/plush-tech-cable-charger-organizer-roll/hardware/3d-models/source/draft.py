"""CB112 / A. Dimensions in mm, lining face up, +y towards hem."""
from math import sin,cos,pi,hypot

def arc(x,y,r,a,b,n=24):
    return [(x+r*cos(t),y+r*sin(t)) for t in [a+(b-a)*i/n for i in range(n+1)]]

def U(w,h,r=10):
    return [(0,0)]+arc(r,h-r,r,pi,pi/2)+arc(w-r,h-r,r,pi/2,0)+[(w,0)]

def outline(w,h,r=0):
    if not r: return [(0,0),(w,0),(w,h),(0,h)]
    return sum([arc(x,y,r,i*pi/2,(i+1)*pi/2) for i,(x,y) in enumerate([(w-r,h-r),(r,h-r),(r,r),(w-r,r)])],[])

def length(p): return sum(hypot(x-a,y-b) for (x,y),(a,b) in zip(p,p[1:]))
def shift(p,a,b): return [(x+a,y+b) for x,y in p]
def wave(x,i): return 21+42*i+6*cos(2*pi*x/80+pi*i)
def cloud():
    # Outline in flap coordinates, high y points up when displayed lifted.
    p=[(130,45),(160,45)]+arc(160,52,7,-pi/2,pi/2)+arc(149,57,11,.18,2.93)+arc(132,53,8,.83,4.46)+[(130,45)]
    return [p,[(136,40),(151,40)],[(155,40),(160,40)]]
# x, y, width, height, nominal extension
bays=[(42,45,72,149,24),(224,45,70,88,36)]
loops=[(12,78,18,12,23),(12,152,18,12,23),(130,170,34,16,42),(168,170,38,16,48),(210,170,44,20,56),(258,170,48,20,62)]
# id by order, net blank width,height, material, trimmed profile
blanks=[('Shell',320,210,'DWR','body'),('Liner',320,210,'ESD','body'),('Loft',320,210,'PAD','body'),('Hood',292,98,'DWR','flap'),('Facing',292,98,'ESD','flap')]
for (x,y,w,h,d),key in zip(bays,['Bank','GaN']):
    blanks.extend([(key,w,h,'SOFT','front'),(key+'U',length(U(w,h)),d,'SOFT','strip')])
blanks.extend([('Zip',86,22,'ESD','box'),('Mesh',86,66,'NET','box'),('Stay',56,40,'STAY','flat')])
