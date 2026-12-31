"""Creative Guild 09. Draft in mm, local y down. Export CAD y up. MIT."""
from pathlib import Path
import json, argparse, math, csv
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import nearest_points
import ezdxf
from shapely.affinity import scale
parser=argparse.ArgumentParser()
parser.add_argument('--revise',type=Path)
parser.add_argument('--out',type=Path,default=Path('patterns'))
args=parser.parse_args(); out=args.out; out.mkdir(exist_ok=True,parents=True)
base=json.loads(Path(__file__).with_name('block.json').read_text())
rev=json.loads(args.revise.read_text()) if args.revise else {}
limits={'chest_mm':(-4,12),'hip_mm':(-4,12),'sleeve_mm':(-5,6),'leg_mm':(-4,6),'hood_depth_mm':(-5,10),'hood_rise_mm':(-5,10)}
for k,v in rev.items(): assert k in limits and limits[k][0]<=v<=limits[k][1],k
D=lambda k:rev.get(k+'_mm',0)
w=base['pieces'][1]['sew_poly'][1][0]+4.5+D('chest')/4
hip=46+D('hip')/4; sl=base['pieces'][2]['sew_poly'][2][1]+D('sleeve'); leg=44+D('leg'); rise=116+D('hood_rise'); dep=D('hood_depth')
P={}; pairs=[]; edges={}
def xy(p):return np.asarray(p,float)
def flip(p):return np.round(xy(p)*[1,-1],6).tolist()
def line(a,b):return np.linspace(a,b,5)
def bez(a,b,c,d,n=48):
 t=np.linspace(0,1,n+1)[:,None];return (1-t)**3*xy(a)+3*t*(1-t)**2*xy(b)+3*t*t*(1-t)*xy(c)+t**3*xy(d)
def join(*arr):
 for a,b in zip(arr,arr[1:]):assert np.linalg.norm(xy(a[-1])-b[0])<1e-4,(a[-1],b[0])
 return np.vstack([a[:-1] for a in arr[:-1]]+[arr[-1]])
def length(a):return LineString(a).length
def rng(a,l,h):
 from shapely.ops import substring
 return xy(substring(LineString(a),l,h).coords)
def add(i,name,cn,qty,ss,width,arrow,label,allow,custom=None):
 edges[i]=ss; sew=join(*ss.values())[:-1]; pol=Polygon(sew);assert pol.is_valid
 cut=pol.buffer(5,join_style='mitre') if custom is None else custom
 assert cut.is_valid and cut.contains(pol) and cut.geom_type=='Polygon'
 x,y,r,b=cut.bounds
 P[i]=dict(id=i,name=name,cn=cn,cut_qty=qty,mirror_pair=True,fabric='honey' if i=='G' else 'mint',seam_allowance_mm=5,edge_allowances_mm={k:allow.get(k,5) for k in ss},sew_poly=flip(sew),cut_poly=flip(list(cut.exterior.coords)[:-1]),cut_bbox=dict(xmin=x,ymin=-b,xmax=r,ymax=-y,w=r-x,h=b-y),sew_area_mm2=round(pol.area,3),cut_area_mm2=round(cut.area,3),sew_perimeter_mm=round(pol.length,4),min_channel_width_mm=width,nap_arrow=dict(start=flip(arrow[0]),end=flip(arrow[1])),label_xy=flip(label),notches=[],seam_segments=[],landmarks=[],mark_paths=[],turning_slot=None,relief_clips=[],edges={k:flip(v) for k,v in ss.items()},draft_method='direct 2D; no UV distortion metric')
def notch(i,k,d):
 p=P[i]; a=edges[i][k]; L=length(a); assert 0<=d<=L+1e-6,(i,k,d,L)
 o=LineString(a).interpolate(d); pt=Point(flip(o.coords[0])); b=nearest_points(Polygon(p['cut_poly']).boundary,pt)[0]; v=xy(pt.coords[0])-b.coords[0]; assert 4.99<=np.linalg.norm(v)<=5.3,(i,k,d,v)
 p['notches'].append(dict(edge=k,offset_mm=d,p_in=(xy(b.coords[0])+v*1.8/np.linalg.norm(v)).tolist(),p_out=list(b.coords[0])))
def mark(i,k,a):P[i]['mark_paths'].append(dict(name=k,points=flip(a)))
def seam(s,i,a,j,b,n=2):
 x=edges[i][a] if isinstance(a,str) else a;y=edges[j][b] if isinstance(b,str) else b
 L,H=length(x),length(y);assert abs(L-H)<.005,(s,L,H)
 pairs.append(dict(seam_id=s,piece_a=i,piece_b=j,len_a_mm=round(L,5),len_b_mm=round(H,5),delta_mm=round(abs(L-H),6),occurrences=n,path_a=flip(x),path_b=flip(y)))
 for u,t,v in [(i,x,j),(j,y,i)]:
  if u==v and np.array_equal(x,y) and t is y and any(q['seam_id']==s for q in P[u]['seam_segments']):continue
  P[u]['seam_segments'].append(dict(seam_id=s,pair_piece=v,length_mm=length(t),points=flip(t)))
for i,z,cf in [('A',9,-6),('B',3,0)]:
 neck=bez((0,z),(12,z),(19,z*.8),(24,0)); shoulder=line((24,0),(w,3)); arm=line((w,3),(w,35)); side=line((w,35),(hip,59));waist=line((hip,59),(0,59))
 ss=dict(neck=neck,shoulder=shoulder,arm=arm,side=side,waist=waist)
 if i=='A':ss.update(lower_tab=line((0,59),(-6,59)),fold=line((-6,59),(-6,9)),upper_tab=line((-6,9),(0,9)))
 else:ss.update(spine=line((0,59),(0,3)))
 cut=Polygon(join(*ss.values())).buffer(5,join_style='mitre');
 if i=='A':cut=cut.union(box(-16,4,-6,64))
 add(i,'Front' if i=='A' else 'Back','前身' if i=='A' else '后身',2,ss,50 if i=='A' else 56,[(33,18),(33,45)],(18,31),{'fold':10},cut)
 notch(i,'arm',16 if i=='A' else 14)
 if i=='B':notch(i,'arm',18)
 notch(i,'side',length(side)/2);notch(i,'shoulder',length(shoulder)/2);notch(i,'waist',hip-23)
mark('A','CF',[(0,9),(0,59)])
for y in [14,40]:mark('A','tape_8x14',[(-4,y),(4,y),(4,y+14),(-4,y+14),(-4,y)])
for d in [3,27,29,53]:notch('B','spine',d)
notch('B','waist',hip-14);notch('A','waist',hip-14)
ss=dict(capF=line((-32,0),(0,0)),capB=line((0,0),(32,0)),underB=line((32,0),(30,sl)),hem=line((30,sl),(-30,sl)),underF=line((-30,sl),(-32,0)))
raw=Polygon(join(*ss.values())).buffer(5,join_style='mitre')
cut=raw.intersection(box(-50,-5,50,sl)).union(scale(raw.intersection(box(-50,sl-8,50,sl)),yfact=-1,origin=(0,sl)))
add('C','Sleeve','袖片',2,ss,30,[(17,10),(17,34)],(-7,22),{'hem':8},cut)
for k,d in [('capF',16),('capF',32),('capB',14),('capB',18)]:notch('C',k,d)
for k in ['underF','underB']:notch('C',k,length(ss[k])/2)
ss=dict(waist=line((0,0),(hip,0)),out=line((hip,0),(41,leg)),hem=line((41,leg),(-4,leg)),inside=line((-4,leg),(-10,20)),rise=join(bez((-10,20),(-4.477,20),(0,15.523),(0,10)),line((0,10),(0,0))))
raw=Polygon(join(*ss.values())).buffer(5,join_style='mitre');
cut=raw.intersection(box(-50,-5,70,leg)).union(scale(raw.intersection(box(-50,leg-8,70,leg)),yfact=-1,origin=(0,leg)))
add('D','Leg','裤片',4,ss,45,[ (29,9),(29,34)],(13,27),{'hem':8},cut)
notch('D','waist',23);notch('D','waist',14)
for k in ['inside','out','rise']:notch('D',k,length(ss[k])/2)
f=length(edges['A']['neck'])+6;b=length(edges['B']['neck']);L=f+b
hood=join(bez((L+20,-rise),(L-20,-rise-12),(-46-dep,-rise+4),(-46-dep,-63),90),bez((-46-dep,-63),(-46-dep,-30),(-22,-9),(0,0),65))
ss=dict(neckB=line((0,0),(b,0)),neckF=line((b,0),(L,0)),brim=bez((L,0),(L+44,-22),(L+42,-rise+27),(L+20,-rise),88),crown=hood)
add('E','Hood','帽侧',2,ss,round(length(ss['brim']),1),[(46,-92),(46,-30)],(9,-60),{})
notch('E','neckB',b)
for d in [33,57,66,90,99,123,165]:notch('E','crown',d)
ss=dict(root=line((-14,0),(14,0)),shell=join(bez((14,0),(14,19),(3,44),(8,54)),bez((8,54),(11,65),(-5,67),(-9,56)),bez((-9,56),(-16,37),(-14,18),(-14,0))))
add('F','Tail','尾片',2,ss,28,[(0,29),(0,51)],(0,16),{})
P['F']['turning_slot']={'start':[-14,0],'end':[14,0]};notch('F','root',14)
for d in [30,80]:notch('F','shell',d)
ss=dict(root=line((12,0),(-12,0)),ridge=join(line((-12,0),(-3,-16)),bez((-3,-16),(-1.5,-19),(1.5,-19),(3,-16)),line((3,-16),(12,0))))
add('G','Spike','软刺',10,ss,24,[(0,-15),(0,-9)],(0,-4.5),{})
notch('G','root',12)
seam('01','A','shoulder','B','shoulder');seam('02','A','arm','C','capF');seam('03','B','arm','C','capB');seam('04','A','side','B','side');seam('05','C','underF','C','underB');seam('06','A','waist','D','waist');seam('07','B','waist','D','waist');seam('08','D','out','D','out');seam('09','D','inside','D','inside');seam('10','D','rise','D','rise');seam('11','B','spine','B','spine',1);seam('12','E','crown','E','crown',1);seam('13','E','neckF','A',join(edges['A']['upper_tab'],edges['A']['neck']));seam('14','E','neckB','B','neck');seam('15','F','shell','F','shell',1);seam('16','G','ridge','G','ridge',5)
seam('17','F','root','B',line((-14,59),(14,59)),1);pairs[-1]['note']='across both joined B panels, 14 mm each'
P['B']['seam_segments'][-1].update(points=flip(line((0,59),(14,59))),length_mm=14,repeat_mirrored=2)
P['G']['turning_slot']=dict(start=[-12,0],end=[12,0])

for num,(i,k,d) in enumerate([('E','crown',33),('E','crown',66),('E','crown',99),('B','spine',29),('B','spine',3)]):seam('S'+str(num+1),'G','root',i,rng(edges[i][k],d,d+24),1)
# Individual placements. Nest single ply, all arrows down.
pl=[];records=[];count={i:0 for i in P};bounds=[]
for row,y in [('EE',5),('AABBFF',152),('DDDDCC',235),('GGGGG',310),('GGGGG',350)]:
 x=5
 for i in row:
  p=P[i];bb=p['cut_bbox']; count[i]+=1;m=count[i]%2==0;uid=i+str(count[i]);W=bb['w'];H=bb['h'];pl.append(dict(piece_id=i,uid=uid,mirrored=m,x=x,y=y,w=W,h=H));bounds.append(box(x,y,x+W,y+H));x+=W+5
assert all(count[k]==p['cut_qty'] for k,p in P.items());assert not any(a.intersects(b) for j,a in enumerate(bounds) for b in bounds[:j])
U=math.ceil(max(b.bounds[2] for b in bounds)+5);V=math.ceil(max(b.bounds[3] for b in bounds)+5)
areas={k:round(sum(p['cut_area_mm2']*p['cut_qty'] for p in P.values() if p['fabric']==k)/1e6,6) for k in ['mint','honey']}
base.update(style='CG09 hooded dinosaur romper',piece_count_unique=len(P),piece_count_total=len(pl),pieces=list(P.values()),seam_pairs=pairs,pdf_pages=4,revision=rev,files={'dxf':'patterns_aama.dxf','plt':'patterns.plt','pdf':'patterns_a4_1to1.pdf','svg':'patterns.svg'},nesting=dict(placements=pl,used_width_mm=U,used_length_mm=V,total_cut_area_m2=sum(areas.values()),roll_width_mm=1600,linear_meters_per_pc=V/1000,fabric_weight_g_per_pc=round(areas['mint']*230+areas['honey']*180,2),area_by_fabric_m2=areas,layout_note='Two colour bands: mint y<305; honey y>=305. Single set, no repeat.'))
base['fabric'].update(min_turn_width_mm=15,accent_gsm=180)
(out/'pattern_manifest.json').write_text(json.dumps(base,ensure_ascii=False,indent=2))
print(U,V,areas,[(k,round(p['cut_bbox']['w'],1),round(p['cut_bbox']['h'],1)) for k,p in P.items()]);print([(z['seam_id'],z['len_a_mm'],z['delta_mm']) for z in pairs]);print('brim',P['E']['min_channel_width_mm'])
# Numeric-layer R12. IDs as strokes, never text or curves on a cutter.
import matplotlib as mpl
mpl.use('Agg');mpl.rcParams.update({'pdf.compression':0,'path.simplify':False,'pdf.fonttype':3})
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
colors={1:'#152e39',4:'#c54c23',7:'#136153',8:'#3472a2',11:'#b14172',15:'#1d3544'}
def paths(q,X,Y):
 p=P[q['piece_id']];b=p['cut_bbox']
 def T(pts):
  a=xy(pts).copy().reshape(-1,2);a[:,0]=(b['xmax']-a[:,0] if q['mirrored'] else a[:,0]-b['xmin'])+X;a[:,1]+=Y-b['ymin'];return a
 yield 1,T(p['cut_poly']),True
 yield 8,T(p['sew_poly']),True
 for n in p['notches']:yield 4,T([n['p_out'],n['p_in']]),False
 a=p['nap_arrow'];r,u=T([a['start'],a['end']]);size=min(2.8,(r[1]-u[1])*.32)
 yield 7,xy([r,u]),False;yield 7,xy([u+[-size*.55,size],u,u+[size*.55,size]]),False
 for mk in p['mark_paths']:yield 11,T(mk['points']),False
 if p['turning_slot']:yield 11,T([p['turning_slot']['start'],p['turning_slot']['end']]),False
 pt=T(p['label_xy'])[0];text=TextPath((0,0),q['uid'],size=1,prop=FontProperties(weight='bold'));ex=text.get_extents();factor=(3.1 if q['piece_id']=='G' else 4.3)/ex.height
 for a in text.to_polygons():yield 15,(a[:-1]-[ex.x0+ex.width/2,ex.y0+ex.height/2])*factor+pt,True
allpaths=[]
for q in pl:
 for layer,a,closed in paths(q,q['x'],q['y']):allpaths.append((q['piece_id'],layer,a,closed))
for a in [[[8,V+6],[108,V+6]],[[8,V+3],[8,V+9]],[[108,V+3],[108,V+9]]]:allpaths.append(('',15,xy(a),False))
doc=ezdxf.new('R12'); space=doc.modelspace()
for k,c in zip(colors,[1,3,5,4,6,7]):doc.layers.new(str(k),dxfattribs={'color':c})
for i,k,t,c in allpaths:space.add_polyline2d(t.round(5).tolist(),close=c,dxfattribs={'layer':str(k)})
doc.saveas(out/'patterns_aama.dxf',encoding='ascii')
for key,ids in [('patterns',''),('mint_cut','ABCDEF'),('honey_cut','G')]:
 cmd=['IN;','PA;']; selected=[(k,t,c) for i,k,t,c in allpaths if not ids or (k==1 and i in ids)]
 offset=np.min(np.vstack([t for _,t,_ in selected]),axis=0)-5 if ids else np.zeros(2)
 for pen,layer in enumerate([1,8,4,7,11,15],1):
  if ids and pen!=1:break
  cmd.append(f'SP{pen};')
  for k,t,c in selected:
   if k!=layer:continue
   pts=np.rint((t-offset)*40).astype(int).tolist();pts+=[pts[0]] if c else []
   cmd.append('PU%d,%d;'%tuple(pts[0]))
   for idx in range(1,len(pts),40):cmd.append('PD'+','.join('%d,%d'%(x,y) for x,y in pts[idx:idx+40])+';')
   cmd.append('PU;')
 cmd.append('SP0;');(out/f'{key}.plt').write_text('\n'.join(cmd),encoding='ascii')
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{U}mm" height="{V+12}mm" viewBox="0 0 {U} {V+12}">',f'<g fill="none" transform="translate(0 {V+12}) scale(1 -1)">']
for k,color in colors.items():
 dash='stroke-dasharray="2 1"' if k==8 else '';svg.append(f'<g id="L{k}" stroke="{color}" stroke-width="{0.34 if k in [1,4,7] else 0.19}" {dash}>')
 for i,layer,t,c in allpaths:
  if layer==k:svg.append('<'+('polygon' if c else 'polyline')+' points="'+' '.join('%.5f,%.5f'%(x,y) for x,y in t)+'"/>')
 svg.append('</g>')
(out/'patterns.svg').write_text('\n'.join(svg+['</g></svg>']))
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
navy='#173843';teal='#126a5c';muted='#4b6168'
def label(x,y,s,size=8,color=navy,align='left'):
 ax.text(x,y,s,fontsize=size,ha=align,va='center',fontproperties=font,color=color)
def stroke(a,col,w=.7,ls='-'):
 x,y=xy(a).T;ax.plot(x,y,color=col,ls=ls,lw=w,solid_capstyle='butt')
layout=[([['E1'],['A1','B1']],'帽与衣身  /  Ⅰ','A1 前身上襟 · 钩面缝反面    B1 后身    E1 帽侧    |    A 紫框为贴位，直线为前中'),([['E2'],['A2','B2']],'帽与衣身  /  Ⅱ','A2 前身下襟 · 毛面缝正面    B2 后身    E2 帽侧    |    A 向内折 10，合拢搭门 12'),([['C1','C2'],['D1','D2'],['D3','D4']],'袖与裤腿','C 袖山中点对肩，单口向前、双口向后    |    D1、D2 前裤    D3、D4 后裤    |    袖脚折 8'),([['F1','F2'],['G1','G2','G3','G4'],['G5','G6','G7','G8'],['G9','G10']],'尾巴与软刺','F 尾根留 28 翻口    |    G 相邻两片配一刺，底边留 24    |    帽 3 枚、背 2 枚')]
with PdfPages(out/'patterns_a4_1to1.pdf',metadata={'Title':'Creative Guild 09 / Mini Dino / 20 cm / 1:1','Author':'Creative Guild'}) as pdf:
 for num,(rows,title,sub) in enumerate(layout,1):
  fig=plt.figure(figsize=(210/25.4,297/25.4));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,210),ylim=(0,297));ax.axis('off')
  label(12,282,'CREATIVE GUILD     /     09     +     MINI DINO',9,teal);label(198,282,f'20 cm     ·     1 : 1     /     0{num}   —   04',9,teal,'right');stroke([(12,277),(198,277)],teal,1.1)
  label(12,270,title,13);label(198,270,'薄荷绿 主布' if num<4 else 'F 薄荷绿    /    G 蜂蜜黄',9,teal,'right');label(12,262,sub,8.4,muted)
  Y=255; lookup={q['uid']:q for q in pl}; rows=[[lookup[s] for s in row] for row in rows];gap=(219-sum(max(q['h'] for q in row) for row in rows))/(len(rows)+1);assert gap>0
  for row in rows:
   Y-=gap;X=(210-sum(q['w'] for q in row)-5*(len(row)-1))/2;assert X>=10
   for q in row:
    for k,t,c in paths(q,X,Y-q['h']):
     if k==15:continue
     stroke(np.vstack((t,t[0])) if c else t,colors[k],{1:.87,4:1.35,7:1.05,8:.68,11:.75}[k],(0,(4,2)) if k==8 else '-')
    p=P[q['piece_id']];b=p['cut_bbox'];x,y=p['label_xy'];cx=X+(b['xmax']-x if q['mirrored'] else x-b['xmin']);cy=Y+y-b['ymax'];label(cx,cy,q['uid']+('' if p['id']=='G' else '  '+p['cn']),9 if p['id']=='G' else 10,navy,'center');X+=q['w']+5
   Y-=max(q['h'] for q in row)
  stroke([(12,34),(198,34)],teal,.7);label(12,29,'实线裁剪    /    蓝虚线净样或折线    /    橙短线剪口 1.8    /    箭头顺毛    /    已含拼缝 5 mm',8.6)
  stroke([(13,15),(113,15)],navy,1)
  for d in range(11):stroke([(13+d*10,15),(13+d*10,15+(5 if d in (0,5,10) else 2.6))],navy,.85)
  label(13,23,'0',7);label(113,23,'100 mm',7,navy,'right');label(198,21,'A4 原大 100%    ·    关闭适应页面',8,navy,'right');label(198,15,'单层正面朝上    ·    每编号只裁一片',8,teal,'right')
  pdf.savefig(fig);fig.savefig(out.parent/f'proof_{num}.png',dpi=105) if out.parent.name=='work' else None;plt.close(fig)
