"""Vector plotter backends shared by all sizes. Invoked from finish.py."""
import ezdxf
# Open stroke alphabet; every mark, including IDs, can be plotted by an R12 reader.
glyph={'0':'acoma cm','1':'dbn mo','2':'abcfjmo','3':'acom gi','4':'agi co','5':'cagiom','6':'camoig','7':'acn','8':'acoma gi','9':'mocagi',
       'A':'mgdbfo gi','B':'amnlhfba gh','C':'camo','D':'amnlfba','E':'camo gh','F':'mac gh','G':'camolih','H':'am co gi','I':'ac bn mo','J':'ac clnm','K':'am cg go','L':'amo','M':'am ahco','N':'am ao co','O':'acoma','P':'macig','Q':'acoma ho','R':'macig ho','S':'cagiom','T':'ac bn','U':'amoc','V':'anc','W':'amhoc','X':'ao cm','Y':'ahc hn','Z':'acmo','+':'gi ek','-':'gi','/':'mc',' ':'','=':'df jl'}
colors={1:'b53e24',4:'007c66',7:'6841ad',8:'215d95',11:'00746f',15:'202c36',12:'c62664'}
widths={1:.31,4:.48,7:.41,8:.24,11:.31,15:.26,12:.65}
def strokes(text,x,y,h):
    w=h*.62;pitch=h*.87;x-=((len(text)-1)*pitch+w)/2
    for c in text:
        for code in glyph[c].split():
            yield A([[x+(k%3)*w/2,y+h*(.5-(k//3)/4)] for k in [ord(b)-97 for b in code]])
        x+=pitch

def drawing(p,mirror=False):
    i=int(p['id'][1:]);art=[]
    def line(k,v,closed=False):art.append((k,A(v)*[-1 if mirror else 1,1],closed))
    def label(txt,x,y,h):
        for v in strokes(txt,-x if mirror else x,y,h):art.append((15,v,False))
    line(1,p['cut_poly'],True);line(8,p['sew_poly'],True)
    for n in p['notches']:line(4,[n['p_in'],n['p_out']])
    a,b=[A(p['nap_arrow'][k]) for k in ['start','end']];line(7,[a,b]);line(7,[b+[-1.7,3.5],b,b+[1.7,3.5]])
    for m in p['details']:line(12 if 'ZIP' in m['name'] or m['name']=='CELL' else 11,m['points'])
    tab=p['turning_slot'];poly=Polygon(p['sew_poly'])
    if tab:
        line(12,tab['path']);
        for k in ['start','end']:
            x,y=tab[k];line(12,[[x-2,y-2],[x+2,y+2]]);line(12,[[x+2,y-2],[x-2,y+2]])
    # Sew codes lie inside the stitch line, centred by walked length.
    if i<=9 or i in (15,16):
        for s in p['seam_segments']:
            path=LineString(s['points']);z=mid(path);d=sample(path,path.length/2+1)-z;norm=A([-d[1],d[0]]);norm/=np.linalg.norm(norm)
            if not poly.contains(Point(z+norm)):norm=-norm
            z+=norm*7;label(s['seam_id'],*z,3)
    if i in (4,5,15):label('Z200',0,67,3)
    if i in (5,17,18):label(tab['note'],-12 if i>10 else 7,-69,3)
    xy={8:(0,38),10:(0,-29),11:(0,-5),12:(0,-33),13:(0,0),14:(5,0),17:(6,0),19:(2,7)}.get(i,(0,0));h=3.4 if i<10 or 15<=i<=18 else 2.35
    if i in (14,19):h=1.8
    if i==11:xy=(0,0)
    if i in (3,6):xy=(0,38)
    if i in (1,2,4,5,7):xy=(0,36)
    if i==19:label('P19 X2',*xy,h);label('SA7',1,-7,h)
    else:
        label(p['id'],xy[0],xy[1]+h*1.65,h*1.2);label('X'+str(p['cut_qty'])+(' M' if i==15 else ''),*xy,h);label('SA7',xy[0],xy[1]-h*1.6,h)
    return art

def shift(item):
    p=P[int(item['piece_id'][1:])-1];b=p['cut_bbox'];r=item['mirrored'];origin=A([item['x']+(b['xmax'] if r else -b['xmin']),item['y']-b['ymin']]);return [(k,v+origin,c) for k,v,c in drawing(p,r)]
art=[d for item in placements for d in shift(item)];doc=ezdxf.new('R12');doc.header['$INSUNITS']=4;ms=doc.modelspace()
for k,n in [(1,1),(4,3),(7,5),(8,4),(11,6),(12,2),(15,7)]:doc.layers.add(str(k),color=n)
for k,v,c in art:ms.add_polyline2d(v.round(6),close=c,dxfattribs={'layer':str(k)})
doc.saveas(output/files['dxf'])
def hpgl(art,path):
    data=['IN;PA;'];current=0
    for k,v,c in sorted(art,key=lambda p:p[0]==1):
        pen={1:1,4:2,7:3,8:4,11:5,12:6,15:7}[k]
        if current!=pen:data.append('SP%d;'%pen);current=pen
        pts=['%d,%d'%(x,y) for x,y in np.rint((loop(v) if c else v)*40).astype(int)];data.append('PU'+pts[0]+';')
        for j in range(1,len(pts),40):data.append('PD'+','.join(pts[j:j+40])+';')
        data.append('PU;')
    path.write_text('\n'.join(data)+'\nSP0;\n')
hpgl(art,output/files['plt'])
for f,rows in beds.items():hpgl([d for x in rows for d in shift(x) if d[0]==1],output/'cut_only'/(f+'.plt'))
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}"><g transform="translate(0 {H}) scale(1 -1)" fill="none" stroke-linejoin="round" stroke-linecap="round">']
for k in colors:
    dash='stroke-dasharray="3 1.8"' if k==8 else '';svg.append(f'<g id="Layer{k}" stroke="#{colors[k]}" stroke-width="{widths[k]}" {dash}>')
    for key,v,c in art:
        if k!=key:continue
        pts=' '.join('%.4f,%.4f'%(x,y) for x,y in v);tag='polygon' if c else 'polyline';svg.append(f'<{tag} points="{pts}"/>')
    svg.append('</g>')
(output/files['svg']).write_text('\n'.join(svg+['</g></svg>']))
# A4 page content is specified in mm, mapped once to PostScript points.
pages=[];descriptions=[];scale=72/25.4

def text(x,y,h,txt):return f'BT /F {h} Tf {x} {y} Td ({txt}) Tj ET\n'
def page(title,rows,crosses=None,note=''):
    n=len(pages)+1;descriptions.append(title);cmd=[f'q {scale:.12f} 0 0 {scale:.12f} 0 0 cm 1 J 1 j 0.12 0.19 0.23 rg\n',text(12,283,4,'CALMCAPY   /   CC40     +     '+title),text(175,283,3,'A4    /    %02d'%n),text(12,277.7,2.6,'BACK SIDE UP     /     CUT outer     /     SEW dashed     /     SA 7 mm     /     X = total count     /     arrow = nap or warp'), 'q 10 21 190 254 re W n\n']
    for i,x,y in rows:
        p=P[i-1];b=p['cut_bbox'];org=[x-(b['xmin']+b['xmax'])/2,y-(b['ymin']+b['ymax'])/2];
        if crosses is None:assert x-b['w']/2>10 and x+b['w']/2<200 and y-b['h']/2>=21 and y+b['h']/2<=275,(title,i,x,y,b)
        for k,v,c in drawing(p):
            v=v+org;col=colors[k];rgb=' '.join('%.3f'%(int(col[j:j+2],16)/255) for j in [0,2,4]);dash='[3 1.8]' if k==8 else '[]';cmd.append(f'{widths[k]} w {rgb} RG {dash} 0 d '+('%.5f %.5f m '%tuple(v[0]))+''.join('%.5f %.5f l '%tuple(q) for q in v[1:])+('h ' if c else '')+'S\n')
    cmd.append('Q 0.12 0.19 0.23 RG .25 w\n')
    if crosses:
        y=crosses;cmd.append(f'[1 2] 0 d 15 {y} m 195 {y} l S [] 0 d\n');
        for x in [17,193]:cmd.append(f'{x-4} {y} m {x+4} {y} l {x} {y-4} m {x} {y+4} l S\n')
    cmd.append('14 13 m 114 13 l S\n');
    for j in range(11):cmd.append(f'{14+10*j} 13 m {14+10*j} {16 if j%5==0 else 14.5} l S\n')
    cmd.extend([text(120,12,3,'100 mm   /   PRINT 100%   /   NO FIT'),text(14,17.5,2.65,note or 'Green = marks only. Pink = opening or operation line. Do not cut internal paths.'),'Q\n']);pages.append(''.join(cmd).encode('ascii'))
for i in (1,2,3,4,5,7):
    rows=[(3,60),(6,150)] if i==3 else [(i,105)];title=' + '.join('P%02d %s'%(j,P[j-1]['name']) for j,x in rows)
    for part,y in [('A',69),('B',227)]:page(title+'   /   '+part,[(j,x,y) for j,x in rows],y,'Join A above B at both crosses. Trim one sheet at dotted line. Do not add seam allowance.')
page('P08 Face',[(8,105,148)],note='Transfer the muzzle attachment oval and centre cross. Walk the seven F sections between junctions.')
page('P09 Rump  +  P10 Muzzle',[(9,105,209),(10,105,85)],note='P10 embroider one face only. Use the second as backing. Pink arc is a turning opening.')
page('P11 Ear  +  P12 Paw  +  P14 Leaf  +  P19 Snap',[(11,55,215),(12,140,213),(14,55,94),(19,140,94)],note='P11 inner oval on 2. P12 pads on 4 soles, toe strokes on 4 uppers. P19 fold edge under.')
page('P15 ZipWing   +   P13 Citrus',[(15,64,148),(13,156,148)],note='P15 mirror pair, align Z200. P13 close last seam after turning. Transfer leaf and snap crosses.')
page('P16 Pocket',[(16,105,148)],note='Match each W to one wing. Leave the centre zipper open while closing the perimeter.')
page('P17 Cells   /   inner core',[(17,105,148)],note='Stitch three sides. Turn. Sew two transverse rows. Fill through the open edge, then double close.')
page('P18 Guard   /   outer sleeve',[(18,105,148)],note='Enclose the sealed core and double stitch the open edge. Keep dry. No unvalidated heating.')
objects=['<< /Type /Catalog /Pages 2 0 R >>',f'<< /Type /Pages /Kids [{" ".join(str(4+j*2)+" 0 R" for j in range(len(pages)))}] /Count {len(pages)} >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
for j,s in enumerate(pages):
    objects.extend([f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {210*scale:.8f} {297*scale:.8f}] /Resources << /Font << /F 3 0 R >> >> /Contents {5+2*j} 0 R >>',f'<< /Length {len(s)} >>\nstream\n'+s.decode('ascii')+'endstream'])
buf=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');offsets=[]
for j,o in enumerate(objects):offsets.append(len(buf));buf.extend(f'{j+1} 0 obj\n{o}\nendobj\n'.encode())
xref=len(buf);buf.extend((f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'+''.join('%010d 00000 n \n'%k for k in offsets)+f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n').encode());(output/files['pdf']).write_bytes(buf);manifest.update(pdf_pages=len(pages),page_index=descriptions)
