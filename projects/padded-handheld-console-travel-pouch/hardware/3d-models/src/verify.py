"""Round-trip release files. Run from release root using python -I src/verify.py."""
import json,math,subprocess,shutil,re,zlib,struct
from pathlib import Path
from collections import Counter
import ezdxf
from shapely.geometry import Polygon,LineString
from shapely.ops import substring
import xml.etree.ElementTree as ET
import trimesh

def load(p):return json.loads(p.read_text())
def paths(f):
    doc=ezdxf.readfile(f);audit=doc.audit();assert doc.dxfversion=='AC1009' and not audit.errors and not audit.fixes
    ls=list(doc.modelspace());assert ls and all(e.dxftype()=='POLYLINE' for e in ls)
    return [(e.dxf.layer,[(v[0],v[1]) for v in e.points()],e.is_closed) for e in ls]
def pdfcheck(path):
    pdf=path.read_bytes();sheets=re.findall(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)',pdf);rulers=[]
    for x,y in sheets:assert abs(float(x)*25.4/72-297)<.001 and abs(float(y)*25.4/72-210)<.001
    for data in re.findall(rb'\bstream\r?\n(.*?)\r?\nendstream',pdf,re.S):
        try:raw=zlib.decompress(data)
        except zlib.error:continue
        for x,y,xx,yy in re.findall(rb'([\d.]+) ([\d.]+) m\s+([\d.]+) ([\d.]+) l',raw):
            if abs(float(x)*25.4/72-11)<.001 and abs(float(y)*25.4/72-10)<.001 and yy==y and abs(float(xx)*25.4/72-111)<.001:rulers.append((float(xx)-float(x))*25.4/72)
    assert 0<len(sheets)==len(rulers),(len(sheets),len(rulers));return dict(a4_landscape=len(sheets),ruler_count=len(rulers),ruler_mm=round(min(rulers),6))
def readback(out):
    m=load(out/'pattern_manifest.json');master={p['id']:p for p in m['pieces']};n=len(master)
    dx=paths(out/'patterns_aama.dxf');cut=paths(out/'contours_only.dxf');assert cut==[e for e in dx if e[0]=='1'];assert n==len(cut)
    svg=ET.parse(out/'patterns.svg').getroot();assert svg.attrib['width'].endswith('mm') and len(next(a for a in svg if a.attrib['id']=='L1'))==n
    hp=(out/'patterns.plt').read_text();hp1=hp.split('SP1;')[-1].split('SP0;')[0];assert hp1.count('PD')==n and hp.endswith('SP0;IN;')
    inds=[];closed=[];error=0;seams={};verts={};allsegments=0;deviations=[]
    for i,pl in enumerate(m['nesting']['placements']):
        p=master[pl['piece_id']];xx,yy=pl['x'],pl['y'];l,v,c=cut[i];assert c and l=='1';pol=Polygon(v);assert pol.is_valid and abs(pol.area-p['cut_area_mm2'])<.002
        cmds=hp1.split('PU;')[i].split(';');coords=[int(w)/40 for w in (cmds[0][2:]+','+cmds[1][2:]).split(',')];pts=list(zip(coords[::2],coords[1::2]));assert pts[0]==pts[-1] and len(pts)==len(v)+1
        error=max(error,max(math.dist(q,u) for q,u in zip(pts,v)));assert error<.018
        assert all(pol.distance(old)>2 for old in closed);closed.append(pol);local=Polygon(p['cut_poly']).buffer(.0001)
        for si in p['seam_segments']:
            line=LineString(si['points']);assert local.covers(line),[p['id'],si];allsegments+=1
        for q in p['marks']:assert local.covers(LineString(q['points']))
        for l,v,c in dx:
            if l=='8' and c and pol.contains(Polygon(v)):
                seams[p['id']]=LineString(v+[v[0]]);verts[p['id']]=v
    for k,info in m['parameters'].items():
        for g in 'ABC':
            s=seams[k+g];back=seams[k+'F'].bounds;rail=seams[k+'E'].bounds
            deviations.append(abs(s.length-(back[2]-back[0]+rail[2]-rail[0])))
            deviations.append(abs(back[3]-back[1]-2*(rail[3]-rail[1])-8))
            assert abs(s.length-info['perimeter_mm'])<.001
        if len(m['parameters'])==1:
            abf=load(Path('qa',k,'abf.json'));assert len(abf['islands'])==6
            ref=max(s['len_a_mm'] for s in abf['seam_pairs']);assert abs(ref-info['U_mm'])<=.5
            for name,stock in m['material_consumption'][k].items():
                pos=paths(out/'by_material'/(name+'.dxf'));assert len(pos)==stock['qty'] and all(l=='1' and c for l,v,c in pos)
                aa=[]
                for (_,v,_),pl in zip(pos,stock['placements']):
                    poly=Polygon(v);assert poly.bounds[2]<1600 and poly.is_valid and all(poly.distance(prev)>2 for prev in aa);aa.append(poly)
                    assert abs(poly.area-master[pl['piece_id']]['cut_area_mm2'])<.002
    assert max(deviations)<.5;assert allsegments==2*len(m['seam_pairs']);stats=pdfcheck(out/'patterns_a4_1to1.pdf');assert len(m['pages'])==stats['ruler_count']
    return dict(**stats,master_contours=n,total_cuts=m['piece_count_total'],dxf_entities=len(dx),dxf_types=['POLYLINE'],dxf_max_perimeter_or_height_mismatch_mm=round(max(deviations),7),hpgl_max_xy_distance_mm=round(error,5),seam_paths_in_bounds=allsegments)

def glbcheck(path):
    buf=path.read_bytes();assert buf[:4]==b'glTF' and struct.unpack('<I',buf[8:12])[0]==len(buf);doc=json.loads(buf[20:20+struct.unpack('<I',buf[12:16])[0]]);assert all('uri' not in x for k in ('images','buffers') for x in doc.get(k,[]));scene=trimesh.load(path,force='scene');dims=scene.extents*1000;assert max(dims)<600 and max(dims)>100
    return dict(extents_gltf_xyz_mm=dims.round(3).tolist(),meshes=len(scene.geometry))
if __name__=='__main__':
    summary={};out=Path('qa');out.mkdir(exist_ok=True);work=Path('work');work.mkdir(exist_ok=True)
    for k in ('S','M','L','all'):
        a=Path('patterns') if k=='all' else Path('patterns',k);target=out if k=='all' else out/k;target.mkdir(exist_ok=True);mf=a/'pattern_manifest.json'
        if shutil.which('plush'):
            sim=[] if k=='all' else ['--sim',target/'sim_report.json']
            subprocess.run(['plush','check',mf,*sim,'--out',target/'check.json'],stdout=subprocess.DEVNULL,check=True)
            subprocess.run(['plush','render',mf,'--out-qa',work/(k+'_qa.png'),'--out-guide',work/(k+'_guide.png')],check=True)
        summary[k]=readback(a);print(k,summary[k])
    for name in ('model.glb','model_open.glb','model_inflated.glb'):
        if Path(name).exists():summary[name]=glbcheck(Path(name))
    (out/'readback.json').write_text(json.dumps(summary,indent=2))
