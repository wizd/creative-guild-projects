"""DeckCozy parametric final patterns. Python 3.11+, shapely, ezdxf, matplotlib, numpy.
All engineering geometry is mm, y up. No network or model download required.
"""
from pathlib import Path
import json,math,sys,copy,os,itertools
from collections import Counter,defaultdict
import numpy as np
from shapely.geometry import Polygon,LineString,box
from shapely.ops import substring
import ezdxf
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from html import escape
mpl.rcParams.update({'pdf.fonttype':42,'font.family':'DejaVu Sans','path.simplify':False})
ROOT=Path(__file__).resolve().parent
sizes=json.loads((ROOT/'sizes.json').read_text())
if '--revise' in sys.argv:
    changes=json.loads(Path(sys.argv[sys.argv.index('--revise')+1]).read_text())
    for k,v in changes.items():
        assert k in sizes and len(v)==4
        sizes[k]=[a+b for a,b in zip(sizes[k],v)]
    Path('revised_sizes.json').write_text(json.dumps(sizes))
base=Path('patterns');base.mkdir(exist_ok=True)
colors={1:'#b02d22',4:'#16834e',7:'#734699',8:'#224e96',9:'#16827d',10:'#ca5907',11:'#92377c',12:'#1d2839',13:'#c42062'}
kind={1:'CUT',4:'MATCH',7:'GRAIN',8:'SEW',9:'QUILT',10:'ZIP',11:'PLACE/FOLD',12:'ID',13:'TURN'}
gsm={'nylon':140,'fleece':190,'loft8':240,'mesh':180,'felt2':300,'elastic':340,'twill':240,'web20':800}

def rect(x,y,w,h):return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
def rr(x,y,w,h,r):
    if not r:return rect(x,y,w,h)
    return [[a+r*math.cos((t+i/32)*math.pi/2),b+r*math.sin((t+i/32)*math.pi/2)] for t,(a,b) in enumerate([(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r),(x+w-r,y+r)]) for i in range(33)]
def closed(p):return p+[p[0]]
def shift(p,x,y):return [[a+x,b+y] for a,b in p]
def ln(p):return LineString(p).length
def make(k,cfg):
    w,d,h,r=cfg;W=w+16;D=d+16;H=h+28;t=(H-8)/2;back=W-2*r-32;g=7;mw=64 if k=='S' else 108;mh=d-19;q=36 if k=='S' else 44
    assert back>84 and W>160 and D<=152 and r>12
    ps={};pairs=[]
    ref=Path('qa',k,'abf.json');abf=None
    if ref.exists() and cfg==json.loads((ROOT/'sizes.json').read_text())[k]:abf=json.loads(ref.read_text())['islands']
    def piece(code,name,materials,a,b,sa=0,radius=0,uv=None):
        cut=rr(0,0,a,b,radius);sew=rr(sa,sa,a-2*sa,b-2*sa,radius-sa if radius else 0)
        p=ps[code]=dict(id=k+code,name=name,fabric='+'.join(materials),materials=materials,cut_qty=sum(materials.values()),mirror_pair=False,seam_allowance_mm=sa,cut_poly=cut,sew_poly=sew,cut_bbox=dict(xmin=0,ymin=0,xmax=a,ymax=b),cut_area_mm2=round(Polygon(cut).area,3),sew_area_mm2=round(Polygon(sew).area,3),min_channel_width_mm=min(a,b),turn_required=False,notches=[],seam_segments=[],marks=[],distortion=abf[uv-1]['distortion'] if abf and uv else {'min_stretch':1,'max_stretch':1,'max_angle_deg':0},metric_source='ABF++' if abf and uv else 'flat stock',nap_arrow={'start':[a*.18,b*.64],'end':[a*.18,b*.36]})
        return p
    def mark(p,layer,pts,tag):p['marks'].append(dict(layer=layer,points=pts,tag=tag))
    def notch(p,x,y,dx,dy,key):p['notches'].append(dict(p_out=[x,y],p_in=[x+dx,y+dy],match=key))
    def dim(p):return p['cut_bbox']['xmax'],p['cut_bbox']['ymax']
    def pair(key,a,pa,b,pb,note=''):
        la,lb=ln(pa),ln(pb);assert abs(la-lb)<.05
        sid=k+key;pairs.append(dict(seam_id=sid,piece_a=a['id'],piece_b=b['id'],len_a_mm=round(la,5),len_b_mm=round(lb,5),delta_mm=round(abs(la-lb),6),note=note))
        for p,pts in [(a,pa),(b,pb)]:
            if len(pts)==2:pts=[pts[0],list(LineString(pts).interpolate(.5,normalized=True).coords[0]),pts[1]]
            p['seam_segments'].append(dict(seam_id=sid,points=pts))
    a=piece('A','Lid',{'nylon':1},W+14,D+14,7,r+7,2);b=piece('B','Base',{'nylon':1},W+14,D+14,7,r+7,1)
    c=piece('C','Liner',{'fleece':2},W+14,D+14,7,r+7,1);pad=piece('D','Loft',{'loft8':2},W-4,D-4,0,r-2)
    # Rear left endpoint, counterclockwise through front, ending at rear right.
    p=a['sew_poly'];left=[g+(W-back)/2,g+D];right=[left[0]+back,left[1]]
    route=[left]+p[33:]+p[:33]+[right];U=ln(route);chain=U+14
    e=piece('E','Rail',{'nylon':2,'fleece':2},chain,t+14,7,0,3);f=piece('F','Spine',{'nylon':1,'fleece':1},back+14,H+14,7,0,6)
    mesh=piece('G','Net',{'mesh':1},mw+12,mh+6);mesh['seam_allowance_mm']={'top':0,'other':6};mesh['sew_poly']=rect(6,6,mw,mh);mesh['sew_area_mm2']=mw*mh
    leaf=piece('H','Leaf',{'fleece':2},w-6,d-12,0,12);core=piece('I','Insert',{'felt2':1},w-10,d-16,0,10)
    el=piece('J','Slots',{'elastic':1},136,22);guard=piece('K','Guard',{'fleece':1},chain,48);guard['seam_allowance_mm']={'ends':7,'long_edges':7,'fold':0}
    hinge=piece('L','Hinge',{'twill':1},64,52);tab=piece('N','Tab',{'web20':1},68,20);strap=piece('Q','Wrist',{'web20':1},380,20);rein=piece('T','Stay',{'twill':1},40,36)
    for o in (a,b,c):
        for x,y,dx,dy,key in [(left[0],D+14,0,-3,'A0'),(right[0],D+14,0,-3,'A8'),(W/2+7,0,0,3,'MID'),(W/2+7,D+14,0,-3,'CB'),(0,7+D/2,3,0,'L'),(W+14,7+D/2,-3,0,'R')]:notch(o,x,y,dx,dy,key)
        for x in (7+r,7+W-r):
            for y,dy in [(0,3),(D+14,-3)]:notch(o,x,y,0,dy,'TAN')
        for y in (7+r,7+D-r):
            for x,dx in [(0,3),(W+14,-3)]:notch(o,x,y,dx,0,'TAN')
    for o in (a,b):
        region=Polygon(o['sew_poly']).buffer(-4)
        for slope in (-1,1):
            for j in range(-12,13):
                l=region.intersection(LineString([(W/2+7+x,D/2+7+slope*x+j*q) for x in (-500,500)]))
                if l.length>3:mark(o,9,list(l.coords),'diamond')
    corner=ln(p[:33]);v=D-2*r
    stations=[0,16,16+corner,16+corner+v/2,16+corner+v,16+2*corner+v,U/2]
    stations+= [U-z for z in stations[:-1][::-1]]
    for s in stations:
        notch(e,s+7,0,0,3,'U '+str(round(s,2)));notch(e,s+7,t+14,0,-3,'ZIP '+str(round(s,2)))
        notch(guard,s+7,0,0,3,'ZIP');notch(guard,s+7,48,0,-3,'ZIP')
    for o in (e,guard):
        y=t+7 if o==e else 7
        mark(o,10,[[7,y],[U+7,y]],'ZIP fold/seat')
        for x in (7,19,chain-19,chain-7):mark(o,10,[[x,y-4],[x,y+4]],'bridge seam / soft stop')
    mark(guard,11,[[0,24],[chain,24]],'fold');mark(guard,8,[[7,41],[7,7],[chain-7,7],[chain-7,41],[7,41]],'two raw edges')
    for o in (guard,mesh):o['sew_poly']=rect(7,7,U,34) if o is guard else o['sew_poly'];o['sew_area_mm2']=Polygon(o['sew_poly']).area
    e['turning_slot']={'start':[U/2+7-w*.36,t+7],'end':[U/2+7+w*.36,t+7]};e['min_channel_width_mm']=t
    for x in [0,back+14]:
        for y in [7,7+t,7+t+8,7+H]:notch(f,x,y,(3 if x==0 else -3),0,'end')
    for y in (0,H+14):notch(f,back/2+7,y,0,(3 if not y else -3),'CB')
    for y in (7+t,7+t+8):mark(f,10,[[7,y],[7+back,y]],'chain gap')
    mark(f,11,closed(rect(back/2+7-32,H+7-19,64,14)),'L hinge on inside')
    mark(f,11,closed(rect(7,7+(H-20)/2,27,20)),'N tab on outside')
    mark(f,11,closed(rect(1,7+(H-36)/2,40,36)),'T stay under N')
    x=W+7-18-mw;y=7+(D-mh)/2
    mark(a,11,closed(rect(x,y,mw,mh)),'G top open');mark(mesh,11,[[6,6+mh],[6,6],[6+mw,6],[6+mw,6+mh]],'turn under 6');mark(mesh,10,[[6,6+mh-4],[6+mw,6+mh-4]],'elastic binding')
    x0=(w-6)/2;y0=(d-12)/2-14
    mark(leaf,11,closed(rect(x0-32,d-26,64,14)),'hinge underside');mark(leaf,11,closed(rect(x0-68,y0,136,22)),'J on card side only')
    for o,xx,yy in [(leaf,x0-66,y0),(el,2,0)]:
        for i in range(7):mark(o,8,[[xx+i*22,yy+1],[xx+i*22,yy+22]],'slot wall')
        mark(o,8,[[xx,yy+1],[xx+132,yy+1]],'slot stop')
    for y in [14,38]:mark(hinge,11,[[0,y],[64,y]],'24 free flex')
    mark(tab,11,[[34,0],[34,20]],'fold around D');mark(tab,8,closed(rect(9,2,18,16)),'box X')
    for x in (25,355):mark(strap,11,[[x,0],[x,20]],'25 end overlap')
    for o in ps.values():
        bw,bh=dim(o)
        if not o['notches']:notch(o,bw/2,bh,0,-2,'centre mark only')
        if o in (tab,strap,el):o['nap_arrow']=dict(start=[bw*.18,bh*.7],end=[bw*.32,bh*.7])
        o['sew_perimeter_mm']=ln(closed(o['sew_poly']))
        if o in (a,b,c):o['turn_required']=True;o['min_channel_width_mm']=round(min(w*.72,D),2)
    pair('1',a,route,e,[[7,7],[U+7,7]],'lid and liner / upper rail');pair('2',b,route,e,[[7,7],[U+7,7]],'base and liner / lower rail')
    for z,o,yf in [('3',a,H+7),('4',b,7)]:pair(z,o,[left,right],f,[[7,yf],[back+7,yf]])
    for j,xe,xf in [('L',7,7),('R',U+7,back+7)]:
        for num,yy in [('5',7),('6',7+t+8)]:pair(num+j,e,[[xe,7],[xe,7+t]],f,[[xf,yy],[xf,yy+t]])
    pair('7',e,[[7,t+7],[U+7,t+7]],guard,[[7,7],[U+7,7]],'lower zipper and folded lip')
    x=W+7-18-mw;y=7+(D-mh)/2
    pair('8',mesh,[[6,mh+6],[6,6],[mw+6,6],[mw+6,mh+6]],a,[[x,y+mh],[x,y],[x+mw,y],[x+mw,y+mh]],'fold registration')
    pair('9',el,[[2,1],[134,1]],leaf,[[x0-66,y0+1],[x0+66,y0+1]])
    pair('X',leaf,[[x0-32,d-26],[x0+32,d-26]],hinge,[[0,14],[64,14]])
    pair('Y',f,[[7+back/2-32,H-12],[7+back/2+32,H-12]],hinge,[[0,38],[64,38]])
    pair('C',c,closed(c['sew_poly']),b,closed(b['sew_poly']),'both faces, pin before assembly')
    info=dict(size=k,net_mm=cfg[:3],seam_box_mm=[W,D,H],radius_mm=r,spine_mm=back,quilt_pitch_xy_mm=q,U_mm=U,perimeter_mm=U+back,zip_cut_mm=U+36,zip_between_soft_stops_mm=U-24,rail_mm=t,stations_mm=stations,turn_gap_mm=w*.72,mesh_finished_mm=[mw,mh],binding_24mm_mm=2*(U+back+25)+leaf['sew_perimeter_mm']+25)
    return list(ps.values()),pairs,info

def packing(pieces,width=1100):
    row=0;x=y=8;places=[]
    for p in sorted(pieces,key=lambda p:-p['cut_bbox']['xmax']):
        w=p['cut_bbox']['xmax'];h=p['cut_bbox']['ymax']
        if x+w>width:x=8;y+=row+10;row=0
        places.append(dict(piece_id=p['id'],x=x,y=y,w=w,h=h,mirrored=False));x+=w+10;row=max(row,h)
    return dict(placements=places,used_width_mm=max(a['x']+a['w'] for a in places)+8,used_length_mm=y+row+8,linear_meters_per_pc='see BOM / mixed media',mode='one master per template; multiply by materials')

def materials(ps):
    total=defaultdict(list)
    for p in ps:
        for k,n in p['materials'].items():total[k]+=[p]*n
    stats={}
    for k,group in total.items():
        area=sum(x['cut_area_mm2'] for x in group)/1e6;lay=packing(group,1600)
        stats[k]=dict(qty=len(group),area_m2=round(area,6),gsm=gsm[k],mass_g=round(area*gsm[k],2),roll_run_m=round(lay['used_length_mm']/1000,3),placements=lay['placements'])
    return stats

def label(p):return p['id']+'  x'+str(p['cut_qty'])+'  '+p['name'].upper()
def features(p):
    yield 1,closed(p['cut_poly'])
    if p['id'][-1] in 'ABCEF':yield 8,closed(p['sew_poly'])
    for m in p['marks']:yield m['layer'],m['points']
    for n in p['notches']:yield 4,[n['p_out'],n['p_in']]
    s=p['nap_arrow'];a,b=s['start'],s['end'];u=np.array(b)-np.array(a);u=u/np.linalg.norm(u);v=np.array([-u[1],u[0]])
    yield 7,[a,b];yield 7,[(b-3*u+1.4*v).tolist(),b,(b-3*u-1.4*v).tolist()]
    if 'turning_slot' in p:
        ts=p['turning_slot'];yield 13,[[x,y-2] for x,y in ts.values()]

def anchor(p):
    w,h=[p['cut_bbox'][s] for s in ('xmax','ymax')];cd=p['id'][-1]
    return w*(.35 if cd=='A' else .5),h*({'H':.245,'J':.5,'K':.32,'F':.32,'E':.4}.get(cd,.5)),min(3.0,w*.033)

def vector(out,ps,nest):
    by={p['id']:p for p in ps};doc=ezdxf.new('R12');space=doc.modelspace();hp=['IN;PA;'];svg=[];paths=defaultdict(list)
    width=nest['used_width_mm'];height=nest['used_length_mm']
    for l,c in colors.items():doc.layers.new(str(l),dxfattribs={'color':{1:1,4:3,7:6,8:5,9:4,10:30,11:202,12:7,13:210}[l]})
    for place in nest['placements']:
        p=by[place['piece_id']];x,y=place['x'],place['y']
        for layer,pts in features(p):paths[layer].append((p['id'],shift(pts,x,y)))
        cx,cy,s=anchor(p);word=TextPath((0,0),label(p),size=s,prop=FontProperties(weight='bold'));bb=word.get_extents()
        for poly in word.to_polygons():paths[12].append((p['id'],shift(poly.tolist(),x+cx-bb.width/2,y+cy-bb.height/2)))
    for l in [8,9,10,11,4,7,13,12,1]:
        svg.append(f'<g id="L{l}" stroke="{colors[l]}" stroke-width="{.23 if l!=12 else .11}" fill="none">');hp.append('SP%d;'%({1:1,8:2,9:3,10:4,11:5,4:6,7:6,12:7,13:8}[l]))
        for pid,pts in paths[l]:
            ring=pts[0]==pts[-1];sub=pts[:-1] if ring else pts
            space.add_polyline2d(sub,close=ring,dxfattribs={'layer':str(l)})
            svg.append('<polyline data-part="'+pid+'" points="'+' '.join(f'{a:.5f},{height-b:.5f}' for a,b in pts)+'"/>')
            cmd=[f'{round(a*40)},{round(b*40)}' for a,b in pts];hp.append('PU'+cmd[0]+';PD'+','.join(cmd[1:])+';PU;')
        svg.append('</g>')
    doc.saveas(out/'patterns_aama.dxf');(out/'patterns.plt').write_text(''.join(hp)+'SP0;IN;',encoding='ascii')
    (out/'patterns.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}">\n'+'\n'.join(svg)+'</svg>')
    cut=ezdxf.new('R12');cut.layers.new('1');cs=cut.modelspace()
    for pid,pts in paths[1]:cs.add_polyline2d(pts[:-1],close=True,dxfattribs={'layer':'1'})
    cut.saveas(out/'contours_only.dxf')
    if out!=base:
        markers=out/'by_material';markers.mkdir(exist_ok=True)
        for k,info in materials(ps).items():
            md=ezdxf.new('R12');md.layers.new('1');ms=md.modelspace()
            for pl in info['placements']:
                ms.add_polyline2d(shift(by[pl['piece_id']]['cut_poly'],pl['x'],pl['y']),close=True,dxfattribs={'layer':'1'})
            md.saveas(markers/(k+'.dxf'))

def sheets(ps):
    by={p['id'][-1]:p for p in ps};layouts=[]
    for names in ['A','B','C','D','EKQ','F','HI','GJLNT']:
        row=[];x=y=rowh=0
        for code in names:
            p=by[code];w=p['cut_bbox']['xmax'];h=p['cut_bbox']['ymax']
            if x and (x+w>266 or names=='EKQ'):x=0;y+=rowh+7;rowh=0
            if y+h>166:
                layouts.append(row);row=[];x=y=rowh=0
            row.append((p,x,y));rowh=max(rowh,h);x+=w+7
        if row:layouts.append(row)
    return layouts

def pdf(out,batches,preview=False):
    count=0;record=[]
    with PdfPages(out/'patterns_a4_1to1.pdf',metadata={'Title':'DeckCozy 111 | 1:1 cutting masters','Author':'Creative Guild Contributors'}) as book:
        for k,ps in batches:
            for group in sheets(ps):
                length=max(p['cut_bbox']['xmax']+x for p,x,y in group);ht=max(p['cut_bbox']['ymax']+y for p,x,y in group);assert ht<=166
                nt=max(1,math.ceil((length-12)/254));start=(266-length)/2 if nt==1 else 0
                for i in range(nt):
                    count+=1;fig=plt.figure(figsize=(297/25.4,210/25.4));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,297),ylim=(0,210));ax.axis('off')
                    def text(x,y,s,sz=7,col='#152d3b',**kw):ax.text(x,y,s,va='center',color=col,fontsize=sz,**kw)
                    def line(pts,col='#152d3b',lw=.6,style='-'):
                        return ax.plot(*zip(*pts),lw=lw,color=col,ls=style,solid_capstyle='butt')[0]
                    clip=Rectangle((15.5,22),266,166,transform=ax.transData);ids=' '.join(p['id'] for p,x,y in group)
                    text(10,199,'DECKCOZY    /    '+k+'     +     '+ids,10,weight='bold');text(287,199,f'1 : 1    •    A4    /    mm      |      TILE {i+1} OF {nt}      |      {count:02}',8,ha='right',weight='bold')
                    info=[]
                    for p,x,y in group:
                        X=15.5+start+x-254*i;Y=22+(166-ht)/2+y;bw=p['cut_bbox']['xmax'];bh=p['cut_bbox']['ymax']
                        if X>281.5 or X+bw<15.5:continue
                        info.append(f"{p['id']}  {bw:g} x {bh:g}   /   "+' + '.join(str(n)+' '+f for f,n in p['materials'].items()))
                        for l,pts in features(p):
                            art=line(shift(pts,X,Y),colors[l],{1:.78,4:1,7:.65,8:.6,9:.42,10:1,11:.72,13:1.1}[l],{8:(0,(4,2)),9:(0,(2,2)),11:'-.',13:':'}.get(l,'-'));art.set_clip_path(clip)
                        cx,cy,s=anchor(p);xc=X+cx
                        if bw>260 and min(281.5,X+bw)-max(15.5,X)>60:xc=(max(15.5,X)+min(281.5,X+bw))/2
                        if 20<=xc<=277:
                            text(xc,Y+cy,label(p),min(s*2.65,8),ha='center',weight='bold',bbox={'fc':'white','ec':'none','alpha':.78,'pad':.65})
                    if nt>1:
                        for xx,dx,valid in [(21.5,-1,i>0),(275.5,1,i<nt-1)]:
                            if not valid:continue
                            line([(xx,20),(xx,190)],'#788e96',.32,':')
                            for yy in (20,190):
                                line([(xx-2,yy),(xx+2,yy)]);line([(xx,yy-2),(xx,yy+2)])
                            text(xx-4*dx,190,('←' if dx<0 else '→')+str(i+1+dx),6,ha='center')
                    text(148.5,192,'      •      '.join(info),6.5,ha='center')
                    for j in range(11):line([(11+10*j,10),(11+10*j,10+(3 if j%5==0 else 1.6))])
                    line([(11,10),(111,10)],lw=1);text(61,15.6,'100 mm    /    ACTUAL SIZE    /    100%',7,ha='center',weight='bold')
                    for j,(key,txt) in enumerate([(1,'CUT'),(8,'SEAM'),(4,'MARK'),(7,'GRAIN'),(9,'QUILT'),(10,'ZIP / BAND'),(11,'FOLD / PLACE'),(13,'TURN')]):
                        xx=119+(j%4)*42;yy=15.6-5.1*(j//4);line([(xx,yy),(xx+5,yy)],colors[key],1.1);text(xx+7,yy,txt,6.3,colors[key],weight='bold')
                    book.savefig(fig);record.append(dict(page=count,parts=ids,tile=i+1,tiles=nt))
                    if preview and ((k=='M' and count<100 and any(z in ids for z in ('MA','ME','MG','MH')))):
                        fig.savefig(f'../work/page{count}.png',dpi=99)
                    plt.close(fig)
    return record

def save(out,batches,pairs,params,stats):
    out.mkdir(exist_ok=True,parents=True);ps=sum([row for k,row in batches],[]);nest=packing(ps,1100 if len(batches)>1 else 835)
    vector(out,ps,nest);pages=pdf(out,batches,preview=len(batches)>1 and '--preview' in sys.argv)
    files={k:str(out/f) for k,f in [('dxf','patterns_aama.dxf'),('plt','patterns.plt'),('pdf','patterns_a4_1to1.pdf'),('svg','patterns.svg')]}
    mf=dict(project='padded-handheld-console-travel-pouch',units='mm',revision='1.0',fabric_key='multilayer',fabric={'min_turn_width_mm':15,'name':'bound layers'},seam_allowance_mm='7 / variable',piece_count_total=sum(p['cut_qty'] for p in ps),master_count=len(ps),parameters=params,pieces=ps,nesting=nest,material_consumption=stats,seam_pairs=pairs,files=files,pages=pages,layers=kind)
    (out/'pattern_manifest.json').write_text(json.dumps(mf,indent=1));print(out,len(ps),len(pages),mf['piece_count_total'],max(p['delta_mm'] for p in pairs))

if __name__=='__main__':
    rows=[];allpairs=[];params={};stats={}
    for k,cfg in sizes.items():
        ps,pairs,info=make(k,cfg);stats[k]=materials(ps);rows.append((k,ps));allpairs+=pairs;params[k]=info
        save(base/k,[(k,ps)],pairs,{k:info},{k:stats[k]})
    save(base,rows,allpairs,params,stats)
