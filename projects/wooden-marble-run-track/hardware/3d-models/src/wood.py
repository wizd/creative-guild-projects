"""Twin Circuit, MIT. The same closed loops drive DXF and 3D solids."""
from model import *
from pathlib import Path
import numpy as np, ezdxf, manifold3d as mf
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
from math import sin, cos, tan, degrees, radians, pi
names=['LongBed','ShortBed','LongWall','ShortWall','Bend','Outer','Inner','Dock','Rocker','Side','Throat','Ring2','Ring3','Ring4','Rim']
labels=['长坡底板','短坡底板','长坡立边','短坡立边','螺旋转台','外弯护栏','内弯护栏','发球台','摇板底','摇板侧耳','漏斗喉圈','漏斗第二圈','漏斗第三圈','漏斗第四圈','漏斗围圈']
def curve(r,a=0,b=pi/2):
    u=np.linspace(a,b,int(np.ceil(abs(b-a)*PARAMS['segments']/(pi/2)))+1)
    return np.stack((r*np.cos(u),r*np.sin(u)),axis=1).tolist()
def circ(r):return curve(r,0,2*pi)[:-1]
def rect(l,h,x=0,y=0):return [[x,y],[x+l,y],[x+l,y+h],[x,y+h]]
def shapes(p):
    T=p['board'];lane=p['lane'];w=lane+2*T;R=p['rad'];outer=R+w/2;inner=R-w/2;N=p['notch'];H=p['rail'];D={}
    for i,(key,tag) in enumerate([('long','L'),('short','S')],1):
        a=pitch(p,tag);length=(p[key]-2*p['seam'])/cos(a);skew=H*tan(a)
        D[i]=[rect(length,w,0,-w/2)];D[i+2]=[[[0,0],[length,0],[length-skew,H],[-skew,H]]]
    D[5]=[[[N,0]]+curve(outer)+[[0,N],[N,N]]]
    for i,r in [(6,outer),(7,inner+T)]:D[i]=[curve(r)+curve(r-T,pi/2,0)]
    c=p['stem'];m=p['launch']
    D[8]=[[[-m,-outer],[0,-outer],[0,-inner],[0,-inner+2*T],[c,-c],[c,c],[-c,c],[-m,-inner]]]
    L=p['rock_left'];F=p['rock_right'];drop=p['ax_drop'];B=p['boss'];D[9]=[rect(L+F,lane,-L,-lane/2)]
    D[10]=[[[-L,-T],[-B*2,-T]]+[[x,y-drop] for x,y in curve(B,pi,2*pi)]+[[B*2,-T],[F,-T],[F,H],[-L,H]],[[x,y-drop] for x,y in circ(p['axle']/2+p['ax_play'])]]
    r=p['bowl_r'];s=p['throat']/2;inc=p['ring_step']/2
    for i in range(4):D[11+i]=[circ(r),circ(s+i*inc)]
    u=s+4*inc;A=pi-math.asin(p['mouth']/2/r);B=pi-math.asin(p['mouth']/2/u)
    D[15]=[curve(r,-A,A)+curve(u,B,-B)]
    return {k:[np.asarray(poly,float) for poly in v] for k,v in D.items()}

def nest(p,D):
    # Hand nests for the stock configuration. Validate again after changing the dimensions.
    plates=[[],[]]
    def put(sheet,i,x,y,angle=0):
        a=radians(angle);P=[arr@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]]) for arr in D[i]]
        shift=np.array([x,y])-P[0].min(axis=0);plates[sheet].append((i,[v+shift for v in P]))
    y=4.
    for i in [1]*4+[3]*8:
        put(0,i,4,y);y+=np.ptp(D[i][0][:,1])+1.5
    for i in range(8):put(0,5,285+64*(i%2),4+61*(i//2))
    for j,i in enumerate([9,10,10]):put(0,i,4+j*104,250)
    put(0,8,321,246,90)
    y=2.5
    for i in [2]*2+[4]*4:
        for x in [4,176]:put(1,i,x,y)
        y+=np.ptp(D[i][0][:,1])+1.5
    for j in range(2):put(1,15,354,3+58*j)
    for j in range(9):put(1,min(11+j,15),244+57.5*(j%3),y+57*(j//3))
    for j in range(8*p['layers']):
        put(1,6,3+j*p['arc_pitch'],y,-45);put(1,7,3+j*p['arc_pitch'],y+91,-45)
    return plates

def dxf(path,parts):
    doc=ezdxf.new('R2010',units=4);doc.layers.add('CUT',color=1);m=doc.modelspace()
    for i,loops in parts:
        for a in reversed(loops):m.add_lwpolyline(a,close=True,dxfattribs={'layer':'CUT'})
    doc.saveas(path);read=ezdxf.readfile(path);assert read.units==4 and not read.audit().errors
    ents=list(read.modelspace());k=0;out=[]
    for i,loops in parts:
        arr=[]
        for pts in reversed(loops):
            ent=ents[k];k+=1;assert ent.closed and ent.dxf.layer=='CUT';q=np.array(ent.get_points('xy'));assert np.allclose(pts,q,atol=1.e-6);arr.insert(0,q)
        out.append((i,arr))
    assert k==len(ents);return out

def check(p,items):
    rects=[];sh=[];margin=1e6
    for i,loops in items:
        a=loops[0];low=a.min(axis=0);high=a.max(axis=0);margin=min(margin,*low,p['sheet_x']-high[0],p['sheet_y']-high[1]);rects.append((low,high))
        s=mf.CrossSection(loops,mf.FillRule.EvenOdd);assert s.num_contour()==len(loops) and len(s.decompose())==1;sh.append(s)
    assert margin>2.4,margin
    inflate=[s.offset(p['nest_gap']/2,circular_segments=32) for s in sh]
    for j,(a,b) in enumerate(rects):
        for k,(c,d) in enumerate(rects[:j]):
            if (a>d+p['nest_gap']).any() or (c>b+p['nest_gap']).any():continue
            assert (inflate[j]^inflate[k]).area()<1.e-6,(items[j][0],items[k][0],j,k,a,c)
    return dict(pieces=len(items),loops=sum(len(v) for i,v in items),margin_mm=round(float(margin),3),gap_at_least=p['nest_gap'],area_mm2=round(sum(s.area() for s in sh),2))

def font(n):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n,index=2)
def sheet(path,items,s):
    f=5;img=Image.new('RGB',(2230,1740),'#f4f2ec');d=ImageDraw.Draw(img);d.text((64,26),'双圈   /   木片分拣图     '+s+'      •      A3     420 × 297 mm',font=font(48),fill='#173a40');d.rectangle((65,132,2165,1617),fill='white',outline='#71817b',width=2)
    for i,loops in items:
        for j,a in enumerate(loops):
            pts=[(65+x*f,1617-y*f) for x,y in a];d.polygon(pts,fill='white' if j else ('#f0c481' if i in [1,2,5,9,8] else '#abe0d0' if i in [3,4,6,7,10] else '#ffa279'),outline='#174452',width=2)
        x,y=(loops[0].max(axis=0)+loops[0].min(axis=0))/2
        if i not in (6,7):d.text((65+x*f,1617-y*f),f'{i:02}',anchor='mm',font=font(31),fill='#123d44')
    foot='01 / 03  长坡底板与立边       05  转台       08  发球台       09 / 10  摇板与侧耳' if s=='A' else '02 / 04  短坡底板与立边      下方密排 · 长弧 06 × 40，短弧 07 × 40      11–15  漏斗'
    d.text((65,1640),foot,font=font(32),fill='#174452');img.save(path)

def laser(p,out):
    dest=out/'laser_cut';one=dest/'single';one.mkdir(parents=True,exist_ok=True);D=shapes(p);plates=nest(p,D);counts=Counter(i for pl in plates for i,q in pl);stats={}
    for k,loops in D.items():
        dxf(one/f'{k:02}_{names[k-1]}.dxf',[(k,[a-loops[0].min(axis=0) for a in loops])])
    for name,pl in zip('AB',plates):
        read=dxf(dest/f'A3_{name}.dxf',pl);stats[name]=check(p,read)
        if Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').exists():sheet(dest/f'key_{name}.png',read,name)
    return stats,counts
if __name__=='__main__':print(laser(PARAMS,Path('output')))
