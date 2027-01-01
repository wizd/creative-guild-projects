"""Build normalized sewing lines, pair edges, register accessories and grain."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import numpy as np
from shapely.geometry import Polygon,LineString
from collections import defaultdict
import subprocess,shutil,argparse
ap=argparse.ArgumentParser();ap.add_argument('--revise');ap.add_argument('--standalone',action='store_true');args=ap.parse_args()
rev=json.loads(Path(args.revise).read_text()) if args.revise else {}
# Corrections only along matching longitudinal seams. No anisotropic change on caps.
w=280*float(rev.get('span_factor',1));assert 265<w<300
q=.98;wl=w-4
base=W/'abf.json'
raw=json.loads((base if base.exists() else Path('source/abf.json')).read_text())
assert len(raw['seam_pairs'])==12 and max(p['delta_mm'] for p in raw['seam_pairs'])<=.5
out=Path('patterns');out.mkdir(exist_ok=True);Path('qa').mkdir(exist_ok=True)
def dump(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def rect(x,y,ox=0,oy=0):return [(ox,oy),(ox+x,oy),(ox+x,oy+y),(ox,oy+y)]
def cap(left,k=1):return [((D-y if left else y)*k,z*k) for y,z in (C,A,B)]
net=[rect(w,F),rect(w,H),rect(w,D/2),rect(w,D/2),cap(True),cap(False),rect(76,70),rect(46,33),rect(240,36),rect(wl,(F+H+D)*q),cap(True,q),cap(False,q)]
names=['68  CA','52  AB','38  BM','38  MC','Left','Right','Phone','Pod','Rail','Wrap','Liner L','Liner R']
ids=['P%02d'%i for i in range(1,10)]+['L01','L02','L03'];pieces={};pairs=[]
for i,(pid,poly,name) in enumerate(zip(ids,net,names)):
    disto=dict(min_stretch=1,max_stretch=1,max_angle_deg=0)
    if i<6:
        uv=raw['islands'][i];disto=uv['distortion'];source=Polygon(uv['boundary_mm']);ref=Polygon(poly)
        if w==280:assert abs(source.area-ref.area)/ref.area<.00015 and abs(source.length-ref.length)<.05
    pieces[pid]=dict(id=pid,name=name,cut_qty=6 if i==8 else 1,boundary_mm=poly,distortion=disto,fabric=['V','K','L'][0 if i<6 else 1 if i<9 else 2],seam_segments=[],marks=[],labels=[],notches=[],turning_slot=None)
def point(a,b,t):return tuple((1-t)*x+t*y for x,y in zip(a,b))
def mark(pid,pts,kind='loc'):
    pieces[pid]['marks'].append(dict(kind=kind,points=pts))
def label(pid,x,y,text,h=3,rot=0):pieces[pid]['labels'].append([x,y,text,h,rot])
def notch(pid,a,b,t):
    x,y=point(a,b,t);l=dist(a,b);dx=(b[1]-a[1])/l;dy=(a[0]-b[0])/l
    if not Polygon(pieces[pid]['boundary_mm']).contains(__import__('shapely').Point(x-dx,y-dy)):dx,dy=-dx,-dy
    pieces[pid]['notches'].append(dict(p_out=[x+8*dx,y+8*dy],p_in=[x+5*dx,y+5*dy]))
def pair(s,p,a,b,u,c,d,double=False):
    la=dist(a,b);lb=dist(c,d);assert abs(la-lb)<.01
    pairs.append(dict(seam_id=s,piece_a=p,piece_b=u,len_a_mm=round(la,4),len_b_mm=round(lb,4),delta_mm=round(abs(la-lb),6)))
    for pid,other,v,z in [(p,u,a,b),(u,p,c,d)]:
        pieces[pid]['seam_segments'].append(dict(seam_id=s,pair_piece=other,points=[v,point(v,z,.5),z],length_mm=dist(v,z)))
        for t in ([.5-3/la,.5+3/la] if double else [.5]):notch(pid,v,z,t)
for s,p,u,y in [('S1','P01','P02',F),('S2','P04','P01',D/2),('S5','P02','P03',H),('S8','P03','P04',D/2)]:
    pair(s,p,(0,y),(w,y),u,(0,0),(w,0),s in ('S2','S8'))
    for pid,t in [(p,y-5),(u,5)]:label(pid,44,t,s+' / '+dict(S1='A',S2='C',S5='B',S8='M')[s])
for j,(side,x) in enumerate([('P05',0),('P06',w)]):
    c,a,b=pieces[side]['boundary_mm'];m=point(b,c,.5)
    for i,(v,z,h,num) in enumerate([(c,a,F,3),(a,b,H,6),(b,m,D/2,9),(m,c,D/2,11)]):
        pid=ids[i];s='S'+str(num+j);pair(s,pid,(x,0),(x,h),side,v,z,i in [1,3]);label(pid,6 if x==0 else w-6,h/2,s,3,90)
        mid=point(v,z,.5);v1=point(mid,((c[0]+a[0]+b[0])/3,Z/3),.13);label(side,*v1,s,2.6)
    for letter,pt in zip('CABM',[c,a,b,m]):
        label(side,*point(pt,((c[0]+a[0]+b[0])/3,Z/3),.095),letter,3.3)
    notch(side,b,c,.5)
for pid,y in [('P03',D/2),('P04',0)]:
    pieces[pid]['turning_slot']=dict(start=[10,y],end=[w-10,y],length_mm=w-20)
    label(pid,w/2,y+(-6 if y else 6),f'ZIP    {w-20:g} mm    /    10 + 10',3)
    for x in (10,w-10):mark(pid,[(x,y-4),(x,y+4)],'zip')
for pid,s,tag in [('P01',23,'C  68   LIP'),('P01',F-23,'A  52   FOOT'),('P02',23,'A  52   LIP'),('P02',H-23,'B  38   FOOT'),('P03',23,'B  38   LIP'),('P04',D/2-23,'C  68   FOOT')]:
    for dy in [-12,12]:mark(pid,[(w/2-120,s+dy),(w/2+120,s+dy)],'rail')
    for x in (w/2-120,w/2+120):mark(pid,[(x,s-12),(x,s+12)])
    label(pid,w/2,s,'P09    /    '+tag,3.5)
for x in (w/2-62,w/2+62):
    v=rect(24,25,x-12,50.5);mark('P02',v+[v[0]]);mark('P02',[v[0],v[2]]);mark('P02',[v[1],v[3]])
label('P02',w/2,63,'HANDLE   /   25 x 180')
for z in (40,102):
    for yy in (41-8,41+8):mark('P05',[(D-yy,z-6),(D-yy,z+6)])
    label('P05',D-41,z,'E',2.5)
for pid,x,y,ww,hh in [('P07',26,9,76,70),('P08',102,9,46,33)]:
    vv=rect(ww,hh,x,y);mark('P06',[vv[3],vv[0],vv[1],vv[2]],'patch');label('P06',x+ww/2,y+hh*.45,pid,3)
    label(pid,ww/2,hh-5,'OPEN / 8',2.6);notch(pid,(0,0),(ww,0),.5);mark('P06',[(x+ww/2,y-2),(x+ww/2,y+2)])
for y in [0,36]:notch('P09',(0,y),(240,y),.5)
label('P09',120,7,'240 mm   /   FOLD BOTH ENDS   /   36 TO 24   /   STRETCH ACROSS',2.7)
per=q*(D+F+H)
pair('T1','L01',(0,0),(wl,0),'L01',(0,per),(wl,per),True)
for x,side,off in [(0,'L02',2),(wl,'L03',5)]:
    c,a,b=pieces[side]['boundary_mm'];t=0
    for j,(v,z,l,tag) in enumerate([(b,c,D,'BC'),(c,a,F,'CA'),(a,b,H,'AB')]):
        u=t+l*q;sid='T'+str(off+j);pair(sid,'L01',(x,t),(x,u),side,v,z,j==2)
        label('L01',7 if x==0 else wl-7,(t+u)/2,sid+'  '+tag,3,90)
        label(side,*point(point(v,z,.5),((c[0]+a[0]+b[0])/3,q*Z/3),.17),sid+' '+tag)
        if j<2:notch('L01',(x,0),(x,per),u/per)
        t=u
for t,tag in [(D*q,'C'),((D+F)*q,'A')]:mark('L01',[(0,t),(wl,t)],'fold');label('L01',wl/2,t+6,'FOLD   /   '+tag)
pieces['L01']['turning_slot']=dict(start=(wl/2-60,0),end=(wl/2+60,0),length_mm=120)
for y in (0,per):label('L01',wl/2,6 if y==0 else y-6,'T1   B   /   LEAVE 120   /   LADDER');mark('L01',[(wl/2-60,y),(wl/2+60,y)],'zip')
fabric=dict(name='Stabilized crystal velvet + knit + optional liner',roll_width_mm=1600,gsm=260,warp_scale=1,weft_scale=1,seam_allowance_mm=8,min_turn_width_mm=15,pile_silhouette_offset_mm=0,nap_strict=True,pile_mm=1.5)
dump(W/'fabric.json',{'pt':fabric});dump(W/'blocks.json',dict(islands=list(pieces.values()),seam_pairs=pairs))
# The optional CLI step produces the basic cutting blocks. Final CAD uses the same offsets with dedicated markings.
if not args.standalone:
    cmd=['plush','pattern',str(W/'blocks.json'),'--out',str(W/'base'),'--fabric','pt','--fabrics-file',str(W/'fabric.json')]
    if args.revise:
        if set(rev)-{'span_factor'}:raise ValueError('Use span_factor only; asymmetric weft corrections break paired seams')
        cmd+=['--revise',args.revise]
    subprocess.run(cmd,check=True)
    engine=json.loads((W/'base/pattern_manifest.json').read_text())
for i,(pid,p) in enumerate(pieces.items()):
    shape=Polygon(p['boundary_mm']);cut=shape.buffer(8,join_style=2,mitre_limit=2)
    if not args.standalone:
        actual=engine['pieces'][i];assert cut.symmetric_difference(Polygon(actual['cut_poly'])).area<.01
        p['cut_poly']=actual['cut_poly']
    else:
        ccw=shape if shape.exterior.is_ccw else Polygon(p['boundary_mm'][::-1])
        p['cut_poly']=list(ccw.buffer(8,join_style=2,mitre_limit=2).exterior.coords)[:-1][::-1]
    x,y,u,v=cut.bounds;l,h=u-x,v-y
    # Functional clearances of open patches and stretched rail sleeve. No bag inversion on flat trims.
    turn=[w-20]*6+[76,46,24]+[120]*3
    p.update(sew_poly=p['boundary_mm'],seam_allowance_mm=8,cut_bbox=dict(xmin=x,ymin=y,xmax=u,ymax=v,w=l,h=h),sew_area_mm2=shape.area,cut_area_mm2=cut.area,min_channel_width_mm=turn[i],turn_measure='usable opening or rail stitch spacing',sew_perimeter_mm=shape.length,relief_clips=[])
    cx,cy=shape.centroid.coords[0];tx,ty=cx,cy;size=4
    if i in (4,5,10,11):tx,ty=(D-58 if i in (4,10) else 58),91;size=3.3
    if i==7:size=2.5;ty=13
    if i==8:size=3.4;ty=21
    if i==2:ty-=7
    if i==3:ty+=7
    label(pid,tx,ty,f'{pid}   {p["name"]}   x{p["cut_qty"]}',size)
    if i<4:label(pid,tx,ty-8,f'V   /   SA 8   /   {w:g} x {shape.bounds[3]:.2f} mm',2.8)
    if i==9:label(pid,tx,ty-9,'L   /   PP ONLY   /   98%   /   SA 8',3)
    ax,ay,al=[(40,F/2,36),(40,H/2,36),(33,55,22),(33,43,22),(D-66,68,24),(87,55,21),(10,35,21),(6,15,12),(18,20,17),(50,per/2,50),(D-65,54,30),(65,54,30)][i]
    p['nap_arrow']=dict(start=[ax,ay+al/2],end=[ax,ay-al/2]);label(pid,ax+5,ay,'NAP' if i<6 else 'G',2.4,90)
placements=[];stock={}
for fam,locs,gsm in [('V',[(0,10,10),(1,325,10),(2,640,10),(3,640,133),(4,956,10),(5,1196,10)],260),('K',[(8,10+263*j,274) for j in range(6)]+[(6,10,334),(7,115,334)],215),('L',[(9,10,450),(10,335,450),(11,575,450)],105)]:
    area=0;ends=[]
    for i,x,y in locs:
        p=pieces[ids[i]];bb=p['cut_bbox'];pl=dict(piece_id=ids[i],x=x,y=y,w=bb['w'],h=bb['h'],mirrored=False,fabric=fam);placements.append(pl);area+=p['cut_area_mm2'];ends.append(y+bb['h']);assert x+bb['w']<1600
    stock[fam]=dict(area_m2=area/1e6,cut_g=area/1e6*gsm,gsm=gsm,marker_m=(max(ends)-min(y for i,x,y in locs)+20)/1000,offset_y=min(y for i,x,y in locs)-10)
manifest=dict(fabric=fabric,fabric_key='PT 110',piece_count_unique=len(ids),piece_count_total=len(placements),seam_allowance_mm=8,pieces=list(pieces.values()),seam_pairs=pairs,stock=stock,nesting=dict(used_width_mm=1595,used_length_mm=1050,placements=placements,linear_meters_per_pc=round(sum(f['marker_m'] for f in stock.values()),3)),files=dict(dxf='patterns/patterns_aama.dxf',plt='patterns/patterns.plt',pdf='patterns/patterns_a4_1to1.pdf',svg='patterns/patterns.svg'),units='mm',span=w)
dump(W/'draft.json',manifest);print(stock)
