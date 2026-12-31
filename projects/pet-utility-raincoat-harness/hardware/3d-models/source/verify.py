"""Round-trip checks for the generated RainPaws master sheets and cutter markers."""
from pathlib import Path
import sys, json, struct, re, zlib, xml.etree.ElementTree as ET
import numpy as np, ezdxf
from shapely.geometry import Polygon, LineString
from PIL import Image
root=Path(sys.argv[1] if len(sys.argv)>1 else '.')

def verify_cad(path,placements,master=False):
    doc=ezdxf.readfile(path);ms=list(doc.modelspace());assert doc.dxfversion=='AC1009' and all(e.dxftype()=='POLYLINE' for e in ms)
    assert not doc.audit().errors
    cuts=[e for e in ms if e.dxf.layer=='1'];assert len(cuts)==len(placements)
    assert master or len(ms)==len(cuts)
    geometry=[]
    for e,pl in zip(cuts,placements):
        assert e.is_closed
        coords=np.array([tuple(x)[:2] for x in e.points()]);shape=Polygon(coords);assert shape.is_valid and shape.area>200
        p=pieces[pl['piece_id']];bb=p['cut_bbox'];target=np.array(p['cut_poly'])+[pl['x']-bb['xmin'],pl['y']-bb['ymin']]
        assert np.max(abs(target-coords))<.00011
        geometry.append(shape)
    gaps=[a.distance(b) for i,a in enumerate(geometry) for b in geometry[i+1:]];assert not gaps or min(gaps)>=7.99
    plt=path.with_name('patterns.plt') if master else path.with_suffix('.plt');commands=plt.read_text().split('SP1;')[1].split('SP')[0];polys=re.findall('PU([0-9,]+);PD([0-9,]+);PU;',commands);assert len(polys)==len(cuts)
    err=[]
    for (a,b),shape in zip(polys,geometry):
        pl=np.fromstring(a+','+b,sep=',').reshape(-1,2)/40;assert np.array_equal(pl[0],pl[-1]);assert Polygon(pl).is_valid
        err.append(float(np.max(abs(pl-np.array(shape.exterior.coords)))))
    assert max(err)<=.01251
    return dict(dxf=doc.dxfversion,entities=len(ms),cuts=len(cuts),min_gap_mm=round(min(gaps),4) if gaps else None,plt_max_axis_error_mm=round(max(err),6))

(root/'validation').mkdir(exist_ok=True)
result={}
for s in ['S','M','SM']:
    folder=root/'patterns'/(s if s!='SM' else '');m=json.loads((folder/'pattern_manifest.json').read_text());pieces={p['id']:p for p in m['pieces']}
    vals=[abs(LineString(a).length-LineString(b).length) for a,b in (pair['paths'] for pair in m['seam_pairs'])];assert max(vals)<=.5
    for p in pieces.values():
        if p['id'].endswith('B'):
            alt=p['landmarks'][-1]['points'];poly=Polygon(p['cut_poly']);assert poly.buffer(.001).covers(LineString(alt))
            L=m['specs'][p['id'][0]]['back_length_mm'];assert abs(max(y for x,y in alt)/L+.60)<.0001
    root_svg=ET.parse(folder/'patterns.svg').getroot();assert root_svg.attrib['width'].endswith('mm') and len(root_svg.find("{*}g[@id='L1']"))==len(pieces)
    data=(folder/'patterns_a4_1to1.pdf').read_bytes();pages=re.findall(rb'/MediaBox\s*\[ 0 0 ([.0-9]+) ([.0-9]+) \]',data);assert len(pages)==m['pdf_pages'];assert np.max(abs(np.asarray(pages,float)*25.4/72-[210,297]))<.001
    rulers=[]
    for raw in re.findall(rb'\nstream\r?\n(.*?)\nendstream',data,re.S):
        try:stream=zlib.decompress(raw)
        except zlib.error:continue
        for a,b in re.findall(rb'([.0-9]+) 34.015748 m\s+([.0-9]+) 34.015748 l',stream):rulers.append((float(b)-float(a))*25.4/72)
    assert len(rulers)==len(pages) and all(abs(x-100)<.001 for x in rulers)
    cad=verify_cad(folder/'patterns_aama.dxf',m['nesting']['placements'],True);jobs={key:verify_cad(folder/'cut_only'/(key+'.dxf'),job['placements']) for key,job in m['material_markers'].items()}
    assert sum(x['cuts'] for x in jobs.values())==m['piece_count_total']
    result[s]=dict(pages=len(pages),rulers_mm=[round(min(rulers),6),round(max(rulers),6)],pairs=len(vals),max_delta_mm=max(vals),master=cad,markers=jobs)
for path in root.glob('*.glb'):
    raw=path.read_bytes();magic,v,size,n,kind=struct.unpack('<4sIII4s',raw[:20]);assert magic==b'glTF' and v==2 and size==len(raw);g=json.loads(raw[20:20+n]);names=[o.get('name','') for o in g['nodes']];assert all(any(k in t for t in names) for k in ['Simulated dorsal','Clear rain','D-ring','Quick release']);assert not any('uri' in b for b in g['buffers']);result[path.name]=dict(meshes=len(g['meshes']),embedded=True)
images=[] if '--patterns-only' in sys.argv else [root/'thumbnail.png',root/'renders'/'rear_S.png']
for path in images:
    im=Image.open(path);assert im.width*3==im.height*4;result[path.name]=im.size;im.verify()
print(json.dumps(result,indent=2));(root/'validation'/'roundtrip.json').write_text(json.dumps(result,indent=2)+'\n')
