"""Decode every image stream and verify bar lengths from the output PDFs themselves."""
from pathlib import Path
from PIL import Image
import numpy as np
import re,io,json,struct,zlib,hashlib
O=Path('output');W=Path('work');M=O/'papercraft_manifest.json';manifest=json.loads(M.read_text());qa=manifest['qa']
assert manifest['page_count']==8 and len(manifest['islands'])==39
assert sorted(p['number'] for p in manifest['pairs'])==list(range(1,36))
assert sum(p['glue_tabs'] for p in manifest['islands'])==35
assert qa['zero_overlap'] and sum(p['intersection_mm2'] for p in qa['pages'])==0
assert sum(p['pairs_tested'] for p in qa['pages'])==251
results={};contact=Image.new('RGB',(4*372,4*526),'white')
for idx,mode in enumerate(['color','coloring']):
    path=O/('papercraft_a4_'+mode+'.pdf');data=path.read_bytes();offset=int(re.search(rb'startxref\n(\d+)\n%%EOF',data)[1]);assert data[offset:offset+4]==b'xref'
    xref=data[offset:].splitlines()[3:29];assert len(xref)==26;ind=[int(s.split()[0]) for s in xref]+[offset]
    objects=[data[a:b] for a,b in zip(ind,ind[1:])]
    for i,obj in enumerate(objects,1):assert obj.startswith(('%d 0 obj\n'%i).encode()) and obj.endswith(b'endobj\n')
    assert b'/Count 8 ' in objects[1];bars=[];pixels=[]
    for i in range(8):
        page,img,cmd=objects[2+i*3:5+i*3];assert b'/MediaBox [0 0 595.275591 841.889764]' in page and b'595.275591 0 0 841.889764 0 0 cm /P Do' in cmd
        assert b'/Width 2480 /Height 3508' in img and (b'DeviceGray' if idx else b'DeviceRGB') in img
        n=int(re.search(rb'/Length (\d+)',img)[1]);raw=img.split(b'stream\n',1)[1];assert raw[n:].startswith(b'\nendstream')
        buf=zlib.decompress(raw[:n]);assert len(buf)==2480*3508*(1 if idx else 3)
        im=Image.frombytes('L' if idx else 'RGB',(2480,3508),buf);contact.paste(im.resize((372,526),Image.Resampling.LANCZOS),(372*(i%4),526*(2*idx+i//4)))
        # Sample 0.45 mm above the baseline: all 51 ticks intersect this scanline.
        row=np.asarray(im.convert('L'))[round(284.55*3508/297),round(147*2480/210):round(201*2480/210)]
        groups=np.flatnonzero(row<125);centres=[v.mean() for v in np.split(groups,np.where(np.diff(groups)>1)[0]+1)]
        assert len(centres)==51 and max(abs(np.diff(centres)-2480/210))<1
        mm=(centres[-1]-centres[0])*210/2480;assert abs(mm-50)<.1;bars.append(round(float(mm),3));pixels.append(int(centres[-1]-centres[0]))
    results[mode]=dict(pages_decoded=len(bars),ticks_per_page=51,ruler_span_pixels=pixels,measured_mm=bars)
contact.save(W/'contact.jpg',quality=94)
for file,sz in [('thumbnail',(2048,1536)),('assembly_guide',(2260,2150)),('preview_sheet',(2400,1760))]:
    with Image.open(O/(file+'.png')) as im:assert im.size==sz;im.verify()
glb=(O/'model.glb').read_bytes();magic,version,total,jsz=struct.unpack_from('<4sIII',glb);assert (magic,version,total)==(b'glTF',2,len(glb));g=json.loads(glb[20:20+jsz]);assert len(g['animations'][0]['channels'])==2 and len(g['images'])==39 and all('uri' not in a for a in g['images']+g['buffers'])
qa['pdf_readback']=results;qa['model_readback']=json.loads((W/'motion_check.json').read_text());qa['status']='PASS';manifest['dimensions_mm_LWH']=qa['model_readback']['size_LWH_mm'];manifest['animation_seconds']=6
M.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n');print('Decoded and verified',results)
