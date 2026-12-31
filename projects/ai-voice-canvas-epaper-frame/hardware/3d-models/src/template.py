"""Two A4 vector templates for checking the nominal, unmodified interfaces. No external fonts."""
from pathlib import Path
import sys,json
root=Path(sys.argv[1]); data=json.loads((root/'MECHANICAL_INTERFACE.json').read_text())
q=72/25.4
pages=[]

def start(title,caption):
    global page
    page=[f'{q:.9f} 0 0 {q:.9f} {148.5*q:.6f} {105*q:.6f} cm','0.16 w 0.12 0.19 0.22 RG 0.12 0.19 0.22 rg']
    text(-135,92,4.5,title);text(-135,85.5,3,caption)
    line(-135,-90,-35,-90)
    for i in range(11):line(i*10-135,-90,i*10-135,-90+(3 if i%5==0 else 5))
    text(-135,-97,2.8,'100 mm    /    CHECK SCALE BEFORE USE');text(4,-96,2.8,'A4 LANDSCAPE     /     PRINT AT 100%     /     DO NOT FIT TO PAGE')

def text(x,y,size,txt):page.append(f'BT /F1 {size} Tf {x} {y} Td ({txt}) Tj ET')
def line(x,y,x1,y1):page.append(f'{x} {y} m {x1} {y1} l S')
def centre(x,y,r):line(x-r,y,x+r,y);line(x,y-r,x,y+r)
def rect(x,y,w,h):page.append(f'{x-w/2} {y-h/2} {w} {h} re S')
def dash(on):page.append('[1.2 1] 0 d' if on else '[] 0 d')
def circle(x,y,d):
    r=d/2;t=.55228475*r
    page.append(f'{x+r} {y} m {x+r} {y+t} {x+t} {y+r} {x} {y+r} c {x-t} {y+r} {x-r} {y+t} {x-r} {y} c {x-r} {y-t} {x-t} {y-r} {x} {y-r} c {x+t} {y-r} {x+r} {y-t} {x+r} {y} c S')

def end():pages.append(('\n'.join(page)+'\n').encode())
start('VoiceCanvas    /    01    PANEL REGISTRATION','Rear of mat, face down. Top edge up. Solid lines show nominal envelopes. Corner notches omitted. Check actual active area offsets.')
e=data['enclosure']; d=data['display'];rect(0,0,*e['mat_outer_WH']);rect(0,0,*d['assumed_panel_WHT'][:2]);dash(True);rect(0,0,*d['active_WH']);dash(False)
for x,z in data['closure']['centers_XZ']:centre(-x,z,2)
centre(0,0,4);line(0,51,0,77);line(0,-77,0,-51);line(79,0,105,0);line(-105,0,-79,0)
text(-72,62,3,'170.2 x 111.2    /    PANEL OUTLINE');text(-72,40,3,'160 x 96    /    ACTIVE IMAGE');text(-72,-66,3,'202 x 144    /    MAT DATUM');end()
start('VoiceCanvas    /    02    REAR TRAY FIT CHECK','Front view of inside cover. +X right, +Z up. Dashed lines show tray / bridge limits. Do not drill through the enclosure.')
rect(0,0,210.2,152.2);g=data['pcb'];c=data['battery'];rect(*g['center_XZ'],*g['board_WHT'][:2]);rect(*c['center_XZ'],*c['max_WHT'][:2]);dash(True);rect(*c['center_XZ'],*c['tray_clear_WH']);rect(0,-20.25,29,106.5);dash(False)
for x,y in g['holes_XZ']:circle(x,y,g['hole_diameter']);centre(x,y,3.3)
for x,y in data['closure']['centers_XZ']:circle(x,y,2.9)
for x,y in [(0,55),(-87,0)]:circle(x,y,8.4)
text(-72,6,3.1,'52 x 82  /  CELL');text(-72,0,2.7,'MAX 6 THICK');text(33,8,3.4,'85 x 60   /   CONTROLLER');text(33,1,2.9,'77 x 52   /   4 HOLES DIA 2.9');text(33,-6,2.9,'USB-C  >  RIGHT EDGE');centre(0,20,3);text(-10,12,2.6,'HINGE AXIS');end()
objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Count 2 /Kids [4 0 R 6 0 R] >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
for n,stream in enumerate(pages):
    objs.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {q*297} {q*210}] /Resources << /Font << /F1 3 0 R >> >> /Contents {5+n*2} 0 R >>'.encode())
    objs.append(f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'endstream')
raw=b'%PDF-1.4\n'; offsets=[]
for i,obj in enumerate(objs,1):offsets.append(len(raw));raw+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
pos=len(raw);raw+=b'xref\n0 8\n0000000000 65535 f \n'+b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets)
raw+=f'trailer\n<< /Size 8 /Root 1 0 R >>\nstartxref\n{pos}\n%%EOF\n'.encode();(root/'fit-A4.pdf').write_bytes(raw)
