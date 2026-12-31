"""Vector exports. Requires numpy, matplotlib and ezdxf. No platform service needed."""
from pathlib import Path
import numpy as np,json,ezdxf,math
import matplotlib as mpl
mpl.use('Agg');mpl.rcParams.update({'pdf.compression':0,'pdf.fonttype':42,'path.simplify':False,'svg.fonttype':'path'})
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
S=Path(__file__).resolve().parent;P=S.parent/'patterns';W=Path('work');W.mkdir(exist_ok=True)
M=json.loads((P/'pattern_manifest.json').read_text());D={p['id']:p for p in M['pieces']};nest=M['nesting'];A=np.array
INK='#183d36';colors={1:'#b53927',4:'#067552',7:'#674496',8:'#255e99',9:'#976100',10:'#286a74',11:'#a63c74',12:'#e33c68',15:INK}
def offset(k):
    b=D[k]['cut_bbox'];return A([b['xmin']+b['xmax'],b['ymin']+b['ymax']])/2

def label(k):
    p=D[k];sa=p['seam_allowance_mm'];l=f'{k}  {p["name"]}  +{sa}'
    if k[0]=='A':return (l,0,-18,3.15)
    if k[0]=='B':return (k+' +5',-9,14,2.35)
    if k[0]=='C':return (k+' +5',0,16.5,2.2)
    if k in ('F','G'):return (l,106,5,2.65)
    if k in ('D1','E1','J1','H1'):return (l,68,17,3.45)
    return (l,0,-12,3.4)

def paths(k,letters=False):
    p=D[k];yield 1,A(p['cut_poly']),True
    if p['seam_allowance_mm']:yield 8,A(p['sew_poly']),True
    for n in p['notches']:yield 4,A([n['p_in'],n['p_out']]),False
    a=p['nap_arrow'];x,y=a['end'];yield 7,A([a['start'],a['end']]),False;yield 7,A([(x-1.5,y+3),(x,y),(x+1.5,y+3)]),False
    if p['turning_slot']:yield 12,A(p['turning_slot']['path']),False
    for m in p['detail']:yield m['layer'],A(m['points']),False
    if letters:
        txt,x,y,size=label(k);tp=TextPath((0,0),txt,size=size*1.28,prop=FontProperties(family='DejaVu Sans',weight='bold'));bb=tp.get_extents()
        for pp in tp.to_polygons():yield 15,pp[:-1]+[x-(bb.x0+bb.x1)/2,y-(bb.y0+bb.y1)/2],True

def origin(pl):
    b=D[pl['piece_id']]['cut_bbox'];return A([pl['x']-b['xmin'],pl['y']-b['ymin']])
# AAMA numeric layer conventions, ASCII R12. Each entity is a lightweight-free classic POLYLINE.
doc=ezdxf.new('R12');ms=doc.modelspace()
for n,c in zip(colors,[1,3,5,4,2,6,6,30,7]):doc.layers.add(str(n),color=c)
strata={};allpens={};allcuts=[]
def hp(pts,close):
    xy=np.rint(40*pts).astype(int);assert np.all(xy>=0)
    if close:xy=np.vstack([xy,xy[0]])
    data=['PU%d,%d;'%tuple(xy[0])];data+=['PD%d,%d;'%tuple(pt) for pt in xy[1:]];return ''.join(data)+'PU;\n'
def plot_file(path,pens):path.write_text('IN;PA;\n'+''.join('SP%d;\n'%n+''.join(pens[n]) for n in sorted(pens,reverse=True))+'SP0;\n',encoding='ascii')
for pl in nest['placements']:
    k=pl['piece_id'];p=D[k];o=origin(pl)
    for n,pt,closed in paths(k,True):
        xy=pt+o;ms.add_polyline2d(np.round(xy,4),close=closed,dxfattribs={'layer':str(n)})
        cmd=hp(xy,closed);pen={1:1,8:2,4:3,7:4,12:5,9:6,10:6,11:7,15:8}[n];allpens.setdefault(pen,[]).append(cmd)
        if n==1:
            allcuts.append(cmd);strata.setdefault(p['fabric'],[]).append(xy)
doc.saveas(P/'patterns_aama.dxf',encoding='ascii');plot_file(P/'patterns.plt',allpens);plot_file(P/'cut_only.plt',{1:allcuts})
C=P/'by_fabric';C.mkdir(exist_ok=True)
for f,curves in strata.items():
    x=5;cmd=[]
    for xy in curves:
        pos=xy-xy.min(axis=0)+[x,5];cmd.append(hp(pos,True));x+=np.ptp(xy[:,0])+5
    plot_file(C/(f+'.plt'),{1:cmd})

def page(w,h):
    fig=plt.figure(figsize=(w/25.4,h/25.4));ax=fig.add_axes([0,0,1,1],xlim=(0,w),ylim=(0,h));ax.axis('off');return fig,ax
def text(ax,x,y,msg,sz=8,bold=False,ha='left',co=INK,**kw):return ax.text(x,y,msg,color=co,ha=ha,va='center',fontsize=sz,weight='bold' if bold else 'normal',**kw)
def stroke(ax,xy,c,lw=.65,**kw):return ax.plot(*A(xy).T,color=c,lw=lw,solid_capstyle='butt',**kw)[0]
def draw(ax,k,where,clip=None,showlabel=True):
    d=A(where)-offset(k);p=D[k]
    for n,pt,closed in paths(k):
        if closed:pt=np.vstack([pt,pt[0]])
        item=stroke(ax,pt+d,colors[n],{1:.95,8:.7,12:1.85,4:1.25,7:1,9:1}.get(n,.72),ls={8:(0,(4,2)),9:'-.',10:':',12:(0,(4,1))}.get(n,'-'))
        if clip is not None:item.set_clip_path(clip)
    msg,x,y,z=label(k);x,y=A([x,y])+d
    if showlabel and (clip is None or clip.get_x()+25<x<clip.get_x()+clip.get_width()-25):text(ax,x,y,msg,z*3.15,True,'center')

def scale(ax,x,y):
    stroke(ax,[(x,y),(x+100,y)],INK,1.0)
    for i in range(11):stroke(ax,[(x+i*10,y),(x+i*10,y+(2.8 if i%5==0 else 1.5))],INK,.85)
    text(ax,x+50,y+4.1,'100 mm   /   1 : 1',7.6,True,'center')
width=math.ceil(nest['used_width_mm']);height=math.ceil(nest['used_length_mm'])+32
fig,ax=page(width,height)
for pl in nest['placements']:
    k=pl['piece_id'];draw(ax,k,origin(pl)+offset(k))
text(ax,9,height-12,'SproutPal     /     01    •    180 mm      /      22 panels',24,True);text(ax,9,height-23,'CUT red    /    SEW dashed blue    /    OPEN pink    /    NAP violet    /    NOTCH green    /    + allowance in mm',15);scale(ax,width-118,height-22)
fig.savefig(P/'patterns.svg',format='svg',metadata={'Date':None});plt.close(fig)
# Use real physical dimensions in the root element as well as its original pt viewBox.
import re
sp=P/'patterns.svg';svg=sp.read_text();svg=re.sub(r'width="[0-9.]+pt" height="[0-9.]+pt"',f'width="{width}mm" height="{height}mm"',svg,count=1);sp.write_text(svg)

def header(title,portrait=False):
    global counter,w,h,fig,ax
    counter+=1;w,h=((210,297) if portrait else (297,210));fig,ax=page(w,h)
    text(ax,10,h-10,'SproutPal   /   '+title,11,True);text(ax,w-10,h-10,f'{counter:02d}   /   12',9,True,'right')
    scale(ax,10,9);text(ax,w-10,12,'A4   •   ACTUAL SIZE   /   + mm included',8,True,'right')

def finish():
    pdf.savefig(fig);fig.savefig(W/f'page{counter:02d}.png',dpi=93);plt.close(fig)
def guide(x,y,items):
    for j,t in enumerate(items):text(ax,x,y-j*5,t,8.4,j==0)
def legend(x,y):
    for j,(n,l) in enumerate([(1,'Cut'),(8,'Sew'),(4,'Notch'),(7,'Nap'),(12,'Leave open'),(11,'Transfer')]):
        a=x+j*30;stroke(ax,[(a,y),(a+5,y)],colors[n],1.5,ls='--' if n==8 else '-');text(ax,a+6,y,l,7.4)

def halfpage(k,side):
    desc={'D1':'Corduroy shell','E1':'Canvas lining','H1':'H1 + J1   /   Batting and stay','F':'F + G   /   Cuff and soil'}[k]
    header(desc+('    /    LEFT' if not side else '    /    RIGHT'))
    mx=249 if side==0 else 48
    # Both tiles contain 12 mm at each side of the same x=0 centre line.
    clip=Rectangle((mx-12 if side else 10,24),251,162,transform=ax.transData);clip.set_visible(False);ax.add_patch(clip)
    for y in [28,181]:
        for u in [mx-6,mx+6]:
            stroke(ax,[(u-2,y),(u+2,y)],INK);stroke(ax,[(u,y-2),(u,y+2)],INK)
    for v in (31,173):stroke(ax,[(mx,v),(mx,v+5)],'#566f65',.6,ls='--')
    text(ax,mx,188,'MATCH   +   +',6.9,True,'center')
    if k=='F':
        for kk,y in [('F',141),('G',71)]:
            draw(ax,kk,(mx,y),clip);text(ax,mx+(-118 if not side else 118),y+30,'F   /   CORD    x1     +7    •    FOLD 18' if kk=='F' else 'G   /   SOIL    x1     +7    •    CHANNEL 8',8.6,True,'center')
        text(ax,mx+(-119 if not side else 119),108,'Dot-dash = fold    /    Dotted = stitch    /    Elastic 300 mm, overlap 12 mm',7.8,False,'center')
    else:
        draw(ax,k,(mx,104),clip);text(ax,75 if not side else 222,181,{'D1':'D1     x1     /    +7 mm     /    R1 top     /    S10 base','E1':'E1     x1     /    +7 mm     /    R1 top     /    S12 base','H1':'H1 + J1     x1 each     /    NET     /    No allowance'}[k],8.7,True,'center')
    text(ax,148.5,19.3,'Align all four crosses with the adjacent sheet. Tape before cutting. The overlap is 24 mm.',7.9,False,'center')
    finish()
counter=0
with PdfPages(P/'patterns_a4_1to1.pdf',metadata={'Title':'SproutPal | 180 mm | full-scale masters','Author':'Creative Guild Contributors'}) as pdf:
    for i in [0,1]:
        header('Bulb and roots   /   '+('front + side' if not i else 'side + back'),True)
        for j in [0,1]:
            k=str(i*2+j+1);draw(ax,'A'+k,(56+98*j,176));draw(ax,'C'+k,(36+51*j,51))
        guide(115,66,['CUT ONE PER CODE','A    Pear plush   /   SA 6','C    Root plush   /   SA 5','Pink: open 24 at foot top.', 'Back opening: A3 / A4, 42.', 'Crosses are transfer marks.'])
        legend(14,22);finish()
    header('Leaves and structural discs')
    for j,k in enumerate(['B1','B2','B3','B4']):draw(ax,k,(41+j%2*56,148-(j//2)*87))
    draw(ax,'H2',(206,123));guide(149,62,['H2   +   J2     /     SAME MASTER     /     96 mm','Cut 1 batting and 1 firm stay. No seam allowance.','B1 + B2  basil     /     B3 + B4  pea     /     SA 5','Open 22 at the leaf base. Transfer veins on B1 and B3.'])
    finish()
    for k in ['D1','E1','H1','F']:
        for side in (0,1):halfpage(k,side)
    header('Circular bases   /   1 each');draw(ax,'D2',(78,114));draw(ax,'E2',(218,114));text(ax,78,181,'D2   /   CORD   /   S10   /   100 mm sew',9,True,'center');text(ax,218,181,'E2   /   LINING   /   S12   /   94 mm sew',9,True,'center');legend(61,32);text(ax,148,45,'Top notch = rear join. Match eighths. Leave the 90 mm pink arc on E1 / E2 open for turning.',9,False,'center');finish()
assert counter==M['pdf_pages']
