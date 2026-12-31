"""Generate the nets, a 3D face map and quality measurements, using only local sources."""
from pathlib import Path
import zlib, collections, math
for src in ['pattern.py','details.py']:
    f=Path(__file__).with_name(src);exec(compile(f.read_text(),str(f),'exec'))
from shapely.affinity import translate
from shapely import set_precision

def note(x,y,s,h=3):
    assert x+font(round(h*S)).getlength(s)/S<203,(s,x)
    text(x-X,y-Y,s,h,ink,'lm')
def header(name):
    text(11,12,'MachiyaGlow',5.5,ink,'lm',True);text(51,12,name,3.6,wood,'lm',True)
    text(198,12,'%02d  /  06'%page,3.65,ink,'rm');text(142,10.4,'50 mm    ·    A4   /   100%',2.6)
    line([(117,14),(167,14)],ink,.27)
    for i in range(11):line([(117+5*i,14),(117+5*i,14-(1.75 if i%2==0 else .95))],ink,.23)
    line([(11,20),(21,20)],'#161616',.22,True);dash((57,20),(67,20));dash((112,20),(122,20),True)
    for x,t in [(23,'剪开  Cut'),(69,'山折  Mountain'),(124,'谷折  Valley'),(163,'同号贴合  Match #')]:text(x,19.9,t,2.8,ink,'lm')
def tag(n,x,y):
    dot(x,y,1.58,'#fff8ea',wood);text(x,y-.18,n,2.32,ink)
def pdf(pages,path):
    # ISO A4 MediaBox and lossless 300 dpi images. All offsets are in bytes.
    objs=[b'<< /Type /Catalog /Pages 2 0 R >>',('<< /Type /Pages /Count %d /Kids [%s] >>'%(len(pages),' '.join('%d 0 R'%(3+i*3) for i in range(len(pages))))).encode()]
    def stream(data,attrs=''):
        return ('<< '+attrs+' /Length %d >>\nstream\n'%len(data)).encode()+data+b'\nendstream'
    for i,(w,h,cs,data) in enumerate(pages):
        n=3*i+3;objs.append(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.275591 841.889764] /Resources << /XObject << /Im %d 0 R >> >> /Contents %d 0 R >>'%(n+1,n+2)).encode())
        objs.append(stream(data,'/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /%s /BitsPerComponent 8 /Filter /FlateDecode'%(w,h,cs)))
        objs.append(stream(b'q 595.275591 0 0 841.889764 0 0 cm /Im Do Q'))
    with path.open('wb') as fh:
        fh.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');offsets=[]
        for i,obj in enumerate(objs):offsets.append(fh.tell());fh.write(('%d 0 obj\n'%(i+1)).encode()+obj+b'\nendobj\n')
        x=fh.tell();fh.write(('xref\n0 %d\n0000000000 65535 f \n'%(len(objs)+1)).encode());
        for pos in offsets:fh.write(('%010d 00000 n \n'%pos).encode())
        fh.write(('trailer\n<< /Root 1 0 R /Size %d >>\nstartxref\n%d\n%%%%EOF\n'%(len(objs)+1,x)).encode())

def finish():
    global X,Y
    flat=[]
    for p in parts:
        X,Y=p['x'],p['y'];i=p['i'];shapes=[q[0] for q in p['faces']]+[q[1] for q in p['tabs']]
        for a,b in itertools.combinations(shapes,2):assert a.intersection(b).area<1e-5,(i,a,b,a.intersection(b).area)
        g=unary_union([set_precision(k,.00001) for k in shapes]);assert g.geom_type=='Polygon',(i,g.geom_type)
        flat.append(translate(g,X,Y));x0,y0,x1,y1=flat[-1].bounds;assert x0>=8 and x1<=202 and y0>22 and y1<=289,(i,flat[-1].bounds)
        for sh,o,u,v,c in p['faces']:
            assert abs(u@v)<1e-6 and abs(np.linalg.norm(u)-1)<1e-6 and abs(np.linalg.norm(v)-1)<1e-6
            if bw:continue
            for tri in constrained_delaunay_triangles(sh).geoms:
                uv=list(tri.exterior.coords)[:3];pts=[(o+x*u+y*v).tolist() for x,y in uv];coords=[((X+x)/210,1-(Y+y)/297) for x,y in uv]
                mesh.append([i,page,pts,coords,c]);
        if not bw:summary.append(dict(id='P'+str(i),page=page,face_count=len(p['faces']),glue_tabs=len(p['tabs']),tab_ids=[a for a,b in p['tabs']],fold_lines=len(p['folds']),bounds_mm=[round(k,3) for k in flat[-1].bounds]))
        for a,b in p['tabs']:tabs.append(a)
        for n,x,y in p['marks']:marks.append(n)
    for a,b in itertools.combinations(flat,2):
        gaps.append(a.distance(b));assert a.distance(b)>=1.5,(page,a.bounds,b.bounds,a.distance(b))
    if not bw:
        im.save(W/f't{page}.png');emim.save(W/f'e{page}.png')
    for p,g in zip(parts,flat):
        X=Y=0;line(list(g.exterior.coords),'#121212',.24,True)
        X,Y=p['x'],p['y']
        for a,b,v in p['folds']:dash(a,b,v)
        for c in p['cuts']:
            assert g.buffer(.001).covers(translate(__import__('shapely').LineString(c),X,Y)),(p['i'],c)
            line(c,'white',.52,True);line(c,'#101010',.235,True)
        for n,t in p['tabs']:tag(n,t.centroid.x,t.centroid.y)
        for n,x,y in p['marks']:tag(n,x,y)
        for x,y,t in p['labels']:text(x,y,t,3.35,navy,'lm',True)
    img=im.convert('L') if bw else im
    img.save(W/'proof'/f'{int(bw)}-{page}.png');img.resize((630,891),Image.Resampling.LANCZOS).save(W/f'page-{int(bw)}-{page}.png')
    pages.append((*img.size,'DeviceGray' if bw else 'DeviceRGB',zlib.compress(img.tobytes(),6)))

(W/'proof').mkdir(exist_ok=True);summary=[];mesh=[];gaps=[]
for bw in [False,True]:
    pages=[];tabs=[];marks=[];holes=[];rng=random.Random(45)
    for page,name in enumerate(['庭院与灯座','茶屋立面','山墙与门廊','屋瓦与雕桁','灯笼与暖帘','庭院红枫'],1):
        parts=[];X=Y=0;im=Image.new('RGB',(round(210*S),round(297*S)),'white');emim=Image.new('RGB',im.size,'black');d=ImageDraw.Draw(im);em=ImageDraw.Draw(emim);header(name)
        if page==1:garden()
        if page==2:facade(5,25);facade(6,158)
        if page==3:side(7,22);side(8,114);canopy()
        if page==4:roof()
        if page==5:small()
        if page==6:trees()
        finish()
    # Numbers 32–35 refer to flat lamination seams, not projecting tabs.
    assert sorted(tabs+['32','32','33','33','34','34','35','35'])==sorted(marks) and len(tabs)==len(set(tabs)),(collections.Counter(marks)-collections.Counter(tabs),tabs)
    assert len(holes)==32
    pdf(pages,W/('coloring.pdf' if bw else 'color.pdf'))
    if not bw:(W/'mesh.json').write_text(json.dumps(mesh))
summary.sort(key=lambda q:int(q['id'][1:]));assert len(summary)==24
stats=dict(islands=summary,print_panels=sum(q['face_count'] for q in summary),glue_tab_pairs=len(tabs),minimum_gap_mm=round(min(gaps),3),window_panes=len(holes),triangles=len(mesh),folds=sum(q['fold_lines'] for q in summary));(W/'metrics.json').write_text(json.dumps(stats,indent=2));print({k:v for k,v in stats.items() if k!='islands'})
