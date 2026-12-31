"""Vector toolpaths, layered R12, HPGL, SVG and reusable tiled A4 templates."""
from pathlib import Path
import math, json
import numpy as np, ezdxf
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from xml.sax.saxutils import escape
from functools import lru_cache
from shapely.geometry import Polygon
from collections import Counter
COL={1:'#b73120',4:'#00734a',7:'#7352b8',8:'#2857a0',11:'#ad2162',15:'#142e3c'}
fn=FontProperties(family='DejaVu Sans',weight='bold')
@lru_cache(maxsize=400)
def txt(s,h):
    u=TextPath((0,0),s,size=h,prop=fn);c=u.get_extents();return [v-[c.x0+c.width/2,c.y0+c.height/2] for v in u.to_polygons()]
def lines(p,mir=False,ox=0,oy=0,label=True):
    bb=p['cut_bbox'];a=p['nap_arrow'];f=lambda pts:np.array(pts,float)*([-1,1] if mir else [1,1])+[ox+(bb['xmax'] if mir else -bb['xmin']),oy-bb['ymin']]
    for k,layer in [('cut_poly',1),('sew_poly',8)]:yield layer,f(p[k]),True
    for m in p['notches']+p['relief_clips']:yield 4,f([m['p_in'],m['p_out']]),False
    x,y=a['end'];yield 7,f([a['start'],a['end']]),False;yield 7,f([[x-2,y+4],[x,y],[x+2,y+4]]),False
    for mk in p['marks']:yield 11,f(mk['points']),False
    if label:
        for pos,s,h in [[p['label'],p['id']+' '+p['fabric']+(' R' if mir else ''),4.0]]+p['text']:
            for v in txt(s,h):yield 15,v+f(pos),True

def dxf(path,draw):
    doc=ezdxf.new('R12');doc.header['$MEASUREMENT']=1
    for k,c in zip(COL,[1,3,5,4,6,7]):doc.layers.add(str(k),color=c)
    m=doc.modelspace()
    for layer,a,close in draw:
        if close and np.linalg.norm(a[0]-a[-1])<1e-6:a=a[:-1]
        if len(a)>1:m.add_polyline2d(a.round(5),close=close,dxfattribs={'layer':str(layer)})
    doc.saveas(path,fmt='asc')
def hp(path,draw):
    with path.open('w',encoding='ascii') as f:
        f.write('IN;PA;\n');pen=0
        for k,v,c in draw:
            if pen!=k:f.write('SP%d;\n'%k);pen=k
            if c:v=np.vstack([v,v[0]])
            z=['%d,%d'%tuple(x) for x in np.rint(v*40).astype(int)];f.write('PU'+z[0]+';PD'+','.join(z[1:])+';PU;\n')
        f.write('SP0;')

def svg(path,draw,w,h):
    with path.open('w') as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><g transform="translate(0 {h}) scale(1 -1)" fill="none" stroke-linejoin="round">\n')
        for k in COL:
            f.write(f'<g id="Layer{k}" stroke="{COL[k]}" stroke-width="{0.23 if k!=15 else 0.13}">\n')
            for layer,a,c in draw:
                if k==layer:f.write('<path d="M'+' '.join('%.4f,%.4f'%tuple(v) for v in a)+(' Z' if c else '')+'"/>\n')
            f.write('</g>\n')
        f.write('</g></svg>')
# Direct PDF content in millimetres, with a single physical transform per page.
class Pages:
    def __init__(self):self.pages=[]
    def add(self):self.buf=['q 2.83464566929 0 0 2.83464566929 0 0 cm 1 J 1 j'];self.pages.append(self.buf)
    def text(self,x,y,s,size=3.1,k=15):
        s=s.replace('(','\\(').replace(')','\\)');self.buf.append(f'{rgb(k)} rg BT /F {size} Tf {x} {y} Td ({s}) Tj ET')
    def path(self,k,a,c=False,width=.24,dash=False):
        s=f'{rgb(k)} RG {width} w '+('[2 1] 0 d ' if dash else '[] 0 d ')+('%.5f %.5f m '%tuple(a[0]))+''.join('%.5f %.5f l '%tuple(x) for x in a[1:])+('h S' if c else 'S');self.buf.append(s)
    def save(self,path):
        objects=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Count %d /Kids [%s] >>'%(len(self.pages),' '.join(str(4+i*2)+' 0 R' for i in range(len(self.pages)))),'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>']
        for i,buf in enumerate(self.pages):
            content='\n'.join(buf)+'\nQ\n';objects+=[f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.275591 841.889764] /Resources << /Font << /F 3 0 R >> >> /Contents {5+2*i} 0 R >>','<< /Length %d >>\nstream\n%sendstream'%(len(content),content)]
        data='%PDF-1.4\n';ix=[]
        for i,obj in enumerate(objects,1):ix.append(len(data));data+=f'{i} 0 obj\n'+obj+'\nendobj\n'
        off=len(data);data+='xref\n0 %d\n0000000000 65535 f \n'%(len(ix)+1)+''.join('%010d 00000 n \n'%v for v in ix)+f'trailer\n<< /Size {len(ix)+1} /Root 1 0 R >>\nstartxref\n{off}\n%%EOF\n';path.write_bytes(data.encode('ascii'))
def rgb(k):return ' '.join('%.4f'%(int(COL[k][i:i+2],16)/255) for i in [1,3,5])
def pdf(path,P):
    pages=Pages();idx=[];groups=[['A1','A2','L1'],['A3','A4','A5'],['L2','L3'],['B1','B2','B3','B4','B5','B6','B7'],['E1','E2','T1','S1','S2','F1']]
    layouts=[]
    for group in groups:
        layout=[];x=y=top=0
        for i in group:
            box=P[i]['cut_bbox'];w=box['w'];h=box['h']
            if (layout and group[0] in ['A3','L2']) or (group[0]=='E1' and x+w>356):x=0;y=top+(3.8 if group[0]=='A3' else 5)
            layout.append((i,x,y));top=max(top,y+h);x+=w+6
        layouts.append(layout)
    # Shared overlap is 10 mm in both directions.
    for gi,layout in enumerate(layouts,1):
        w=max(x+P[i]['cut_bbox']['w'] for i,x,y in layout);h=max(y+P[i]['cut_bbox']['h'] for i,x,y in layout)
        nx=max(1,math.ceil((w-4)/178));ny=max(1,math.ceil((h-5)/238));shift=np.array([(nx*178+10-w)/2,(ny*238+10-h)/2])
        for row in range(ny):
            for col in range(nx):
                pos=np.array([col*178,(ny-1-row)*238]);pages.add();number=len(pages.pages);key=f'{gi}.{chr(65+row)}{col+1}';ids=[]
                pages.text(11,283,'SHIBAFLIP   /   41',5);pages.text(88,283,'TILE '+key+'     '+str(nx)+' x '+str(ny)+'     |     PAGE %02d'%number,4)
                pages.text(11,274,'CUT',3.2,1);pages.text(24,274,'SEW',3.2,8);pages.text(39,274,'MARK ONLY',3.2,11);pages.text(66,274,'NOTCH',3.2,4);pages.text(86,274,'NAP',3.2,7);pages.text(113,274,'SA 7 mm   /   OVERLAP 10 mm',3.2)
                pages.buf.append('q 11 21 188 248 re W n')
                for i,x,y in layout:
                    p=P[i];off=np.array([x,y])+shift-pos+[11,21];bb=p['cut_bbox']
                    if off[0]>199 or off[0]+bb['w']<11 or off[1]>269 or off[1]+bb['h']<21:continue
                    ids.append(i);label=off+np.array(p['label'])-[bb['xmin'],bb['ymin']]
                    for k,v,c in lines(p,False,*off,False):pages.path(k,v,c,{1:.32,4:.55,7:.4,8:.24,11:.34}[k],k==8)
                    for point,s,size in [[p['label'],i+'  '+p['fabric']+' x'+str(p['cut_qty']),3.8]]+p['text']:
                        q=off+np.array(point)-[bb['xmin'],bb['ymin']];pages.text(q[0]-.28*size*len(s),q[1]-size*.31,s,size)
                pages.buf.append('Q');pages.path(15,[[11,21],[199,21],[199,269],[11,269]],True,.12)
                for xx in (16,194):
                    for yy in (26,264):pages.path(15,[[xx-3,yy],[xx+3,yy]]);pages.path(15,[[xx,yy-3],[xx,yy+3]])
                pages.path(15,[[12,11],[112,11]],False,.4)
                for x in range(12,113,10):pages.path(15,[[x,10],[x,14 if x in [12,112] else 12.5]])
                pages.text(12,15,'100 mm  /  ACTUAL SIZE 100%',3);pages.text(119,11,' '.join(ids),3);idx.append(dict(page=number,tile=key,pieces=ids))
    pages.save(path);return idx

def generate(out,m):
    P={p['id']:p for p in m['pieces']};nest=m['nesting'];path=out/'cut_only';path.mkdir(exist_ok=True);allpaths=[];cut={k:[] for k in nest['by_material']};polys=[]
    for pl in nest['placements']:
        i=pl['piece_id'];p=P[i];mat=p['fabric'];paths=list(lines(p,pl['mirrored'],pl['x'],pl['y']));allpaths.extend(paths);poly=Polygon(paths[0][1]);assert poly.is_valid and all(poly.distance(j)>4.9 for j in polys);polys.append(poly)
        cut[mat].append((1,paths[0][1]-[0,nest['by_material'][mat]['origin_y_mm']],True))
    allpaths.append((15,np.array([[10,2],[10,6],[10,4],[110,4],[110,2],[110,6]]),False))
    dxf(out/'patterns_aama.dxf',allpaths);hp(out/'patterns.plt',allpaths);svg(out/'patterns.svg',allpaths,1600,round(nest['used_length_mm'],3))
    for mat,paths in cut.items():dxf(path/(mat+'.dxf'),paths);hp(path/(mat+'.plt'),paths)
    m['tiles']=pdf(out/'patterns_a4_1to1.pdf',P);m['pdf_pages']=len(m['tiles']);print('A4',m['pdf_pages'])
    (out/'tiles.txt').write_text('\n'.join('%02d   %-6s   %s'%(r['page'],r['tile'],', '.join(r['pieces'])) for r in m['tiles'])+'\n')
