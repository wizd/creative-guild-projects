"""Lossless, exact MediaBox A4 export and verification. Millimetres from bottom left."""
from pathlib import Path
import runpy,math,re,struct
vars().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('printkit.py'))).items() if not k.startswith('__')})
notes=['P4  钥匙贴在底座前沿右侧  /  Glue the key low on the front right.','P10  S 舌内折粘 P18 底面  /  Fold S tabs in. Fix to the underside of P18.','P9  两孔与 P8 同心，轴不涂胶  /  Align both holes with P8. Keep the shaft dry.','P5  两侧铜框留给翼根  /  Mount the wing roots in the two frames on P5.','长羽向后，短羽向前  /  Fold long feathers back and short feathers forward.','P15  先定位眼眶和鸟喙  /  Centre the goggles and bill on their marks.','镜面同心对齐，两侧分别贴眉羽  /  Centre each lens and add the matching brow.']
heads=['PLINTH   /   DECKS','BACK   /   SPINDLE','PERCH   /   BEARING','TORSO','WINGS   /   CAPS','HEAD SHELL','GOGGLES']
def pageimage(pg,mono):
    im=paint(pg,mono);d=ImageDraw.Draw(im);fg=ink if not mono else '#151515';acc=teal if not mono else '#404040'; light='#edf3ef' if not mono else '#f6f6f6'
    def write(xy,txt,sz=2.7,fill=fg,align='mm',style='Sans-Bold'):
        d.text(pix(xy),txt,font=font(round(sz*D),style),anchor=align,fill=fill)
    def seg(a,b,c=fg,w=.2):d.line([pix(a),pix(b)],fill=c,width=round(w*D))
    def line(a,b,kind):
        if kind=='C':seg(a,b,fg,.245);return
        u=unit(b-a);L=np.linalg.norm(b-a);t=0;arr=[1.65,.69] if kind=='M' else [1.65,.52,.35,.52]; col=('#ad361d' if kind=='M' else '#1252ba') if not mono else fg
        seg(a,b,white,.39)
        for j in itertools.cycle(range(len(arr))):
            if t>=L:break
            if j%2==0:seg(a+t*u,a+min(L,t+arr[j])*u,col,.19)
            t+=arr[j]
    def digit(center,num,angle=0,size=2.22,halo=True):
        f=font(round(D*size),'SansNarrow-Bold');tmp=Image.new('RGBA',(105,58));dd=ImageDraw.Draw(tmp)
        dd.text((52,29),num,font=f,anchor='mm',fill=fg,stroke_width=3 if halo else 0,stroke_fill=white)
        tmp=tmp.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True);x,y=pix(center);im.paste(tmp,(x-tmp.width//2,y-tmp.height//2),tmp)
    write((10,283.8),'CLOCKWORK  OWL',5.7,fg,'lm','Serif-Bold');write((10,277.1),'46    /    '+heads[pg-1]+'     •     '+('COLOUR IN' if mono else 'FULL COLOUR'),2.65,acc,'lm');write((200,283),f'0{pg}   /   07',4.12,fg,'rm');seg((10,273.5),(200,273.5),acc,.34)
    for x,tag,t in [(91,'剪切 CUT','C'),(121,'山折 M','M'),(149,'谷折 V','V')]:
        line(A([x,282]),A([x+8.8,282]),t);write((x+10.1,282.2),tag,2.48,fg,'lm','cn')
    write((91,277.1),'同号相粘   Match numbers    /    ×  挖空   Remove',2.36,acc,'lm','cn')
    seg((10,19.2),(200,19.2),acc,.27);write((10,13.5),notes[pg-1],2.85,fg,'lm','cn')
    seg((150,11.5),(200,11.5),fg,.35)
    for j in range(11):seg((150+j*5,11.5),(150+j*5,11.5+(2.6 if j%2==0 else 1.3)),fg,.25)
    write((175,16.2),'50 mm    /    A4    100%',2.18,fg)
    regions=unary_union([p['region'] for p in parts if p['page']==pg]);labels=[]
    for index,*_ in plan[pg-1]:
        p=parts[index-1];l,b,r,t=p['bounds'];xx=(l+r)/2;yy=t+3.32
        write((xx,yy),p['id']+'    '+p['name'].upper(),2.9,acc)
        def cv(q):return A(q)@p['rot']+p['off']
        for sh,num in p['tabs']:d.polygon([pix(v) for v in cv(sh)],fill=light)
        for fi in p['faces']:
            F=faces[fi];kind,i,*_=F['art']
            def loc(q):return cv(A(q)@F['mat']+F['d'])
            for hole in F['holes']:
                ringpts=loc(hole);d.line([pix(x) for x in [*ringpts,ringpts[0]]],fg,3,joint='curve');cen=ringpts.mean(0)
                write(cen,'×',4.7,fg)
                if kind!='key':write(cen-[0,5],'Ø24 mm',2.5,fg)
            if kind=='pivot':write(loc((0,0)),'S  /  P10',2.9,white if not mono else fg)
            if kind=='mask' and i==0:write(loc((48.8,6.65)),'B',2.6,fg)
            if kind=='mask' and i==0:
                for sx,lab in [(24.8,'P20'),(72.8,'P21')]:write(loc((sx,22)),lab,3.5,white if not mono else fg)
            if kind=='chest' and i==0:
                for sx,lab in [(4.46,'11'),(48.46,'13')]:write(loc((sx,32)),lab,2.6,white if not mono else fg)
        for a,b in p['cuts']:line(cv(a),cv(b),'C')
        for a,b,k in p['folds']:line(cv(a),cv(b),k)
        def ang(e):
            a,b=e;return (math.degrees(math.atan2(*(b-a)[::-1]))+90)%180-90
        for sh,num in p['tabs']:
            q=cv(sh); center=A(Polygon(q).centroid.coords[0]);digit(center,num,ang(q[:2]),2.22 if len(num)<3 else 2.10,False)
        for e,num in p['marks']:
            a,b=cv(endpoints(e));u=unit(b-a);n=rot90(u);mid=(a+b)*.5
            def labelbox(pos):
                s=.53*len(num)+.27;return Polygon([pos+j*s*u+k*1.04*n for j,k in ((-1,-1),(-1,1),(1,1),(1,-1))])
            pos=mid-n*1.55;sh=labelbox(pos)
            if sh.intersects(regions) or any(sh.intersects(x) for x in labels) or sh.bounds[0]<9 or sh.bounds[2]>201:pos=mid+n*1.52
            labels.append(labelbox(pos));digit(pos,num,ang([a,b]),2.18)
    return im.convert('L') if mono else im

def pdf(name,mono):
    objs=[b'<< /Type /Catalog /Pages 2 0 R /ViewerPreferences << /PrintScaling /None >> >>',b'<< /Type /Pages /Kids [ '+b' '.join(f'{3+3*k} 0 R'.encode() for k in range(7))+b' ] /Count 7 >>'];width=210/25.4*72;height=297/25.4*72;channels='DeviceGray' if mono else 'DeviceRGB'
    def stream(h,s):return f'<< {h} /Length {len(s)} >>\nstream\n'.encode()+s+b'\nendstream'
    for page in range(1,8):
        im=pageimage(page,mono);raw=im.tobytes();data=zlib.compress(raw,6);assert zlib.decompress(data)==raw
        idx=len(objs)+1;objs.extend([f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width:.6f} {height:.6f}] /Resources << /XObject << /Print {idx+2} 0 R >> >> /Contents {idx+1} 0 R >>'.encode(),stream('',f'q {width:.6f} 0 0 {height:.6f} 0 0 cm /Print Do Q'.encode()),stream(f'/Type /XObject /Subtype /Image /Width {W} /Height {H} /ColorSpace /{channels} /BitsPerComponent 8 /Filter /FlateDecode',data)])
        im.resize((620,877),Image.Resampling.LANCZOS).save(work/f'sheet{page}-{int(mono)}.png')
        if page in (3,4,7):im.save(work/f'proof{page}-{int(mono)}.png')
    outb=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'); offsets=[]
    for j,obj in enumerate(objs,1):offsets.append(len(outb));outb+=f'{j} 0 obj\n'.encode()+obj+b'\nendobj\n'
    pos=len(outb);outb+=f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'.encode()
    for off in offsets:outb+=f'{off:010d} 00000 n \n'.encode()
    outb+=f'trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{pos}\n%%EOF\n'.encode();(out/name).write_bytes(outb)
    check=(out/name).read_bytes();assert check.count(b'/Type /Page ')==7 and check.count(b'/Width 2480 /Height 3508')==7
    for match in re.finditer(rb'/FlateDecode /Length (\d+) >>\nstream\n',check):assert len(zlib.decompress(check[match.end():match.end()+int(match[1])]))==W*H*(1 if mono else 3)
    print(name,len(outb))

pdf('papercraft_a4_color.pdf',False);pdf('papercraft_a4_coloring.pdf',True)
# Compare exported metre-scale GLB vertices with their corresponding construction points.
import trimesh
sm=trimesh.load_scene(out/'model.glb'); worldmesh=sm.to_mesh();dims=worldmesh.extents*1000
assert abs(dims[1]-220)<.001 and len(worldmesh.faces)==707
physical=np.concatenate([F['a'] for F in faces.values()]);assert np.max(abs(np.ptp(physical,axis=0)-dims[[0,2,1]]))<.001
# Sweep the circumscribed spindle in the INSCRIBED aperture. Check every fixed obstacle above the shoulder plane.
rmin=12*cos(pi/64); shaft3=pin.copy();radial=[]
for deg in range(-90,91):
    a=math.radians(deg); xy=shaft3@A([[cos(a),sin(a)],[-sin(a),cos(a)]])
    radial.append(rmin-max(np.linalg.norm(xy,axis=1)))
assert min(radial)>.73
clearance=min(F['a'][:,2].min() for F in faces.values() if int(F['p']['id'][1:])>=15)-max(F['a'][:,2].max() for F in faces.values() if 11<=int(F['p']['id'][1:])<=14)
assert clearance>=12
pairs=[t for t in alltabs if t['id'].isnumeric()];assert sorted(int(t['id']) for t in pairs)==list(range(1,164));assert len({p['id'] for p in parts})==24
report=dict(title='Clockwork Owl',slug='mechanical-owl-automaton-papercraft',category='papercraft',license='MIT',batch=2,project_number=46,paper='A4',paper_mm=[210,297],dpi=300,image_px=[W,H],difficulty='hard',target_height_mm=220,dimensions_xyz_mm=[round(v,3) for v in dims[[0,2,1]]],face_count=len(faces),mesh_triangles=len(worldmesh.faces),island_count=len(parts),page_count=7,glue_tab_pairs=len(pairs),mount_tabs={'S':16,'B':4},total_tabs=len(tabs),tab_depth_range_mm=[min(t[2] for t in tabs),max(t[2] for t in tabs)],estimated_build_minutes=270,recommended_paper_gsm='160–200',qa=dict(status='PASS',zero_overlap=True,all_fit_paper=True,min_part_gap_mm=round(min(gaps),4),min_sheet_margin_mm=round(min(margins),4),max_edge_delta_mm=float(max(errors)),aperture_min_radial_gap_mm=round(min(radial),5),head_to_wings_vertical_gap_mm=float(clearance),rotation_sample_degrees=[-90,90,1],pdf_pages_verified=[7,7],physical_prototype=False),islands=[dict(id=p['id'],name=p['name'],page=p['page'],face_count=len(p['faces']),glue_tabs=len(p['tabs']),fold_lines=len(p['folds']),bounds_mm=[round(v,3) for v in p['bounds']]) for p in parts],seams=alltabs,files=dict(color_pdf='papercraft_a4_color.pdf',coloring_pdf='papercraft_a4_coloring.pdf',preview_sheet='preview_sheet.png',assembly_guide='assembly_guide.png',model='model.glb',thumbnail='thumbnail.png',bom='BOM.csv',instructions='REPORT.md'))
(out/'papercraft_manifest.json').write_text(json.dumps(report,indent=2,ensure_ascii=False));print(report['qa'],report['dimensions_xyz_mm'])
