"""CamRing 104 • MIT • Copyright 2026 Creative Guild Contributors.
Run with scene.blend open. Exports model and four independent 256 mm print plates.
"""
import bpy,struct,math,sys,json,csv,zipfile,itertools,bmesh
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import xml.etree.ElementTree as ET
from collections import Counter,defaultdict
base=Path(__file__).resolve().parents[1];dest=base/'print';dest.mkdir(exist_ok=True);single=dest/'parts';single.mkdir(exist_ok=True);out=base/'checks';out.mkdir(exist_ok=True)
obs=sorted([o for o in bpy.context.scene.objects if o.type=='MESH' and o.name!='Sweep'],key=lambda a:a.name);pieces=[o for o in obs if o.get('plate')]
assert len(pieces)==9
bpy.ops.object.select_all(action='DESELECT')
for o in obs:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(base/'model.glb'),export_format='GLB',use_selection=True,export_animations=False,export_cameras=False,export_lights=False,export_texcoords=False,export_apply=True,export_yup=True,export_extras=True)
with open(base/'model.glb','rb') as f:
    magic,v,sz,n,kind=struct.unpack('<4s4I',f.read(20));g=json.loads(f.read(n));assert magic==b'glTF' and v==2 and sz==(base/'model.glb').stat().st_size
    tri=sum(g['accessors'][p['indices']]['count']//3 for o in g['meshes'] for p in o['primitives']);print('GLB',sz,len(g['meshes']),tri,len(g['materials']));assert tri==sum(len(o.data.polygons) for o in obs)
with open(out/'inventory.csv','w',encoding='utf-8-sig') as f:
    writer=csv.writer(f);writer.writerow(['name','collection','plate','X_mm','Y_mm','Z_mm','triangles','material','volume_cm3'])
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data);vol=bm.calc_volume(signed=True)*1e6;bm.free();writer.writerow([o.name,o.users_collection[0].name,o.get('plate','-'),*[round(v*1000,3) for v in o.dimensions],len(o.data.polygons),'/'.join(m.name for m in o.data.materials),round(vol,4)])
# Rotation only, orient bearing surfaces parallel to the print bed. Coordinates baked into each mesh.
layout={'A':(128,128,lambda x,y,z:(x,-z,y)), 'B':(77,128,lambda x,y,z:(x,-z,y)), 'C':(179,128,lambda x,y,z:(x,-z,y)), 'D':(92,178,lambda x,y,z:(x,y,z)), 'E':(166,178,lambda x,y,z:(x,-y,-z)), 'F':(78,101,lambda x,y,z:(x,z,-y)), 'G':(175,101,lambda x,y,z:(x,-z,y)), 'T01':(128,112,lambda x,y,z:(x,y,z)), 'T02':(128,144,lambda x,y,z:(x,y,z))}
plates=defaultdict(list)
def f32(v):return struct.unpack('<3f',struct.pack('<3f',*v))
for o in pieces:
    x,y,r=layout[o.name[:3] if o.name.startswith('T') else o.name[0]];vs=[r(*(v.co*1000)) for v in o.data.vertices];low=[min(c) for c in zip(*vs)];high=[max(c) for c in zip(*vs)];vs=[f32((u+x-(low[0]+high[0])/2,v+y-(low[1]+high[1])/2,w-low[2])) for u,v,w in vs];fs=[tuple(p.vertices) for p in o.data.polygons];plates[o['plate']].append((o.name,vs,fs))
def stl(path,items):
    with path.open('wb') as f:
        f.write(b'CamRing Rig 104 | MIT | mm'.ljust(80,b' '));f.write(struct.pack('<I',sum(len(fs) for _,_,fs in items)))
        for _,vs,fs in items:
            for a,b,c in fs:
                p,q,r=map(Vector,(vs[a],vs[b],vs[c]));f.write(struct.pack('<12fH',*(q-p).cross(r-p).normalized(),*p,*q,*r,0))
def mf(path,items):
    model=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'})
    for key,value in [('Title','CamRing Rig '+path.stem),('Designer','Creative Guild Contributors'),('LicenseTerms','MIT')]:ET.SubElement(model,'metadata',name=key).text=value
    res=ET.SubElement(model,'resources');build=ET.SubElement(model,'build')
    for i,(name,vs,fs) in enumerate(items,1):
        obj=ET.SubElement(res,'object',id=str(i),type='model',name=name);me=ET.SubElement(obj,'mesh');verts=ET.SubElement(me,'vertices');tris=ET.SubElement(me,'triangles')
        for v in vs:ET.SubElement(verts,'vertex',dict(zip('xyz',map(lambda x:format(x,'.9g'),v))))
        for a,b,c in fs:ET.SubElement(tris,'triangle',v1=str(a),v2=str(b),v3=str(c))
        ET.SubElement(build,'item',objectid=str(i))
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>');z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='UTF-8',xml_declaration=True))
def readstl(path):
    raw=path.read_bytes();n=struct.unpack_from('<I',raw,80)[0];assert len(raw)==84+50*n;return [tuple(t[3:12]) for t in struct.iter_unpack('<12fH',raw[84:])]
def check(name,vs,fs):
    assert len(vs)==len(set(vs));directed=Counter((a,b) for f in fs for a,b in zip(f,f[1:]+f[:1]));bad=sum(1 for (a,b),n in directed.items() if n!=1 or directed[b,a]!=1)
    b=bmesh.new();verts=[b.verts.new(v) for v in vs]
    for f in fs:b.faces.new(tuple(verts[i] for i in f))
    b.normal_update();badverts=sum(not v.is_manifold for v in verts);volume=b.calc_volume(signed=True);area=min(f.calc_area() for f in b.faces);b.free();tree=BVHTree.FromPolygons(vs,fs,all_triangles=True);intr=sum(1 for i,j in tree.overlap(tree) if i<j and set(fs[i]).isdisjoint(fs[j]));dims=[round(max(t)-min(t),4) for t in zip(*vs)];assert min(v[2] for v in vs)==0
    print(name,dims,len(fs),bad,badverts,intr,round(volume/1000,2));assert bad==badverts==intr==0 and area>0 and volume>0
    return [name,*dims,len(fs),round(volume/1000,4),bad,badverts,intr,round(area,8)]
rows=[]
for key,items in sorted(plates.items()):
    stem='P'+key+'_'+{'01':'Chassis','02':'Grips','03':'Modules','04':'TPU'}[key];stl(dest/(stem+'.stl'),items);mf(dest/(stem+'.3mf'),items)
    for item in items:stl(single/(item[0]+'.stl'),[item])
    with zipfile.ZipFile(dest/(stem+'.3mf')) as z:
        assert not z.testzip();doc=ET.fromstring(z.read('3D/3dmodel.model'));assert doc.get('unit')=='millimeter';rebuilt=[];boxes=[]
        for ob in doc.findall('.//{*}object'):
            name=ob.get('name');vs=[f32(tuple(float(v.get(k)) for k in 'xyz')) for v in ob.findall('.//{*}vertex')];fs=[tuple(int(f.get(k)) for k in ('v1','v2','v3')) for f in ob.findall('.//{*}triangle')];rows.append([key]+check(name,vs,fs));tris=[vs[a]+vs[b]+vs[c] for a,b,c in fs];assert readstl(single/(name+'.stl'))==tris;rebuilt.extend(tris);box=[(min(c),max(c)) for c in list(zip(*vs))[:2]];assert all(0<l<h<256 for l,h in box);boxes.append(box)
        for a,b in itertools.combinations(boxes,2):assert any(min(r,t)+5<max(l,s) for (l,r),(s,t) in zip(a,b))
        assert rebuilt==readstl(dest/(stem+'.stl')) and len(doc.findall('.//{*}item'))==len(items)
with open(out/'mesh.csv','w') as f:
    w=csv.writer(f);w.writerow(['plate','part','bed_x_mm','bed_y_mm','height_mm','triangles','solid_cm3','bad_directed_edges','nonmanifold_vertices','nonadjacent_BVH_crossings','min_area_mm2']);w.writerows(rows)
print('Verified',len(rows),'parts,',sum(r[5] for r in rows),'facets')
