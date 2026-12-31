"""ShibaFlip production net. Run from project root. No network or proprietary modules."""
import sys, json, argparse,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blocks import *
import numpy as np
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import nearest_points
from shapely.geometry.polygon import orient
from shapely.ops import substring
from collections import defaultdict
ap=argparse.ArgumentParser();ap.add_argument('--out',default='patterns');ap.add_argument('--revise');ap.add_argument('--raw',action='store_true');args=ap.parse_args()
out=Path(args.out);out.mkdir(exist_ok=True,parents=True)
rev=json.loads(Path(args.revise).read_text()) if args.revise else {}
u=rev.get('U_scale',1.0);b=rev.get('ball_scale',1.0);eye=rev.get('eye_spacing_mm',72.)
assert .93<u<1.08 and .98<=b<1.06 and 62<=eye<=78
P={};pairs=[];SA=7
mat={'G':['Honey / gold',240],'C':['Milk / ivory',240],'L':['Dense stretch liner',170],'T':['Lagoon / teal',220]}
def arr(a):return np.array(a,dtype=float)
def pts(a):return arr(a).round(6).tolist()
def chain(*edges):
    q=[]
    for e in edges:
        for v in e:
            if not q or dist(q[-1],v)>1e-5:q.append(v)
    if dist(q[0],q[-1])<1e-5:q.pop()
    return arr(q)
def length(e):return LineString(e).length
def at(e,d):return arr(LineString(e).interpolate(d).coords[0])
def sub(e,a,z):return arr(substring(LineString(e),a,z).coords)
def ellipse(x,y,rx,ry,angle=0):
    t=np.linspace(0,2*pi,65);a=radians(angle);return np.array([x+rx*np.cos(t)*cos(a)-ry*np.sin(t)*sin(a),y+ry*np.sin(t)*cos(a)+rx*np.cos(t)*sin(a)]).T
def curve(a,b,c,d,n=32):
    t=np.linspace(0,1,n+1)[:,None];return (1-t)**3*arr(a)+3*t*(1-t)**2*arr(b)+3*t*t*(1-t)*arr(c)+t**3*arr(d)
def measure(vs,faces,uv):
    # Same face area root and corner-angle metric as the reference SLIM audit.
    st=[];ang=[]
    for n in (3,4):
        ii=[i for i,f in enumerate(faces) if len(f)==n]
        if not ii:continue
        xyz=arr(vs)[np.array([faces[i] for i in ii])];xy=arr([uv[i] for i in ii]);xy=np.pad(xy,((0,0),(0,0),(0,1)))
        def norm(x):return np.linalg.norm(x,axis=-1)
        def area(x):return sum(norm(np.cross(x[:,j]-x[:,0],x[:,j+1]-x[:,0])) for j in range(1,n-1))/2
        def corners(x):
            s=np.roll(x,-1,axis=1)-x;t=np.roll(x,1,axis=1)-x
            return np.degrees(np.arccos(np.clip((s*t).sum(axis=2)/(norm(s)*norm(t)),-1,1)))
        st.extend(np.sqrt(area(xy)/area(xyz)));ang.append(np.abs(corners(xyz)-corners(xy)).max())
    return dict(min_stretch=round(float(min(st)),5),max_stretch=round(float(max(st)),5),max_angle_deg=round(float(max(ang)),3))
v,f,t,uv=sphere();ball=measure(v,f,[arr(h)*b for h in uv]);print('B',ball)
v,f,t=shell();ff=[face for face,tag in zip(f,t) if tag=='deck1']
def deckdist(k):return measure(v,ff,[arr([v[j][:2] for j in face])*k for face in ff])
def uniform(k=1):return dict(min_stretch=k,max_stretch=k,max_angle_deg=0.)
def put(i,name,m,q,a,width,nap,label,d=None,mirror=False):
    p=orient(Polygon(a),1);assert p.is_valid,i
    cut=orient(p.buffer(SA,join_style=2,mitre_limit=1.8),1);assert cut.is_valid and not cut.interiors
    x,y,X,Y=cut.bounds
    P[i]=dict(id=i,name=name,fabric=m,cut_qty=q,mirror_pair=mirror,seam_allowance_mm=SA,sew_poly=pts(p.exterior.coords[:-1]),cut_poly=pts(cut.exterior.coords[:-1]),cut_bbox=dict(xmin=x,ymin=y,xmax=X,ymax=Y,w=X-x,h=Y-y),sew_area_mm2=round(p.area,3),cut_area_mm2=round(cut.area,3),sew_perimeter_mm=round(p.length,4),min_channel_width_mm=round(float(width),2),distortion=d or uniform(),nap_arrow=dict(start=pts(nap[0]),end=pts(nap[1])),label=pts(label),notches=[],relief_clips=[],seam_segments=[],landmarks=[],turning_slot=None,marks=[],text=[])
def mark(i,e,kind='register'):P[i]['marks'].append(dict(kind=kind,points=pts(e)))
def text(i,pos,s,size=3.2):P[i]['text'].append([pts(pos),s,size])
def tick(i,v,kind='match',relief=False):
    p=P[i];cut=Polygon(p['cut_poly']);a=Point(v);c=arr(nearest_points(a,cut.exterior)[1].coords[0]);t=c-arr(v);t=t/np.linalg.norm(t)
    h=dict(p_in=pts(c-(3.5 if relief else 2.5)*t),p_out=pts(c),sew_xy=pts(v),kind=kind)
    key='relief_clips' if relief else 'notches'
    if h not in p[key]:p[key].append(h)
def slot(i,e,start,end,code):
    seg=sub(e,start,end);mark(i,seg,code);tick(i,seg[0],code);tick(i,seg[-1],code)
    if code in ['ZIP','TURN','FILL']:P[i]['turning_slot']=dict(start=pts(seg[0]),end=pts(seg[-1]),path=pts(seg),length_mm=round(length(seg),3),type=code)
    return seg
def pair(s,i,e,j,g,desc='',count=1,n=3):
    la,lb=length(e),length(g);assert abs(la-lb)<.5,(s,la,lb)
    pairs.append(dict(seam_id=s,piece_a=i,piece_b=j,len_a_mm=round(la,5),len_b_mm=round(lb,5),delta_mm=round(abs(la-lb),6),description=desc,repeat=count))
    for x,h,other in [(i,e,j),(j,g,i)]:
        P[x]['seam_segments'].append(dict(seam_id=s,pair_piece=other,points=pts(h),length_mm=round(length(h),5)))
        for z in range(1,n+1):tick(x,at(h,length(h)*z/(n+1)))

def strip(e,side):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))];h=arr([height(y)/2 for x,y in e]);s-=s[-1]/2
    return np.c_[s,side*h]
outer,inner=map(arr,rails());o=strip(outer,1);a=strip(inner,1);zero=o*[1,0];low=o*[1,-1];bot=a*[1,-1]
# Top and bottom are projected onto XY. Both wall edges follow the exact 3D rim length.
# Match that rim in XY by solving the axial increments station by station instead.
for w,h,rail in [(o,low,outer),(a,bot,inner)]:
    dx=np.sqrt((np.diff(rail,axis=0)**2).sum(axis=1)-np.diff(w[:,1])**2);s=np.r_[0,np.cumsum(dx)];w[:,0]=h[:,0]=s-s[-1]/2
zero[:,0]=o[:,0];zipedges=[]
for i,m in [('A1','G'),('A2','C'),('L1','L')]:
    k=u*(.97 if m=='L' else 1);qty=4 if m=='L' else 1
    put(i,{'A1':'Crown','A2':'Base','L1':'Core deck'}[i],m,qty,chain(outer,inner[::-1])*k,82*k,arr([[-107,42],[-107,-28]])*k,[0,105*k],deckdist(k))
    for r in inner[16+L+3:16+L+N:5]:tick(i,r*k,'relief',True)
    for r in [outer[0],outer[-1]]:tick(i,r*k,'tip')
    for r in [-1,1]:text(i,[r*107*k,-117*k],'TIP '+('L' if r<0 else 'R'))
for i,m,t1,t2,nm,qty in [('A3','G',o,zero,'Upper zip',1),('A4','C',zero,low,'Lower zip',1),('A5','C',a,bot,'Throat',1),('L2','L',o,low,'Core outer',2),('L3','L',a,bot,'Core inner',2)]:
    k=u*(.97 if m=='L' else 1);x=190 if i in ['A3','A4','L2'] else 145;h=(t1[len(t1)//2,1]+t2[len(t2)//2,1])/2
    # The developed wall differs in X only by the rise correction.
    e=inner if i in ('A5','L3') else outer
    # Measure every wall cell after trueing using top/bottom tangents.
    space=[];uv2=[];faces=[]
    for v1,v2 in zip((t1,t2),(0,1)):
        space.extend([[xx,yy,z] for (xx,yy),(_,z) in zip(e,v1)])
    for j in range(len(e)-1):
        faces.append([j,j+1,j+1+len(e),j+len(e)]);uv2.append(arr([t1[j],t1[j+1],t2[j+1],t2[j]])*k)
    d=measure(space,faces,uv2)
    put(i,nm,m,qty,chain(t1,t2[::-1])*k,(t1[:,1]-t2[:,1]).min()*k,arr([[x,h+12],[x,h-12]])*k,[-x*k,h*k],d)
    text(i,[-t1[-1,0]*k+19,h*k],'L');text(i,[t1[-1,0]*k-19,h*k],'R')
    if i in ['A3','A4']:
        c=length(zero)*k/2;zipedges.append(slot(i,zero*k,c-ZIP/2,c+ZIP/2,'ZIP'));text(i,[0,h*k],'Z1  |  REVERSIBLE ZIP 270  |  Z2',3.6)
    if i=='L2':
        center=length(o)*k/2;slot(i,o*k,center-60,center+60,'FILL');text(i,[0,20],'120  CORE PORT')
for deck,wall,s,edge,w in [('A1','A3','U1',outer,o),('A2','A4','U2',outer,low),('A1','A5','U3',inner,a),('A2','A5','U4',inner,bot)]:pair(s,deck,edge*u,wall,w*u,n=7)
for side,j in [('L',0),('R',-1)]:
    pair('H'+side,'A3',arr([o[j],zero[j]])*u,'A5',arr([a[j],[a[j,0],0]])*u,n=1)
    pair('D'+side,'A4',arr([zero[j],low[j]])*u,'A5',arr([[a[j,0],0],bot[j]])*u,n=1)
for code,seg in [('XL',sub(zero*u,0,length(zero)*u/2-135)),('XR',sub(zero*u,length(zero)*u/2+135,length(zero)*u))]:pair(code,'A3',seg,'A4',seg,n=2)
k=.97*u
for z in [-60,60]:tick('L1',at(outer*k,length(outer)*k/2+z),'port on top only')
for s,j,e,w in [('I1','L2',outer,o),('I2','L2',outer,low),('I3','L3',inner,a),('I4','L3',inner,bot)]:pair(s,'L1',e*k,j,w*k,'one per bag',2,7)
for j,s in [(0,'I5'),(-1,'I6')]:pair(s,'L2',arr([o[j],low[j]])*k,'L3',arr([a[j],bot[j]])*k,'one per bag',2,1)
# Symmetric tabs captured in the crown/throat seam, 16 mm either side of the anchor.
anchors=[]
for sign in [-1,1]:
    c=(pi*W/2+25)*u if sign<0 else length(inner)*u-(pi*W/2+25)*u
    for i,e in [('A1',inner),('A5',a)]:
        q=slot(i,e*u,c-16,c+16,'TAB');
        if i=='A1':anchors.append(q)
        text(i,[sign*97*u,-76] if i=='A1' else [q[:,0].mean(),22],'TAB 32',3)
# Face in the centre, split back on the reverse zip, side gores share the same pole marks.
left=arr(gore(-30))*b;right=arr(gore(30))*b;mid=arr(gore(0))*b
names=['Rear L','Hip L','Cheek L','Face','Cheek R','Hip R','Rear R'];E={}
for j,nm in enumerate(names):
    i='B'+str(j+1);l=mid if j==0 else left;r=mid if j==6 else right;E[i]=(l,r);half=j in [0,6];x=28*(1 if j==0 else -1) if half else 0
    put(i,nm,'G',1,chain(l,r[::-1]),ZIP,[[x*.47,107],[x*.47,85]],[x,53 if half else 72],ball)
    if half:
        c=length(mid)/2;zipedges.append(slot(i,mid,c-135,c+135,'ZIP'));text(i,[x,0],'ZIP 270');text(i,[x*.35,-126],'Z1');text(i,[x*.35,127],'Z2')
for j in range(1,7):
    i='B'+str(j);h='B'+str(j+1);pair('G'+str(j),i,E[i][1],h,E[h][0],n=5)
for s,seg in [('P1',sub(mid,0,c-135)),('P2',sub(mid,c+135,2*c))]:pair(s,'B1',seg,'B7',seg,n=1)
pair('ZL','A3',zipedges[0],'B1',zipedges[2],'tape 1, Z1 to Z1',n=1);pair('ZR','A4',zipedges[1],'B7',zipedges[3],'tape 2, Z1 to Z1',n=1)
for i in ['B1','B7']:
    slot(i,mid,length(mid)-21,length(mid)-6,'LOOP');text(i,[6.5 if i=='B1' else -6.5,144],'LOOP',2.1)
ears=[]
for j in (3,4):
    for i,e in [('B'+str(j),right),('B'+str(j+1),left)]:
        h=length(e);seg=slot(i,e,h-99,h-37,'EAR');text(i,at(e,h-68)*[.60,1],'EAR',2.7)
        if i=='B4':ears.append(seg)
for i,e in [('B5',right),('B6',left)]:
    h=length(e)/2;tail=slot(i,e,h-53,h-19,'TAIL');text(i,at(e,h-36)*[.63,1],'TAIL',2.7)
# Front embroidery and the milk-colour print boundary are mapped from the same spherical design as the scene.
for i,lo in [('B3',-60),('B4',0),('B5',60)]:
    border=[]
    for angle in np.linspace(lo-30,lo+30,101):
        z=bib(angle);border.append(flat(radians(angle-lo),asin(z/B)))
    mark(i,arr(border)*b,'MILK');text(i,[0,-91],'IVORY BELOW',3)
for side in [-1,1]:
    for kind,x,y,rx,ry,angle in [('Eye',eye/2,8,7,9,0),('Brow',32,31,10,5,-side*17),('Blush',45,-9,7,4,side*8)]:
        xx=x*side;mark('B4',ellipse(xx,y,rx,ry,angle),kind);P['B4']['landmarks'].append(dict(name=kind+str(side),xy=[xx,y]))
    mark('B4',curve([0,-15],[4*side,-24],[13*side,-23],[18*side,-15]),'Smile')
mark('B4',chain(curve([-10,-6],[-10,1],[10,1],[10,-6]),curve([10,-6],[4,-15],[-4,-15],[-10,-6])),'Nose');mark('B4',[[0,-11],[0,-15]],'Smile')
for z in [-60,49]:
    mark('B4',[[-3,z],[3,z]]);mark('B4',[[0,z-3],[0,z+3]]);P['B4']['landmarks'].append(dict(name='Hoop',xy=[0,z]))
# Small parts
side=curve([-31,0],[-32,15],[-18,65],[0,65]);ear=chain(side,side[::-1]*[-1,1]);base=[[-31,0],[31,0]]
for i,m in [('E1','G'),('E2','C')]:
    put(i,'Ear '+m,m,2,ear,62,[[0,49],[0,32]],[0,18]);slot(i,base,0,62,'TURN');tick(i,[0,0]);text(i,[0,6],'EAR 62',2.8)
pair('E','E1',ear,'E2',ear,'per ear',2);pair('EL','E1',base,'B4',ears[0],n=1);pair('ER','E1',base,'B4',ears[1],n=1)
ang=np.linspace(radians(-100),radians(160),121);r=34;g=np.c_[np.cos(ang),np.sin(ang)];z=np.linspace(ang[-1],ang[-1]+pi,48);c=chain(51*g,r*g[-1]+17*np.c_[np.cos(z),np.sin(z)],17*g[::-1]);root=[c[-1],c[0]]
put('T1','Curl','G',2,c,34,[[35,10],[35,-11]],[0,34],mirror=True);slot('T1',root,0,34,'TURN');mark('T1',[17*g[95],51*g[95]],'MILK');text('T1',[-31,10],'TIP',2.5)
pair('T','T1',c,'T1',c,'reflected mate',n=5);pair('TR','T1',root,'B5',tail,n=1)
for j in range(8,116,10):tick('T1',17*g[j],'relief',True)
for i in ['S1','S2']:
    p=arr([[0,0],[92,0],[92,32],[0,32]]);put(i,'Snap '+i[-1],'T',2,p,32,[[26,25],[26,8]],[48,17]);slot(i,[[0,0],[0,32]],0,32,'TURN');pair('K'+i[-1],i,p,i,p,n=1);pair('V'+i[-1],i,[[0,0],[0,32]],'A1',anchors[int(i[-1])-1],n=1)
    for x in ([76] if i=='S1' else [61,78]):mark(i,ellipse(x,16,5,5),'SNAP');P[i]['landmarks'].append(dict(name='Inner ply only',xy=[x,16]))
# Decorative stitching on the exposed S2 face, between tip and snap, and embroidered eye lights.
for x,y,r in [(84,15,3.4),(80,20,1.25),(84,21,1.25),(88,20,1.25)]:mark('S2',ellipse(x,y,r,r*.79),'PAW')
for side in (-1,1):mark('B4',ellipse(side*eye/2-2,11,1.8,2.1),'Glint')
text('T1',[21,-26],'1 + 1 MIRROR',2.6)
put('F1' ,'Zip flap','G',2,[[-140,0],[140,0],[140,36],[-140,36]],36,[[-90,28],[-90,7]],[0,28]);mark('F1',[[-140,18],[140,18]],'FOLD');text('F1',[0,8],'FOLD 18   /   ZIP 270 + 5 EACH END')
for x in [-135,0,135]:tick('F1',[x,0]);tick('F1',[x,36])
pair('F','F1',[[-140,0],[140,0]],'F1',[[-140,36],[140,36]],'folded lip',2,1)
raw=dict(islands=[dict(id=i,name=p['name'],cut_qty=p['cut_qty'],mirror_pair=p['mirror_pair'],fabric=p['fabric'],boundary_mm=p['sew_poly'],distortion=p['distortion'],seam_segments=p['seam_segments'],landmarks=p['landmarks']) for i,p in P.items()],seam_pairs=pairs)
if args.raw:
    (out/'true_net.json').write_text(json.dumps(raw));sys.exit()
# Material-separated packing, locked nap. Deterministic best-fit shelves.
places=[];use={};base_y=0
for m,(name,gsm) in mat.items():
    rows=[];area=0
    for p in sorted([p for p in P.values() if p['fabric']==m],key=lambda p:-p['cut_bbox']['h']):
        w,h=[p['cut_bbox'][j] for j in ['w','h']]
        for j in range(p['cut_qty']):
            choices=[row for row in rows if row[0]+w<1590]
            if not choices:rows.append([10,10+sum(r[2]+6 for r in rows),h]);row=rows[-1]
            else:row=min(choices,key=lambda a:a[2]-h)
            places.append(dict(piece_id=p['id'],copy=j+1,mirrored=p['mirror_pair'] and j%2==1,x=row[0],y=row[1]+base_y,w=w,h=h));row[0]+=w+6;area+=p['cut_area_mm2']
    used=rows[-1][1]+rows[-1][2]+10;use[m]=dict(name=name,gsm=gsm,origin_y_mm=base_y,length_mm=round(used,2),area_m2=round(area/1e6,6),mass_g=round(gsm*area/1e6,2),util_pct=round(100*area/(1600*used),2));base_y+=used
print(use,len(P),len(places),len(pairs))
nest=dict(placements=places,roll_width_mm=1600,used_width_mm=1600,used_length_mm=base_y,linear_meters_per_pc=round(base_y/1000,4),by_material=use,total_cut_area_m2=round(sum(i['area_m2'] for i in use.values()),5),fabric_weight_g_per_pc=round(sum(i['mass_g'] for i in use.values()),2))
manifest=dict(fabric_key='ShibaFlip',fabric=dict(name='mixed stretch',min_turn_width_mm=15),seam_allowance_mm=SA,piece_count_unique=len(P),piece_count_total=len(places),seam_pairs=pairs,nesting=nest,pieces=list(P.values()),files={k:str(Path(out.name)/v) for k,v in dict(dxf='patterns_aama.dxf',plt='patterns.plt',svg='patterns.svg',pdf='patterns_a4_1to1.pdf').items()})
from export import generate
generate(out,manifest)
(out/'pattern_manifest.json').write_text(json.dumps(manifest,indent=1))
