"""Alchemist's Library | net coordinates in mm, print face up, v points down."""
from math import sin,cos,pi,sqrt
from shapely.geometry import box, Polygon, Point, LineString, mapping
from shapely import constrained_delaunay_triangles as cdt, union_all
import json, numpy as np
from pathlib import Path
W=Path('work'); O=Path('output')
depths=[3,36,72,116]
centers=[25,85]
parts=[]

def arc(x,y,r,a,b,n=18):
    return [(x+r*cos(t),y+r*sin(t)) for t in np.linspace(a,b,n+1)]
def lancet(cx,top,rad,base):
    # Two circular arcs sharing the same pointed apex
    spring=top+sqrt(3)*rad
    return [(cx-rad,base)]+arc(cx+rad,spring,2*rad,pi,4*pi/3,12)+arc(cx-rad,spring,2*rad,-pi/3,0,12)[1:]+[(cx+rad,base)]
window=Polygon(lancet(54,19,28,84))
portal=Polygon([(11,178)]+arc(54,61,43,pi,2*pi,30)+[(97,178)])
left=[(22,186),(22,163),(19,163),(25,122),(27,122),(27,117),(25,117),(29,75),(31,75),(31,69),(29,69),(32,36),(34,36),(34,29),(23,29),(23,10)]
shelf=Polygon(left+[(108-x,y) for x,y in left[::-1]])
bench=Polygon([(6,8),(102,8),(102,142),(94,142),(94,131),(91,128),(91,120),(83,120),(83,128),(80,130),(80,127),(81,119),(79,113),(75,107),(69,104),(62,104),(56,107),(51,113),(50,119),(51,125),(55,131),(61,135),(61,139),(57,142),(52,142),(52,135),(49,131),(49,122),(42,122),(42,131),(39,134),(38,127),(34,123),(34,114),(26,114),(26,123),(21,128),(21,142),(6,142)])
knees=Polygon([(36,163),(72,163),(72,185),(36,185)])
class Part:
    def __init__(self,en,cn,w,h,plane,cut=()):
        self.id=len(parts)+1;parts.append(self);self.en=en;self.cn=cn;self.w=w;self.h=h
        self.plane=plane;self.core=box(0,0,w,h).difference(union_all(cut));self.faces=[(self.core,plane)]
        self.folds=[];self.targets=[];self.slots=[]
    def tab(self,a,b,offset,fn,kind,num=None,bevel=1.5):
        a,b,d=map(np.array,(a,b,offset));e=(b-a)/np.linalg.norm(b-a)*bevel
        t=Polygon([a,b,b+d-e,a+d+e]);self.faces.append((t,fn));self.folds.append((tuple(a),tuple(b),kind,num,tuple(t.centroid.coords[0])))
    def net(self):return union_all([p for p,f in self.faces])
    def loc(self):
        l,t,r,b=self.net().bounds;return ((210-r-l)/2,(292-t-b)/2)
    def triangles(self):
        for i,(p,fn) in enumerate(self.faces):
            for tri in cdt(p).geoms:
                uv=list(tri.exterior.coords)[:3];yield i,uv,[fn(x,y) for x,y in uv]

def horizontal(top):
    slots=[];tags=[]
    for j,d in enumerate(depths):
        y=d if top else 160-d
        for k,c in enumerate(centers):
            slots.append(box(c-11,y-.4,c+11,y+.4));tags.append((5+j*4+k+2*int(top),c,y+(3.5 if top else -3.5)))
    p=Part('Ceiling' if top else 'Floor','顶板' if top else '底板',110,160,lambda u,v:(u,v if top else 160-v,195 if top else 0),slots)
    p.slots=slots;p.targets=tags+[(1+2*int(top),4,80),(2+2*int(top),106,80)]
horizontal(False)
for i in range(2):
    X=lambda u,v,i=i:(109.7 if i else .3,160-u if i else u,97.5-v+97.5)
    p=Part(['West lining','East lining'][i],['左内壁','右内壁'][i],160,195,X)
    for top in [False,True]:
        v=0 if top else 195
        p.tab((0,v),(160,v),(0,-8 if top else 8),lambda a,b,i=i,t=top:(109.7-(-b if t else b-195) if i else .3+(-b if t else b-195),160-a if i else a,194.85 if t else .15),'V',1+i+2*int(top),2)
for j,(en,cn,holes) in enumerate([('The sun gate','日轮石门',[portal]),('Leaning stacks','斜列藏书架',[shelf]),('The apothecary','药瓶与天球仪',[bench,knees]),('Spiral observatory','螺梯与尖拱窗',[window])]):
    d=depths[j];p=Part(en,cn,108,195,lambda u,v,d=d:(1+u,d,195-v),holes)
    for top in [False,True]:
        v=0 if top else 195
        for k,c in enumerate(centers):
            p.tab((c-11.5,v),(c+9.5,v),(0,-5 if top else 5),lambda a,b,t=top,d=d:(1+a,d+(-b if t else b-195),195 if t else 0),'M',5+j*4+k+2*int(top),1)
horizontal(True)
vents=[box(23+i*17,10,33+i*17,13) for i in range(4)]
p=Part('Lantern hatch','可拆灯仓盖',106,191,lambda u,v:(108-u,159.7,193-v),vents+[box(46,179,60,195)])
for u,s in [(0,-1),(106,1)]:p.tab((u,0),(u,191),(s*23,0),lambda a,b,u=u:(108-u,159.7-abs(a-u),193-b),'M',None,4)
for v,s in [(0,-1),(191,1)]:
    for a,b in ([(0,106)] if v==0 else [(0,46),(60,106)]):
        p.tab((a,v),(b,v),(0,s*23),lambda a,b,v=v:(108-a,159.7-abs(b-v),193-v),'M',None,4)
for i in range(2):
    Part(['West binding','East binding'][i],['左外封','右外封'][i],160,195,lambda u,v,i=i:(110 if i else 0,u if i else 160-u,195-v))
Part('The midnight sun','硫酸纸窗芯',68,78,lambda u,v:(21+u,116.32,182-v))

def save_geometry():
    scene=[]
    for p in parts:
        net=p.net();assert net.is_valid and net.geom_type=='Polygon',p.id
        assert abs(sum(g.area for g,f in p.faces)-net.area)<1e-5
        scene.append(dict(id=p.id,name=p.en,w=p.w,h=p.h,triangles=list(p.triangles())))
    (W/'rig.json').write_text(json.dumps(scene))
if __name__=='__main__':save_geometry();print([(p.id,len(list(p.triangles())),p.net().bounds) for p in parts])
