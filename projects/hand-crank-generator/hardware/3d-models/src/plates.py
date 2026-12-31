"""cadpython src/plates.py BUILD OUTPUT. 3MF Core base materials and Bambu plate/filament metadata."""
import sys, json, math, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import trimesh as tm
import numpy as np
root,out=map(Path,sys.argv[1:3]); (out/'plates').mkdir(exist_ok=True)
parts=json.loads((root/'result.json').read_text())['parts']
colors=list(dict.fromkeys(x['color'] for x in parts.values()))
# Use one spool per support plate. The last plate can use four PLA spools.
beds=[('01_front',{'front':(128,128)}),('02_rear',{'rear':(128,128)}),
      ('03_navy',{'plinth':(128,59),'deck':(48,138),'crank':(128,131),'socket':(211,139),'drive_D':(37,186),'idler_pin':(68,186),'tie_1':(100,186),'tie_2':(128,186),'grip_pin':(157,186)}),
      ('04_gears',{'wheel':(68,88),'cluster':(188,88),'pinion':(46,178),'liner_130':(92,178),'lever':(153,178),'roller':(211,178)})]
assert sorted(sum([list(d) for _,d in beds],[]))==sorted(parts)
meshes={n:tm.load(root/v['stl']) for n,v in parts.items()}; T=ET.SubElement
for _,d in beds:
    checked=[]
    for name,(x,y) in d.items():
        mesh=meshes[name]; assert mesh.is_volume and abs(mesh.bounds[0,2])<.001
        w,h,z=mesh.extents; assert 5<x-w/2 and x+w/2<251 and 5<y-h/2 and y+h/2<251 and z<256
        for u,v,a,b in checked: assert abs(x-u)>(a+w)/2+4 or abs(y-v)>(b+h)/2+4
        checked.append((x,y,w,h))

def meta(el,k,v): T(el,'metadata',key=k,value=str(v))
def save(beds,path):
    used=[c for c in colors if any(parts[n]['color']==c for _,d in beds for n in d)]
    ids={}; geom=ET.Element('model',unit='millimeter',xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',attrib={'xml:lang':'en-US'})
    T(geom,'metadata',name='Title').text='Creative Guild 06 | Hand dynamo'; T(geom,'metadata',name='Application').text='Creative Guild | CadQuery'
    T(geom,'metadata',name='BambuStudio:3mfVersion').text='1'
    res=T(geom,'resources'); build=T(geom,'build'); mat=T(res,'basematerials',id='1'); config=ET.Element('config')
    for c in used: T(mat,'base',name='Clear PETG' if c==parts['front']['color'] else 'PLA '+c,displaycolor=c+'FF')
    for i,(title,d) in enumerate(beds):
        for n,(x,y) in d.items():
            idx=str(len(ids)+2); ids[n]=idx; slot=used.index(parts[n]['color']); mesh=meshes[n]
            obj=T(res,'object',id=idx,name=n,type='model',pid='1',pindex=str(slot)); shape=T(obj,'mesh'); verts=T(shape,'vertices'); faces=T(shape,'triangles')
            for v in mesh.vertices: T(verts,'vertex',x='%.7f'%v[0],y='%.7f'%v[1],z='%.7f'%v[2])
            for u,v,w in mesh.faces: T(faces,'triangle',v1=str(u),v2=str(v),v3=str(w))
            dx=x+(i%2)*307.2; dy=y-(i//2)*307.2
            T(build,'item',objectid=idx,transform='1 0 0 0 1 0 0 0 1 %.4f %.4f 0'%(dx,dy),printable='1')
            ob=T(config,'object',id=idx); meta(ob,'name',n); meta(ob,'extruder',slot+1); pt=T(ob,'part',id=idx,subtype='normal_part'); meta(pt,'name',n); meta(pt,'extruder',slot+1)
    for i,(title,d) in enumerate(beds):
        pl=T(config,'plate'); meta(pl,'plater_id',i+1); meta(pl,'plater_name',title); meta(pl,'locked','false')
        for n in d:
            inst=T(pl,'model_instance');meta(inst,'object_id',ids[n]);meta(inst,'instance_id',0);meta(inst,'identify_id',ids[n])
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/octet-stream"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        for xml,n in [(geom,'3D/3dmodel.model'),(config,'Metadata/model_settings.config')]: z.writestr(n,ET.tostring(xml,encoding='utf-8',xml_declaration=True))
        z.writestr('Metadata/project_settings.config',json.dumps(dict(filament_colour=used,filament_type=['PETG' if c==parts['front']['color'] else 'PLA' for c in used],filament_settings_id=['Generic '+('PETG' if c==parts['front']['color'] else 'PLA') for c in used],enable_prime_tower='0',printable_area=['0x0','256x0','256x256','0x256'],printable_height='256')))
    reloaded=tm.load(path,force='scene'); assert len(reloaded.geometry)==len(ids)
    assert all(q.is_volume for q in reloaded.geometry.values()); print(path,len(ids),used,reloaded.bounds.round(2).tolist())
save(beds,out/'parts.3mf')
for d in beds: save([d],out/'plates'/(d[0]+'.3mf'))
