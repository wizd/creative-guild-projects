"""Cross-check PDF page objects, embedded artwork, GLB vertices and parts list."""
import json, re, struct, zlib, sys, csv
from decimal import Decimal
from pathlib import Path
import numpy as np
import trimesh
from PIL import Image
out=Path('output');work=Path('work');man=json.loads((out/'papercraft_manifest.json').read_text());qa=man['qa'];assert sys.flags.optimize==0
for filename in man['files'].values():
    path=out/filename
    assert path.stat().st_size>50
    if path.suffix=='.png':
        with Image.open(path) as im:im.verify()
    if path.suffix!='.pdf':continue
    data=path.read_bytes();start=int(data.split(b'startxref\n')[-1].splitlines()[0]);xref=data[start:].splitlines();assert xref[:2]==[b'xref',b'0 24']
    refs=[int(row[:10]) for row in xref[3:26]]+[start];assert len(refs)==24
    for j,(a,b) in enumerate(zip(refs,refs[1:]),1):
        obj=data[a:b];assert obj.startswith(f'{j} 0 obj\n'.encode()) and obj.endswith(b'endobj\n')
        if j<3:continue
        if j%3==0:
            assert f'/Print {j+2} 0 R'.encode() in obj and f'/Contents {j+1} 0 R'.encode() in obj
            bounds=re.search(rb'MediaBox \[0 0 (\S+) (\S+)\]',obj);assert np.allclose(np.array([float(x) for x in bounds.groups()])*25.4/72,[210,297],atol=.00001)
        else:
            header,body=obj.split(b'\nstream\n',1);n=int(re.search(rb'Length (\d+)',header)[1]);assert body[n:]==b'\nendstream\nendobj\n'
            if j%3==2:
                mono='coloring' in filename;mode='L' if mono else 'RGB';im=Image.frombytes(mode,(2480,3508),zlib.decompress(body[:n]));assert im.getextrema()[0]!=(255,255)
                # End ticks printed at 150 and 200 mm, scan halfway up the ruler.
                y=round((297-13.6)*300/25.4);row=np.asarray(im.convert('L'))[y];xs=np.where((row<125)&(np.arange(len(row))>1740))[0];span=xs[-1]-xs[0]-2
                assert abs(span*25.4/300-50)<.15,span
            else:assert b'/Print Do' in body
    print(filename,'7 x A4, image data, xref and 50 mm ticks OK')
source=np.concatenate([v for f in json.loads((work/'scene.json').read_text()) for v,uv in f['mesh']]);src=np.unique(source,axis=0);mx={}
for f in (work/'01_raw.glb',work/'02_lowpoly.glb',out/'model.glb'):
    if not f.exists() and f.name=='02_lowpoly.glb':continue
    m=trimesh.load_scene(f).to_mesh();v=np.unique(m.vertices[:,[0,2,1]]*[1000,-1000,1000],axis=0);assert len(m.faces)==man['mesh_triangles']
    dist=max(np.linalg.norm(dst-x,axis=1).min() for s,dst in [(src,v),(v,src)] for x in s);assert dist<1e-4;mx[f.name]=float(dist)
    if f.name=='model.glb':
        raw=f.read_bytes();n=struct.unpack_from('<I',raw,12)[0];meta=json.loads(raw[20:20+n]);assert len(meta['images'])==7 and all('bufferView' in x for x in meta['images']);assert len(next(t['children'] for t in meta['nodes'] if t['name'].startswith('Turn head')))==11
print('Symmetric vertex distance (mm)',mx)
assert sum(i['glue_tabs'] for i in man['islands'])==len(man['seams'])==183
assert sum(i['fold_lines'] for i in man['islands'])==300
qa.update(vertex_error_mm=mx,calibration_rulers_checked=14,pdf_xref_checked=True)
(out/'papercraft_manifest.json').write_text(json.dumps(man,indent=2,ensure_ascii=False)+'\n')
with (out/'BOM.csv').open(encoding='utf-8-sig') as fp:
    total=Decimal(0)
    for row in csv.DictReader(fp):
        amt=Decimal(row['unit_price_cny'])*Decimal(row['qty']);assert amt==Decimal(row['subtotal_cny']);total+=amt
    print('BOM total CNY',total)
