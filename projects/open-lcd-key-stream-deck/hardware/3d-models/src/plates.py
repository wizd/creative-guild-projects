# SPDX-License-Identifier: MIT
"""Create neutral independent plates, a one-bed layout and a five-bed 3MF with plate assignments."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import io,sys,json
import xml.etree.ElementTree as ET
import numpy as np
import trimesh as tm

GROUPS=[('01_ivory',{'hood':(128,128)}),('02_ink',{'tray':(128,93),'bezel':(128,182)}),
        ('03_optics',{'lens_'+str(i+1):(94+34*(i%3),111+34*(i//3)) for i in range(6)}),
        ('04_coral',{'page_L':(107,128),'page_R':(149,128)}),
        ('05_grip',{'foot_'+str(i+1):(114+28*(i%2),114+28*(i//2)) for i in range(4)})]
ALL={'hood':(83,37),'tray':(83,120),'bezel':(83,207),'page_L':(180,222),'page_R':(218,222),
     **{'lens_'+str(i+1):(179+36*(i%2),38+36*(i//2)) for i in range(6)},
     **{'foot_'+str(i+1):(179+36*(i%2),155+29*(i//2)) for i in range(4)}}


def metadata(parent,k,v):ET.SubElement(parent,'metadata',key=k,value=str(v))


def write(path,groups,meshes,multi=False):
    scene=tm.Scene(); cfg=ET.Element('config'); pos={};index=0
    for j,(title,layout) in enumerate(groups):
        displace=np.array([j%3*307.2,-(j//3)*307.2,0.])
        used=[]
        for name,(x,y) in layout.items():
            m=meshes[name].copy();m.apply_translation([x-m.bounds[:,0].mean(),y-m.bounds[:,1].mean(),-m.bounds[0,2]])
            a,b=m.bounds
            assert np.all(a[:2]>=5) and np.all(b[:2]<=251) and abs(a[2])<.001 and b[2]<256
            for u,v in used:assert ((v[:2]+5<=a[:2])|(b[:2]+5<=u[:2])).any()
            used.append((a,b));index+=1
            pos[name]=(j+1,displace,m.bounds.copy(),index)
            m.apply_translation(displace);scene.add_geometry(m,node_name=name,geom_name=name)
            obj=ET.SubElement(cfg,'object',id=str(index));metadata(obj,'name',name);metadata(obj,'extruder',1)
            pt=ET.SubElement(obj,'part',id=str(index),subtype='normal_part');metadata(pt,'name',name)
            ET.SubElement(pt,'mesh_stat',face_count=str(len(m.faces)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
    for j,(title,layout) in enumerate(groups):
        plate=ET.SubElement(cfg,'plate');metadata(plate,'plater_id',j+1);metadata(plate,'plater_name',title);metadata(plate,'locked','false')
        for name in layout:
            inst=ET.SubElement(plate,'model_instance');metadata(inst,'object_id',pos[name][3]);metadata(inst,'instance_id',0);metadata(inst,'identify_id',pos[name][3]+100)
    raw=io.BytesIO(scene.export(file_type='3mf'))
    with ZipFile(raw) as data,ZipFile(path,'w',ZIP_DEFLATED) as out:
        for k in data.namelist():
            v=data.read(k)
            if k.endswith('.model'):
                tree=ET.fromstring(v);objs=tree.findall('{*}resources/{*}object')
                assert all(int(o.get('id'))==pos[o.get('name')][3] for o in objs)
                if multi:
                    key=b'<resources>';v=v.replace(key,b'<metadata name="Title">StreamKey LCD - 5 plates</metadata><metadata name="Designer">Creative Guild Contributors</metadata>'+key)
            if k=='[Content_Types].xml' and multi:
                v=v.replace(b'</Types>',b'<Default Extension="config" ContentType="text/xml"/></Types>')
            out.writestr(k,v)
        if multi:out.writestr('Metadata/model_settings.config',ET.tostring(cfg,encoding='utf-8',xml_declaration=True))
    loaded=tm.load_scene(path)
    assert len(loaded.geometry)==len(pos)
    for name,m in loaded.geometry.items():
        _,delta,bounds,_=pos[name]
        assert np.allclose(m.bounds-delta,bounds,atol=.001) and m.is_volume
        assert abs(m.volume/meshes[name].volume-1)<.0001
    print(path,len(pos),'volumes checked')
    return {name:dict(plate=j,origin_mm=origin.tolist(),bounds_on_plate_mm=bounds.round(4).tolist(),id=idx) for name,(j,origin,bounds,idx) in pos.items()}


def main(root):
    meshes={f.stem:tm.load_mesh(f) for f in (root/'parts').glob('*.stl')}
    assert set(meshes)==set(ALL) and len(meshes)==15
    assert all(m.is_volume and m.body_count==1 and abs(m.bounds[0,2])<.001 for m in meshes.values())
    (root/'plates').mkdir(exist_ok=True)
    for name,layout in GROUPS:write(root/'plates'/(name+'.3mf'),[(name,layout)],meshes)
    write(root/'plates'/'all_one_bed.3mf',[('all',ALL)],meshes)
    manifest=write(root/'parts.3mf',GROUPS,meshes,True)
    (root/'plates'/'layout.json').write_text(json.dumps(manifest,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]))
