"""Pack a SwitchLab export. python src/pack.py OUTPUT. All bed coordinates are mm."""
import io, json, itertools, sys, zipfile
from pathlib import Path
from lxml import etree as ET
import numpy as np
import trimesh as tm
import cadquery as cq

PLATES=[('01_deck',{'deck':(128,128)}),
        ('02_flat',{'plinth':(128,83),'matrix':(87,194),'tester_plate':(187,194)}),
        ('03_docks',{'tester':(86,128),'caddy':(167,128)}),
        ('04_tools',{'hinge':(86,86),'stop':(152,84),'mx_arm':(67,139),'box_arm':(101,139),
                     'mx':(137,128),'box':(176,128),'pawl':(196,88),'collet':(137,167),'dial':(181,177)})]

def meta(parent,k,v):ET.SubElement(parent,'metadata',key=k,value=str(v))

def pack(out):
    out=Path(out);folder=out/'plates';folder.mkdir(exist_ok=True)
    settings=ET.Element('config'); master=tm.Scene(); report=[]; src=out/'parts'
    config=json.loads((out/'cad-check.json').read_text())['parts'];assembly=cq.Assembly(name='SwitchLab_9')
    for name,spec in config.items():
        color=[v/255 for v in bytes.fromhex(spec['color'][1:])]
        assembly.add(cq.importers.importStep(str(src/(name+'.step'))),name=name,color=cq.Color(*color))
    assembly.export(str(out/'assembly.step'))
    for i,(title,layout) in enumerate(PLATES):
        plate=ET.Element('plate');meta(plate,'plater_id',i+1);meta(plate,'plater_name',title);meta(plate,'locked','false')
        shift=np.array([i%2*307.2,-(i//2)*307.2,0]); scene=tm.Scene();bounds={}
        for name,(x,y) in layout.items():
            mesh=tm.load(src/(name+'.stl')); assert mesh.is_volume
            mesh.apply_translation([x-mesh.bounds[:,0].mean(),y-mesh.bounds[:,1].mean(),-mesh.bounds[0,2]])
            a,b=mesh.bounds; assert a[0]>=5 and a[1]>=5 and b[0]<=251 and b[1]<=251 and b[2]<=256
            bounds[name]=mesh.bounds.copy();scene.add_geometry(mesh,node_name=name,geom_name=name)
            world=np.eye(4);world[:3,3]=shift; master.add_geometry(mesh,node_name=name,geom_name=name,transform=world)
            idnum=str(len(master.geometry));obj=ET.SubElement(settings,'object',id=idnum);meta(obj,'name',name);meta(obj,'extruder',1)
            part=ET.SubElement(obj,'part',id=idnum,subtype='normal_part');meta(part,'name',name)
            inst=ET.SubElement(plate,'model_instance');meta(inst,'object_id',idnum);meta(inst,'instance_id',0);meta(inst,'identify_id',idnum)
        for u,v in itertools.combinations(bounds,2):
            a,b=bounds[u];c,d=bounds[v];assert np.maximum(a[:2]-d[:2],c[:2]-b[:2]).max()>=6,(u,v)
        settings.append(plate)
        f=folder/(title+'.3mf');scene.export(str(f)); check=tm.load(f)
        assert set(check.geometry)==set(layout) and all(m.is_volume for m in check.geometry.values())
        report.append({'plate':title,'offset':shift.tolist(),'bounds_mm':{n:a.round(4).tolist() for n,a in bounds.items()}})
    assert set(master.geometry)==set(config) and len(master.geometry)==sum(len(g) for _,g in PLATES)
    data=io.BytesIO(master.export(file_type='3mf')); dest=out/'parts.3mf'
    with zipfile.ZipFile(data) as z, zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as w:
        for filename in z.namelist():
            raw=z.read(filename)
            if filename=='3D/3dmodel.model':
                tree=ET.fromstring(raw)
                for obj in tree.findall('.//{*}object'):
                    assert list(master.geometry)[int(obj.get('id'))-1]==obj.get('name')
                raw=raw.replace(b'<resources>',b'<metadata name="Title">SwitchLab 9</metadata><resources>',1)
            if filename=='[Content_Types].xml':
                raw=raw.replace(b'</Types>',b'<Default Extension="config" ContentType="application/xml"/></Types>')
            w.writestr(filename,raw)
        w.writestr('Metadata/model_settings.config',ET.tostring(settings,xml_declaration=True,encoding='UTF-8',pretty_print=True))
    check=tm.load(dest);assert set(check.geometry)==set(master.geometry)
    for d in report:
        for n,b in d['bounds_mm'].items():
            mat,mesh=check.graph[n];actual=check.geometry[mesh].copy().apply_transform(mat)
            assert actual.is_volume and np.allclose(actual.bounds,np.asarray(b)+d['offset'],atol=.001)
    (folder/'layout.json').write_text(json.dumps(report,indent=2)+'\n')
    print('3MF reload OK, plates',len(PLATES),'unique parts',len(check.geometry))
if __name__=='__main__': pack(sys.argv[1])
