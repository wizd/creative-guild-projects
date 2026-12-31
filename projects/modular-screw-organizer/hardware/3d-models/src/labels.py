# SPDX-License-Identifier: MIT
"""Generate a single vector A4 sheet using the PDF standard font Helvetica."""
from pathlib import Path


def make_page(path):
    mm=72/25.4
    ops=['0.105 0.247 0.29 rg']
    def text(x,y,size,title,center=False):
        # Helvetica Bold advance widths in 1/1000 em for the card alphabet.
        metrics={' ':278,'/':278,'M':833,'x':556,'H':722,'E':667,'X':667,'N':722,'U':722,'T':611,'W':944,'A':722,'S':667,'R':722}
        shift=sum(metrics.get(k,556) for k in title)*size/2000 if center else 0
        ops.append(f'BT /F1 {size} Tf {x*mm-shift:.4f} {(297-y)*mm:.4f} Td ({title}) Tj ET')
    def line(x,y,x1,y1):
        ops.append(f'{x*mm:.4f} {(297-y)*mm:.4f} m {x1*mm:.4f} {(297-y1)*mm:.4f} l S')
    text(17.5,18,18,'GUILD  /  7050     Fastener labels')
    text(17.5,25,9,'A4     Print at 100%     Trim to 35 x 11.5 mm     Check the 50 mm line below')
    ops.append('0.65 0.72 0.74 RG 0.28 w')
    for j in range(21):line(17.5,34+j*11.5,192.5,34+j*11.5)
    for i in range(6):line(17.5+35*i,34,17.5+35*i,264)
    for i,m in enumerate([3,4,5,6,8]):
        rows=[f'M{m}',f'M{m}  HEX',f'M{m}  NUT',f'M{m}  WASHER']+[f'M{m} x {l}' for l in (6,8,10,12,16,20,25,30)]
        rows+=['M3  /  M4','M5  /  M6','M6  /  M8','M3  /  M5','M4  /  M6'][i:i+1]
        for j,t in enumerate(rows):text(35+35*i,34+11.5*j+7,11 if 'WASHER' in t else 13,t,True)
    ops.append('0.105 0.247 0.29 RG 0.7 w')
    line(17.5,276,67.5,276)
    for i in (17.5,67.5):line(i,274,i,278)
    text(72,277.3,10,'50 mm')
    text(159,277.3,10,'7050   /   MIT')
    stream=('\n'.join(ops)+'\n').encode('ascii')
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
             f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {210*mm:.6f} {297*mm:.6f}] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>'.encode(),
             b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>',
             f'<< /Length {len(stream)} >>\nstream\n'.encode()+stream+b'endstream']
    raw=b'%PDF-1.4\n%\xe9\xe9\xe9\xe9\n'
    offsets=[]
    for i,obj in enumerate(objects,1):
        offsets.append(len(raw));raw+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    xref=len(raw)
    raw+=b'xref\n0 6\n0000000000 65535 f \n'
    for offset in offsets:raw+=f'{offset:010d} 00000 n \n'.encode()
    raw+=f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
    Path(path).write_bytes(raw)


if __name__=='__main__':
    make_page('labels-A4.pdf')
