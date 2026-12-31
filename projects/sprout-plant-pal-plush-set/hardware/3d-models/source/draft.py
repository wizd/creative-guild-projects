"""Draft in mm. From job root run `plushpython -I output/source/draft.py seed`, then build or use baked body.json."""
import sys,json,math,shutil
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import substring
from math import pi,sqrt,cos,sin
S=Path(__file__).resolve().parent; O=S.parent; P=O/'patterns';W=Path('work');W.mkdir(exist_ok=True);P.mkdir(exist_ok=True)
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=1,default=lambda x:x.tolist())+'\n')
def load(path):return json.loads(path.read_text())
def canonical(x):
    x=np.array(x);x-=x.mean(axis=0);i=np.linalg.norm(x,axis=1).argmax();v=x[i]/np.linalg.norm(x[i]);x=np.roll(x,-i,axis=0)@np.array([v[::-1]*[-1,1],v]).T
    # Reflect and average corresponding quadrants before rounding the common master.
    a,b=np.split(x,2);a=(a-b)/2;a=np.vstack([a,-a[0]])
    h=(np.abs(a[:,0])+np.abs(a[::-1,0]))/2;y=(a[:,1]-a[::-1,1])/2;h[[0,-1]]=0
    return np.vstack([np.c_[h,y],np.c_[-h[-2:0:-1],y[-2:0:-1]]])
if sys.argv[-1]=='seed':
    data=load(W/'patterns_raw.json');assert len(data['islands'])==4
    master=np.mean([canonical(i['boundary_mm']) for i in data['islands']],axis=0)
    for i,(p,name) in enumerate(zip(data['islands'],['Front','Right','Left','Back'])):
        p.update(id='A'+str(i+1),name=name,boundary_mm=master)
    for pair in data['seam_pairs']:
        for k in ['piece_a','piece_b']:pair[k]='A'+str(int(pair[k][1:]))
    save(W/'aligned.json',data);sys.exit()
if sys.argv[-1]=='build':
    body=load(W/'core/pattern_manifest.json')['pieces'];save(S/'body.json',[{k:p[k] for k in ('id','sew_poly','distortion')} for p in body]);shutil.copy(W/'patterns_raw.json',S/'slim.json')
body=load(S/'body.json');pieces={};pairs=[];edge={};pi2=2*pi
fabric={'Pear':260,'Basil':260,'Pea':260,'Root':260,'Cord':280,'Lining':160,'Soil':170,'Batting':100,'Stay':180}
def seq(x):return np.asarray(x,dtype=float)
def circle(r,x=0,y=0,n=288,ry=None):
    t=np.linspace(0,pi2,n+1);return np.c_[x+r*np.sin(t),y+(r if ry is None else ry)*np.cos(t)]
def add(id,name,material,pts,sa,channel,nap,dist=None):
    poly=Polygon(pts);assert poly.is_valid and poly.area>200,id
    cut=poly.buffer(sa,join_style=2,mitre_limit=2) if sa else poly
    x,y,X,Y=cut.bounds
    p=pieces[id]=dict(id=id,name=name,fabric=material,cut_qty=1,mirror_pair=False,seam_allowance_mm=sa,sew_poly=seq(poly.exterior.coords[:-1]),cut_poly=seq(cut.exterior.coords[:-1]),sew_area_mm2=round(poly.area,3),cut_area_mm2=round(cut.area,3),sew_perimeter_mm=round(poly.length,4),min_channel_width_mm=channel,min_inner_radius_mm=999,distortion=dist or dict(min_stretch=1.,max_stretch=1.,max_angle_deg=0.),method='SLIM + warp/weft' if dist else 'flat draft; identity before sewing',seam_segments=[],notches=[],relief_clips=[],nap_arrow=dict(start=nap[0],end=nap[1]),turning_slot=None,landmarks=[],detail=[],cut_bbox=dict(xmin=x,ymin=y,xmax=X,ymax=Y,w=X-x,h=Y-y))
    return p
def mark(p,path,layer=11):p['detail'].append(dict(layer=layer,points=seq(path)))
def dot(p,x,y,name):
    p['landmarks'].append(dict(name=name,xy=[x,y]));mark(p,[[x-1,y],[x+1,y]]);mark(p,[[x,y-1],[x,y+1]])
def slot(p,line):p['turning_slot']=dict(start=line[0],end=line[-1],length_mm=round(LineString(line).length,3),path=line)
def reg(p,line,fractions,tag):
    L=LineString(line);cut=Polygon(p['cut_poly']);sa=p['seam_allowance_mm']
    for f in fractions:
        d=f*L.length;q=seq(L.interpolate(d).coords[0]);v=seq(L.interpolate(min(d+.2,L.length)).coords[0])-seq(L.interpolate(max(d-.2,0)).coords[0]);v=np.array([-v[1],v[0]])/np.linalg.norm(v)
        if cut.contains(Point(q+v*(sa+1))):v=-v
        u=q+sa*v;p['notches'].append(dict(p_out=u,p_in=u-min(2.5,sa*.48 if sa else 2)*v,label=tag,seam_id=tag,fraction=f))
def pair(s,a,b,la,lb,f=(.25,.5,.75),kind='join'):
    aa,bb=map(lambda x:LineString(x).length,[la,lb]);delta=abs(aa-bb);assert delta<=.5,(s,aa,bb)
    pairs.append(dict(seam_id=s,piece_a=a,piece_b=b,len_a_mm=round(aa,5),len_b_mm=round(bb,5),delta_mm=round(delta,5),operation=kind))
    for k,other,l in [(a,b,la),(b,a,lb)]:
        p=pieces[k];p['seam_segments'].append(dict(seam_id=s,pair_piece=other,points=l,length_mm=round(LineString(l).length,5)))
        if f:reg(p,l,f,s)
# Pole-to-pole gores. The front right-hand edge in the flat layout meets A2.
for g in body:
    k=g['id'];q=canonical(g['sew_poly']);half=len(q)//2;edge[k]=(q[:half+1],np.vstack([q[0],q[:half-1:-1]]))
    p=add(k,{'A1':'Smile','A2':'Side +','A3':'Side -','A4':'Back'}[k],'Pear',q,6,42,[(0,-29),(0,-49)],g['distortion'])
    if k=='A1':
        for s in [-1,1]:
            for x,y,w,h,l in [(18*s,13,4.0,5.1,'eye'),(27*s,5,6.2,3.2,'cheek'),(8*s,35,1.2,2.4,'fleck'),(12*s,36,1.2,1.9,'fleck')]:
                mark(p,circle(w,x,y,40,h))
                if l!='fleck':dot(p,x,y,l)
            for x in [-1.6,1.6]:mark(p,[(27*s+x-.6,4),(27*s+x+.6,6)])
            mark(p,circle(1.12,18*s-1.1,14.65,20));mark(p,circle(.45,18*s+.95,12,16))
        t=np.linspace(-1,1,33);mark(p,np.c_[6.6*t,4.6+4.25*t*t]);dot(p,0,0,'hoop');dot(p,-26,-8,'hoop L');dot(p,26,-8,'hoop R')
    if k in ['A2','A3']:
        dot(p,0,69,'leaf base');dot(p,0,-62,'root mount')
for i,(a,b) in enumerate([('A1','A2'),('A2','A4'),('A4','A3'),('A3','A1')],1):
    l,r=edge[a][0],edge[b][1];pair('S'+str(i),a,b,l,r,(.2,.5,.80))
    if i==3:
        for k,path in [(a,l),(b,r)]:
            L=LineString(path);slot(pieces[k],seq(substring(L,L.length*.55,L.length*.55+42).coords))
# Petal and foot openings are the flat base, never the narrow tip.
def bez(a,b,c,d):
    t=np.linspace(0,1,61)[:,None];return (1-t)**3*seq(a)+3*t*(1-t)**2*seq(b)+3*t*t*(1-t)*seq(c)+t**3*seq(d)
for prefix in 'BC':
    leaf=prefix=='B'
    for j in [0,1]:
        if leaf:
            h=72;w=11;side=bez((w,0),(15,14),(28,37),(12,60));tip=bez((12,60),(8,66),(5,72),(0,72));half=np.vstack([side,tip[1:]])
        else:
            h=36;w=12;half=bez((w,36),(18.5,17),(18,-.5),(0,0))
        path=np.vstack([half,half[-2::-1]*[-1,1]]);opening=path[[-1,0]];ids=[]
        for i in [1,2]:
            k=prefix+str(j*2+i);ids.append(k);p=add(k,'Leaf' if leaf else 'Foot',('Basil' if j==0 else 'Pea') if leaf else 'Root',path,5,w*2,[(10,43),(10,26)] if leaf else [(0,31),(0,21)])
            slot(p,opening)
            if leaf and i==1:
                mark(p,[(0,5),(0,61)])
                for s in [-1,1]:
                    for y in [19,35]:mark(p,[(0,y),(s*11,y+10)])
            if not leaf and i==1:
                for x in [-3,3]:mark(p,[(x,7),(x,13)])
        pair('S'+str((5 if leaf else 7)+j),*ids,path,path,(.25,.5,.75))
# True truncated cone developments with the rear seam at the ends.
for k,r,h,name,material in [('D',50,64,'Shell','Cord'),('E',47,60,'Liner','Lining')]:
    sl=math.hypot(h,62-r);theta=pi2*(62-r)/sl;R=sl*62/(62-r);a=np.linspace(-theta/2,theta/2,289)
    def arc(rad):return np.c_[rad*np.sin(a),rad*np.cos(a)-(R-sl)]
    top=arc(R);bot=arc(R-sl);wall=np.vstack([top,bot[::-1]])
    p=add(k+'1',name,material,wall,7,90,[(-56,33),(-56,7)]);p['min_inner_radius_mm']=round(R-sl,3)
    pair('S9' if k=='D' else 'S11',k+'1',k+'1',[top[0],bot[0]],[top[-1],bot[-1]],(.5,))
    q=add(k+'2',name+' disk',material,circle(r),7,90,[(0,26),(0,7)])
    pair('S10' if k=='D' else 'S12',k+'1',k+'2',bot,circle(r),[.125,.25,.375,.5,.625,.75,.875]);reg(q,circle(r),[0],'CB')
    edge[k]=top
    if k=='E':
        for z,line in [(p,bot),(q,circle(r))]:
            m=LineString(line);slot(z,seq(substring(m,m.length/2-45,m.length/2+45).coords))
    if k=='D':
        mark(p,[(0,11),(0,29)]);mark(p,circle(3.8,0,29,40));dot(p,0,29,'Daisy')
        for i in range(7):
            th=pi2*i/7;mark(p,circle(2.55,0,5.65,32,4.16)@seq([[cos(th),-sin(th)],[sin(th),cos(th)]])+[0,29])
        for sign in [-1,1]:
            th=.52*sign;mark(p,circle(5,0,0,32,2.24)@seq([[cos(th),sin(th)],[-sin(th),cos(th)]])+[4.2*sign,17+sign*.9]);
            for j in range(3):
                xx=sign*(14+3.3*abs(j-1));yy=23+j*4;mark(p,circle(.86,0,0,18,1.6)@seq([[cos(sign*(1.55+(j-1)*.64)),sin(sign*(1.55+(j-1)*.64))],[-sin(sign*(1.55+(j-1)*.64)),cos(sign*(1.55+(j-1)*.64))]])+[xx,yy])
        for code,mat in [('H','Batting'),('J','Stay')]:
            net=seq(Polygon(wall).buffer(-2,join_style=2).exterior.coords[:-1]);z=add(code+'1',mat,mat,net,0,60,[(0,40),(0,13)]);z['min_inner_radius_mm']=round(R-sl+2,3);reg(z,arc(R-2),[.25,.5,.75],'position');z=add(code+'2',mat+' disk',mat,circle(48),0,96,[(0,26),(0,7)]);reg(z,circle(48),[0,.25,.5,.75],'position')
L=pi*124
for k,h,name,mat in [('F',36,'Cuff','Cord'),('G',36,'Soil','Soil')]:
    t=np.linspace(-L/2,L/2,289);upper=np.c_[t,0*t+h];lower=np.c_[t,0*t];p=add(k,name,mat,[(-L/2,0),(L/2,0),(L/2,h),(-L/2,h)],7,L/pi,[(-69,16),(-69,3)])
    pair('S13' if k=='F' else 'S14',k,k,[upper[0],lower[0]],[upper[-1],lower[-1]],(.25,.75));mark(p,[(-L/2,h/2),(L/2,h/2)],9)
    if k=='G':
        for y in [10,26]:mark(p,[(-L/2,y),(L/2,y)],10)
    else:mark(p,[(-L/2,14),(L/2,14)],10)
    edge[k]=[upper,lower]
for j,(a,b) in enumerate([('D','E'),('F','F'),('G','G')]):
    pair('R'+str(j+1),a+'1' if not j else a,b+'1' if not j else b,*([edge[a],edge[b]] if not j else edge[a]),(.25,.5,.75),'same stacked rim R')
# All six layers meet in a single rim seam. Record cross-stack comparisons without duplicating marks.
for j,k in enumerate(['F','G']):
    aa=LineString(edge['D']).length;bb=LineString(edge[k][0]).length
    pairs.append(dict(seam_id='R'+str(4+j),piece_a='D1',piece_b=k,len_a_mm=round(aa,5),len_b_mm=round(bb,5),delta_mm=round(abs(aa-bb),5),operation='stack R1 to R'+str(j+2)))
# Roll map: 1:1, all physical pieces, no hidden multipliers. Separate material summaries.
placements=[];yy=6
for row in [['J1','J2','H2'],['H1','D2','E2'],['G'],['F'],['D1','E1'],['A1','A2','A3','A4','B1','B2','B3','B4','C1','C2','C3','C4']]:
    xx=6;hh=0
    for k in row:
        p=pieces[k];b=p['cut_bbox'];ww=b['w'];hh=max(hh,b['h']);placements.append(dict(piece_id=k,x=xx,y=yy,w=ww,h=b['h'],mirrored=False));xx+=ww+9
    yy+=hh+9
width=max(i['x']+i['w'] for i in placements)+6;area=sum(i['cut_area_mm2'] for i in pieces.values())/1e6
usage={}
for f,gsm in fabric.items():
    ps=[p for p in pieces.values() if p['fabric']==f];a=sum(p['cut_area_mm2'] for p in ps)/1e6
    usage[f]=dict(gsm=gsm,area_m2=round(a,6),mass_g=round(a*gsm,2),pieces=len(ps),row_width_mm=round(sum(p['cut_bbox']['w']+5 for p in ps),1),row_length_mm=round(max(p['cut_bbox']['h'] for p in ps)+5,1),linear_m_at_1600_with_75pct_yield=round(a/1.6/.75,5))
nest=dict(used_width_mm=width,used_length_mm=yy,roll_width_mm=1600,placements=placements,total_cut_area_m2=round(area,6),linear_meters_per_pc=round(area/1.6/.75,4),fabric_weight_g_per_pc=round(sum(u['mass_g'] for u in usage.values()),2),usage=usage,layout='mixed master, segregate by fabric; length uses 75% planning yield')
manifest=dict(slug='sprout-plant-pal-plush-set',units='mm',fabric_key='SproutPal',fabric=dict(name='Mixed fabrics',min_turn_width_mm=15),seam_allowance_mm='0/5/6/7',piece_count_unique=len(pieces),piece_count_total=len(placements),seam_pairs=pairs,nesting=nest,pdf_pages=12,pieces=list(pieces.values()),files={k:'patterns/'+v for k,v in dict(dxf='patterns_aama.dxf',plt='patterns.plt',pdf='patterns_a4_1to1.pdf',svg='patterns.svg').items()},elastic=dict(width=5,cut=300,overlap=12,loop=288,test_to=360))
save(P/'pattern_manifest.json',manifest);print('usage',usage);print('Sheet',width,yy,area,nest['fabric_weight_g_per_pc']);print([(k,round(p['cut_bbox']['w'],1),round(p['cut_bbox']['h'],1)) for k,p in pieces.items()]);print(pairs)
