from art import *
import json,math,shutil,os
from pathlib import Path
from shapely.geometry import Polygon,LineString,Point
from shapely.affinity import translate
W=Path('work');O=Path('output');D=W/'patterns';D.mkdir(exist_ok=True)
def load(path):return json.loads(Path(path).read_text())
def dump(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
m=load(W/'base/pattern_manifest.json');m['pieces']+=load(W/'patch/pattern_manifest.json')['pieces'];P={i+1:p for i,p in enumerate(m['pieces'])};pairs=[];L={i:[] for i in P}
# A coordinated height-only sample correction, with the front design anchored to the base.
height=P[1]['cut_bbox']['h']-14
assert 145 <= height <= 150, 'Relayout required for corrections larger than the page permits.'
for i in range(1,7):
 w,h=(144 if i in [1,2,5,6] else 88),(height if i<5 else 88);p=P[i]
 assert abs(p['cut_bbox']['w']-14-w)<.006 and abs(p['cut_bbox']['h']-14-h)<.006
 # Restore the lower left origin after centroid-based scaling.
 p.update(sew_poly=rect(0,0,w,h),cut_poly=rect(-7,-7,w+14,h+14)[1:]+[(-7,-7)],cut_bbox=dict(xmin=-7,ymin=-7,xmax=w+7,ymax=h+7,w=w+14,h=h+14),sew_area_mm2=w*h,cut_area_mm2=(w+14)*(h+14),sew_perimeter_mm=2*(w+h))
mounts[1]=[(k,[(u,height) for u,v in q])for k,q in mounts[1]]
# Vectors are always in mm looking at the pile side, positive y up.
colors={1:'#152e40',4:'#008462',7:'#7352af',8:'#215bb6',9:'#c32854',10:'#008578',11:'#7e49ac',12:'#704134',13:'#253646',14:'#c1532b',15:'#dc6570',16:'#264252',17:'#bc9364'}
def line(i,k,q,closed=False,fill=None):L[i].append((k,[(float(x),float(y)) for x,y in q],closed,fill))
def arrow(i,k,a,b,h=1.65):
 x,y=b;u,v=x-a[0],y-a[1];r=math.hypot(u,v);u*=h/r;v*=h/r;line(i,k,[a,b]);line(i,k,[(x-u-.55*v,y-v+.55*u),b,(x-u+.55*v,y-v-.55*u)])
# Engraved stroke alphabet so that all labels remain POLYLINEs, even on a plotter.
letters={'0':'02860','1':'417 68','2':'025368','3':'0286 35','4':'035 28','5':'203586','6':'2036853','7':'026','8':'0286035','9':'835203','P':'60253','S':'203586','F':'602 34','A':'631258 35','B':'601453 4586','C':'2068','D':'6015876','E':'2068 34','T':'02 17','U':'0682','R':'6025348','N':'6082','L':'068','M':'60428','O':'02860','H':'06 28 35','I':'02 17 68','W':'06482','G':'206854','K':'06 238','Y':'047 24','X':'08 26','V':'072','Z':'0268',' ':'','-':'35','+':'35 17','/':'26'}
letters.update({'1':'317 68','2':'025368','6':'206853','9':'853025','A':'631258 35','B':'6025386 35','D':'6015876','3':'0286 35'})
# Correct digits 2, 3, 5, 6, 8, 9 on a three by three skeleton.
letters.update({'9':'825302','B':'601453 345876','D':'6015876','A':'630258 35'})
def label(i,k,text,x,y,h=3,ang=0):
 a=math.radians(ang);w=h*.61;pitch=h*.89
 for j,c in enumerate(text):
  for stroke in letters[c].split():
   q=[]
   for t in stroke:
    z=int(t);u=(j-(len(text)-1)/2)*pitch+(z%3-1)*w/2;v=(1-z//3)*h/2;q.append((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)))
   line(i,k,q)
def seg(i,a,b):return [a,b]
def notch(i,a,b):
 P[i]['notches'].append({'p_in':a,'p_out':b});line(i,4,[a,b])
def opening(i,a,b):
 P[i]['turning_slot']=dict(start=a,end=b,length_mm=round(math.dist(a,b),3));line(i,9,[a,b]);
 for x,y in [a,b]:line(i,9,[(x,y-1.7),(x,y+1.7)])
def pair(s,i,j,a,b,qty=1):
 l1,l2=[LineString(z).length for z in (a,b)];assert abs(l1-l2)<.005,(s,l1,l2)
 pairs.append(dict(seam_id=s,piece_a=P[i]['id'],piece_b=P[j]['id'],len_a_mm=round(l1,3),len_b_mm=round(l2,3),delta_mm=round(abs(l1-l2),4),repeat=qty))
 for t,u,q in [(i,j,a),(j,i,b)]:P[t]['seam_segments'].append(dict(seam_id=s,pair_piece=P[u]['id'],length_mm=round(LineString(q).length,3),points=q))
cn=['前脸','后背','左侧','右侧','顶盖','底片','折耳','折臂','折脚','尾外','尾内','面腹贴','眼睛']
nap=[None,(12,42,17),(18,100,70),(14,114,84),(74,114,84),(19,25,54),(18,32,12),(-12,21,7),(-17,36,14),(-16,18,6),(0,21,7),(0,21,7),(54,42,21),(12,19,9)]
for i,p in P.items():
 p.update(name_cn=cn[i-1],turning_slot=None,notches=[],relief_clips=[],seam_segments=[],color=['orange','white','black'][int(i>=12)+int(i>=13)],fabric='felt_1_5mm' if i==13 else 'crystal_velvet_1_5mm',mounts=mounts.get(i,[]))
 p['clearance_estimate_mm']=p['min_channel_width_mm'];p['width_basis']='panel proxy' if i<=6 else ('minimum cross section after folding' if i<12 else 'flat applique, no enclosed channel, reference width only')
 if i>=7:p['min_channel_width_mm']={7:22,8:32,9:24,10:31.5,11:31.5,12:41,13:24}[i]
 p['requires_turn']=i<12
 if i==13:p['corner_radius_proxy_mm']=p.pop('min_inner_radius_mm');p['edge_finish']='raw cut felt, square corners, surface stitch only'
 x,y,z=nap[i];p['nap_arrow']=dict(start=(x,y),end=(x,z),orientation_only=i==13);arrow(i,7,(x,y),(x,z),min(3,abs(y-z)*.25))
 line(i,1,p['cut_poly'],True)
 if i<=11:line(i,8,p['sew_poly'],True)
 if i<=6:
  x,y={1:(72,33),2:(72,96),3:(44,100),4:(44,100),5:(72,45),6:(72,31)}[i];label(i,13,p['id'],x,y,5.4)
for i,q in mounts.items():
 for key,(a,b) in q:
  y=a[1];x=(a[0]+b[0])/2;line(i,10,[a,b]);label(i,10,key,x,y+(5 if i==5 else -5),2.8)
  for t,_ in [a,b]:line(i,10,[(t,y-2.4),(t,y+2.4)])
for tag,col,poly in art:
 k={'white':17,'cream':12,'rose':15,'ink':16,'rust':14}[col];line(1,k,poly,True,{'white':'#ffffff','cream':'#fff7e5','rose':'#ffb0ad','ink':'#32404b','rust':'#e99664'}[col])
for x,y in [(42,104),(102,104),(72,104)]:
 for a,b in [(1.45,0),(0,1.45)]:line(1,4,[(x-a,y-b),(x+a,y+b)])
# main box, paired arrows in outside view. offset marks from corners.
wh={1:(144,height),2:(144,height),3:(88,height),4:(88,height),5:(144,88),6:(144,88)}
def edge(i,side,n):
 w,h=wh[i];a,b,nx,ny={'L':((0,0),(0,h),-1,0),'R':((w,0),(w,h),1,0),'T':((0,h),(w,h),0,1),'B':((0,0),(w,0),0,-1)}[side[0]]
 if '-' in side:a,b=b,a
 l=math.dist(a,b);dx=(b[0]-a[0])/l;dy=(b[1]-a[1])/l
 def at(t,r):return (a[0]+dx*t+nx*r,a[1]+dy*t+ny*r)
 for t in [l*.27,l*.73]:notch(i,at(t,4.1),at(t,7))
 label(i,8,'S'+str(n),*at(l*.43,3.55),2.72,90 if nx else 0);arrow(i,8,at(l*.54,3.5),at(l*.66,3.5))
 return [a,b]
for n,(i,s,j,t) in enumerate([(1,'L',3,'R'),(1,'R',4,'L'),(1,'T',5,'B'),(1,'B',6,'T'),(2,'R',3,'L'),(2,'L',4,'R'),(2,'T-',5,'T'),(2,'B-',6,'B'),(3,'T-',5,'L'),(3,'B-',6,'L-'),(4,'T',5,'R'),(4,'B',6,'R-')],1):pair('S'+str(n),i,j,edge(i,s,n),edge(j,t,n))
for i in [2,6]:opening(i,(50,0),(94,0));label(i,9,'44',72,5,2.8)
for i,r,h in [(7,40,28),(8,32,50),(9,44,24)]:
 v=22 if i==7 else r;y=0 if i==7 else h;end=h-y;sid='S'+str(i+6);p=P[i];p['fold']=[(0,0),(0,h)];line(i,11,p['fold']);opening(i,(-r,y),(r,y));a=[(-r,y),(-v,end),(0,end)];b=[(-x,t) for x,t in a];pair(sid,i,i,a,b,2)
 for sign in [-1,1]:
  yy=-1 if end==0 else 1
  notch(i,(v*.5*sign,end+yy*4),(v*.5*sign,end+yy*7));notch(i,(sign*((v+r)/2+4.3),h/2),(sign*((v+r)/2+(8.31 if i==7 else 7)),h/2))
  arrow(i,8,(sign*v*.86,end+yy*3.5),(sign*v*.62,end+yy*3.5),1.32)
  label(i,8,sid,sign*v*.25,end+yy*3.55,2.3)
 label(i,13,p['id'],-26 if i==7 else r/2,10 if i==7 else h/2,3.4)
 if i==7:line(i,15,inner,True,'#ffc3bc')
for i,s in [(10,1),(11,-1)]:
 opening(i,(-16,0),(16,0));p=P[i];q=p['sew_poly'];k=next(z for z,a in enumerate(q) if abs(a[0]-16*s)<.001 and abs(a[1])<.001);q=q[k:]+q[:k]
 if q[1][1]<.001:q=q[:1]+q[:0:-1]
 p['tail_path']=q;label(i,13,p['id'],s*1,34,3.5);label(i,8,'S16',s*xc,yc,3.0)
 arrow(i,8,(s*19.5,6),(s*19.5,17));arrow(i,8,(-s*19.5,17),(-s*19.5,6))
 for rad,off in [(R-16,-1),(R+16,1)]:
  for t in [theta*.36,theta*.76]:
   pts=[arc(t,rad+off*e) for e in [4,7]];notch(i,*[(s*x,y) for x,y in pts])
 for t in [.17,.54,.93]:
  pts=[(s*x,y) for x,y in [arc(theta*t,R-18),arc(theta*t,R-23)]];line(i,14,pts);p['relief_clips'].append({'points':pts})
pair('S16',10,11,P[10]['tail_path'],P[11]['tail_path'])
for i,x,y in [(12,75,39),(13,12,6)]:
 label(i,13,P[i]['id'],x,y,3 if i==13 else 4)
 # surface alignment and direction; no notches to cut into finished edges
 y0=10 if i==12 else 0;mid=72 if i==12 else 12;notch(i,(mid,y0),(mid,y0+2));arrow(i,10,(mid+1.5,y0+1.65),(mid+(14 if i==12 else 6.5),y0+1.65),1.05)
 line(1,10,[(mid,y0),(mid,y0+2)]) if i==12 else None
for x in [42,102]:line(1,10,[(x,90),(x,92)])
# Lay out like fabrics in separate strips; mirrored tail is already handed.
ps=[];placed=[];x=6
for i in range(1,12):
 b=P[i]['cut_bbox'];y=6
 for rep in range(P[i]['cut_qty']):
  ps.append(dict(piece_id=P[i]['id'],x=x,y=y,w=b['w'],h=b['h'],mirrored=False,copy=rep+1));y+=b['h']+6
 x+=b['w']+6
for i,x0 in [(12,6),(13,132),(13,163)]:
 b=P[i]['cut_bbox'];ps.append(dict(piece_id=P[i]['id'],x=x0,y=190,w=b['w'],h=b['h'],mirrored=False,copy=2 if x0==163 else 1))
for pl in ps:
 p=P[int(pl['piece_id'][1:])];b=p['cut_bbox'];g=translate(Polygon(p['cut_poly']),pl['x']-b['xmin'],pl['y']-b['ymin']);assert g.is_valid and all(g.distance(z)>4 for z in placed);placed.append(g)
stocks=[]
for col,gsm,roll,length in [('orange',260,1600,height+26),('white',260,1600,94),('black',220,1000,40)]:
 a=sum(p['cut_area_mm2']*p['cut_qty'] for p in P.values() if p['color']==col);stocks.append(dict(color=col,gsm=gsm,width_mm=roll,cut_mm2=round(a,2),grams=round(a*gsm/1e6,2),marker_length_mm=length,area_equiv_m=round(a/roll/1000,5)))
area=sum(a['cut_mm2'] for a in stocks);m.update(piece_count_unique=13,piece_count_total=17,pdf_pages=5,seam_pairs=pairs,nesting=dict(roll_width_mm=1600,used_width_mm=round(x,2),used_length_mm=278,linear_meters_per_pc=round((height+120)/1000,5),total_cut_area_m2=round(area/1e6,6),fabric_weight_g_per_pc=round(sum(a['grams'] for a in stocks),2),placements=ps,by_material=stocks,notes='Composite view only. Linear metres for the two plush rolls combined. Felt separate.'),files=dict(dxf='patterns_aama.dxf',plt='patterns.plt',svg='patterns.svg',pdf='patterns_a4_1to1.pdf'),units='mm',style='CG07 / Tangerine Cat',license='MIT',layers={'1':'cut','4':'registration','7':'nap/orientation','8':'sew + directions','9':'leave open','10':'attachment','11':'fold','12-17':'artwork / labels'},embroidery=art)
for i,p in P.items():p['drawing_mm']=L[i]
dump(D/'pattern_manifest.json',m);print(stocks,x,pairs[-4:])
