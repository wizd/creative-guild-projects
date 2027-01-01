"""Standalone production draft. Run from project root with python -I source/pattern.py.
Master dimensions in draft.py are preconditioned, before turn and edge binding.
"""
import sys,json,os,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from draft import *
import ezdxf
from shapely.geometry import Polygon,LineString,box
from collections import defaultdict
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
mpl.rcParams.update({'pdf.fonttype':42,'path.simplify':False})
parser=argparse.ArgumentParser();parser.add_argument('--revise',type=Path,default=Path(__file__).with_name('revise.json'));parser.add_argument('--out',type=Path,default=Path('patterns'));opts=parser.parse_args()
out=opts.out;out.mkdir(exist_ok=True,parents=True)
raw=json.loads(Path(__file__).with_name('patterns_raw.json').read_text())['islands']
rev=json.loads(opts.revise.read_text()); assert len(raw)==len(blanks)
# x/y scale factors apply to the conditioned cut panels. Do not scale stitching or placement hardware.
W,H=744,490
positions=[(4,4),(330,4),(4,220),(330,220),(330,330),(656,4),(4,440),(656,165),(372,440),(640,351),(640,267),(651,391)]
gsm=dict(DWR=175,ESD=95,PAD=150,SOFT=245,STAY=200,NET=105)
P={}; paths=[]; nesting=[]; sp=[]; marks=defaultdict(list); mat=defaultdict(float)
def closed(p): return list(p)+[p[0]]
def add(i,layer,points,ring=False):
    points=list(points);assert len(points)>1
    paths.append((i,layer,points,ring))
    if layer==11:marks[i].append(points)
def notch(i,p,q):
    P[i]['notches'].append(dict(p_in=p,p_out=q));add(i,4,[p,q])
def tick(i,x,y):notch(i,(x-1.5,y),(x+1.5,y))
def label(i,t,x,y,size=3.2):
    tp=TextPath((0,0),t,size=size);bb=tp.get_extents()
    for q in tp.to_polygons():add(i,15,[(x+a-bb.x0-bb.width/2,y-b+bb.y0+bb.height/2) for a,b in q])
def match(a,b,p,q,op):
    s=f'S{len(sp)+1:02d}';l,r=map(length,[p,q]);assert abs(l-r)<=.5
    sp.append(dict(seam_id=s,piece_a=f'P{a:02d}',piece_b=f'P{b:02d}',len_a_mm=round(l,4),len_b_mm=round(r,4),delta_mm=round(abs(l-r),4),operation=op))
    for i,j,pp in [(a,b,p),(b,a,q)]:
        if len(pp)==2:pp=[pp[0],tuple((a+b)/2 for a,b in zip(*pp)),pp[1]]
        P[i]['seam_segments'].append(dict(seam_id=s,points=pp,length_mm=round(length(pp),4),pair_piece=f'P{j:02d}'))
        if s not in ['S01','S02'] and not (s=='S04' and i==2):add(i,8,pp)
def rbox(x,y,w,h):return shift(outline(w,h),x,y)
for i,((name,w,h,f,t),uv,(ox,oy)) in enumerate(zip(blanks,raw,positions),1):
    pid=f'P{i:02d}';assert abs(w*h-uv['area_3d_mm2'])<.3, 'Rebuild SLIM islands'
    sew=outline(w,h);cut=sew;sa='0';top=0;left=0
    if t=='body':cut=outline(w,h,14);sew=shift(outline(w-8,h-8,10),4,4);sa='bind 0, guide 4'
    if t in ['flap','front']:
        r=18 if t=='flap' else 10;sew=U(w,h,r);cut=shift(U(w+12,h+6,r+6),-6,0);left=-6;sa='U 6, top 0'
    if t=='strip':cut=rbox(0,-6,w,h+12);top=-6;sa='long edges 6, ends 0'
    if t=='box':cut=rbox(-6,-6,w+12,h+12);top=left=-6;sa='6'
    s=rev.get('pieces',{}).get(pid,{});sx=s.get('scale_x',1)*rev.get('global',{}).get('weft_scale',1);sy=s.get('scale_y',1)*rev.get('global',{}).get('warp_scale',1)
    assert .96<=sx<=1.04 and .96<=sy<=1.04
    def scale(ps):return [(w/2+(x-w/2)*sx,h/2+(y-h/2)*sy) for x,y in ps]
    # Only shell and batting overcut are consumed by quilting before trimming on the original outline.
    if (sx,sy)!=(1,1):
        assert i in [1,3] and sx>=1 and sy>=1,'Only P01/P03 quilting stock may grow'
        add(i,11,cut,True); cut=scale(cut)
    a,b,c,d=Polygon(cut).bounds;cw,ch=c-a,d-b
    assert ox+cw<W and oy+ch<H
    for u in nesting:assert not box(ox,oy,ox+cw,oy+ch).intersects(box(u['x'],u['top'],u['x']+u['w'],u['top']+u['h'])), 'Increase nesting clearance'
    nesting.append(dict(piece_id=pid,x=ox,y=H-oy-ch,top=oy,w=cw,h=ch,mirrored=False))
    mat[f]+=Polygon(cut).area
    P[i]=dict(id=pid,name=name,fabric=f,cut_qty=1,mirror_pair=False,seam_allowance_mm=sa,cut_poly=cut,sew_poly=sew,cut_area_mm2=round(Polygon(cut).area,3),sew_area_mm2=round(Polygon(sew).area,3),sew_perimeter_mm=round(Polygon(sew).length,4),min_channel_width_mm=round(min(w,h),2),min_inner_radius_mm=None,distortion=uv['distortion'],seam_segments=[],notches=[],turning_slot=None,landmarks=[],relief_clips=[],cut_bbox=dict(xmin=a,ymin=-d,xmax=c,ymax=-b,w=cw,h=ch))
    del P[i]['min_inner_radius_mm'] # no re-entrant contours
    add(i,1,cut,True)
    if t=='body':add(i,8,sew,True)
    if i==10:add(i,8,[(0,h),(w,h)])
    if i==11:add(i,8,[(0,0),(w,0)])
    if t=='strip':add(i,11,[(0,h/2),(w,h/2)])
    if t in ['flap','front','body','box','flat']:
        for yy,delta in [(b,3),(d,-3)]:notch(i,(w/2,yy),(w/2,yy+delta))
    if t=='body':
        for xx,delta in [(a,3),(c,-3)]:notch(i,(xx,h/2),(xx+delta,h/2))
    gx,gy=(w*.12,h*.32) if i!=2 else (35,112)
    ge=gy+min(30,h*.36);P[i]['nap_arrow']=dict(start=(gx,gy),end=(gx,ge));add(i,7,[(gx,gy),(gx,ge)]);add(i,7,[(gx-1.6,ge-3),(gx,ge),(gx+1.6,ge-3)])
    lx,ly={1:(155,84),2:(165,25),3:(160,94),4:(66,45),5:(66,45),12:(28,4),7:(75,6),9:(50,9)}.get(i,(w*.55,h*.45))
    label(i,pid+'  '+f+'  x1',lx,ly,4 if w>100 else 2.9)
    if t not in ['strip','flat','box']:label(i,f'{cw:g} x {ch:g}',lx,ly+6,2.7)
# The external template is viewed from lining side through the cloth.
for path in cloud():add(5,11,path)
for k in range(5):add(1,11,[(x,wave(x,k)) for x in range(321)])
for i in [1,12]:
    x,y=(260,105) if i==1 else (28,20)
    add(i,11,rbox(x-16,y-8,32,16),True);add(i,11,[(x-16,y-8),(x+16,y+8)]);add(i,11,[(x-16,y+8),(x+16,y-8)])
add(1,11,rbox(232,85,56,40),True)
for k,(x,y,w,h,l) in enumerate(loops,1):
    for xx in [x,x+w]:add(2,11,[(xx,y-h/2),(xx,y+h/2)])
    label(2,'E'+str(k),x+w/2,y,2.7)
for i in [1,2,3]:
    for x in [14,306]:notch(i,(x,0),(x,5))
match(1,2,closed(P[1]['sew_poly']),closed(P[2]['sew_poly']),'perimeter @4');match(1,3,closed(P[1]['sew_poly']),closed(P[3]['sew_poly']),'batting @4')
match(4,5,P[4]['sew_poly'],P[5]['sew_poly'],'hood U');match(5,2,[(0,4),(292,4)],[(14,4),(306,4)],'hood root')
for i in [4,5]:P[i]['turning_slot']=dict(start=[0,0],end=[292,0])
for idx,(x,y,w,h,depth) in enumerate(bays):
    a=6+idx*2;b=a+1;u=P[a]['sew_poly'];l,d=blanks[b-1][1:3];seat=shift(U(w,h),x,y)
    match(a,b,u,[(0,0),(l,0)],'face to gusset');match(b,2,[(0,d),(l,d)],seat,'gusset foot to liner')
    for n in [1,25,26,50]:
        xx,yy=u[n];v=length(u[:n+1]);dx=xx-(10 if n<=25 else w-10);dy=yy-(h-10)
        notch(a,(xx,yy),(xx+dx*.5,yy+dy*.5));notch(2,(xx+x,yy+y),(xx+x+dx*.3,yy+y+dy*.3))
        for yy0,yy1 in [(-6,-1),(d+6,d+1)]:notch(b,(v,yy0),(v,yy1))
    for yy0,yy1 in [(-6,-1),(d+6,d+1)]:notch(b,(l/2,yy0),(l/2,yy1))
    notch(2,(x+w/2,y+h),(x+w/2,y+h+3))
    label(b,'FACE',l*.69,d*.22,2.5);label(b,'LINER',l*.69,d*.78,2.5)
match(10,2,[(0,22),(0,0),(86,0),(86,22)],[(128,67),(128,45),(214,45),(214,67)],'zip crown')
match(11,2,[(0,0),(0,66),(86,66),(86,0)],[(128,79),(128,145),(214,145),(214,79)],'mesh base')
for x in [128,214]:add(2,11,[(x,67),(x,79)])
add(2,11,[(128,73),(214,73)])
for i,y in [(10,22),(11,0)]:label(i,'ZIP',43,y+(-3 if i==10 else 4),2.5)
# Build every interchange format from the same vectors. DXF uses y up. No font entities in machine drawings.
allpaths=[];doc=ezdxf.new('R12');ms=doc.modelspace();colors={1:'#152b3b',4:'#eb6834',7:'#1baf7a',8:'#2a78d6',11:'#805536',15:'#172a37'}
for n,c in zip(colors,[1,3,5,4,6,7]):doc.layers.add(str(n),color=c)
for i,layer,p,ring in paths:
    u=nesting[i-1];bbox=P[i]['cut_bbox'];ps=shift(p,u['x']-bbox['xmin'],u['top']+bbox['ymax']);allpaths.append((i,layer,ps,ring));ms.add_polyline2d([(round(x,4),round(H-y,4)) for x,y in ps],close=ring,dxfattribs={'layer':str(layer)})
doc.saveas(out/'patterns_aama.dxf')
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}" fill="none"><title>CableBuddy 112 / mm / CUT only 1</title>'];hp=['IN;PA;']
for layer in [11,7,4,8,15,1]:
    svg.append(f'<g id="L{layer}" stroke="{colors[layer]}" stroke-width="{.32 if layer==1 else .19}">')
    for i,m,ps,ring in allpaths:
        if layer!=m:continue
        tag='polygon' if ring else 'polyline';xy=' '.join(f'{x:.4f},{y:.4f}' for x,y in ps);dash={8:'stroke-dasharray="3 1.5"',11:'stroke-dasharray="1.2 1"'}.get(m,'')
        svg.append(f'<{tag} {dash} points="{xy}"><title>P{i:02d} / L{m}</title></{tag}>')
        if layer==1:
            q=[f'{round(x*40)},{round((H-y)*40)}' for x,y in closed(ps)];hp.append('SP1;PU'+q[0]+';PD'+','.join(q[1:])+';PU;')
    svg.append('</g>')
# Compact, separated single-material cutting jobs with 5 mm edge margins.
(out/'by_material').mkdir(exist_ok=True)
for material in gsm:
    data=['IN;PA;SP1;'];x0=5
    for piece in P.values():
        if piece['fabric']!=material:continue
        u=piece['cut_bbox'];v=[f'{round((x+x0-u["xmin"])*40)},{round((5-y-u["ymin"])*40)}' for x,y in closed(piece['cut_poly'])];data.append('PU'+v[0]+';PD'+','.join(v[1:])+';PU;');x0+=u['w']+5
    (out/'by_material'/f'{material}.plt').write_text('\n'.join(data+['SP0;']))
(out/'patterns.svg').write_text('\n'.join(svg+['</svg>']));(out/'patterns.plt').write_text('\n'.join(hp+['SP0;']))
# A4, 186 x 245 mm tile pitch; overlap 6 mm. Fit to page must be OFF.
with PdfPages(out/'patterns_a4_1to1.pdf',metadata={'Title':'CableBuddy Roll | 1:1 | 4 x 2'}) as pdf:
    for row in range(2):
        for col in range(4):
            fig=plt.figure(figsize=(210/25.4,297/25.4));ax=fig.add_axes([9/210,23/297,192/210,251/297]);ax.set(xlim=(-3,189),ylim=(248,-3));ax.axis('off')
            for i,m,p,ring in allpaths:
                q=shift(closed(p) if ring else p,-186*col,-245*row);x,y=zip(*q)
                if max(x)<-3 or min(x)>189 or min(y)<-3 or max(y)>248:continue
                ax.plot(x,y,color=colors[m],linewidth={1:.93,15:.39}.get(m,.61),linestyle={8:(0,(6,3)),11:(0,(2,2))}.get(m,'-'))
            ax.plot([0,186,186,0,0],[0,0,245,245,0],ls=(0,(1,5)),lw=.38,color='#829390')
            for x in (0,186):
                for y in (0,245):ax.plot([x-2,x+2,x,x,x],[y,y,y,y-2,y+2],lw=.55,color='k')
            fig.text(.05,.961,'CABLEBUDDY    /    112      +      '+chr(65+row)+str(col+1)+'     |     4 x 2     |     1:1    mm',size=10,weight='bold');fig.text(.05,.941,'Trim to dotted frame. Match crosses.   Solid = CUT    Dash = SEW    Dot = MARK    x1 each',size=7.5)
            from matplotlib.lines import Line2D
            for x,y in [([12,112],[14,14])]+[([x,x],[14,18 if x in [12,112] else 16]) for x in range(12,113,10)]:fig.add_artist(Line2D([a/210 for a in x],[b/297 for b in y],transform=fig.transFigure,lw=.8,color='k'))
            fig.text(.56,13/297,'100 mm    /    100%    /    NO FIT',size=8.5);pdf.savefig(fig);plt.close(fig)
for i,p in P.items():
    flip=lambda ps:[(round(x,5),round(-y,5)) for x,y in ps]
    for k in ['cut_poly','sew_poly']:p[k]=flip(p[k])
    for seg in p['seam_segments']:seg['points']=flip(seg['points'])
    for mark in p['notches']+[p['nap_arrow']]+([p['turning_slot']] if p['turning_slot'] else []):
        for k,v in mark.items():mark[k]=flip([v])[0]
    p['mark_paths']=[flip(v) for v in marks[i]]
files=dict(plt='patterns.plt',svg='patterns.svg',pdf='patterns_a4_1to1.pdf',dxf='patterns_aama.dxf')
mats={k:dict(gsm=gsm[k],area_m2=round(v/1e6,6),net_g=round(v*gsm[k]/1e6,2),ideal_m_at_1600=round(v/1.6e6,5)) for k,v in mat.items()}
m=dict(slug='plush-tech-cable-charger-organizer-roll',category='plush',unit='mm',piece_count_total=len(P),piece_count_unique=len(P),pieces=list(P.values()),seam_pairs=sp,fabric_key='CB112 mixed / trim stock',fabric=dict(min_turn_width_mm=15,name='CB112'),seam_allowance_mm='0/6',pdf_pages=8,files={k:str(out/v) for k,v in files.items()},nesting=dict(used_width_mm=W,used_length_mm=H,placements=nesting,linear_meters_per_pc=round(sum(mat.values())/1.6e6,4),total_cut_area_m2=round(sum(mat.values())/1e6,6),fabric_weight_g_per_pc=round(sum(q['net_g'] for q in mats.values()),2),roll_utilization_pct=round(100*sum(mat.values())/(W*H),2),note='Mixed-material template sheet only. Linear meters = area / 1.6, not purchase length.'),materials=mats,elastic_xy_span_width_free=loops,bays_xywhd=bays,placement_coordinates='mm down from inner top left; piece vectors local Y up; paths relative to package root')
(out/'pattern_manifest.json').write_text(json.dumps(m,indent=2));print(mats,sp)
