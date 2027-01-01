"""Lossless image PDF, exact A4 MediaBox. Run from the project root. MIT."""
import sys, zlib, csv, re, hashlib, struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from nets import *
from PIL import Image, ImageDraw, ImageFont, ImageChops
from functools import lru_cache
import trimesh
sans='/usr/share/fonts/truetype/liberation/LiberationSans-'
@lru_cache(maxsize=128)
def font(s,b=True,cn=False):
    path='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc' if cn else sans+('Bold' if b else 'Regular')+'.ttf'
    return ImageFont.truetype(path,s,index=2 if cn else 0)
W,H=2480,3508;S=2;U=300/25.4*S
def pos(x,y):return (round(x*U),round((297-y)*U))
def label(x,y,txt,h,ink,b=True,a=0,anchor='mm'):
    txt=str(txt);f=font(round(h*U),b,any(ord(c)>255 for c in txt))
    if abs(a)<.02:draw.text(pos(x,y),txt,font=f,anchor=anchor,fill=ink);return
    if a>90:a-=180
    if a<-90:a+=180
    im=Image.new('L',(int(U*h*6),int(U*h*2)));ImageDraw.Draw(im).text((im.width/2,im.height/2),txt,font=f,anchor='mm',fill=255)
    im=im.rotate(a,Image.Resampling.BICUBIC,expand=True);u,v=pos(x,y);canvas.paste(ink,(u-im.width//2,v-im.height//2,u-im.width//2+im.width,v-im.height//2+im.height),im)
def line(a,b,ink,width=.19):draw.line([pos(*a),pos(*b)],fill=ink,width=max(1,round(U*width)))
def stroke(a,b,style):
    if style=='C':line(a,b,black,.21);return
    d=np.linalg.norm(b-a); t=0;i=0;u=(b-a)/d;pat=[2.6,1.22] if style=='M' else [3.4,1,.54,1]
    while t<d:
        if i%2==0:line(a+u*t,a+u*min(d,t+pat[i]),ridge if style=='M' else valley,.165)
        t+=pat[i];i=(i+1)%len(pat)
def fill(poly,ink):
    draw.polygon([pos(*q) for q in poly.exterior.coords],fill=ink)
    for path in poly.interiors:draw.polygon([pos(*q) for q in path.coords],fill='white')
def paint(p):
    i=p.number;off=p.pos
    if not bw:
        if i<=20:
            k=(i-1)//4
            for j,f in enumerate(p.faces):
                x,y,t,h=f.bounds; vs=np.array(f.exterior.coords[:3]); v=vs[0] if j%2 else vs[2];m,n=(vs[1],vs[2]) if j%2 else (vs[0],vs[1]);shade=np.array(([243,228,207],[255,248,233])[j%2]); shade=shade+np.array([0,1,2])*k
                for r in range(48):
                    a=r/48;b=min((r+1.025)/48,1);rgb=tuple(np.clip(shade+np.array([3,6,9])*(1-r/47),0,255).astype(int))
                    draw.polygon([pos(*(off+v+u*(pt-v))) for u,pt in [(a,m),(b,m),(b,n),(a,n)]],fill=rgb)
        else:fill(p.placed,('#d3a574' if i<=23 else '#f2e0c4' if i<=26 else '#dfb379'))
        for t in p.tabs:fill(translate(t,xoff=off[0],yoff=off[1]),'#f2f2ec')
        for a,b in p.acc:line(a+off,b+off,'#ffe6b0',.4)
    for a,b,sty in p.lines:stroke(a+off,b+off,sty)
    for q,name,u,dep in p.labels:
        label(*(q+off),name,2.42 if dep else 2.19,black if dep or bw else '#765c4b',bool(dep),degrees(np.arctan2(u[1],u[0])))
    a,b,c,d=p.placed.bounds
    if i<=23:
        label(a-2.3,(b+d)/2,'P%d'%i,3.1,black,True,0,'rm')
        if i==21:label(a+L/2,b+18,'14 × 8',2.25,black)
    else:
        x,y=p.pos
        label(x,y+4,'P%d'%i,5.3,black)
        label(x,y-2,['Ø92','Ø40','Ø40','Ø62','Ø62'][i-24],3.4,black)
        label(x,y-8,'挖空  /  CUT OUT',2.45,black,False)
        if i in [25,26]:
            label(x+41,y,'CUT',2.55,black);label(x+41,y+13,'16 × 14',2.52,black)
            label(x,y+43,'仅用低温 LED  •  ≤9 W  /  USB 5 V',3.0,alert)
            label(x,y+37,'NO INCANDESCENT OR HALOGEN',2.35,alert)
            label(x,y-35,'Ø88 定位点勿剪  /  DOTS • DO NOT CUT',2.65,black)
            if i==26:
                for deg in [30,45,135,150,180,210,225,315,330]:
                    v=pt(44,deg)[:2];label(*(off+v),'·',3.8,black)
        if i==24:label(x+1,y-19,'背面走线口  /  CABLE  →',2.8,black)
        if i in [27,28]:
            label(14,y+19,'USB 5 V',3.5,black,True,0,'lm');label(14,y+11,'选装定位圈',3,black,True,0,'lm');label(14,y+4,'P27 + 2 mm + P28',2.95,black,False,0,'lm');label(14,y-3,'内径 62  /  外径 88',2.75,black,False,0,'lm')
            for idx,txt in enumerate(['槽口对准穿线孔','再接到底座缺口','Align all cable exits','before bonding.']):label(156,y+10-idx*6,txt,2.9,black,idx==0,0,'lm')

def page(no,mono):
    global canvas,draw,black,ridge,valley,alert,bw
    bw=mono;canvas=Image.new('L' if bw else 'RGB',(W*S,H*S),'white');draw=ImageDraw.Draw(canvas)
    black='#000000' if bw else '#222c30';ridge=black if bw else '#4e6465';valley=black if bw else '#955839';alert=black if bw else '#a33017'
    title=['下摆  /  LOWER','扩肩  /  FLARE','中腰  /  BELLY','收肩  /  TAPER','顶口  /  CROWN','底座  /  BASE','内层  /  DECK I','面层  /  DECK II'][no-1]
    label(10,284.8,'OrigamiGlow',5.6,black,True,0,'lm');label(47,284.5,'%02d  /  08     %s'%(no,title),3.35,black,True,0,'lm')
    label(10,278.9,'A4   •   100%      /      1 : 1      /      '+('LINE ART' if bw else 'WARM WHITE')+'      /      GUILD   114',2.36,black,False,0,'lm')
    line((148,281),(198,281),black,.28)
    for i in range(11):line((148+5*i,280.9),(148+5*i,281+(2.1 if i in (0,10) else 1)),black,.24)
    label(173,285.4,'50 mm',2.9,black)
    for p in parts:
        if p.page==no:paint(p)
    for j,(sty,txt) in enumerate([('C','实线剪开  /  CUT'),('M','山折  /  MOUNTAIN'),('V','谷折  /  VALLEY')]):
        x=[10,55,107][j];stroke(np.array([x,17.5]),np.array([x+11,17.5]),sty);label(x+13,17.5,txt,2.74,black,False,0,'lm')
    label(199,17.5,'同号内贴  /  MATCH IDs',2.74,black,False,0,'rm')
    label(10,11.4,'仅限 ≤9 W 低热 LED 或 5 V USB LED  ·  禁用白炽灯、卤素灯及高温灯',3.02,alert,True,0,'lm');label(199,11.4,'LOW-HEAT LED ONLY   /   NO HALOGEN',2.64,alert,True,0,'rm')
    im=canvas.resize((W,H),Image.Resampling.LANCZOS)
    if not bw:
        # An original, low contrast woven grain on printed shade faces only.
        a=np.asarray(im).copy();y,x=np.indices((144,144));pattern=np.round(1.45*np.sin(2*pi*(x+2*y)/18)+.95*np.sin(2*pi*(x-y)/12)).astype(np.int16)
        for j in range(0,H,144):
            patch=a[j:j+144];m=(patch[:,:,0]>=226)&(patch[:,:,2]<245)&(patch[:,:,0]>patch[:,:,2]+6);g=np.tile(pattern,(1,18))[:len(patch),:W];patch[m]=np.clip(patch[m]+g[m,None],0,255)
        im=Image.fromarray(a)
    return im

def pdf(target,mono):
    # Each printing surface is one losslessly compressed 300 dpi raster with no resampling by the writer.
    mmx=210*72/25.4;mmy=297*72/25.4
    def blob(data,attrs=''):
        return f'<< {attrs} /Length {len(data)} >>\nstream\n'.encode()+data+b'\nendstream'
    obj=[b'<< /Type /Catalog /Pages 2 0 R >>',('<< /Type /Pages /Count 8 /Kids ['+' '.join(f'{3+i*3} 0 R' for i in range(8))+'] >>').encode()]
    for i in range(8):
        im=page(i+1,mono);j=3+i*3
        obj.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {mmx:.7f} {mmy:.7f}] /Resources << /XObject << /Art {j+1} 0 R >> >> /Contents {j+2} 0 R >>'.encode())
        data=zlib.compress(im.tobytes(),6)
        obj.append(blob(data,f"/Type /XObject /Subtype /Image /Width {W} /Height {H} /ColorSpace /Device{'Gray' if mono else 'RGB'} /BitsPerComponent 8 /Filter /FlateDecode"));obj.append(blob(f'q {mmx:.7f} 0 0 {mmy:.7f} 0 0 cm /Art Do Q'.encode()))
    with target.open('wb') as f:
        f.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');offsets=[]
        for i,data in enumerate(obj):offsets.append(f.tell());f.write(f'{i+1} 0 obj\n'.encode()+data+b'\nendobj\n')
        start=f.tell();f.write(f'xref\n0 {len(obj)+1}\n0000000000 65535 f \n'.encode());
        for x in offsets:f.write(f'{x:010d} 00000 n \n'.encode())
        f.write(f'trailer\n<< /Size {len(obj)+1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    raw=target.read_bytes();assert raw[start:].startswith(b'xref') and raw.count(b'/Type /Page ')==8
    for idx,x in enumerate(offsets):assert raw[x:].startswith(f'{idx+1} 0 obj'.encode())
    for i in range(8):
        chunk=raw[offsets[3+3*i]:offsets[4+3*i]];d=zlib.decompress(chunk.split(b'stream\n',1)[1]);img=Image.frombytes('L' if mono else 'RGB',(W,H),d)
        row=np.asarray(img.convert('L'))[pos(0,281)[1]//2,round(146*U/2):round(200*U/2)];inds=np.flatnonzero(row<140);assert 589<=inds[-1]-inds[0]<=593
        img.thumbnail((744,1052));img.save(base/('proof_%d_%d.png'%(mono,i+1)))
    print(target,target.stat().st_size)

def qa():
    reference='01_raw.glb' if '--direct' in sys.argv else '02_lowpoly.glb'
    raw=trimesh.load(str(base/reference),force='mesh'); m=trimesh.load('model.glb',force='mesh')
    a=raw.triangles*1000;b=np.array([t for k in range(-1,5) for i in range(12) for t in cell(k,i)])
    mapping=np.linalg.norm(a.mean(1)[:,None]-b.mean(1),axis=2).argmin(1)
    assert sorted(mapping)==list(range(len(b)))
    delta=np.linalg.norm(a[:,:,None,:]-b[mapping,None,:,:],axis=-1).min(2).max()
    assert delta<.00001
    xyz=m.vertices*1000;height=np.ptp(xyz[:,1]);dia=2*max(np.linalg.norm(xyz[:,[0,2]],axis=1));assert abs(height-235)<.001 and abs(dia-185)<.001
    bb=sh.total_bounds([p.placed for p in parts]);assert bb[0]>=10 and bb[1]>=22 and bb[2]<=200 and bb[3]<=276
    dist=min(p.placed.distance(q.placed) for p in parts for q in parts if p.page==q.page and p.number>q.number)
    with open('seams.csv','w',encoding='utf8',newline='') as f:
        writer=csv.writer(f);writer.writerow(['id','tab_part','receiver_part','edge_mm','depth_mm']);writer.writerows(sorted(folds,key=lambda r:str(r[0]).zfill(4)))
    js=dict(title='OrigamiGlow Lamp',slug=slug,category='papercraft',project=114,license='MIT',paper='A4',paper_mm=[210,297],dpi=300,pixels=[W,H],difficulty='hard',target_height_mm=235,diameter_mm=185,face_count=len(raw.faces),shade_triangles=120,base_wall_triangles=24,additional_flat_base_parts=5,island_count=len(parts),page_count=8,glue_tab_pairs=len(folds),estimated_build_minutes=210,recommended_paper_gsm='180–200',qa=dict(status='PASS',zero_overlap=True,all_fit_paper=True,stock_clearance_mm=round(dist,4),part_bounds_mm=bb.round(4).tolist(),max_net_area_difference_mm2=max(errors),max_matching_edge_error_mm=max(fits),max_prepped_vertex_error_mm=delta,glb_height_mm=height,glb_diameter_mm=dia,top_clear_across_flats_mm=104*cos(pi/12),top_area_mm2=8112,tab_footprints_checked=len(folds),physical_validation=False),islands=[dict(id='P%d'%p.number,page=p.page,panels=len(p.faces),glue_tabs=len(p.tabs),fold_lines=sum(l[2]!='C' for l in p.lines),bounds_mm=[round(x,4) for x in p.placed.bounds]) for p in parts],files=dict(color_pdf='papercraft_a4_color.pdf',coloring_pdf='papercraft_a4_coloring.pdf',preview_sheet='preview_sheet.png',assembly_guide='assembly_guide.png',model='model.glb',thumbnail='thumbnail.png',seams='seams.csv'))
    Path('papercraft_manifest.json').write_text(json.dumps(js,ensure_ascii=False,indent=2)+'\n');print(js['qa'])
if __name__=='__main__':
    arrange();qa()
    for mono in (False,True):pdf(Path('papercraft_a4_'+('coloring' if mono else 'color')+'.pdf'),mono)
