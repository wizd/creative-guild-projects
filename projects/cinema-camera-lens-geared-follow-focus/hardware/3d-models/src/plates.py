"""Create six named 256 mm beds, a 3MF project and six independent Core 3MFs."""
import json,sys,zipfile,itertools
from pathlib import Path
from lxml import etree as ET
import trimesh as tm
import numpy as np
root=Path(sys.argv[1]);out=Path(sys.argv[2]);(out/'plates').mkdir(parents=True,exist_ok=True)
names=list(json.loads((root/'result.json').read_text())['parts']);plates={
 '01_body':['arm','rail_clamp','carrier100'],
 '02_grip':['wheel','bezel','shoe_A','shoe_B'],
 '03_orange':['stator60','sun20','lock','index','stop_A'],
 '04_teal':['planet_1','planet_2','planet_3','planet_4','trim','stop_B'],
 '05_white':['dial'], '06_TPU':[k for k in names if k.startswith('tpu_')]}
assert sorted(itertools.chain(*plates.values()))==sorted(names)
E=ET.Element;add=ET.SubElement
core='http://schemas.microsoft.com/3dmanufacturing/core/2015/02';bb='http://schemas.bambulab.com/package/2021'
ct='''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/xml"/></Types>'''
rel='''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''
def meta(el,k,v):add(el,'metadata',key=k,value=str(v))
def xml(el):return ET.tostring(el,encoding='UTF-8',xml_declaration=True)
def project(file,data,multi):
    model=E('model',unit='millimeter',nsmap={None:core,'BambuStudio':bb});config=E('config');links=[]
    if multi:
        add(model,'metadata',name='Application').text='BambuStudio-01.09.07.52'
        add(model,'metadata',name='BambuStudio:3mfVersion').text='1'
    add(model,'metadata',name='Title').text='FollowFocus Gear 107'
    res=add(model,'resources');build=add(model,'build');idx=0;mapping=[]
    for j,(label,group) in enumerate(data.items()):
        col=j%3;row=j//3;plate=E('plate'); meta(plate,'plater_id',j+1);meta(plate,'plater_name',label);meta(plate,'locked','false');links.append(plate)
        rows=[];x=y=h=0
        for name in group:
            m=tm.load(root/'parts'/(name+'.stl'));w,d,_=m.extents
            if x+w>234:x=0;y+=h+10;h=0
            rows.append((name,m,x,y));x+=w+10;h=max(h,d)
        sx=(256-max(x+m.extents[0] for _,m,x,y in rows))/2;sy=(256-y-h)/2;assert min(sx,sy)>=8
        for name,m,x,y in rows:
            idx+=1; oid=str(idx);bid=str(100+idx); assert m.is_volume
            pos=np.array([x+sx,y+sy,0])-m.bounds[0];mapping.append((j+1,name,(m.bounds+pos).round(4).tolist()))
            pos+=np.array([307.2*col,-307.2*row,0]); item=add(res,'object',id=oid,type='model',name=name);mesh=add(item,'mesh');verts=add(mesh,'vertices');faces=add(mesh,'triangles')
            for a,b,c in m.vertices:add(verts,'vertex',x='%.8f'%a,y='%.8f'%b,z='%.8f'%c)
            for a,b,c in m.faces:add(faces,'triangle',v1=str(a),v2=str(b),v3=str(c))
            if multi:
                main=add(res,'object',id=bid,type='model',name=name);add(add(main,'components'),'component',objectid=oid)
                obj=add(config,'object',id=bid);meta(obj,'name',name);meta(obj,'extruder',1)
                sub=add(obj,'part',id=oid,subtype='normal_part');meta(sub,'name',name);meta(sub,'matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1');meta(sub,'source_file',name+'.stl')
                instance=add(plate,'model_instance');meta(instance,'object_id',bid);meta(instance,'instance_id',0);meta(instance,'identify_id',idx)
            add(build,'item',objectid=bid if multi else oid,transform='1 0 0 0 1 0 0 0 1 '+' '.join('%.8f'%v for v in pos),printable='1')
    for l in links:config.append(l)
    with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rel);z.writestr('3D/3dmodel.model',xml(model))
        if multi:z.writestr('Metadata/model_settings.config',xml(config))
    check=tm.load(file,force='scene'); assert len(check.graph.nodes_geometry)==idx
    for u,v in itertools.combinations(mapping,2):
        if u[0]==v[0]:assert any(np.array(u[2][0])[:2]>=np.array(v[2][1])[:2]+9.9) or any(np.array(v[2][0])[:2]>=np.array(u[2][1])[:2]+9.9)
    print(file,idx,check.bounds)
    return mapping
bounds=project(out/'parts.3mf',plates,True)
for label,group in plates.items():project(out/'plates'/(label+'.3mf'),{label:group},False)
(out/'plates'/'layout.json').write_text(json.dumps(bounds,indent=2))
