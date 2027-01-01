# MIT · mm native binary STL & 3MF Core. Executed by build.py.
import struct,zipfile,numpy as np,xml.etree.ElementTree as ET
from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
P=OUT/'print';trays=defaultdict(list);audit=[]
def assess(v,f):
    edges=Counter((a,b) for tri in f for a,b in zip(tri,tri[1:]+tri[:1]))
    bad=sum(1 for e,n in edges.items() if n!=1 or edges[e[::-1]]!=1)
    bvh=BVHTree.FromPolygons(v,f,all_triangles=True)
    cross=[(a,b) for a,b in bvh.overlap(bvh) if a<b and set(f[a]).isdisjoint(f[b])]
    a,b,c=np.array(v,dtype=float)[f].transpose(1,0,2);normals=np.cross(b-a,c-a);areas=np.linalg.norm(normals,axis=1);vol=(np.sum(a*normals)/6)
    return bad,len(cross),np.min(areas)/2,vol,normals/areas[:,None]
def write_stl(path,parts):
    data=bytearray(b'VinylSpin Clean / MIT / mm'.ljust(80,b' '));data+=struct.pack('<I',sum(len(f) for n,v,f,nor in parts))
    for n,v,f,nor in parts:
        for tri,normal in zip(f,nor):data+=struct.pack('<12fH',*normal,*v[tri[0]],*v[tri[1]],*v[tri[2]],0)
    path.write_bytes(data)
def read_stl(path):
    data=path.read_bytes();cnt=struct.unpack_from('<I',data,80)[0];assert len(data)==84+cnt*50
    ids={};faces=[]
    for values in struct.iter_unpack('<12fH',data[84:]):
        faces.append(tuple(ids.setdefault(values[j:j+3],len(ids)) for j in (3,6,9)))
    return list(ids),faces
def pack(path,parts):
    body=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">VinylSpin Clean</metadata><resources>'];items=[]
    for k,(name,v,f,nor) in enumerate(parts,1):
        body.append(f'<object id="{k}" name="{name}" type="model"><mesh><vertices>');items.append(f'<item objectid="{k}"/>')
        body.extend(f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>' for x,y,z in v);body.append('</vertices><triangles>')
        body.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in f);body.append('</triangles></mesh></object>')
    body+=['</resources><build>',*items,'</build></model>']
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as file:
        file.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        file.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        file.writestr('3D/3dmodel.model',''.join(body))
    with zipfile.ZipFile(path) as file:
        assert not file.testzip();root=ET.fromstring(file.read('3D/3dmodel.model'));assert len(root[-1])==len(parts)
        for element,(name,v,f,_) in zip(root[-2],parts):
            reloaded=np.array([[float(vertex.get(c)) for c in 'xyz'] for vertex in element[0][0]],dtype='f');assert np.array_equal(reloaded,v)
            assert [tuple(map(int,tri.attrib.values())) for tri in element[0][1]]==f
for name,plate,v,f,m in pieces:
    v=np.array(v,dtype='f');v-=v.min(axis=0)
    if np.ptp(v[:,1])>np.ptp(v[:,0]):v=v[:,[1,0,2]];v[:,1]*=-1;v-=v.min(axis=0)
    trays[plate].append((name,v,f,m))
whole=[];dy=0;tot=0
for plate,parts in sorted(trays.items()):
    width={'01':352,'07':280,'04':320}.get(plate[:2],255);x=y=5;row=0;layout=[];right=0
    for name,v,f,m in sorted(parts,key=lambda p:-max(p[1][:,1])):
        w,h,z=v.max(axis=0);assert w<=width-10
        if x+w>width-4.98:x=5;y+=row+5;row=0
        folder=P/plate;folder.mkdir(exist_ok=True)
        file=folder/(name+'.stl');write_stl(file,[(name,v,f,assess(v.tolist(),f)[-1])]);verts,faces=read_stl(file)
        bad,ix,amin,vol,norms=assess(verts,faces);assert bad==ix==0 and amin>1e-7 and vol>0,(name,bad,ix,amin,vol)
        audit.append([name,plate,m,*[round(float(k),4) for k in (w,h,z)],len(verts),len(faces),bad,ix,round(float(amin),7),round(float(vol)*.001,4)])
        v+=(x,y,0);layout.append((name,v,f,norms));right=max(right,x+w);x+=w+5;row=max(row,h)
    print(plate,len(layout),float(right+5),float(y+row+5));write_stl(P/(plate+'.stl'),layout);pack(P/(plate+'.3mf'),layout)
    vs,fs=read_stl(P/(plate+'.stl'));b,i,a,v,_=assess(vs,fs);assert b==i==0 and a>0 and v>0;tot+=v
    whole.extend((n,v+np.array([0,dy,0],dtype='f'),f,no) for n,v,f,no in layout);dy+=y+row+20
pack(OUT/'model.3mf',whole);print('Solid cc',tot*.001,'parts',len(audit))
with (OUT/'checks'/'print.csv').open('w',newline='') as stream:
    t=csv.writer(stream);t.writerow('part,plate,finish,X_mm,Y_mm,Z_mm,vertices,triangles,bad_directed_edges,nonadjacent_BVH_hits,min_area_mm2,solid_cm3'.split(','));t.writerows(audit)
