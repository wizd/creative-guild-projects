# SPDX-License-Identifier: MIT
# Called by quadmic.py after the assembly passes topology checks.
import struct,zipfile,re,io
from collections import defaultdict
from xml.sax.saxutils import escape
from mathutils.bvhtree import BVHTree
from collections import Counter
from itertools import chain
P=out/'print'; (P/'parts').mkdir(exist_ok=True); (P/'plates').mkdir(exist_ok=True)
sets=defaultdict(list)
for o in objs:
    if o['plate']:sets[o['plate']].append(o.name)
    else:sets['R_envelopes'].append(o.name)
sets['L_options']=list(option_data);raw.update(option_data)
ct='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rel='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
def stl(path,meshes):
    with path.open('wb') as f:
        f.write(b'QuadMic R1 | MIT | mm'.ljust(80,b'\0'));f.write(struct.pack('<I',sum(len(ts) for vs,ts in meshes)))
        for vs,ts in meshes:
            for i,j,k in ts:
                a,b,c=vs[i],vs[j],vs[k];norm=(b-a).cross(c-a).normalized();f.write(struct.pack('<12fH',*norm,*a,*b,*c,0))
def fmt(x):return f'{x:.8f}'.rstrip('0').rstrip('.') if x else '0'
def emit(plate,batch):
    header='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">QuadMic / '+plate+'</metadata><resources>'
    xml=[header];build=[];meshes=[]
    for objid,(name,vs,ts,x,y) in enumerate(batch,1):
        xml.append(f'<object id="{objid}" type="model" name="{escape(name)}"><mesh><vertices>');xml.extend(f'<vertex x="{fmt(a)}" y="{fmt(b)}" z="{fmt(c)}"/>' for a,b,c in vs);xml.append('</vertices><triangles>');xml.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in ts);xml.append('</triangles></mesh></object>')
        build.append(f'<item objectid="{objid}" transform="1 0 0 0 1 0 0 0 1 {x:.6f} {y:.6f} 0"/>');meshes.append(([v+V((x,y,0)) for v in vs],ts))
        slug=re.sub('[^A-Za-z0-9.-]+','_',name);stl(P/'parts'/(slug+'.stl'),[(vs,ts)])
        writer.writerow([plate,objid,name,slug+'.stl',round(x,4),round(y,4),len(ts)])
    xml+=['</resources><build>',*build,'</build></model>'];stl(P/'plates'/(plate+'.stl'),meshes)
    with zipfile.ZipFile(P/'plates'/(plate+'.3mf'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for path,data in [('[Content_Types].xml',ct),('_rels/.rels',rel),('3D/3dmodel.model',''.join(xml))]:z.writestr(path,data)
with (P/'index.csv').open('w') as file:
    writer=csv.writer(file);writer.writerow(['plate','id','part','single_stl','x_mm','y_mm','triangles'])
    for key,names in sorted(sets.items()):
        todo=[]
        for name in names:
            vs,ts=raw[name];k=name[:3];R=Mat.Identity(3)
            if k in ['Y01','I07','I13','I17','I06','V01','V02']:R=Mat.Rotation(pi/2,3,'X')
            if k in ['Y02','Y03','Y05']:R=Mat.Rotation(pi/2 if ' L ' in name else -pi/2,3,'Y')
            vs=[R@V(v) for v in vs];low=V(tuple(map(min,zip(*vs))));vs=[p-low for p in vs];w,h,high=map(max,zip(*vs));todo.append((name,vs,ts,w,h))
        x=y=8;line=0;batch=[];page=1
        for name,vs,ts,w,h in sorted(todo,key=lambda row:-row[-1]):
            if x+w>212:x=8;y+=line+5;line=0
            if y+h>212:
                emit(key+'_'+str(page),batch);batch=[];x=y=8;line=0;page+=1
            assert x+w<213 and y+h<213
            batch.append((name,vs,ts,x,y));x+=w+5;line=max(line,h)
        emit(key+'_'+str(page),batch)
print('Fabrication index:',len(raw),'meshes')
