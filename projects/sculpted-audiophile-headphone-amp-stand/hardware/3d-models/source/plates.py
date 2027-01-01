# SPDX-License-Identifier: MIT
# blender -b 01_parts.blend -P plates.py -- output/print
import bpy,sys,zipfile,struct,itertools,collections,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from xml.etree import ElementTree as ET
root=Path(sys.argv[-1]).resolve();root.mkdir(exist_ok=True,parents=True)
parts={o.name[:3]:o for o in bpy.context.scene.objects if o.type=='MESH'}
layout={'01_Hull_and_hooks':[('A01',110,83),('D01',87,173),('D02',133,173)],'02_Walnut':[('A02',110,80),('C01',110,173)],'03_Ribs':[('B01',72,110),('B02',148,110)],'04_TPU':[('C02',110,110)]}
content='''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'''
rels='''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''
ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';float32=lambda f:struct.unpack('<f',struct.pack('<f',f))[0]
def packed(data):return tuple(float32(x) for x in data)
def place(k,x0,y0):
    o=parts[k];v=[]
    for p in o.data.vertices:
        x,y,z=(round(a*1000,5) for a in o.matrix_world@p.co)
        v.append((x,-z,y) if k.startswith('C') else (x,z,-y) if k.startswith('D') else (x,y,z))
    x,y,z=zip(*v);dx=x0-(min(x)+max(x))/2;dy=y0-(min(y)+max(y))/2;dz=-min(z)
    v=[packed((a+dx,b+dy,c+dz)) for a,b,c in v];t=[tuple(p.vertices) for p in o.data.polygons];return v,t

def stl(path,items):
    with path.open('wb') as f:
        f.write(b'Creative Guild / Headphone Arch / 102 / MIT / mm'.ljust(80,b' '));f.write(struct.pack('<I',sum(len(t) for v,t in items)))
        for v,t in items:
            for a,b,c in t:
                n=(Vector(v[b])-Vector(v[a])).cross(Vector(v[c])-Vector(v[a])).normalized()
                f.write(struct.pack('<12fH',*n,*v[a],*v[b],*v[c],0))

def readstl(path):
    raw=path.read_bytes();count=struct.unpack_from('<I',raw,80)[0];assert len(raw)==84+50*count
    return [tuple(tuple(row[j:j+3]) for j in [3,6,9]) for row in struct.iter_unpack('<12fH',raw[84:])]

def verify(v,t):
    assert len(set(v))==len(v)
    edges=collections.Counter((a,b) for f in t for a,b in zip(f,f[1:]+f[:1]));assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    b=BVHTree.FromPolygons(v,t,all_triangles=True);hits=sum(i<j and not set(t[i]).intersection(t[j]) for i,j in b.overlap(b));assert not hits
    p=[Vector(q)-Vector(v[0]) for q in v];vol=sum(p[i].dot(p[j].cross(p[k])) for i,j,k in t)/6;assert vol>0
    x,y,z=zip(*v);assert min(z)==0 and min(x)>6 and min(y)>6 and max(x)<214 and max(y)<214 and max(z)<=220
    low=[min(x),min(y),0];high=[max(x),max(y),max(z)]
    return dict(tris=len(t),v=len(v),mm3=round(vol,2),min_xyz=low,max_xyz=high,nonmanifold=0,self_hits=hits)

report={}
for name,places in layout.items():
    folder=root/name;folder.mkdir(exist_ok=True);m=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':ns});ET.SubElement(m,'metadata',name='Title').text='Headphone Arch / '+name;res=ET.SubElement(m,'resources');build=ET.SubElement(m,'build');meshlist=[];alltris=[]
    for num,(k,x,y) in enumerate(places,1):
        v,t=place(k,x,y);meshlist.append((v,t));ob=ET.SubElement(res,'object',id=str(num),name=k,type='model');me=ET.SubElement(ob,'mesh');verts=ET.SubElement(me,'vertices');tris=ET.SubElement(me,'triangles')
        for a,b,c in v:ET.SubElement(verts,'vertex',x=f'{a:.9g}',y=f'{b:.9g}',z=f'{c:.9g}')
        for a,b,c in t:ET.SubElement(tris,'triangle',v1=str(a),v2=str(b),v3=str(c))
        ET.SubElement(build,'item',objectid=str(num));stl(folder/(k+'.stl'),[(v,t)])
    stl(root/(name+'.stl'),meshlist)
    path=root/(name+'.3mf')
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',content);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',ET.tostring(m,encoding='utf-8',xml_declaration=True))
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None;doc=ET.fromstring(z.read('3D/3dmodel.model'));assert doc.get('unit')=='millimeter';assert len(doc.findall('.//{*}item'))==len(places)
        detail={}
        for ob in doc.findall('.//{*}object'):
            k=ob.get('name');v=[packed(float(p.get(j)) for j in 'xyz') for p in ob.findall('.//{*}vertex')];t=[tuple(int(f.get(j)) for j in ('v1','v2','v3')) for f in ob.findall('.//{*}triangle')];detail[k]=verify(v,t)
            faces=[tuple(v[j] for j in f) for f in t];assert faces==readstl(folder/(k+'.stl'));alltris.extend(faces)
        for a,b in itertools.combinations(detail.values(),2):
            assert any(a['max_xyz'][j]+10<b['min_xyz'][j] or b['max_xyz'][j]+10<a['min_xyz'][j] for j in (0,1))
        assert alltris==readstl(root/(name+'.stl'));report[name]=detail;print(name,detail)
(root/'validation.json').write_text(json.dumps(report,indent=2))
