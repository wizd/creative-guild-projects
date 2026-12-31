"""Lossless A4 print plates. Each physical part uses a single sheet."""
from art import *
import zlib,hashlib,sys
from itertools import combinations
from shapely.affinity import translate
import trimesh
PW,PH=round(210*S),round(297*S)
hints=[('前沿朝下。开 8 槽，保留浅色贴边。','Front at bottom. Open all eight slots. Keep both side strips.'),('前沿在左。上下舌片向印面折，背面上胶。','Front at left. Fold both tabs toward you. Glue their backs.'),('前沿在右。上下舌片向印面折，背面上胶。','Front at right. Fold both tabs toward you. Glue their backs.'),('挖空石门。先穿底槽，再向灯仓折。','Cut out the arch. Pass tabs through slots before folding back.'),('沿书架边缘挖空。书脊、藤叶均保留。','Remove the center. Keep the spines and vines intact.'),('挖空两处。沿瓶口、仪器和桌腿内侧慢切。','Open both voids. Keep the bottles, globe and legs.'),('挖空尖拱。从背面贴 P12，日轮朝前。','Cut the lancet. Mount P12 behind it, sun facing forward.'),('印面朝下装顶。前沿在本页上方。','Front at top. Fit printed side down over all eight tabs.'),('开 4 个气孔和底部线口。五翼折向背面，免胶。','Open vents and cable notch. Fold five wings back. Leave loose.'),('对齐 P2 外侧，空白面相贴，压平。','Bond blank sides together on the outside of P2.'),('对齐 P3 外侧，空白面相贴，压平。','Bond blank sides together on the outside of P3.'),('仅裁外框。印在可打印硫酸纸上，或描摹。','Use printable vellum or trace this design. Cut rectangle only.')]
def dash(a,p,q,kind,inkcolor=ink):
    seg=[2.2,1.15] if kind=='M' else [3.4,.95,.52,.95];d=np.subtract(q,p);length=np.linalg.norm(d);s=i=0
    while s<length:
        if i%2==0:a.line([p+d*s/length,p+d*min(s+seg[i%len(seg)],length)/length],inkcolor,.29)
        s+=seg[i%len(seg)];i+=1

def plate(p,bw):
    n=p.id;im=Image.new('RGB',(PW,PH),white);pen=Pen(im);f=ink if not bw else '#111111';em=teal if not bw else '#222222';accent=rust if not bw else '#404040'
    pen.text(13,13,'A L C H E M I S T ’ S   L I B R A R Y',3.1,em,'b','lm');pen.text(197,13,('COLOR YOUR OWN' if bw else 'FULL COLOR')+'    /    '+('VELLUM' if n==12 else 'CARD')+'    /    %02d   OF   12'%n,3,em,'b','rm')
    pen.text(13,21.8,'P%d   %s'%(n,p.en),6.7,f,'s','lm');pen.text(197,21.8,p.cn,4.2,em,'c','rm');pen.l(13,27,197,27,em,.22)
    x,y=p.loc();b=Pen(im,(x,y));net=p.net();clip=Image.new('L',im.size);cd=ImageDraw.Draw(clip)
    for j,g in enumerate([p.core.exterior,*p.core.interiors]):cd.polygon([b.pt(*a) for a in g.coords],0 if j else 255)
    tex=texture(p,bw);xx,yy=b.pt(-24,-24);im.paste(tex,(xx,yy),clip.crop((xx,yy,xx+tex.width,yy+tex.height)))
    for ((a,q,k,num,center),(poly,_)) in zip(p.folds,p.faces[1:]):
        b.cutout(poly,white if bw else '#f5e2bd',None);u,v=center
        if num:b.text(u,v,'%02d'%num,3.35,f,'b')
        elif a[1]==q[1]:b.text(u,v,'NO GLUE',3.1,em,'b')
        else:b.text(u,v,'M',4,em,'s')
        b.line([a,q],white,.62);dash(b,a,q,k,f)
    for j,g in enumerate([net.exterior,*net.interiors]):
        coords=list(g.coords);b.line(coords,white,.65);b.line(coords,'#080808',.33)
        if j and n in [4,5,6,7]:
            gx,gy=Polygon(g).representative_point().coords[0]
            if n==6 and gy<140:gx,gy=54,65
            if n==7:gx,gy=54,61
            if n==5:gx,gy=54,89
            if n==4:gx,gy=54,103
            b.l(gx-1.6,gy-3.2,gx+1.6,gy,accent,.33);b.l(gx+1.6,gy-3.2,gx-1.6,gy,accent,.33);b.text(gx,gy+3,'CUT OUT',2.85,accent,'b')
    for num,u,v in p.targets:
        if num>4:
            left=u<55;yy=v+(-3.5 if n==8 else 3.5);edge=0 if left else 110;sign=-1 if left else 1
            b.text(edge-4*sign,yy,'%02d'%num,3.1,f,'b')
        else:
            b.rect(u-3.65,v-2.03,u+3.65,v+2.03,white if bw else '#ffefcd',None,r=.68);b.text(u,v,'%02d'%num,3,ink if not bw else '#000000','b')
    if n in [1,8]:
        b.text(55,166 if n==1 else -6,'F R O N T   /   P4',3.1,em,'b');b.text(55,-6 if n==1 else 166,'R E A R   /   P9',3.1,em,'b')
        for i,dp in enumerate(depths):
            y0=160-dp if n==1 else dp;b.text(-4,y0,'P%d   %d mm'%(i+4,dp),3.15,em,'b','rm');b.text(114,y0,'P%d   %d mm'%(i+4,dp),3.15,em,'b','lm')
    if n in [2,3]:
        for u,t in [(0,'FRONT' if n==2 else 'REAR'),(160,'REAR' if n==2 else 'FRONT')]:b.text(u+(-8 if not u else 8),97.5,t,3.1,em,'b')
    if n==12:
        b.text(34,-6,'TOP   /   P7',3.3,em,'b');b.text(34,85,'68 × 78 mm',3.5,em,'b');b.text(34,104,'Do not cut the inner arch.',4,em,'i');b.text(34,112,'保留完整矩形，胶只涂四周。',3.6,f,'c')
    if n==9:
        for u in [28,45,62,79]:b.text(u,11.5,'×',2.6,f,'b')
    pen.l(13,265,197,265,em,.2);cn,en=hints[n-1];pen.text(13,269.4,cn,3.05,f,'c','lm');pen.text(13,274.2,en,3.06,f,'a','lm')
    pen.text(197,269.5,'A4    /    100%    /    '+('90 gsm' if n==12 else '200–250 gsm'),3.05,em,'b','rm');pen.text(197,274.2,'ACTUAL SIZE   •   NO FIT',2.8,em,'b','rm')
    for i,(label,typ) in enumerate([('CUT  剪开','C'),('MOUNTAIN  山折','M'),('VALLEY  谷折','V')]):
        u=13+41*i
        if i:dash(pen,(u,283),(u+10,283),typ,f)
        else:pen.l(u,283,u+10,283,f,.33)
        pen.text(u+12,282.8,label,2.82,f,'c','lm')
    pen.l(147,284,197,284,f,.3)
    for i in range(11):pen.l(147+i*5,284,147+i*5,284-(2 if i%2 else 3.4),f,.24)
    pen.text(172,279.2,'50 mm',2.8,em,'b')
    return im

def pdf(path,bw):
    # A4 MediaBox is exact, image resolution rounds to nearest pixel.
    with path.open('wb') as fp:
        offsets=[0];write=fp.write;write(b'%PDF-1.5\n%\xeb\xec\xed\xee\n')
        def obj(data):
            offsets.append(fp.tell());write(('%d 0 obj\n'%(len(offsets)-1)).encode());write(data);write(b'\nendobj\n')
        def stream(attr,data):obj(('<< %s /Length %d >>\nstream\n'%(attr,len(data))).encode()+data+b'\nendstream')
        obj(b'<< /Type /Catalog /Pages 2 0 R >>');obj(('<< /Type /Pages /Count 12 /Kids ['+' '.join('%d 0 R'%(3+3*i) for i in range(12))+'] >>').encode())
        dims='595.275591 841.889764'
        for i,p in enumerate(parts):
            im=plate(p,bw);im.resize((583,825),Image.Resampling.LANCZOS).save(W/('sheet%d_%02d.png'%(int(bw),i+1)))
            if bw:im=im.convert('L')
            obj(('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+dims+'] /Resources << /XObject << /Art %d 0 R >> >> /Contents %d 0 R >>'%(5+3*i,4+3*i)).encode());stream('',b'q 595.275591 0 0 841.889764 0 0 cm /Art Do Q');stream('/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /Device%s /BitsPerComponent 8 /Filter /FlateDecode'%(PW,PH,'Gray' if bw else 'RGB'),zlib.compress(im.tobytes(),5))
        at=fp.tell();write(('xref\n0 %d\n0000000000 65535 f \n'%len(offsets)).encode());
        for a in offsets[1:]:write(('%010d 00000 n \n'%a).encode())
        write(('trailer\n<< /Root 1 0 R /Size %d >>\nstartxref\n%d\n%%%%EOF\n'%(len(offsets),at)).encode())

def audit():
    mesh=trimesh.load(W/'02_lowpoly.glb',force='mesh');source=mesh.triangles*1000+[55,80,0];actual={tuple(sorted(tuple(v) for v in tri.round(3))):tri for tri in source}
    assert len(actual)==len(source);errors=[];overlap=0;islands=[];margins=[];pairs={};targets={};geo=[]
    for p in parts:
        x,y=p.loc();net=translate(p.net(),x,y);l,t,r,b=net.bounds;margins.append(min(l,t,210-r,297-b));assert box(10,27,200,265).covers(net);assert net.is_valid
        g=[]
        for fi,uv,tri in p.triangles():
            src=actual.pop(tuple(sorted(tuple(v) for v in np.round(tri,3))))
            lengths=lambda pts: sorted(np.linalg.norm(np.subtract(a,b)) for a,b in combinations(pts,2))
            errors.extend(abs(np.subtract(lengths(uv),lengths(src))))
            g.append(Polygon([(u+x,v+y) for u,v in uv]))
        for a,b in combinations(g,2):overlap+=a.intersection(b).area
        assert net.symmetric_difference(union_all(g)).area<1e-5
        for a,b,k,num,c in p.folds:
            if num:pairs[num]=p.id
        for num,u,v in p.targets:targets[num]=p.id
        islands.append(dict(id=f'P{p.id}',page=p.id,name=p.en,face_count=len(g),glue_tabs=sum(n is not None for a,b,k,n,c in p.folds),fold_lines=len(p.folds),bounds_mm=[round(z,2) for z in net.bounds],net_area_mm2=round(net.area,3)))
        geo.append(dict(page=p.id,outline=mapping(net),folds=[{'from':[float(a[0]+x),float(a[1]+y)],'to':[float(b[0]+x),float(b[1]+y)],'kind':k,'pair':num} for a,b,k,num,c in p.folds]))
    (O/'cut_paths.json').write_text(json.dumps(dict(units='mm from A4 top left, y down',pages=geo),indent=2))
    assert not actual and len(pairs)==len(targets)==20 and pairs.keys()==targets.keys()==set(range(1,21));assert overlap<1e-6 and max(errors)<.001
    for j,p in enumerate(parts[3:7]):
        for k,(poly,fn) in enumerate(p.faces[1:]):
            v=0 if k>=2 else 195;u=centers[k%2]-1;slot=parts[7 if k>=2 else 0].slots[j*2+k%2]
            for a in [u-10.5,u+10.5]:
                X,Y,Z=fn(a,v);assert slot.contains(Point(X,Y if k>=2 else 160-Y))
            assert targets[5+4*j+k]==(8 if k>=2 else 1)
    verify=[]
    for name,nc in [('color',3),('coloring',1)]:
        path=O/('papercraft_a4_'+name+'.pdf');data=path.read_bytes();xref=int(data.split(b'startxref\n')[-1].splitlines()[0]);rows=data[xref:].splitlines();assert rows[0]==b'xref' and data.count(b'/MediaBox [0 0 595.275591 841.889764]')==12
        for j in range(1,39):
            a=int(rows[j+2][:10]);assert data[a:].startswith(('%d 0 obj'%j).encode())
            if j>=5 and (j-5)%3==0:
                pos=data.index(b'stream\n',a)+7;pixels=zlib.decompress(data[pos:data.index(b'\nendstream',pos)]);assert len(pixels)==PW*PH*nc
                check=Image.frombytes('RGB' if nc==3 else 'L',(PW,PH),pixels).convert('L');row=np.array(check)[round(282*S),:];black=np.where((row<100)&(np.arange(PW)>144*S))[0];ticks=np.split(black,np.where(np.diff(black)>1)[0]+1);assert len(ticks)==11;mm=(ticks[-1].mean()-ticks[0].mean())*210/PW;assert abs(mm-50)<.1;verify.append(round(float(mm),3))
    model=O/'model.glb';m=trimesh.load(model,force='scene');blob=model.read_bytes();glb=json.loads(blob[20:20+int.from_bytes(blob[12:16],'little')]);assert len(glb['meshes'])==12 and len(glb['images'])==12 and all('bufferView' in x for x in glb['images']);size=m.extents[[0,2,1]]*1000;assert max(abs(size-[110,160,195]))<.8
    qa=dict(status='PASS',zero_overlap=True,overlap_area_mm2=round(overlap,8),all_fit_paper=True,min_cut_margin_mm=min(margins),max_edge_delta_mm=round(float(max(errors)),7),paired_slots=16,verified_pdf_pages=len(verify),bar_center_span_mm=[min(verify),max(verify)],glb_size_mm=size.round(3).tolist(),physical_test=False)
    meta=dict(slug='alchemist-library-paper-booknook',category='papercraft',license='MIT',title="Alchemist’s Library",paper='A4',paper_mm=[210,297],dpi=300,pixels=[PW,PH],difficulty='hard',target_height_mm=195,frame_depths_mm=depths,face_count=len(source),island_count=len(parts),page_count=len(parts),glue_tab_pairs=len(pairs),estimated_build_minutes=180,recommended_paper_gsm='P1–P11 200–250, P12 90 translucent',qa=qa,islands=islands,glue_map={str(k):[pairs[k],targets[k]] for k in sorted(pairs)},files=dict(color_pdf='papercraft_a4_color.pdf',coloring_pdf='papercraft_a4_coloring.pdf',preview_sheet='preview_sheet.png',assembly_guide='assembly_guide.png',model='model.glb',thumbnail='thumbnail.png',cut_paths='cut_paths.json'))
    (O/'papercraft_manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));print(qa)
if __name__=='__main__':
    if sys.argv[-1]!='audit':
        for bw,name in enumerate(['color','coloring']):pdf(O/('papercraft_a4_'+name+'.pdf'),bw)
    audit()
