"""Develop and verify the production nets. Units mm, +y up on printed side. MIT."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import shapely as sh
from shapely.geometry import Polygon,Point,box
from shapely.affinity import translate
from collections import defaultdict
base=Path('build');base.mkdir(exist_ok=True)
L=136*sin(pi/12);D=68*cos(pi/12)
# All reliefs are cut before lamination. Magnetic insert is optional.
outer=Polygon([vert(0,i)[:2] for i in range(N)])
def disc(r):return Point(0,0).buffer(r,quad_segs=96)
foot=outer-disc(46)-box(40,-7,75,7)
deck=outer-disc(20)-box(33,-7,49,7)
ring=disc(44)-disc(31)-box(29,-7,52,7)
plates=[foot,deck,deck,ring,ring]
def export_plates():
    deckmesh={}
    for i,(p,z,name) in enumerate(zip(plates,[.2,19.8,20,22.2,22.4],['foot','deck I','deck II','cradle I','cradle II'])):
        tris=sh.constrained_delaunay_triangles(p).geoms
        assert abs(sum(t.area for t in tris)-p.area)<1e-5
        deckmesh[f'P{i+24} {name}']=[[[x,y,z] for x,y in list(sh.orient_polygons(t).exterior.coords)[:3]] for t in tris]
    # Core inserted between P26 and P27. This geometry is a purchased board cut to the P27 outline.
    skin=[]
    for edge in [sh.orient_polygons(ring).exterior]:
        for a,b in zip(edge.coords,list(edge.coords)[1:]):skin.append([[*a,20.01],[*b,20.01],[*b,22.01],[*a,22.01]])
    deckmesh['Cork • 2 mm']=skin
    (base/'decks.json').write_text(json.dumps(deckmesh))

segments=defaultdict(list); parts=[];errors=[];fits=[]; folds=[]
class Part:
    def __init__(self,i,page,faces):
        self.number=i;self.page=page;self.faces=faces;self.lines=[];self.labels=[];self.tabs=[];self.acc=[];self.tris=[];self.pos=np.zeros(2);parts.append(self)
    def line(self,a,b,style):
        self.lines.append((a,b,style))
    def edge(self,a,b,n,depth=0,mark=True,pad=1.0,tip=None):
        v=b-a;u=unit(v);w=left(u);size=np.linalg.norm(v)
        if depth:
            r=tip if tip is not None else depth*1.25
            s=a+pad*u;t=b-pad*u;c=s+r*u-depth*w;d=t-r*u-depth*w
            assert (d-c)@u>1
            self.tabs.append(Polygon([s,c,d,t]));self.line(s,t,'M');self.line(a,s,'C');self.line(s,c,'C');self.line(c,d,'C');self.line(d,t,'C');self.line(t,b,'C')
        else:self.line(a,b,'C')
        if n:
            segments[str(n)].append((self.number,depth,size,a,b,self.tabs[-1] if depth else None))
            if mark:self.labels.append(((a+b)/2+w*(-depth*.50 if depth else 2.0),n,u,depth))
    def finish(self):
        pp=self.faces+self.tabs
        assert all(p.is_valid for p in pp)
        # Merge near-coincident tab roots after computing exact polygon intersections.
        self.poly=sh.union_all([q.buffer(1e-8,join_style=2) for q in pp]).buffer(-1e-8,join_style=2)
        assert self.poly.geom_type=='Polygon' and self.poly.is_valid
        err=abs(sum(p.area for p in pp)-self.poly.area);errors.append(err);assert err<.0001,(self.number,err)
    def loc(self,x,y):
        self.pos=np.array([x,y]);self.placed=translate(self.poly,xoff=x,yoff=y)
    def center(self,x,y):
        a,b,c,d=self.poly.bounds;self.loc(x-(a+c)/2,y-(b+d)/2)

def strip(k,s):
    A,B=flat(k,3); u=unit(A[-1]-A[0]); rot=np.array([u,left(u)]).T;A=A@rot;B=B@rot
    triangles=[]
    for i in range(3):
        for face,src in zip([[A[i],A[i+1],B[i+1]],[A[i],B[i+1],B[i]]],cell(k,s*3+i)):
            triangles.append(Polygon(face))
            for j in range(3):fits.append(abs(np.linalg.norm(face[j]-face[j-1])-np.linalg.norm(src[j]-src[j-1])))
    p=Part(4*k+s+1,k+1,triangles)
    for i in range(3):
        n=3*s+i+1
        p.edge(A[i],A[i+1],(k-1)*12+n if k else 'F%02d'%n,0 if k else 6.5,tip=4.5)
        p.edge(B[i+1],B[i],k*12+n if k<4 else None,5.5 if k<4 else 0,tip=10)
        p.line(A[i],B[i+1],'V')
        if i:p.line(A[i],B[i],'M')
    p.edge(A[3],B[3],49+4*k+s,5.5,tip=[10,11,12,14.5,17][k]);p.edge(B[0],A[0],49+4*k+(s-1)%4)
    p.finish()

def wall_strip(s):
    p=Part(21+s,6,[])
    def v(x,y):return np.array([x,y],float)
    for j in range(4):
        i=4*s+j;x=L*j; b=box(x,0,x+L,20)
        p.edge(v(x+L,20),v(x,20),'T%02d'%(i+1),8,tip=3)
        if not i:
            a=L/2-7;c=L/2+7;b=b-box(a,-1,c,8)
            p.edge(v(x,0),v(a,0),'B1a',7,pad=.6,tip=2.5);p.edge(v(c,0),v(L,0),'B1b',7,pad=.6,tip=2.5)
            for f,g in [(v(a,0),v(a,8)),(v(a,8),v(c,8)),(v(c,8),v(c,0))]:p.line(f,g,'C')
        else:p.edge(v(x,0),v(x+L,0),'B%02d'%(i+1),8,tip=3)
        for z in [2.6,17.1]:
            for a,c in ([(0,L/2-7),(L/2+7,L)] if not i and z<8 else [(x,x+L)]):p.acc.append((v(a,z),v(c,z)))
        p.faces.append(b)
        if j:p.line(v(x,0),v(x,20),'M')
    p.edge(v(4*L,0),v(4*L,20),69+s,6,tip=3);p.edge(v(0,20),v(0,0),69+(s-1)%3);p.finish()

def disk_part(i):
    p=Part(i+24,[6,7,8,7,8][i],[plates[i]])
    for path in (plates[i].exterior,*plates[i].interiors):
        coords=np.asarray(path.coords)
        for a,b in zip(coords,coords[1:]):p.line(a,b,'C')
    if i<3:
        for j in range(12):
            a,b=vert(0,j)[:2],vert(0,j+1)[:2];u=unit(b-a)
            def match(a,b,n):
                segments[n].append((p.number,0,np.linalg.norm(b-a),a,b,None));p.labels.append(((a+b)/2+left(u)*3,n,u,0))
            if not j and not i:
                match(a,a+u*(L/2-7),'B1a');match(b-u*(L/2-7),b,'B1b')
            else:match(a,b,'BTF'[i]+'%02d'%(j+1))
    p.finish()

def arrange():
    for k in range(5):
        for i in range(4):strip(k,i)
        group=parts[-4:];p=group[0];a,b,c,d=p.poly.bounds
        step=.1
        # Check identical shapes at successive translations, including staggered curved boundaries.
        while step<d-b+6:
            if p.poly.distance(translate(p.poly,yoff=step))>=4:break
            step+=.1
        height=3*step+d-b
        print(k+1,'width / height / pitch',round(c-a,2),round(height,2),round(step,2))
        for i,q in enumerate(group):q.loc(105-(a+c)/2,149+height/2-d-i*step)
    for i in range(3):wall_strip(i);parts[-1].center(105,257.3-i*40.1)
    for i in range(5):disk_part(i);parts[-1].center(105,[89.2,201,201,80,80][i])
    for p in parts:
        for q in parts[:p.number-1]:
            if p.page==q.page:assert p.placed.distance(q.placed)>3.9,(p.number,q.number)
    targets=defaultdict(list)
    for n,pair in segments.items():
        assert len(pair)==2,n
        (i,w,length,a,b,t),(j,w0,l,c,d,empty)=sorted(pair,key=lambda z:-z[1]);assert w>0 and not w0 and empty is None
        fits.append(abs(l-length));assert abs(l-length)<1e-6
        # Mirror across the matching edge via reversed boundary order, then check the glue footprint.
        u=unit(b-a);v=unit(c-d);coords=(np.array(t.exterior.coords)-a)@np.array([u,left(u)]).T@np.array([v,left(v)])+d
        loss=min((Polygon(coords)-f).area for f in parts[j-1].faces)
        for other in targets[j]:assert (Polygon(coords)&other).area<.0001,n
        targets[j].append(Polygon(coords))
        if loss>.0001:print(n,'tab outside',loss)
        assert loss<.0001,n
        folds.append([str(n),i,j,round(length,4),w])
    print('Bounds',sh.total_bounds([p.placed for p in parts]),'Max error',max(fits),'tabs',len(folds))
if __name__=='__main__':export_plates();arrange()
