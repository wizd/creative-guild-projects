"""Pack the standard STLs on A1 beds. Pure Core 3MF per bed + Bambu plate map in parts.3mf."""
import sys,math,itertools,json,zipfile
import xml.etree.ElementTree as et
from pathlib import Path
import trimesh,numpy as np
root=Path(sys.argv[1]);(root/'plates').mkdir(exist_ok=True); (root/'checks').mkdir(exist_ok=True)
spec=[('PETG_A',[('frame_L',128,85),('splice',128,205)]),('PETG_B',[('frame_R',128,85),('leg_duct',128,202)]),
      ('PETG_baskets',[('basket_L',128,70),('basket_R',128,186)]),('PETG_carriers',[('carrier_L',128,72),('carrier_R',128,184)]),
      ('PETG_drives',[('screw_L',87,128),('screw_R',169,128)]),('TPU_95A',[('liner_L',68,86),('liner_R',116,86),('shoe_L',162,86),('shoe_R',211,86),('comb_L',58,161),('comb_C',128,161),('comb_R',198,161)])]
loads={n:trimesh.load(root/'parts'/(n+'.stl')) for _,row in spec for n,x,y in row}
assert set(loads)=={q.stem for q in (root/'parts').glob('*.stl')}
placements={}; meta=lambda tag,key,val:et.SubElement(tag,'metadata',key=key,value=str(val))
def package(path,beds,multi):
    doc=et.Element('model',xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',unit='millimeter',**{'xml:lang':'en-US'})
    et.SubElement(doc,'metadata',name='Title').text='BrickTidy Dock'
    if multi:
        doc.set('xmlns:BambuStudio','http://schemas.bambulab.com/package/2021');et.SubElement(doc,'metadata',name='BambuStudio:3mfVersion').text='1'
    res=et.SubElement(doc,'resources');build=et.SubElement(doc,'build'); config=et.Element('config');plates=[];idx=0
    cols=math.ceil(math.sqrt(len(beds)));mat='1 0 0 0 1 0 0 0 1 '
    for k,(label,row) in enumerate(beds):
        pl=et.Element('plate');plates.append(pl);meta(pl,'plater_id',k+1);meta(pl,'plater_name',label);meta(pl,'locked','false'); bounds=[]
        for name,x,y in row:
            m=loads[name]; idx+=1;id=str(idx);dx=x-m.bounds[:,0].mean();dy=y-m.bounds[:,1].mean();dz=-m.bounds[0,2]
            low,high=m.bounds[:,:2]+(dx,dy);assert min(low)>7 and max(high)<249 and m.extents[2]<=256
            for l,h in bounds: assert np.any((l-high>=5)|(low-h>=5))
            bounds.append((low,high));ox=k%cols*307.2;oy=-(k//cols)*307.2
            obj=et.SubElement(res,'object',id=id,name=name,type='model'); mesh=et.SubElement(obj,'mesh');vs=et.SubElement(mesh,'vertices');ts=et.SubElement(mesh,'triangles')
            for v in m.vertices.tolist(): et.SubElement(vs,'vertex',x='%.9g'%v[0],y='%.9g'%v[1],z='%.9g'%v[2])
            for i,j,l in m.faces.tolist():et.SubElement(ts,'triangle',v1=str(i),v2=str(j),v3=str(l))
            et.SubElement(build,'item',objectid=id,transform=mat+'%.9g %.9g %.9g'%(dx+ox,dy+oy,dz),printable='1')
            info=et.SubElement(config,'object',id=id);meta(info,'name',name);meta(info,'extruder',1)
            part=et.SubElement(info,'part',id=id,subtype='normal_part');meta(part,'name',name);meta(part,'matrix','1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1')
            inst=et.SubElement(pl,'model_instance');meta(inst,'object_id',id);meta(inst,'instance_id',0);meta(inst,'identify_id',idx+50)
            if multi:placements[name]={'plate':k+1,'local_aabb_xy':[low.tolist(),high.tolist()],'z':m.extents[2]}
    config.extend(plates)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as f:
        f.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/xml"/></Types>')
        f.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        f.writestr('3D/3dmodel.model',et.tostring(doc,encoding='utf-8',xml_declaration=True))
        if multi:f.writestr('Metadata/model_settings.config',et.tostring(config,encoding='utf-8',xml_declaration=True))
    del doc,res,mesh,ts,vs,obj
    reread=trimesh.load(path,force='scene'); assert len(reread.geometry)==idx and all(g.is_volume for g in reread.geometry.values())
    if not multi: assert min(reread.bounds[0])>=-0.0001 and max(reread.bounds[1])<256
    print(path,len(reread.geometry))
for i,bed in enumerate(spec): package(root/'plates'/('%02d_%s.3mf'%(i+1,bed[0])),[bed],False)
package(root/'parts.3mf',spec,True)
(root/'checks'/'plates.json').write_text(json.dumps(placements,indent=2))
