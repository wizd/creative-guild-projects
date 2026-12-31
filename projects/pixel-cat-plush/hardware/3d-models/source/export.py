from marks import *
import csv,ezdxf,matplotlib
matplotlib.use('Agg');matplotlib.rcParams.update({'pdf.compression':0,'pdf.fonttype':42})
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon as Patch
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from PIL import Image
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');bold=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
def shapes(i,copy,x,y,rot=False,marker=False):
 b=P[i]['cut_bbox']
 for k,q,c,f in L[i]:
  if i==7 and copy==2 and k in (13,15):q=[(-a,t) for a,t in q] if k==15 else [(a+52,t) for a,t in q]
  if i==7 and copy==2 and k==7:q=[(-a,t) for a,t in q]
  v=[(a-b['xmin'],t-b['ymin']) for a,t in q];v=[(t,b['w']-a) for a,t in v] if rot else v
  if marker and i==5:v=[(b['w']-a,b['h']-t) for a,t in v]
  yield k,move(v,x,y),c,f
def formatplt(shapes):
 r=['IN;PA;'];last=0
 for k,q,c,f in sorted(shapes,key=lambda a:-a[0]):
  if k!=last:r.append('SP%d;'%k);last=k
  qq=['%d,%d'%(round(40*x),round(40*y)) for x,y in q];r.append('PU'+qq[0]+';PD'+','.join(qq[1:]+qq[:int(c)])+';PU;')
 return '\n'.join(r)+'\nSP0;\n'
def doc():
 d=ezdxf.new('R12');d.header['$MEASUREMENT']=1
 for k in colors:d.layers.add(str(k),color={1:1,4:3,7:6,8:5,9:2}.get(k,4))
 return d
def add(space,paths):
 for k,q,c,f in paths:space.add_polyline2d(q,close=c,dxfattribs={'layer':str(k)})
d=doc();db=doc();allpaths=[];groups={c:[] for c in ['orange','white','black']};sp=db.modelspace()
for z in ps:
 i=int(z['piece_id'][1:]);cp=z['copy'];a,b=z['x'],z['y'];paths=list(shapes(i,cp,a,b,marker=True));allpaths+=paths
 name='CG07_'+z['piece_id']+'_'+str(cp);block=db.blocks.new(name);add(block,shapes(i,cp,0,0,marker=True));sp.add_blockref(name,(a,b))
 col=P[i]['color'];u,v={'orange':(0,0),'white':(0,184),'black':(126,184)}[col];groups[col].extend([t for t in shapes(i,cp,a-u,b-v,marker=True) if t[0]==1]);z['block']=name
 z['rotation_deg']=180 if i==5 else 0
 if i==7 and cp==2:z['placement_note']='Mirror inner ear embroidery across fold. Shift ID to right and nap arrow to right half.'
add(d.modelspace(),allpaths);d.saveas(D/'patterns_aama.dxf');db.saveas(D/'cad_blocks.dxf');(D/'patterns.plt').write_text(formatplt(allpaths));(D/'cut_only').mkdir(exist_ok=True)
for col,paths in groups.items():
 doc1=doc();add(doc1.modelspace(),paths);doc1.saveas(D/'cut_only'/f'{col}.dxf');(D/'cut_only'/f'{col}.plt').write_text(formatplt(paths))
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{x}mm" height="278mm" viewBox="0 0 {x} 278"><title>Creative Guild 07 | master mm | cut only layer 1</title>']
for k in colors:
 svg.append(f'<g id="layer{k}" fill="none" stroke="{colors[k]}" stroke-width="{.34 if k==1 else .25}">')
 for j,q,c,f in allpaths:
  if j!=k:continue
  tag='polygon' if c else 'polyline';pts=' '.join('%.4f,%.4f'%(a,278-b)for a,b in q);style=' stroke-dasharray="2 1"' if k==8 and c else ''
  svg.append(f'<{tag} points="{pts}"{style}/>')
 svg.append('</g>')
svg.append('</svg>');(D/'patterns.svg').write_text('\n'.join(svg))
# Page coordinates refer to cut-box lower left in mm, clockwise rotation only for the sides.
pages=[[(1,1,26,109),(8,1,22,31),(8,2,110,31)],[(2,1,26,112),(7,1,19,65),(7,2,19,20)],[(3,1,24,171,1),(4,1,24,65,1),(9,1,24,22)],[(5,1,26,171),(6,1,26,65),(9,2,26,22)],[(10,1,14,148),(11,1,109,148),(12,1,24,36),(13,1,145,85),(13,2,145,43)]]
headers=['前脸与两臂','后背与双耳','左、右侧身与左脚','顶盖、底片与右脚','弯尾与净裁贴布']
sub=['P01 先转印五官，再剪纸格。 P08 沿紫线对折，顶部留开。','P02 底边留口 44 mm。 P07 先绣粉色耳心，折边朝外。','P03、P04 在本页转了 90°。 顺紫箭头排毛。 P09 另见第 4 页。','P05 的 A1、A2 接耳根。 P06 的 C1、C2 接脚掌。','P10、P11 各裁一次。 P12 白绒、P13 黑毡均净裁，贴绣。']
textcol='#173442'
def tx(x,y,v,size=8,c=textcol,ha='left',b=False):ax.text(x,y,v,fontproperties=bold if b else font,fontsize=size,ha=ha,va='center',color=c)
def plot(v,c,l=.7,ls='-'):ax.plot(*zip(*v),color=c,lw=l,ls=ls,solid_capstyle='butt',solid_joinstyle='round')
with PdfPages(D/'patterns_a4_1to1.pdf',metadata={'Title':'CG07 | Tangerine Cat | 1:1 A4','Author':'Creative Guild'}) as pdf:
 for no,page in enumerate(pages,1):
  fig=plt.figure(figsize=(210/25.4,297/25.4));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,210),ylim=(0,297));ax.axis('off');tx(11,285,'CG 07    /    '+headers[no-1],12.2,b=True);tx(199,285,'A4   •   100%%      /      0%d   OF   05'%no,8.3,'#9d4b23','right',True);tx(11,278.6,sub[no-1],8.2)
  if no==1:
   tx(105,102,'黑实线裁剪     蓝虚线缝合     小箭头指缝向     紫箭头指毛向     绿短线对齐     红线留开',8,ha='center')
   tx(105,25,'每个轮廓各裁 1 片。结构片已含 7 mm 缝份，贴片净裁。全部按布料正面观察。',8,ha='center')
  if no==2:
   for yy,side in [(87,'左耳  A1'),(42,'右耳  A2')]:tx(134,yy,side,9,b=True);tx(134,yy-6,'耳底留开 40 mm',7.5);tx(134,yy-11,'翻正后夹入 S3',7.5)
  if no in [3,4]:
   tx(135,46,'C1   /   左脚' if no==3 else 'C2   /   右脚',9,b=True);tx(135,39,'沿中线对折，脚口留开。',7.4);tx(135,33,'翻正，薄填后缝到底片。',7.4)
  if no==5:
   tx(105,267,'弯尾  /  橘绒两片正面相对，根部留开 32 mm。内弧棕线处剪口，距缝线留 2 mm。',8.1,ha='center');tx(24,132,'白绒  P12   × 1',9,b=True);tx(145,132,'黑毡  P13   × 2',9,b=True);tx(24,25,'贴片沿外缘包缝。眼内高光、鼻口、胡须和腮红照第 1 页绣。',8)
  for it in page:
   for k,q,c,f in shapes(*it):
    if f:ax.add_patch(Patch(q,closed=True,facecolor=f,edgecolor='none',zorder=1.9))
    plot(q+q[:int(c)],colors[k],1.4 if k==9 else (.95 if k==1 else .72),(0,(5,3)) if k==8 and c else ((0,(7,2,1,2)) if k==11 else '-'))
  plot([(11,11),(111,11)],textcol,1.1)
  for r in range(11):plot([(11+10*r,11),(11+10*r,15 if r in [0,5,10] else 13)],textcol,1)
  tx(116,12,'100 mm    /    实际大小打印，关闭适应页面',7.8,b=True)
  pdf.savefig(fig);fig.savefig(W/f'a4_{no}.png',dpi=125);plt.close(fig)
m['print_layout']=pages;dump(D/'pattern_manifest.json',m)
with (D/'pieces.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['编号','名称','面料','颜色','实裁数量','缝份 mm','外框宽 mm','外框高 mm','单片裁切 mm²','页码','备注'])
 for i,p in P.items():w.writerow([p['id'],p['name_cn'],'1.5 mm 不织布' if i==13 else '1.5 mm 水晶超柔','橘' if i<12 else ('白' if i==12 else '黑'),p['cut_qty'],p['seam_allowance_mm'],p['cut_bbox']['w'],p['cut_bbox']['h'],p['cut_area_mm2'],' / '.join(str(j+1) for j,pg in enumerate(pages)if any(a[0]==i for a in pg)),['单层顺毛','正面向内对折','镜向已展开','净裁贴绣'][int(i>6)+int(i>9)+int(i>11)]])
with (D/'seams.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=pairs[0]);w.writeheader();w.writerows(pairs)
