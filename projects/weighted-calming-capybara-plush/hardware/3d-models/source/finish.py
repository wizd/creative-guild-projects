"""True arcs, mixed-material markers, and plot paths. No dependency on the plush CLI for re-export."""
from pathlib import Path
import json,math,sys,numpy as np
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import nearest_points,substring
from collections import defaultdict
A=np.array;output=Path('output/patterns');output.mkdir(parents=True,exist_ok=True);(output/'cut_only').mkdir(exist_ok=True)
P=json.load(open('work/ready.json'))['islands'];native=Path('work/native/pattern_manifest.json')
if native.exists():
    stock=json.load(open(native))['pieces'];assert all(a['id']==b['id'] and a['cut_qty']==b['cut_qty'] and b['seam_allowance_mm']==7 for a,b in zip(P,stock))
# Keep the constrained boundaries; generic smoothing can move mating arcs by different amounts.
def loop(x):return np.vstack([x,x[0]])
def sample(path,d):return A(path.interpolate(d).coords[0])
def mid(path):return sample(path,path.length*.5)
def clean(x):return A(x).round(7).tolist()
def channel(p,B):
    q=np.array(p.minimum_rotated_rectangle.exterior.coords);minor=np.linalg.norm(np.diff(q,axis=0),axis=1).min();return round(float(min(minor,max(2.3*p.area/p.length,.5*minor))),2)
def radius(B):
    a=np.roll(B,1,axis=0)-B;b=np.roll(B,-1,axis=0)-B;z=(a[:,0]*b[:,1]-a[:,1]*b[:,0])*(1 if Polygon(B).exterior.is_ccw else -1);k=z>.0001
    return round(float(min([999.]+list((np.linalg.norm(a[k],axis=1)*np.linalg.norm(b[k],axis=1)*np.linalg.norm(a[k]-b[k],axis=1))/(2*z[k])))),2)
refs=defaultdict(list);all_pairs=[];gsm={'Cotton':160,'Caramel':260,'Citrus':260,'Chestnut':260,'Oat':260,'Leaf':260,'Toffee':260};stats={}
for i,p in enumerate(P,1):
    B=A(p.pop('boundary_mm'));pg=Polygon(B);assert pg.is_valid
    cut=pg.buffer(7,join_style=2,mitre_limit=2);C=A(cut.exterior.coords[:-1]);x,y,X,Y=cut.bounds
    c=channel(pg,B);tab=p['turning_slot'];slot=[]
    if tab:
        a,b=[pg.exterior.project(Point(tab[k])) for k in ('start','end')];ls=LineString(pg.exterior.coords);u=substring(ls,min(a,b),max(a,b));
        if u.length>pg.length/2:u=LineString(list(substring(ls,max(a,b),ls.length).coords)+list(substring(ls,0,min(a,b)).coords)[1:])
        tab['path']=clean(u.coords);tab['arc_mm']=round(u.length,3);c=min(c,tab['width_mm'])
    p.update(seam_allowance_mm=7,sew_poly=B.tolist(),cut_poly=clean(C),cut_bbox=dict(xmin=x,ymin=y,xmax=X,ymax=Y,w=X-x,h=Y-y),cut_area_mm2=round(cut.area,3),sew_area_mm2=round(pg.area,3),sew_perimeter_mm=round(pg.length,4),min_channel_width_mm=c,min_inner_radius_mm=radius(B),notches=[],relief_clips=[])
    def tick(k,path,l,label):
        a=sample(path,l);t=sample(path,min(l+.3,path.length))-sample(path,max(l-.3,0));n=A([-t[1],t[0]])/np.linalg.norm(t)
        if pg.contains(Point(a+n*.3)):n=-n
        pt=cut.exterior.intersection(LineString([a,a+20*n]));assert pt.geom_type=='Point';b=A(pt.coords[0]);p['notches'].append(dict(seam_id=k,label=label,s_mm=round(l,4),on_seam=clean(a),p_in=clean(b-2.5*n),p_out=clean(b)))
    for s in p['seam_segments']:
        k=s['seam_id'];path=LineString(s['points']);refs[k].append((p['id'],path));L=path.length
        num=max(1,math.floor(L/47));ds=[L*j/(num+1) for j in range(1,num+1)]
        if k in ('G','C'):ds=[path.length*z for z in (.07,.375,.57,.875)]
        if k=='W':ds=[36,128,240,332]
        if k in ('M','E','P','L'):ds=[L*z for z in (.125,.375,.625,.875)]
        if k=='B5':ds=[37,L-37]
        for j,l in enumerate(ds,1):tick(k,path,l,k+'-'+str(j))
    if i in (8,9):
        rim=LineString(pg.exterior.coords)
        for s in p['seam_segments']:
            tick(s['seam_id'],rim,rim.project(Point(s['points'][0])),'JOIN-'+s['seam_id'])
    if i==19:
        for l in [0.25,0.75]:tick('D',LineString(pg.exterior.coords),l*pg.length,'AXIS')
    if i in (4,5,15):refs['Z'].append((p['id'],LineString(next(m['points'] for m in p['details'] if m['name']=='ZIP 200'))))
    if i==15:refs['Z'].append(refs['Z'][-1]);
    ax,ay,span={1:(-26,-10,52),2:(-23,0,46),7:(23,0,46),3:(-17,-5,44),6:(17,-5,44),4:(-21,0,44),5:(21,0,44),8:(-56,0,23),9:(-37,0,35),10:(-51,-5,18),11:(-18,0,10),12:(-25,-4,19),13:(-16,0,16),14:(-11,0,12),15:(-23,0,49),16:(-39,0,49),17:(-38,0,26),18:(-40,0,44),19:(-10,0,9)}[i]
    p['nap_arrow']=dict(start=[ax,ay+span/2],end=[ax,ay-span/2],direction='nap' if i<15 else 'warp')
    assert pg.contains(LineString([p['nap_arrow']['start'],p['nap_arrow']['end']]))
# Curves used twice or repeated are measured on distinct copies, not assigned a nominal delta.
def register(k,u,v,times):
    a,b=u[1].length,v[1].length;assert abs(a-b)<.01
    all_pairs.append(dict(seam_id=k,piece_a=u[0],piece_b=v[0],len_a_mm=round(a,6),len_b_mm=round(b,6),delta_mm=round(abs(a-b),7),repeat=times))
for k,r in refs.items():
    if k=='Z':register('Z+',r[0],r[2],1);register('Z-',r[1],r[3],1)
    elif k=='W':register('W+',r[0],r[1],1);register('W-',r[0],r[2],1)
    elif len(r)==2:register(k,r[0],r[1],4 if k=='Y' else 1)
    else:register(k,r[0],r[0],{'M':1,'E':2,'P':4,'L':1,'G':1,'C':1}[k])
# Compact, nap-locked composite marker; independent cutting beds by fabric below.
def place(p,x,y,j):
    b=p['cut_bbox'];return dict(piece_id=p['id'],x=round(x,4),y=round(y,4),w=b['w'],h=b['h'],mirrored=bool(j and p['mirror_pair']),copy=j+1)
placements=[];beds={};origin=[(12,430,range(1,8)),(12,278,[8,9,10,11,12]),(12,12,[15,16,17,18,13,14,19])]
# Pack duplicate templates in two rows where appropriate
for x,y,ids in origin:
    for i in ids:
        p=P[i-1];b=p['cut_bbox'];n=p['cut_qty'];rows=2 if i in (11,13,14,19) else 1
        for j in range(n):placements.append(place(p,x+(b['w']+10)*(j//rows),y+(b['h']+9)*(j%rows),j))
        x+=math.ceil(n/rows)*(b['w']+10)
for fab in sorted(set(p['fabric'] for p in P)):
    row=sorted([p for p in P if p['fabric']==fab],key=lambda p:-p['cut_bbox']['h']);beds[fab]=[];x=8;area=0
    for p in row:
        b=p['cut_bbox'];area+=p['cut_area_mm2']*p['cut_qty']
        for j in range(p['cut_qty']):beds[fab].append(place(p,x,8,j));x+=b['w']+6
    assert x<1500;h=max(r['h'] for r in beds[fab])+16;stats[fab]=dict(roll_mm=1500 if fab=='Cotton' else 1600,marker_mm=[math.ceil(x+2),math.ceil(h)],area_m2=round(area/1e6,6),grams=round(area*gsm[fab]/1e6,2),gsm=gsm[fab],placements=beds[fab])
def extent(pl):return (math.ceil(max(x['x']+x['w'] for x in pl)+12),math.ceil(max(x['y']+x['h'] for x in pl)+12))
W,H=extent(placements);nest=dict(placements=placements,used_width_mm=W,used_length_mm=H,linear_meters_per_pc=H/1000,roll_width_mm=1600,total_cut_area_m2=round(sum(x['area_m2'] for x in stats.values()),6),fabric_weight_g_per_pc=round(sum(x['grams'] for x in stats.values()),2),note='Mixed marker only. Separate colors using material_markers.')
files=dict(dxf='patterns_aama.dxf',svg='patterns.svg',plt='patterns.plt',pdf='patterns_a4_1to1.pdf')
manifest=dict(slug='weighted-calming-capybara-plush',units='mm',fabric_key='CC40 mixed marker',fabric=dict(name='Velour 1.5 / Cotton',min_turn_width_mm=15),piece_count_unique=len(P),piece_count_total=len(placements),seam_allowance_mm=7,material_markers=stats,nesting=nest,seam_pairs=all_pairs,pieces=P,files={k:'patterns/'+s for k,s in files.items()})
print(W,H,len(placements),len(all_pairs),nest['total_cut_area_m2'],nest['fabric_weight_g_per_pc']);print([(k,v['marker_mm'],v['grams']) for k,v in stats.items()]);print([(p['id'],p['min_channel_width_mm']) for p in P]);
import runpy
runpy.run_path(str(Path(__file__).with_name('plot.py')),init_globals=globals())
(output/'pattern_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1,default=lambda x:x.tolist()))
