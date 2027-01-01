"""1:1 manufacturing export. All views use the same geometry, in mm."""
import sys,json,csv,math,html
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import W
import numpy as np,ezdxf,matplotlib as mpl
mpl.use('Agg');mpl.rcParams.update({'pdf.fonttype':42,'pdf.compression':6,'font.family':'DejaVu Sans'})
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from shapely.geometry import Polygon
from functools import lru_cache
m=json.loads((W/'draft.json').read_text());P={p['id']:p for p in m['pieces']};out=Path('patterns');w=m['span'];unit=72/25.4
colors={1:'#bb3f2d',4:'#007647',7:'#6554a5',8:'#185688',11:'#99611b',13:'#bf235c',15:'#172f3e'}
def shapes(p,ox,oy):
    off=np.array([ox-p['cut_bbox']['xmin'],oy-p['cut_bbox']['ymin']]);a=p['nap_arrow'];x,y=a['end']
    yield 1,np.array(p['cut_poly'])+off,True
    yield 8,np.array(p['sew_poly'])+off,True
    for n in p['notches']:yield 4,np.array([n['p_in'],n['p_out']])+off,False
    yield 7,np.array([a['start'],a['end']])+off,False
    yield 7,np.array([[x-2,y+4],[x,y],[x+2,y+4]])+off,False
    for q in p['marks']:yield 13 if q['kind']=='zip' else 11,np.array(q['points'])+off,False
    if p['turning_slot']:
        q=p['turning_slot'];yield 13,np.array([q['start'],q['end']])+off,False
    for x,y,txt,h,rot in p['labels']:yield 15,[x+off[0],y+off[1],txt,h,rot],False
@lru_cache(None)
def letters(text,sz,rot):
    path=TextPath((0,0),text,size=sz,prop=FontProperties(weight='bold'));bb=path.get_extents();ctr=[bb.x0+bb.width/2,bb.y0+bb.height/2]
    return [(p-ctr)@np.array([[0,1],[-1,0]]) if rot else p-ctr for p in path.to_polygons()]
doc=ezdxf.new('R12');space=doc.modelspace()
for k,col in zip(colors,[1,3,5,4,2,6,7]):doc.layers.add(str(k),color=col)
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1600mm" height="1050mm" viewBox="0 0 1600 1050">']
plt=['IN;PA;'];cuts={c:['IN;PA;SP1;'] for c in m['stock']};check=[]
def hp(pts,close):
    if close:pts=np.vstack([pts,pts[0]])
    coords=[f'{round(x*40)},{round(y*40)}' for x,y in pts];return 'PU'+coords[0]+';PD'+','.join(coords[1:])+';PU;'
for ix,pl in enumerate(m['nesting']['placements']):
    pid=pl['piece_id'];p=P[pid];fam=p['fabric'];svg.append(f'<g id="{pid}_{ix+1}">')
    for k,pts,close in shapes(p,pl['x'],pl['y']):
        col=colors[k]
        if k==15:
            x,y,txt,h,rot=pts
            svg.append(f'<text font-family="DejaVu Sans,sans-serif" font-weight="bold" font-size="{h}" text-anchor="middle" dominant-baseline="central" transform="translate({x} {1050-y}) rotate({-rot})" fill="{col}">{html.escape(txt)}</text>')
            for poly in letters(txt,h,rot):space.add_polyline2d(poly+[x,y],close=True,dxfattribs={'layer':'15'})
            continue
        if k==1:
            sh=Polygon(pts);assert sh.is_valid and all(sh.distance(r)>2 for r in check);check.append(sh)
            cuts[fam].append(hp(pts-[0,m['stock'][fam]['offset_y']],True))
        space.add_polyline2d(pts,close=close,dxfattribs={'layer':str(k)})
        plt.append('SP'+str({1:1,4:3,7:4,8:2,11:5,13:6}[k])+';'+hp(pts,close))
        tag='polygon' if close else 'polyline';coords=' '.join(f'{x:.4f},{1050-y:.4f}' for x,y in pts);dash='stroke-dasharray="2 1"' if k in [8,11] else ''
        svg.append(f'<{tag} points="{coords}" fill="none" stroke="{col}" stroke-width="{.55 if k in [4,13] else .28}" {dash}/>')
    svg.append('</g>')
svg.append('</svg>');(out/'patterns.svg').write_text('\n'.join(svg));doc.saveas(out/'patterns_aama.dxf',encoding='ascii');(out/'patterns.plt').write_text('\n'.join(plt+['SP0;']))
for c,p in cuts.items():(out/f'cut_{c}.plt').write_text('\n'.join(p+['SP0;']))
# Reusable paper templates. One copy of P09 is printed, six copies nested.
sets=[('A','SHELL 68 + RAIL',1,[('P01',29,5),('P09',49,185)]),('B','SHELL 52',1,[('P02',29,5)]),('C','SHELL 38 + ZIP',1,[('P03',29,4),('P04',29,126)]),('D','LEFT + POCKETS',1,[('P05',6,20),('P07',247,110),('P08',247,34)]),('E','RIGHT / POCKET LAYOUT',1,[('P06',62,20)]),('F','PP WRAP',3,[('L01',31,60)]),('G','PP LEFT',1,[('L02',62,25)]),('H','PP RIGHT / FOAM NET',1,[('L03',62,25)])]
# Clip overlapping tiles in physical units. The seam between adjacent pages is at the crosshairs.
page=0;m['tiles']=[]
with PdfPages(out/'patterns_a4_1to1.pdf',metadata={'Title':'PillowTab 110   /   Full scale blocks','Author':'Creative Guild Contributors'}) as pdf:
    for code,title,rows,group in sets:
        for row in range(rows):
            for col in range(2):
                page+=1;fig=Figure(figsize=(210/25.4,297/25.4),dpi=100);ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,210),ylim=(0,297));ax.set_axis_off();ink=colors[15]
                def t(x,y,s,h=2.9,c=ink,align='left',rot=0,bold=False,clip=None):
                    obj=ax.text(x,y,s,fontsize=h*unit,ha=align,va='center',rotation=rot,color=c,weight='bold' if bold else 'normal');
                    if clip is not None:obj.set_clip_on(True);obj.set_clip_path(clip)
                def ln(pts,c=ink,l=.22,dash=False,clip=None):
                    ob=Line2D(*np.array(pts).T,color=c,lw=l*unit,solid_capstyle='butt',linestyle=(0,(5,3)) if dash else '-');ax.add_line(ob)
                    if clip is not None:ob.set_clip_path(clip)
                tag=f'{code}{row+1}{"LR"[col]}';m['tiles'].append(dict(page=page,tile=tag,templates=[p[0] for p in group]));t(11,285,'PILLOWTAB    /    110',3.7,bold=True);t(199,285,f'{tag}     {title}      {page:02d}/20',3.25,align='right',bold=True)
                t(11,278,'1:1    mm    /    SA 8    /    FACE UP    /    JOIN + MARKS    /    8 mm OVERLAP    /    NO FIT',2.6)
                frame=Rectangle((11,23),188,251,transform=ax.transData);origin=(15-180*col,27-243*(rows-1-row))
                for pid,sx,sy in group:
                    for k,pts,close in shapes(P[pid],origin[0]+sx,origin[1]+sy):
                        if k==15:
                            x,y,tx,h,rot=pts
                            if -65<x<275 and -100<y<400:t(x,y,tx,h,ink,'center',rot,True,frame)
                        else:ln(np.vstack([pts,pts[0]]) if close else pts,colors[k],.55 if k in (4,13) else .28,k in [8,11],frame)
                for x in (15,195):
                    for y in (27,270):ln([(x-3,y),(x+3,y)]);ln([(x,y-3),(x,y+3)])
                ln([(13,14),(113,14)],l=.35)
                for j in range(11):ln([(13+j*10,14),(13+j*10,14+(4 if j in (0,10) else 2))])
                t(63,18,'100 mm   /   PRINT 100%',2.6,align='center',bold=True)
                for x,k,tx in [(119,1,'CUT'),(136,8,'SEW'),(152,4,'NICK'),(170,7,'NAP'),(186,13,'ZIP')]:t(x,16,tx,2.7,colors[k],bold=True)
                pdf.savefig(fig);fig.savefig(W/f'tile_{page:02}.png',dpi=82);fig.clear()
m['pdf_pages']=page
(out/'pattern_manifest.json').write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
with (out/'cut_list.csv').open('w',encoding='utf-8-sig') as f:
    wr=csv.writer(f);wr.writerow(['id','name','material','qty','cut_bbox_mm','sew_area_mm2','allowance_mm','application'])
    for p in P.values():wr.writerow([p['id'],p['name'],p['fabric'],p['cut_qty'],'%.2f x %.2f'%(p['cut_bbox']['w'],p['cut_bbox']['h']),round(p['sew_area_mm2'],3),8,'PP only' if p['fabric']=='L' else 'both'])
print('Tiles',page,'cut contours',len(check))
