"""Design primitives and markers. Local coordinates in mm on fabric back."""
import numpy as np,json,math,sys
from pathlib import Path
from shapely.geometry import LineString,Polygon,Point
A=np.array; t=np.linspace(0,2*np.pi,129)[:-1];G=json.load(open('work/grid.json'));D=json.load(open('work/balanced.json'))
names=['Crown','Cheek+','Flank+','Belly+','Belly-','Flank-','Cheek-','Face','Rump','Muzzle','Ear','Paw','Citrus','Leaf','ZipWing','Pocket','Cells','Guard','Snap']
cloth=['Caramel']*3+['Oat']*2+['Caramel']*4+['Chestnut']*2+['Toffee','Citrus','Leaf']+['Cotton']*5
qty=[1]*9+[2,4,8,4,2,2,1,2,2,2]
P=[]
def oval(w,h,x=0,y=0,angle=0):
    a=np.radians(angle);return np.stack([w*np.cos(t)/2,h*np.sin(t)/2],1)@A([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])+[x,y]
def box(w,h):return A([[-w/2,h/2],[w/2,h/2],[w/2,-h/2],[-w/2,-h/2]])
def closed(x):return np.vstack([x,x[0]])
def marker(name,pts):p['details'].append(dict(name=name,points=np.array(pts).tolist()))
def cross(name,x,y):
    p['landmarks'].append(dict(name=name,xy=[x,y]));marker(name,[[x-2.5,y],[x+2.5,y]]);marker(name,[[x,y-2.5],[x,y+2.5]])
def segment(key,pts,repeat=1):p['seam_segments'].append(dict(seam_id=key,points=A(pts).tolist(),length_mm=LineString(pts).length,repeat=repeat))
def slot(a,b,note='TURN'):
    p['turning_slot']=dict(start=list(a),end=list(b),width_mm=round(math.dist(a,b),2),note=note)
def anchor(row,j):return A(D[i-1]['land'][str(G[row][j])])
for i,name in enumerate(names,1):
    p=dict(id=f'P{i:02}',name=name,fabric=cloth[i-1],cut_qty=qty[i-1],mirror_pair=False,landmarks=[],details=[],seam_segments=[],turning_slot=None,distortion_source='constrained SLIM' if i<=9 else 'direct flat draft; identity only',distortion=dict(min_stretch=1,max_stretch=1,max_angle_deg=0));P.append(p)
    if i<=9:
        x=D[i-1];p['distortion']=x['distortion'];B=A(x['boundary_mm']);
        for k,path in x['segments'].items():segment(k,path)
        if i==1:
            a=anchor(9,0);cross('SNAP',*a);marker('P19',closed(oval(32,32,*a)))
        if i in (2,7):
            s=1 if i==2 else -1;u=np.linspace(-1,1,25);a=anchor(4,s*10);cross('EYE HOOP',*a);marker('EYE',np.stack([s*(1-4*u*u+.5*u),-15*u],1)+a)
            for j in [-1,0,1]:marker('BLUSH',A([[9*s,-6+j*5],[13*s,-9+j*5]])+a)
            a=anchor(11,s*6);cross('EAR',*a);marker('EAR ROOT',A([[s*14,6],[-s*14,-6]])+a)
        if i in (3,6):
            for j in [6,40]:
                a=anchor(j,18 if i==3 else 30);a[0]+=-9 if i==3 else 9;cross('PAW',*a);marker('PAW ROOT',A([[0,16],[0,-16]])+a)
        if i in (4,5):
            z=A(x['segments']['B5']);a=z[9]+[0,-16];b=a-[0,200];marker('ZIP 200',[a,b]);cross('ZIP A',*a);cross('ZIP B',*b)
            if i==5:
                line=LineString(x['segments']['B6']);a,b=[line.interpolate(l).coords[0] for l in (148,228)];slot(a,b)
        if i==8:cross('MUZZLE',0,-5);marker('P10 ROOT',closed(oval(98,62,0,-5)))
    elif i in (10,11,12,14,19):
        w,h={10:(134,98),11:(46,48),12:(70,98),14:(34,54),19:(32,32)}[i];B=oval(w,h)
        if i!=19:
            segment({10:'M',11:'E',12:'P',14:'L'}[i],closed(B),p['cut_qty']//2)
            if i==14:slot(B[116],B[12]);marker('MIDRIB',[[0,24],[0,-23]])
            else:
                d={10:8,11:15,12:12}[i];slot(B[96-d],B[96+d]);
        if i==10:
            cross('HOOP',0,0);marker('NOSE',[[0,11],[0,-5]])
            for s in [-1,1]:
                marker('NOSTRIL',closed(oval(9,15,s*21,17,s*31)));u=np.linspace(0,1,33);marker('SMILE',np.stack([s*25*u,-5-6*np.sin(np.pi*u)-5*u],1))
                for a,b in [(35,2),(43,2),(37,-5)]:marker('KNOT',closed(oval(2,2,a*s,b)))
        if i==11:marker('INNER EAR',closed(oval(29,31,0,1)))
        if i==12:
            marker('PAD',closed(oval(33,36,0,-6)));cross('HOOP',0,-6)
            for k in [-1,0,1]:marker('TOE',closed(oval(9,12,12*k,20)));marker('TOE LINE',[[10*k,30],[10*k,40]])
        if i==19:cross('SNAP',0,0)
    elif i==13:
        u=np.linspace(0,1,65);R=np.stack([25*np.sin(np.pi*u),45-90*u],1);L=R*[-1,1];B=np.vstack([R[:-1],L[:0:-1]]);segment('Y',R,4);segment('Y',L,4);slot(R[20],R[44]);cross('LEAF',0,32);cross('BASE',0,-32)
    else:
        w,h={15:(72,224),16:(144,224),17:(106,172),18:(120,186)}[i];B=box(w,h);tl,tr,br,bl=B
        if i==15:
            segment('W',np.array([tl,[0,112],tr,[36,0],br,[0,-112],bl]));marker('ZIP 200',[[-36,100],[-36,-100]]);cross('ZIP A',-36,100);cross('ZIP B',-36,-100);p['mirror_pair']=True
        if i==16:
            for s in [-1,1]:segment('W',[[0,112],[36*s,112],[72*s,112],[72*s,0],[72*s,-112],[36*s,-112],[0,-112]])
        if i in (17,18):
            segment('C' if i==17 else 'G',closed(B));slot(tl,bl,'FILL' if i==17 else 'INSERT')
            if i==17:
                for y in [-172/6,172/6]:marker('CELL', [[-53,y],[53,y]])
    p['boundary_mm']=np.round(B,8).tolist()
Path('work/ready.json').write_text(json.dumps(dict(islands=P,seam_pairs=[]),indent=1,default=lambda x:x.tolist()))
