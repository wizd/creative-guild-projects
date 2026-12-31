"""RainPaws flat draft. Run with Python 3 + numpy, shapely, ezdxf, matplotlib."""
from pathlib import Path
import argparse, json, math, copy
import numpy as np
from shapely.geometry import Polygon, LineString, Point
import shapely, ezdxf
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from functools import lru_cache

ROOT=Path(__file__).resolve().parent
sizes=json.loads((ROOT/'sizes.json').read_text())
def dump(path,d): path.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def line(a,b,n=2):return np.linspace(a,b,n+1).round(5).tolist()
def bez(a,b,c,d,n=32):
    return [np.round(np.array([u**3,3*u*u*t,3*u*t*t,t**3])@np.array([a,b,c,d]),5).tolist() for t in np.linspace(0,1,n+1) for u in [1-t]]
def join(*paths):
    out=[]
    for p in paths:
        for x,y in p:
            if not out or out[-1]!=[x,y]:out.append([x,y])
    if out[0]==out[-1]:out.pop()
    return out
def mirror(path):return [[-x,y] for x,y in path]
def rect(x,y,w,h):return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]
def box(x,y,w,h):return rect(x,y,w,h)+[[x,y]]
def length(path):return round(LineString(path).length,5)
def radius(path):
    a=np.array(Polygon(path).exterior.coords[:-1]);sgn=1 if Polygon(a).exterior.is_ccw else -1
    b=a-np.roll(a,1,0);c=np.roll(a,-1,0)-a;v=sgn*(b[:,0]*c[:,1]-b[:,1]*c[:,0]);k=v<-.00001
    return round(float(np.min(np.linalg.norm(b[k],axis=1)*np.linalg.norm(c[k],axis=1)*np.linalg.norm((b+c)[k],axis=1)/(-2*v[k]))),2) if k.any() else 999

def draft(s,q):
    L=q['back_length_mm'];a=q['back_flat']/2;b=q['bib_flat']/2;n=q['half_collar'];m=q['bib_neck']/2;t=q['shoulder'];u=q['belt'];v=q['band']/2;z=q['throat']/2
    H=q['hood'];j=q['visor_half'];h=q['visor_depth'];p=q['port'];r=q['slot']/2;w=q['flap']/2;f=q['patch']/2;g=q['guard'];k=q['keep'];ar=q['armhole_depth_mm']
    P={};pairs=[]
    def part(id,name,mat,sew,cut,width,sa,anchor,grain,ticks,marks=(),text=()):
        pol=Polygon(cut);net=Polygon(sew);assert pol.is_valid and net.is_valid and pol.buffer(.001).covers(net),id
        x,y,X,Y=pol.bounds
        ns=[dict(label=str(i+1),p_in=A,p_out=B) for i,(A,B) in enumerate(ticks)]
        P[id]=dict(id=s+id,name=name,fabric=mat[0],layers=mat,cut_qty=len(mat),mirror_pair=id in ['C','K'],edge_allowances_mm=sa,sew_poly=sew,cut_poly=cut,sew_area_mm2=round(net.area,2),cut_area_mm2=round(pol.area,2),sew_perimeter_mm=round(net.length,3),min_channel_width_mm=width,min_inner_radius_mm=radius(sew),distortion={'basis':'native 2D, no 3D flattening'},seam_segments=[],notches=ns,nap_arrow=dict(start=grain[0],end=grain[1]),turning_slot=None,landmarks=[dict(name=N,points=path) for N,path in marks],cut_bbox=dict(xmin=x,ymin=y,xmax=X,ymax=Y,w=X-x,h=Y-y),label_xy=anchor,notes=text)
    def pair(code,first,path,second,other,detail):
        l1=length(path);l2=length(other);assert abs(l1-l2)<=.5
        for i,seg,o in [(first,path,second),(second,other,first)]:
            if i==second and first==second:continue
            P[i]['seam_segments'].append(dict(seam_id=code,pair_piece=s+o,length_mm=length(seg),points=seg))
        pairs.append(dict(seam_id=s+'-'+code,piece_a=s+first,piece_b=s+second,len_a_mm=l1,len_b_mm=l2,delta_mm=round(abs(l1-l2),5),description=detail,paths=[path,other]))
    # Net perimeter, neck at y=0. A left shoulder is stitched, right is bound.
    def side(N,W,Z):
        return join(bez([N,-t],[N,-t-13],[Z,-ar+18],[Z,-ar]),bez([Z,-ar],[Z,-ar-(26 if W==b else 20)],[W,-u+v+23],[W,-u+v]),[[W,-u-v]])
    A=join(side(n,a,n*.78),bez([a,-u-v],[a,-L*.77],[a*.78,-L],[0,-L]))
    back=join([[-n,0],[n,0]],A,mirror(A[::-1]));acut=join([[-n-10,10],[n,10]],A,mirror(A[::-1]),[[-n-10,-t]])
    port=line([-r,-p],[r,-p]);hinge=line([-w,30-p],[w,30-p]);neck=line([-n,0],[n,0]);shoulder=line([-n,0],[-n,-t]);strap=[];bib=[]
    for d in [-1,1]:
        strap.extend([('HOOK 24x32',box(d*(a-2),-u-16,-24*d,32)),('WEB 68x32',box(d*(a-2),-u-16,-68*d,32)),('ROLL TAB',box(d*n*.54-8,-22,16,16))]);bib.append(('LOOP FIELD',box(d*(b-2),-u-16,-k*d,32)))
    strap.extend([('RING - OPEN AFTER FIT',port),('HINGE',hinge),('PATCH',box(-f,-p-22,2*f,44)),('NECK HOOK',box(n-30,-t+5,25,t-10)),('CASING',line([-n,-24],[n,-24]))])
    part('A','Back',['sun','net'],back,acut,round(n*1.56,1),dict(neck=10,left=10,bound=0),[0,-.70*L],[[0,-L+50],[0,-L+14]],[[[0,5],[0,10]],[[-n-5,-t/2],[-n-10,-t/2]],*[[[d*(a-5),-u],[d*a,-u]] for d in [-1,1]]],strap,[[0,-p+7,'RING / FIT FIRST'],[0,-p+36,'E  /  HINGE'],[0,-33,'D  /  CASING'],[0,-u,'WRAP AXIS']])
    # Two alternatives sharing the same side points. Keep a continuous tangent at the centre.
    tail=join(side(m,b,z),bez([b,-u-v],[b,-.74*L],[.84*b,-.83*L],[.70*b,-.83*L]))
    def arch(ratio):
        h1=bez(tail[-1],[.39*b,-.83*L],[.41*b,-L*ratio],[0,-L*ratio]);return join(h1,mirror(h1[::-1]))
    B=join(tail,arch(.75),mirror(tail[::-1]));belly=join([[-m,0],[m,0]],B);bcut=join([[-m-10,0],[m+10,0],[m+10,-t]],B,[[-m-10,-t]])
    part('B','Bib',['sea','net'],belly,bcut,2*z,dict(shoulders=10,bound=0),[0,-u+6],[[0,-ar+18],[0,-ar-12]],[[[d*(m+5),-t/2],[d*(m+10),-t/2]] for d in [-1,1]]+[[[d*(b-6),-u],[d*b,-u]] for d in [-1,1]],bib+[('MALE ALT CUT',arch(.60))],[[0,-L*.6+7,'HIGH ARC  /  M'],[0,-L*.75+7,'LONG ARC  /  F']])
    crown=join([[n,0]],bez([n,.33*H],[n,.80*H],[.96*n,H],[0,H]))
    cap=join([[0,0]],crown);capcut=list(Polygon(cap).buffer(10,join_style='mitre').intersection(shapely.box(0,-10,n+20,H+20)).exterior.coords)[:-1]
    for code,d in [('C',1),('K',-1)]:
        op=lambda xy:[[d*x,y] for x,y in xy]
        part(code,'Hood '+('R' if d==1 else 'L'),['sun'],op(cap),op(capcut),n,dict(crown=10,base=10,face_bound=0),[d*.5*n,.48*H],[[d*.5*n,45],[d*.5*n,13]],[[[0,H-j],[6*d,H-j]],[[n*d,.25*H],[(n+6)*d,.25*H]],[[.5*n*d,-5],[.5*n*d,-10]]],[],[[d*.47*n,11,'BASE'],[d*.38*n,H-j+3,'VISOR']])
    part('D','Casing',['sea'],rect(-n,-24,2*n,24),rect(-n-8,-32,2*n+16,42),24,dict(top=10,other=8),[0,-12],[[30,-3],[30,-20]],[[[0,5],[0,10]]],[(f'CORD {d}',box(d*(n-14)-2,-15,4,6)) for d in [-1,1]])
    flap=rect(-w,-60,2*w,60);U=[[-w,0],[-w,-60],[0,-60],[w,-60],[w,0]]
    part('E','Fly',['sun','sun'],flap,rect(-w-8,-68,2*w+16,78),2*w,dict(hinge=10,other=8),[0,-23],[[0,-36],[0,-54]],[[[0,5],[0,10]]],[('TURN / HINGE',line([-w,0],[w,0]))])
    P['E']['turning_slot']={'start':[-w,0],'end':[w,0]}
    part('F','Bond',['sea'],rect(-f,-22,2*f,44),rect(-f,-22,2*f,44),44,dict(bond=0),[0,11],[[0,-5],[0,-18]],[[[0,17],[0,22]]],[('RING - OPEN AFTER FIT',line([-r,0],[r,0]))])
    part('G','Guard',['sea'],rect(0,-t,g,t),rect(-10,-t,g+10,t),t,dict(root=10,bound=0),[g/2,-t*.68],[[g-5,-4],[g-5,-t+4]],[[[-5,-t/2],[-10,-t/2]]],[('NECK LOOP',box(4,-t+5,36,t-10))])
    visor=join([[-j,0],[j,0]],bez([j,0],[j,-h*.9],[.66*j,-h],[0,-h]),bez([0,-h],[-.66*j,-h],[-j,-h*.9],[-j,0]))
    part('V','Visor',['clear'],visor,visor,h,dict(bound=0),[0,-h*.52],[[.68*j,-4],[.68*j,-h*.65]],[[[0,-6],[0,0]]])
    pair('1','A',shoulder,'B',line([m,0],[m,-t]),'fixed shoulder, repeat on mesh')
    pair('2','B',line([-m,0],[-m,-t]),'G',line([0,0],[0,-t]),'underlap, capture lining')
    pair('3','C',crown,'K',mirror(crown),'crown')
    pair('4','A',line([-n,0],[0,0]),'K',line([0,0],[-n,0]),'left neck')
    pair('5','A',line([0,0],[n,0]),'C',line([n,0],[0,0]),'right neck')
    pair('6','D',line([-n,0],[n,0]),'A',neck,'neck casing')
    pair('7','K',line([0,H-j],[0,H]),'V',line([-j,0],[0,0]),'bind left peak')
    pair('8','C',line([0,H],[0,H-j]),'V',line([0,0],[j,0]),'bind right peak')
    pair('9','E',U,'E',U[::-1],'turn two fly layers')
    pair('10','E',line([-w,0],[w,0]),'A',hinge,'rain fly hinge')
    pair('11','A',port,'F',line([-r,0],[r,0]),'reinforced slit')
    for i in 'AB':
        xy=P[i]['sew_poly'];pairpath=xy+[xy[0]];l=length(pairpath);pairs.append(dict(seam_id=s+'-'+i+'N',piece_a=s+i,piece_b=s+i,len_a_mm=l,len_b_mm=length(pairpath[::-1]),delta_mm=0,description='shell to net, identical template',paths=[pairpath,pairpath[::-1]]))
    overlaps=[round((2*a+2*b-x-q['default_ease_mm'])/2,2) for x in q['chest_range']]
    assert min(overlaps)>=28 and max(overlaps)<=k+4 and .60*L>u+v and p-30>24
    return P,pairs,dict(overlap_each_mm=overlaps,neck_open_mm=2*(n+m),high_arc_ratio=.4,long_arc_ratio=.25,axis_mm=u)

# Templates represent different materials. Each separate cutter job below expands actual quantities.
def arrange(P,Y=0):
    out=[]
    def place(i,x,y):
        p=P[i];bb=p['cut_bbox'];out.append(dict(piece_id=p['id'],x=x,y=y+Y,w=bb['w'],h=bb['h'],mirrored=False));return x+bb['w']+12
    x=8
    for i in 'ABCK':x=place(i,x,8)
    y=28+P['A']['cut_bbox']['h'];right=x-12;x=8
    for i in 'DE':x=place(i,x,y)
    place('F',right*.56,y)
    place('G',right-P['V']['cut_bbox']['w']-P['G']['cut_bbox']['w']-24,y)
    place('V',right-P['V']['cut_bbox']['w'],y)
    return out

def layout_box(pl):return [max(p['x']+p['w'] for p in pl)+8,max(p['y']+p['h'] for p in pl)+8]
def packing(parts):
    jobs={}
    for p in parts:
        for mat in p['layers']:jobs.setdefault(mat,[]).append(p)
    result={}
    for mat,ps in jobs.items():
        x=y=10;row=0;pl=[];area=0;roll=300 if mat=='clear' else 1500
        for p in sorted(ps,key=lambda p:-p['cut_bbox']['h']):
            b=p['cut_bbox'];w=b['w'];h=b['h']
            if x+w+10>roll:x=10;y+=row+10;row=0
            pl.append(dict(piece_id=p['id'],x=x,y=y,w=w,h=h,mirrored=False));x+=w+10;row=max(row,h);area+=p['cut_area_mm2']
        result[mat]=dict(roll_width_mm=roll,length_mm=round(y+row+10,2),cut_m2=round(area/1e6,5),placements=pl)
    return result

colors={1:'#122e42',4:'#248459',7:'#6952a2',8:'#14789b',9:'#a75411',10:'#a12d52',11:'#162b41',12:'#a44018'}
@lru_cache(None)
def glyph(txt,ht):
    paths=TextPath((0,0),txt,size=1,prop=FontProperties(family='DejaVu Sans',weight='bold'));bb=paths.get_extents();scale=ht/bb.height
    return [(r-[(bb.x0+bb.x1)/2,(bb.y0+bb.y1)/2])*scale for r in paths.to_polygons()]
def paths(P,pl):
    for o in pl:
        p=P[o['piece_id']];bb=p['cut_bbox'];shift=np.array([o['x']-bb['xmin'],o['y']-bb['ymin']]);
        def seg(layer,pts,close=False):return (layer,(np.asarray(pts)+shift).round(4),close)
        yield seg(1,p['cut_poly'],True);yield seg(8,p['sew_poly'],True)
        for n in p['notches']:yield seg(4,[n['p_in'],n['p_out']])
        start,end=p['nap_arrow'].values();x,y=end
        yield seg(7,[start,end]);yield seg(7,[[x-1.6,y+3],end,[x+1.6,y+3]])
        for m in p['landmarks']:
            layer=10 if 'ALT' in m['name'] else 12 if 'RING' in m['name'] else 9
            yield seg(layer,m['points'])
        x,y=p['label_xy'];id=p['id'];code=id[-1];name=p['name'].upper();qty={'A':'SUN + NET','B':'SEA + NET','E':'SUN x2'}.get(code,p['fabric'].upper()+' x1')
        labels=[(x,y+3,id+'  '+name,3.2 if code not in 'GF' else 2.5),(x,y-3,qty,2.2)]+[(a,b,t,2) for a,b,t in p['notes']]
        for X,Y,txt,ht in labels:
            for contour in glyph(txt,ht):yield seg(11,contour+[X,Y])

def plot(out,shapes,W,H,full=True):
    doc=ezdxf.new('R12');ms=doc.modelspace();hp=['IN;PA;'];sv=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">']
    for layer,c in colors.items():
        if not full and layer!=1:continue
        doc.layers.add(str(layer),color={1:7,4:3,7:6,8:5,9:30,10:1,11:7,12:12}[layer]);hp.append(f'SP{list(colors).index(layer)+1};');sv.append(f'<g id="L{layer}" fill="none" stroke="{c}" stroke-width="{.32 if layer==1 else .16}"'+(' stroke-dasharray="2 1.5"' if layer in [8,10] else '')+'>')
        for ly,xy,closed in shapes:
            if ly!=layer:continue
            if len(xy)<2:continue
            ms.add_polyline2d(xy,close=closed,dxfattribs={'layer':str(layer)})
            if closed:xy=np.vstack((xy,xy[0]))
            pa=[f'{round(40*x)},{round(40*y)}' for x,y in xy];hp.append('PU'+pa[0]+';PD'+','.join(pa[1:])+';PU;')
            sv.append('<polyline points="'+' '.join(f'{x:.4f},{H-y:.4f}' for x,y in xy)+'"/>')
        sv.append('</g>')
    doc.saveas(str(out.with_suffix('.dxf')));out.with_name('patterns' if full else out.name).with_suffix('.plt').write_text('\n'.join(hp+['SP0;']))
    if full:(out.parent/'patterns.svg').write_text('\n'.join(sv+['</svg>']))

def pdf(dest,sets):
    pages=0
    with PdfPages(dest/'patterns_a4_1to1.pdf') as writer:
        for s,shapes,(W,H) in sets:
            nx=math.ceil(W/180);ny=math.ceil(H/248)
            for row in range(ny):
                for col in range(nx):
                    l=col*180;bt=(ny-row-1)*248;fig=Figure(figsize=(210/25.4,297/25.4),dpi=96);canvas=FigureCanvasAgg(fig);ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,210),ylim=(0,297));ax.axis('off');ink='#122e42'
                    def text(x,y,msg,size=8,**kw):ax.text(x,y,msg,fontsize=size,va='center',color=ink,**kw)
                    def mark(x,y,X,Y,lw=.5,c=ink):ax.plot([x,X],[y,Y],color=c,lw=lw)
                    text(12,285,'RainPaws   /   '+s,14,weight='bold');text(198,285,f'ROW {row+1}/{ny}    COL {col+1}/{nx}     •     {s}{chr(row+65)}{col+1}',9,ha='right',weight='bold')
                    text(12,278,'CUT solid    /    SEAM blue    /    HIGH ARC berry    /    MARK amber    /    100% actual size',7.3)
                    for x in [15,195]:
                        for y in [23,271]:mark(x-4,y,x+4,y);mark(x,y-4,x,y+4)
                    for y in [23,271]:mark(15,y,195,y,.25,'#a9bac1')
                    for x in [15,195]:mark(x,23,x,271,.25,'#a9bac1')
                    clip=matplotlib.patches.Rectangle((11,19),188,256,transform=ax.transData)
                    for ly,xy,closed in shapes:
                        if xy[:,0].max()<l-4 or xy[:,1].max()<bt-4 or xy[:,0].min()>l+184 or xy[:,1].min()>bt+252:continue
                        a=xy+[15-l,23-bt]
                        if closed:a=np.vstack((a,a[0]))
                        stroke,=ax.plot(a[:,0],a[:,1],color=colors[ly],lw={1:1,8:.55,11:.47,10:1.05}.get(ly,.8),ls='--' if ly in [8,10] else '-',solid_joinstyle='round');stroke.set_clip_path(clip)
                    mark(15,12,115,12,1.1)
                    for i in range(11):mark(15+i*10,10,15+i*10,14 if i%5==0 else 12.8,.7)
                    text(119,12,'100 mm',8,weight='bold');text(198,12,'Align + marks   /   8 mm overlap',7,ha='right');writer.savefig(fig);pages+=1
                    if row==ny-1 and col==1:canvas.print_png(str(dest/(s+'_proof.png')))
                    fig.clear()
    return pages

def generate(out,ss):
    out.mkdir(parents=True,exist_ok=True);P={};pl=[];pairs=[];checks={};sets=[];Y=0
    for s in ss:
        ps,pair,fit=draft(s,sizes[s]);P.update({p['id']:p for p in ps.values()});pairs+=pair;checks[s]=fit
        loc=arrange(ps);dims=layout_box(loc);sets.append((s,list(paths(P,loc)),dims));pl+=arrange(ps,Y);Y+=dims[1]+12
    width,height=layout_box(pl);pack=packing(P.values());pc=sum(p['cut_qty'] for p in P.values());total=round(sum(r['cut_m2'] for r in pack.values()),5)
    for group in [pl]+[r['placements'] for r in pack.values()]:
        polys=[Polygon(a) for ly,a,c in paths(P,group) if ly==1];assert all(x.distance(y)>=8 for i,x in enumerate(polys) for y in polys[i+1:])
    plot(out/'patterns_aama',list(paths(P,pl)),width,height);(out/'cut_only').mkdir(exist_ok=True)
    for key,r in pack.items():
        items=r['placements'];plot(out/'cut_only'/key,list(paths(P,items)),*layout_box(items),full=False)
    pages=pdf(out,sets)
    data=dict(mode='garment',category='pet',style='RainPaws',units='mm',preset=ss,specs={s:sizes[s] for s in ss},fit=checks,fabric_key='TPU + mesh / template sheet',fabric=dict(name='TPU woven',min_turn_width_mm=18),seam_allowance_mm='0/8/10',piece_count_unique=len(P),piece_count_total=pc,seam_pairs=pairs,material_markers=pack,nesting=dict(placements=pl,used_width_mm=width,used_length_mm=height,total_cut_area_m2=total,linear_meters_per_pc=round(height/1000,3),type='master templates only, use material_markers for cutting'),pdf_pages=pages,files=dict(dxf='patterns_aama.dxf',plt='patterns.plt',svg='patterns.svg',pdf='patterns_a4_1to1.pdf'),pieces=list(P.values()))
    dump(out/'pattern_manifest.json',data);print(ss,width,height,pc,pages,checks,[(k,v['length_mm'],v['cut_m2']) for k,v in pack.items()]);print([(p['id'],p['min_inner_radius_mm']) for p in P.values()])
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=Path('patterns'));ap.add_argument('--revise',type=Path);args=ap.parse_args()
    if args.revise:
        for s,d in json.loads(args.revise.read_text()).items():
            assert set(d)<=set(sizes[s]);sizes[s].update(d)
    for s in ['S','M','SM']:generate(args.out/s if len(s)==1 else args.out,s)
