# MIT | Creative Guild Contributors 2026. Python 3 standard library. Units mm.
from pathlib import Path
import struct,zipfile,json,math,csv,collections,xml.etree.ElementTree as ET
out=Path(__file__).resolve().parents[1];work=out.parent/'work';geo=json.loads((work/'prints.json').read_text());stats=json.loads((work/'record.json').read_text())
plates=[{'Deck':(22,12),'Keel':(24,114)}, {'Bridge_L':(12,10),'Bridge_R':(88,10),'Flywheel':(166,10),'Bay_cover':(166,90),'Reveal':(11,156),'Crown':(165,119),'Thrust_L':(202,118),'Thrust_R':(222,118),'Stop':(202,136),'Finger_roll':(223,137)}]
vanes=sorted(k for k in geo if k.startswith('Vane'))
for i in range(2):plates.append({v:(16+38*(k%5),15+104*(k//5)) for k,v in enumerate(vanes[9*i:9*i+9])})
assert len(geo)==sum(map(len,plates))==30 and set(geo)==set().union(*plates)
for plate,bed in zip(plates,[220,256,220,220]):
    boxes=[]
    for n,(x,y) in plate.items():
        w,h,z=geo[n][2];assert x+w<=bed and y+h<=bed
        for a,b,c,d in boxes:assert x>c+2 or y>d+2 or x+w+2<a or y+h+2<b
        boxes.append((x,y,x+w,y+h))
def sub(a,b):return [x-y for x,y in zip(a,b)]
def cross(a,b):return [a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3)]
def verify(V,F):
    edges=collections.Counter();vol=0;neigh=collections.defaultdict(set);areas=[]
    for i,j,k in F:
        a,b,c=V[i],V[j],V[k];n=cross(sub(b,a),sub(c,a));areas.append(math.hypot(*n)/2);vol+=sum(x*y for x,y in zip(n,a))/6
        for p,q in [(i,j),(j,k),(k,i)]:edges[p,q]+=1;neigh[p].add(q)
    assert min(areas)>.0001 and vol>0 and len(set(map(tuple,V)))==len(V) and min(p[2] for p in V)==0
    assert all(cnt==1 and edges[q,p]==1 for (p,q),cnt in edges.items())
    seen=set();todo=[0]
    while todo:
        p=todo.pop()
        if p not in seen:seen.add(p);todo.extend(neigh[p]-seen)
    assert len(seen)==len(V);return vol
summary=[]
for name,(V,F,dims) in geo.items():
    path=out/'STL'/(name+'.stl');st=struct.Struct('<12fH')
    with path.open('wb') as f:
        f.write(struct.pack('<80sI',('HelixWave / mm / '+name).encode(),len(F)))
        for i,j,k in F:
            a,b,c=V[i],V[j],V[k];n=cross(sub(b,a),sub(c,a));mag=math.hypot(*n);f.write(st.pack(*[x/mag for x in n],*a,*b,*c,0))
    buf=path.read_bytes();assert len(buf)==84+50*len(F);ids={};tri=[]
    for data in st.iter_unpack(buf[84:]):tri.append(tuple(ids.setdefault(data[i:i+3],len(ids)) for i in (3,6,9)))
    vol=verify(list(ids),tri);vol2=verify(V,F);assert abs(vol-vol2)<.05
    summary.append([name,next(i+1 for i,p in enumerate(plates) if name in p),*[round(v,3) for v in dims],len(V),len(F),round(vol,3),0,0,1,next(t[-1] for t in stats if t[0]==name)])
with (out/'parts.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['name','plate','X_mm','Y_mm','Z_mm','vertices','triangles','solid_mm3','boundary_edges','nonmanifold_edges','shells','finish']);w.writerows(summary)
ct='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rel='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
def save(path,layout):
    objects=[];build=[]
    for oid,(name,(x,y)) in enumerate(layout.items(),1):
        V,F,_=geo[name];v=''.join(f'<vertex x="{a}" y="{b}" z="{c}"/>' for a,b,c in V);t=''.join(f'<triangle v1="{i}" v2="{j}" v3="{k}"/>' for i,j,k in F);objects.append(f'<object id="{oid}" type="model" name="{name}"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>');build.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')
    text=f'<model unit="millimeter" xml:lang="en-US" xmlns="{ns}"><metadata name="Title">HelixWave</metadata><metadata name="Designer">Creative Guild Contributors</metadata><resources>'+''.join(objects)+'</resources><build>'+''.join(build)+'</build></model>'
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rel);z.writestr('3D/3dmodel.model',text)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        m=ET.fromstring(z.read('3D/3dmodel.model'));assert len(m.find('{*}build'))==len(layout)
        for obj,it in zip(m.find('{*}resources'),m.find('{*}build')):
            name=obj.get('name');assert it.get('objectid')==obj.get('id') and list(map(float,it.get('transform').split()[9:]))==[*layout[name],0]
            mesh=obj.find('{*}mesh');V=[[float(v.get(c)) for c in 'xyz'] for v in mesh[0]];F=[[int(v.get(c)) for c in ['v1','v2','v3']] for v in mesh[1]];assert [V,F]==geo[name][:2]
    print(path.name,len(layout))
for i,p in enumerate(plates):save(out/'plates'/(['01_Plinth','02_Structure','03_Warm_01-09','04_Cool_10-18'][i]+'.3mf'),p)
save(out/'model.3mf',{n:(x+256*(i%2),y+256*(i//2)) for i,p in enumerate(plates) for n,(x,y) in p.items()})
print('Verified',len(summary),'parts',sum(t[6] for t in summary),'triangles',sum(t[7] for t in summary),'mm3')
