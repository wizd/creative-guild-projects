"""Clockwork Owl | Creative Guild #46. Physical units are millimetres, Z up, front -Y.
Run with Python 3, NumPy, Pillow and Shapely. Part identifiers follow build order.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,hypot,tau
import json, sys, itertools, zlib, functools, random
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles
from shapely.affinity import translate,rotate
A=np.array
out=Path('output'); work=Path('work'); work.mkdir(exist_ok=True); out.mkdir(exist_ok=True)
navy='#11283c'; blue='#1b455d'; aqua='#268189'; teal='#155e6d'; ice='#7cd3c6'; dark='#091a2a'; gold='#e9ac50'; honey='#ffd784'; rust='#a6532e'; copper='#bd723b'; tan='#f9e9bb'; white='#ffffff'; ink='#182731'
parts=[]; faces={}; edges={}; joins=[]; tabs=[]; loose=[]; seam=[]

def unit(v): return v/np.linalg.norm(v)
def rot90(v): return A([-v[1],v[0]])
def edge(a,b): return tuple(sorted([tuple(np.round(a,5)),tuple(np.round(b,5))]))
def part(name,group):
    p=dict(id='P'+str(1+len(parts)),name=name,group=group,faces=[],tabs=[],folds=[],cuts=[],marks=[],labels=[]); parts.append(p); return p

def face(p,coord,art,base,attach=None,xy=None,holes=(),boundary=False):
    a=A(coord,float); n=len(a); name=len(faces); u=unit(a[1]-a[0]); normal=unit(np.cross(u,a[-1]-a[0])); v=np.cross(normal,u)
    local=np.stack([(a-a[0])@u,(a-a[0])@v],axis=1) if xy is None else A(xy,float)
    assert Polygon(local).is_valid and Polygon(local).exterior.is_ccw,(p['id'],local)
    assert abs((a-a[0])@normal).max()<1e-6
    mat=np.eye(2); d=np.zeros(2)
    if attach is not None:
        old=faces[attach]; matches=[]
        for i,j in itertools.product(range(n),range(len(old['a']))):
            if np.linalg.norm(a[i]-old['a'][j-1])<1e-5 and np.linalg.norm(a[i-1]-old['a'][j])<1e-5: matches.append((i,j))
        assert len(matches)==1,(p['id'],matches); i,j=matches[0]
        r=unit(local[i]-local[i-1]); s=unit(old['xy'][j-1]-old['xy'][j]); mat=A([r,rot90(r)]).T@A([s,rot90(s)]); d=old['xy'][j-1]-local[i]@mat
    q=local@mat+d
    f=dict(a=a,local=local,xy=q,normal=normal,mat=mat,d=d,p=p,art=art,base=base,holes=[A(h,float) for h in holes]); faces[name]=f;p['faces'].append(name)
    if not boundary:
        for i in range(n): edges.setdefault(edge(a[i-1],a[i]),[]).append((name,i))
    else:
        for i in range(n): loose.append((name,i))
    return name

def oval(center,r,n=64,phase=0):return [A(center)+r*A([cos(tau*k/n+phase),sin(tau*k/n+phase)]) for k in range(n)]
def octo(x,y,w=.55,h=.46):return A([(-x*w,-y),(x*w,-y),(x,-h*y),(x,h*y),(x*w,y),(-x*w,y),(-x,h*y),(-x,-h*y)])
def ring(q,z):return [A([x,y,z]) for x,y in q]
def cap(p,q,z,up,art,c,holes=(),anchor=None):
    k=1 if up else -1; xy=q.copy()*[1,k]; xy=xy if up else xy[::-1]
    return face(p,ring(q if up else q[::-1],z),art,c,anchor,xy,holes)
def band(p,levels,indices,arts,cols,mid=0):
    prev=None; allf=[]
    for i in indices:
        def panel(j,anc):
            lo,hi=levels[j:j+2]; k=(i+1)%len(lo)
            return face(p,[lo[i],lo[k],hi[k],hi[i]],(arts[j],i),cols[j][i%len(cols[j])],anc)
        prev=panel(mid,prev); allf.append(prev)
        for delta in (1,-1):
            cur=prev
            for j in range(mid+delta,len(arts) if delta>0 else -1,delta):cur=panel(j,cur)
    return allf
# Plinth, octagonal log and winding key
base=octo(73.,42.,.83,.65)
for i,indices in enumerate([[7,0,1,2],[3,4,5,6]]):
    p=part(['Plinth / front','Plinth / back'][i],1); side=band(p,[ring(base,0),ring(base,16)],indices,['rail'],[[navy,teal,blue,teal]])
    cap(p,base,16 if not i else 0,not i,('deck',i),blue if not i else navy,anchor=side[1])
log=octo(18.,12.,.74,.58); ends=[[[x,y,z+28] for y,z in log] for x in [-69,69]]
p=part('Ancient bough',2); prev=None; bodylog=[]
for i in range(8):
    k=(i+1)%8; prev=face(p,[ends[0][k],ends[1][k],ends[1][i],ends[0][i]],('wood',i),['#70402e','#8a4c30','#955435','#b16d40','#a9603b','#905032','#80432d','#ad633d'][i],prev);bodylog.append(prev)
for side in (0,1):face(p,ends[side] if side else ends[side][::-1],('grain',side),copper,bodylog[4],xy=log if side else log[::-1]*[-1,1])

def plaque(p,pts,y,art,c,holes=(),anchor=None,bound=True):
    pts=A(pts,float)
    if not Polygon(pts).exterior.is_ccw:pts=pts[::-1]
    return face(p,[[x,y(x) if callable(y) else y,z] for x,z in pts],art,c,anchor,pts,holes,bound)
# Two lobes are a single continuous silhouette
keyshape=unary_union([Point(x,44).buffer(9,quad_segs=6) for x in [45,59]]+[box(48,17,56,43),box(54,17,62,21),box(54,24,60,28)])
key_id=plaque(part('Winding key',2),list(keyshape.exterior.coords)[:-1],-42.15,('key',0),gold,[oval([x,44],4.45,32) for x in (45,59)])
faces[key_id]['a'][:,2]-=14
# Breast and the neck socket
trunk=octo(49.,31.,.54,.45); sizes=[.53,1,1,.72]; lev=[ring(trunk*r,z) for r,z in zip(sizes,[40,74,113,130])]
for i,idx in enumerate([[7,0,1,2],[3,4,5,6]]):
    band(part(['Breast','Mantle'][i],3),lev,idx,['skirt','chest','ruff'],[[blue,teal,navy,aqua],[blue,teal,navy,blue],[teal,blue,teal,navy]],1)
cap(part('Belly floor',3),trunk*.53,40,False,('belly',0),navy)
cap(part('Shoulder deck',3),trunk*.72,130,True,('socket',0),blue,[oval((0,0),12)])
collar=A(oval((0,0),18.5,8,-5*pi/8)); p=part('Twin bearing',4)
strip=band(p,[ring(collar,130),ring(collar,137)],range(8),['brass'],[[copper,gold]])
for top in [0,1]:cap(p,collar,130+7*top,top,('washer',top),gold,[oval((0,0),12)],strip[2+top*3])
# 16-sided removable pin, upper tabs fold IN towards its centre
pin=A(oval((0,0),11.25,16,-9*pi/16));p=part('Head spindle',4);shaft=band(p,[ring(pin,109),ring(pin,137)],range(16),['pin'],[[teal,blue]])
# The folded outer wing and shorter coverts are separate, stacked at the root.
# In local wing coordinates u follows the developed paper, v is height.
for hand in (-1,1):
    for layer in range(2):
        ang=[.25,-.18][layer]; side='L' if hand<0 else 'R';p=part(side+[' / primaries',' / coverts'][layer],5+int(hand>0)); y=-31.12-.28*layer
        def wingpanel(pts,kind,root=None):
            xy=A([(hand*x,z) for x,z in pts]); xy=xy if Polygon(xy).exterior.is_ccw else xy[::-1]; a=[]
            for x,z in xy:
                t=max(abs(x)-26,0);a.append([x-hand*t*(1-cos(ang)),y+t*sin(ang),z])
            return face(p,a,(kind,hand,layer),[blue,teal][layer],root,xy,boundary=True)
        f=wingpanel([(18,94),(26,94),(26,112),(18,112)],'root')
        tips=[[(102,67),(83,71),(91,52),(70,60),(75,38),(55,49),(51,32),(37,49)],[(91,88),(75,89),(79,75),(61,80),(62,65),(48,73),(42,60),(32,76)]][layer]
        g=wingpanel([(26,94),(26,112),(36,125-layer*2),(54,121),(73,110)]+tips,'plumes',f)
        for ix in (f,g):
            for j,x in enumerate(faces[ix]['local']):
                if abs(x[0])==26 and abs(faces[ix]['local'][j-1,0])==26:loose.remove((ix,j))
        p['folds'].append((A([26*hand,94.]),A([26*hand,112.]),'V' if layer else 'M'))
# Broad octagonal skull and its base / top
skull=octo(61.,38.5,.8,.49); lev=[ring(skull*r,z) for r,z in zip([.79,1,1,.74],[137,152,195,208])]
for i,idx in enumerate([[7,0,1],[2,3,4],[5,6]]):band(part(['Mask','Skull / right','Skull / left'][i],7),lev,idx,['chin','mask','crown'],[[teal,blue,navy],[navy,blue,teal,blue],[blue,teal,navy]],1)
cap(part('Head floor',7),skull*.79,137,False,('pivot',0),navy)
cap(part('Crown plate',7),skull*.74,208,True,('lid',0),teal)
for hand in [-1,1]:
    cx=24*hand; p=part(('L' if hand<0 else 'R')+' / goggle',8); lens=A(oval((cx,174),21.8,12,-7*pi/12));prev=None; seq=[]
    for i in range(12):
        k=(i+1)%12
        def rim(j,y):return [lens[j,0],y,lens[j,1]]
        prev=face(p,[rim(i,-38.5),rim(k,-38.5),rim(k,-47),rim(i,-47)],('rim',i),[rust,copper,gold,copper][i%4],prev);seq.append(prev)
    plaque(p,lens,-47,('lens',hand),gold,anchor=seq[2],bound=False)
    face(p,[[x,-38.5,z] for x,z in lens[::-1]],('back',hand),blue,seq[8],lens[::-1]*[-1,1])
# Beak is an open pyramid with a diamond footprint
p=part('Bill',8); bp=[[0,-38.5,152],[6,-38.5,158],[0,-38.5,166],[-6,-38.5,158]];prev=None
for i in range(4):prev=face(p,[bp[i],bp[(i+1)%4],[0,-52,154]],('bill',i),[rust,gold,honey,copper][i],prev)
for s in [-1,1]:
    p=part(('L' if s<0 else 'R')+' / ear tuft',8)
    plaque(p,[(s*x,z) for x,z in [(5,186),(16,197),(40,206),(59,220),(55,204),(64,207),(53,195),(57,193),(32,192),(16,186)]],-47.15,('ear',s),teal)
# Constrain join detection by component. Coincident contact planes need no mesh welding.
def endpoints(e):
    f,i=e;return faces[f]['xy'][i-1],faces[f]['xy'][i]
def samepart(a,b):return faces[a[0]]['p'] is faces[b[0]]['p']
def foldtype(a,b):
    f,i=a; v=faces[f]; t=faces[b[0]];return 'M' if np.dot(t['a'].mean(0)-v['a'][i],v['normal'])<0 else 'V'
for key,es in edges.items():
    if len(es)==1:
        f,i=es[0]; kind=faces[f]['art'][0];assert kind in ['pin','bill'],(key,es)
        if kind=='pin' and i==1: loose+=es
        else:seam.append((es[0],None))
        continue
    assert len(es)==2,(key,es)
    a,b=es
    if samepart(a,b) and np.allclose(endpoints(a),endpoints(b)[::-1],atol=1e-6):
        joins.append((a,b));faces[a[0]]['p']['folds'].append((*endpoints(a),foldtype(a,b)))
    else:seam.append((a,b))
for f,i in loose:faces[f]['p']['cuts'].append(endpoints((f,i)))
for p in parts:
    p['poly']=[Polygon(faces[f]['xy']) for f in p['faces']]
    for a,b in itertools.combinations(p['poly'],2):assert a.intersection(b).area<1e-5,(p['id'],a.intersection(b).area)

def tabshape(e,w):
    a,b=endpoints(e);u=unit(b-a); n=-rot90(u); l=np.linalg.norm(b-a); t=min(w*.82,l*.31)
    p=faces[e[0]]['p']
    for left,right in [(t,t)]+[(l*m,t) if flip else (t,l*m) for m in [.4,.52,.63,.71,.78] for flip in [0,1] if l*m+t<l*.96]:
        sh=A([a,b,b+n*w-u*right,a+n*w+u*left])
        if room(e,Polygon(sh)):return sh
    return A([a,b,b+n*w-u*t,a+n*w+u*t])
def room(e,shape):
    p=faces[e[0]]['p'];return all(shape.intersection(x).area<1e-6 for x in p['poly'])
def label(e,offset):
    a,b=endpoints(e);return (a+b)/2-offset*rot90(unit(b-a))
def addtab(e,other,w,num):
    f=faces[e[0]];p=f['p'];sh=tabshape(e,w); p['poly'].append(Polygon(sh));p['tabs'].append((sh,num));p['folds'].append((*sh[:2],'M'));p['cuts'].extend([(sh[i-1],sh[i]) for i in (0,2,3)])
    if other:
        t=faces[other[0]]['p'];t['cuts'].append(endpoints(other));t['marks'].append((other,num))
    tabs.append((e,other,w,num))

def options(a,b):
    if b is None:return [(a,b,3.2 if faces[a[0]]['art'][0]=='pin' else 2.75)]
    return [(s,t,w) for w in [4.5,4,3.5,3,2.5,2,1.6] for s,t in [(a,b),(b,a)] if room(s,Polygon(tabshape(s,w)))]
ranked=sorted(seam,key=lambda ab:len(options(*ab)))
for a,b in ranked:
    opt=options(a,b)
    if not opt:print('no tab',[(faces[k]['p']['id'],faces[k]['art'],i) for k,i in (a,b)]);continue
    e,o,w=opt[0];kind=faces[e[0]]['art'][0]; num=('S' if kind=='pin' else 'B') if not o else str(1+sum(t[1]!=None for t in tabs))
    addtab(e,o,w,num)
assert len(tabs)==len(seam)
for p in parts:
    x,y,X,Y=unary_union(p['poly']).bounds;print(p['id'],p['name'],round(X-x,2),round(Y-y,2),len(p['tabs']))
print('pairs',len(tabs),'narrow',[(faces[e[0]]['p']['id'],n,w) for e,o,w,n in tabs if w<2.5]);print('faces',len(faces))
