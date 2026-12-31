"""Creative Guild #10. Draft with mm coordinates, outside face up. See REPORT.md."""
from pathlib import Path
import json,math,argparse,csv
import numpy as np
import shapely as sh
from shapely.geometry import LineString as Line,Point,Polygon,box
from shapely.ops import split,substring
import ezdxf
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from xml.sax.saxutils import escape
mpl.rcParams['pdf.fonttype']=42
mpl.rcParams['path.simplify']=False
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=Path('output/patterns'));ap.add_argument('--revise',type=Path);ap.add_argument('--proof',type=Path);args=ap.parse_args()
revisions=json.loads(args.revise.read_text()) if args.revise else {}
col={1:'#ba263c',8:'#1b5e8d',4:'#168056',7:'#643d98',11:'#bd561c',15:'#1c313e'}
def bez(pts):
 t=np.linspace(0,1,101)[:,None];s=1-t
 return np.column_stack([s**3,3*s*s*t,3*s*t*t,t**3])@np.array(pts)
def q(a):return np.round(np.array(a)*[1,-1],5).tolist()
def circle(x,y,r):return [[x+r*math.cos(a),y+r*math.sin(a)] for a in np.arange(160)*math.pi/80]
def rect(x,y,w,h):return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
def boundary(p):return list(p.exterior.coords)[:-1]
def strip(s,edge):
 a=np.array(s.coords);a[0]+=50*(a[0]-a[1])/np.linalg.norm(a[0]-a[1]);a[-1]+=50*(a[-1]-a[-2])/np.linalg.norm(a[-1]-a[-2]);parts=split(edge,Line(a)).geoms;assert len(parts)==2
 return max(parts,key=lambda p:p.bounds[3])
def build(size,root):
 root.mkdir(exist_ok=True,parents=True);m=size=='M';rev=revisions.get(size,{})
 b,h,d,W,T,L,H,r=(224,60,12,122,24,350,35,47) if m else (188,52,10,103,22,310,32,43)
 b+=rev.get('back_delta_mm',0);W+=rev.get('half_width_delta_mm',0);L+=rev.get('collar_delta_mm',0)
 assert 160<=b<=265 and h+35<=W<=148 and L>=295
 z=b+d;sa=8
 nx=np.linspace(-h,h,161);neck=Line(np.c_[nx,d*(1-(nx/h)**2)]);N=neck.length
 a=bez([[-h,0],[-h-6,z*.27],[-W,z*.42],[-W,z*.665]])
 c=bez([[-W,z*.665],[-W,z*.865],[-.60*W,z],[0,z]])
 left=np.vstack([a,c[1:]]);outer=Line(np.vstack([left,left[-2::-1]*[-1,1]]));O=outer.length
 body=Polygon(list(outer.coords)+list(neck.coords)[-2:0:-1]);cut=body.buffer(sa,join_style=2)
 bandline=outer.offset_curve(-T,quad_segs=20);band=strip(bandline,body);bcut=strip(bandline,cut)
 top=outer.offset_curve(3-T).intersection(body);assert top.geom_type=='LineString'
 pieces={};pairs=[]
 def add(id,name,mat,s,c,nap,w,labels,notes):
  assert c.is_valid and s.is_valid and c.buffer(.001).contains(s)
  x,y,X,Y=c.bounds
  p=dict(id=id,name=name,cut_qty=1,fabric=mat,cut_poly=q(boundary(c)),sew_poly=q(boundary(s)),cut_bbox=dict(xmin=x,ymin=-Y,xmax=X,ymax=-y),sew_area_mm2=round(s.area,2),cut_area_mm2=round(c.area,2),min_channel_width_mm=round(w,2),nap_arrow=dict(zip(['start','end'],q(nap))),seam_allowance_mm=sa,edge_finish=notes,seam_segments=[],notches=[],landmarks=[],labels=[dict(x=x,y=-y,text=size+'  '+text,height=ht) for x,y,text,ht in labels],distortion=dict(method='flat drafted, identity in 2D only',min_stretch=1,max_stretch=1,max_angle_deg=0))
  pieces[id]=p
 def notch(id,pt,label):
  p=pieces[id];pt=Point(q(pt));ring=Polygon(p['cut_poly']).exterior;out=ring.interpolate(ring.project(pt));v=np.array(pt.coords[0])-out.coords[0];assert np.linalg.norm(v)>2.01
  p['notches'].append(dict(code=label,p_out=list(out.coords[0]),p_in=(out.coords[0]+2*v/np.linalg.norm(v)).tolist(),sew=list(pt.coords[0])))
 def pair(sid,i,j,s1,s2):
  for k,l,s in [(i,j,s1),(j,i,s2)]:
   pieces[k]['seam_segments'].append(dict(seam_id=sid,pair_piece=l,length_mm=s.length,points=q(s.coords)))
  assert abs(s1.length-s2.length)<.001
  pairs.append(dict(seam_id=sid,piece_a=i,piece_b=j,len_a_mm=s1.length,len_b_mm=s2.length,delta_mm=abs(s1.length-s2.length)))
 def mark(i,name,path):pieces[i]['landmarks'].append(dict(name=name,points=q(path)))
 add('A','Cape','red',body,cut,[[-37,66],[-37,117]],2*h,[(2,z*.48,'A   CAPE  /  RED  x1',4),(2,z*.54,'SA 8   /   CB',3)],'8 all edges. Neaten under B. Orange curved line = B topstitch.')
 add('B','Fur border','ivory',band,bcut,[[W-T*.56,z*.605],[W-T*.56,z*.716]],T,[(0,z-T/2,'B   FUR  x1',3.6)],'8 outer and neck ends. Overlock inner U on cut line without trimming. Topstitch 3 from inner edge.')
 for i in 'AB':
  mark(i,'B stitch 3',top.coords)
  for f,code in [(.16,'1'),(.34,'2'),(.5,'CB'),(.66,'2'),(.84,'1')]:notch(i,outer.interpolate(f,normalized=True).coords[0],code)
 for t in [.0,.5,1.]:notch('A',neck.interpolate(t,normalized=True).coords[0],'N'+str(t))
 for i in 'AB':pieces[i]['min_inner_radius_mm']=round(h*h/(2*d),2) if i=='A' else round(sh.minimum_clearance(band)*0+min(np.linalg.norm(a-bb)*np.linalg.norm(bb-c)*np.linalg.norm(a-c)/(2*max(1e-12,abs(np.linalg.det(np.array([bb-a,c-a]))))) for a,bb,c in zip(*[np.array(bandline.coords)[j::1] for j in range(3)])),2)
 for sid,st,en in [('U1',0,O/2),('U2',O/2,O)]:pair(sid,'A','B',substring(outer,st,en),substring(outer,st,en))
 pair('F','A','B',top,top)
 for i,name,mat,lab,tape in [('C','Collar','ivory','C   OUTER  x1',80),('D','Lining','red','D   INNER  x1',30)]:
  add(i,name,mat,box(0,0,L,H),box(-8,-8,L+8,H+8),[[L-40,5],[L-40,H-5]],H,[(L*.50,H/2,lab,3.8)],'8 all around. View each piece face up. Mirror D horizontally when joining.')
  mark(i,'LOOP' if i=='C' else 'HOOK',rect(5,(H-20)/2,tape,20)+[[5,(H-20)/2]])
  pieces[i]['labels'].append(dict(x=5+tape/2,y=-H/2,text='LOOP 80' if i=='C' else 'HOOK 30',height=2.5))
  for t in [-1,0,1]:notch(i,[L/2+t*N/2,H],'CB' if t==0 else 'N')
  notch(i,[L/2,0],'CB')
 u=(L-N)/2;v=L-u;pieces['C']['turning_slot']=dict(start=[u,-H],end=[v,-H],length_mm=N)
 pair('N','A','C',neck,Line([(u,H),(L/2,H),(v,H)]))
 pair('I','A','D',neck,Line([(v,H),(L/2,H),(u,H)]))
 for sid,pts in [('T',[(0,0),(L/2,0),(L,0)]),('L',[(u,H),(0,H),(0,0)]),('R',[(v,H),(L,H),(L,0)])]:pair(sid,'C','D',Line(pts),Line([(L-x,y) for x,y in pts]))
 add('E','Pom','ivory',Polygon(circle(0,0,r-8)),Polygon(circle(0,0,r)),[[-25,-16],[-25,16]],2*(r-8),[(2,0,'E   POM  x1',3.2)],'Gather 8 from cut. Stuff lightly and stitch down across base.')
 for x,y in [(0,r-8),(0,8-r),(r-8,0),(8-r,0)]:notch('E',[x,y],'quarter')
 for i,y in [('A',d+34),('E',0)]:
  if i=='A':mark(i,'POM base (sew)',circle(0,y,9)+[[9,y]]);mark(i,'centre',[[0,y-4],[0,y+4]]);mark(i,'centre',[[-4,y],[4,y]])
 sizes={i:(p['cut_bbox']['xmax']-p['cut_bbox']['xmin'],p['cut_bbox']['ymax']-p['cut_bbox']['ymin']) for i,p in pieces.items()}
 # Two printable rows. A+B on one strip, collar and pom on the next.
 ah=sizes['A'][1];aw=sizes['A'][0];cw=L+16;row=ah+12;total=row+2*(H+16)+12+2*r+10
 wide=max(aw*2+12,cw)+12
 loc={'A':(6,6),'B':(aw+18,6),'C':(6,row+4),'D':(6,row+H+26),'E':(6,row+2*(H+16)+16)}
 placements=[];geom=[];labels=[]
 for i,p in pieces.items():
  w,hh=sizes[i];x,y=loc[i];x0=x-p['cut_bbox']['xmin'];y0=total-y-p['cut_bbox']['ymax'];placements.append(dict(piece_id=i,x=x,y=total-y-hh,w=w,h=hh,mirrored=False))
  def path(l,a,closed=False):geom.append((l,np.array(a)+[x0,y0],closed,i))
  path(1,p['cut_poly'],True)
  if i=='B':
   path(8,q(outer.coords));xo=neck.intersection(band.buffer(.00001));
   for ln in sh.get_parts(xo):
    if ln.length>.1:path(8,q(ln.coords))
  else:path(8,p['sew_poly'],True)
  for n in p['notches']:path(4,[n['p_out'],n['p_in']])
  for mk in p['landmarks']:path(11,mk['points'])
  a1,a2=p['nap_arrow'].values();path(7,[a1,a2]);path(7,[np.add(a2,[-2,4]),a2,np.add(a2,[2,4])]);
  for lab in p['labels']:labels.append((x0+lab['x'],y0+lab['y'],lab['text'],lab['height'],i))
 # Calibration outside all cut parts
 xx=2*r+35;yy=total-(loc['E'][1]+r);geom.extend([(15,np.array(t),False,'-') for t in [[[xx,yy],[xx+100,yy]],[[xx,yy-3],[xx,yy+3]],[[xx+100,yy-3],[xx+100,yy+3]]]])
 labels.append((xx+50,yy+8,'100 mm',3.5,'-'))
 doc=ezdxf.new('R12',setup=False);doc.header['$MEASUREMENT']=1;ms=doc.modelspace()
 for la,ci in zip(col,[1,5,3,6,30,7]):doc.layers.add(str(la),color=ci)
 for la,pts,closed,i in geom:ms.add_polyline2d(pts,close=closed,dxfattribs={'layer':str(la)})
 for x,y,txt,fs,i in labels:
  tp=TextPath((0,0),txt,size=fs*1.25,prop=FontProperties(family='DejaVu Sans'));bb=tp.get_extents()
  for poly in tp.to_polygons():ms.add_polyline2d(poly[:-1]+[x-bb.x0-bb.width/2,y-bb.y0-bb.height/2],close=True,dxfattribs={'layer':'15'})
 doc.saveas(root/'patterns_aama.dxf')
 def pltfile(fn,filter_ids):
  data=['IN;PA;SP1;']
  for la,pts,closed,i in geom:
   if la!=1 or i not in filter_ids:continue
   v=['%d,%d'%tuple(np.rint(p*40)) for p in pts];data+=['PU'+v[0]+';PD'+','.join(v[1:]+v[:1])+';PU;']
  (root/fn).write_text('\n'.join(data+['SP0;']))
 pltfile('patterns.plt','ABCDE');pltfile('red.plt','AD');pltfile('ivory.plt','BCE')
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}mm" height="{total}mm" viewBox="0 0 {wide} {total}">']
 for la in col:
  svg.append(f'<g id="layer{la}" fill="none" stroke="{col[la]}" stroke-width="{.56 if la==4 else .30}">')
  for l,pts,closed,i in geom:
   if l!=la:continue
   tag='polygon' if closed else 'polyline';dash='stroke-dasharray="3 1.5"' if la==8 else '';pstr=' '.join(f'{x:.4f},{total-y:.4f}' for x,y in pts);svg.append(f'<{tag} {dash} points="{pstr}"/>')
  svg.append('</g>')
 for x,y,txt,fs,i in labels:svg.append(f'<text x="{x}" y="{total-y+fs*.35}" text-anchor="middle" font-family="sans-serif" font-size="{fs*1.22}" fill="{col[15]}">{escape(txt)}</text>')
 (root/'patterns.svg').write_text('\n'.join(svg+['</svg>']))
 mm=72/25.4;pg=0
 with PdfPages(root/'patterns_a4_1to1.pdf',metadata={'Title':f'Creative Guild / No.10  |  Snowfall {size}  |  1:1'}) as pdf:
  for group,ids,rw,rh,ybase in [('A','AB',wide,ah+5.5,3),('B','CDE-',cw+4,total-row,row)]:
   cols=math.ceil((rw-10)/180);rows=math.ceil((rh-10)/251)
   for rr in range(rows):
    for k in range(cols):
     pg+=1;fig=plt.figure(figsize=(210/25.4,297/25.4));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,210),ylim=(297,0));ax.axis('off');ax2=fig.add_axes([10/210,19/297,190/210,261/297]);ax2.set(xlim=(0,190),ylim=(261,0));ax2.axis('off')
     def stroke(a,lc='#527078',w=.45,ls='-'):ax.plot(*np.array(a).T,lw=w,color=lc,ls=ls,solid_capstyle='butt')
     def text(x,y,t,f=8,c='#193241',al='left'):ax.text(x,y,t,size=f,color=c,va='center',ha=al)
     text(10,7,'CREATIVE GUILD     /     10     +     SNOWFALL',9,col[1]);text(200,7,f'{size}    |    {group}  {k+1} / {cols}     ROW {rr+1}/{rows}    +    {pg:02}',9,col[15],'right');text(10,13,'ACTUAL SIZE   100%      |      10 mm overlap     +     Match crosses     /     SA 8 mm, B inside 0',7.6)
     stroke(rect(10,17,190,261)+[[10,17]],'#b9c7c9',.35)
     dx=180*k+(4 if group=='B' else 0);dy=251*rr+ybase
     for l,pts,closed,i in geom:
      if i not in ids:continue
      pts=np.vstack([pts,pts[0]]) if closed else pts
      ax2.plot(pts[:,0]-dx,total-pts[:,1]-dy,color=col[l],ls=(0,(6,3)) if l==8 else '-',lw=1.55 if l==4 else .85,solid_capstyle='round')
     for x,y,t,fs,i in labels:
      if i in ids:ax2.text(x-dx,total-y-dy,t,fontsize=fs*1.25*mm,ha='center',va='center',color=col[15],clip_on=True)
     for x in ([15] if k else [])+([195] if k<cols-1 else []):
      for y in [21,274]:stroke([(x-3,y),(x+3,y)]);stroke([(x,y-3),(x,y+3)])
     for y in ([22] if rr else [])+([273] if rr<rows-1 else []):
      for x in [35,175]:stroke([(x-3,y),(x+3,y)]);stroke([(x,y-3),(x,y+3)])
     stroke([(10,286),(110,286)],col[15],.9)
     for j in range(11):stroke([(10+j*10,286),(10+j*10,282 if j%5==0 else 284)],col[15],.65)
     text(114,285,'100 mm',8);text(138,283,'CUT',7,col[1]);text(153,283,'SEW',7,col[8]);text(169,283,'NAP',7,col[7]);text(184,283,'MARK',7,col[11]);text(138,288,'GREEN   /   NOTCH  2 mm',7,col[4]);pdf.savefig(fig)
     if args.proof:args.proof.mkdir(parents=True,exist_ok=True);fig.savefig(args.proof/f'{size}{pg}.png',dpi=85)
     plt.close(fig)
 used={}
 for fabric,ids,gsm in [('red','AD',260),('ivory','BCE',320)]:
  area=sum(pieces[i]['cut_area_mm2'] for i in ids);used[fabric]=dict(ids=ids,gsm=gsm,cut_area_m2=round(area/1e6,6),net_g=round(area*gsm/1e6,2),swatch_mm=[math.ceil(sum(sizes[i][0] for i in ids)+10*(len(ids)+1)),math.ceil(ah+20)])
 files={k:str(root/f) for k,f in [('pdf','patterns_a4_1to1.pdf'),('svg','patterns.svg'),('plt','patterns.plt'),('dxf','patterns_aama.dxf')]}
 manifest=dict(project='Creative Guild #10 / Snowfall',license='MIT',mode='garment',category='pet',style='open cape',preset='cat_standard_M' if m else 'toy_poodle_S',size=size,units='mm',face='each part right side up; flip D horizontally to sew',fabric_key='coral + faux fur',fabric={'min_turn_width_mm':15,'roll_width_mm':1600},seam_allowance_mm=8,dimensions=dict(collar=L,stand=H,neck_seam=N,overlap=[40,90],back=b,width=W*2,border=T,neck_drop=d,neck_half_chord=h),piece_count_unique=5,piece_count_total=5,pieces=list(pieces.values()),seam_pairs=pairs,pdf_pages=pg,files=files,nesting=dict(placements=placements,used_width_mm=wide,used_length_mm=total,linear_meters_per_pc=round(sum(v['swatch_mm'][1] for v in used.values())/1000,3),note='Two separate color swatches. Sheet is a template layout, re-nest before cutting.',materials=used))
 (root/'pattern_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(size,pg,manifest['dimensions'],used,[(i,round(a,2),round(b,2)) for i,(a,b) in sizes.items()]);print([(s['seam_id'],round(s['len_a_mm'],3)) for s in pairs]);print('B radius',pieces['B']['min_inner_radius_mm'])
for size in ('M','S'):build(size,args.out if size=='M' else args.out/'S')
