"""Rebuild GridDock without the cad CLI. MIT, 2026 Creative Guild Contributors."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import cadquery as cq
import numpy as np
import trimesh as tm
from griddock import PARAMS, build

# Index, name, physical centres on a 256 mm bed. Each plate needs one spool.
BEDS = [
    ('navy', [('A',128,128)]),
    ('apricot', [('B1',40,82),('B2',84,82),('B3',128,82),('B4',172,82),('B5',216,82),('G',128,174)]),
    ('linen', [('C',66,128),('E',128,128),('H',190,128)]),
    ('lagoon', [('D',77,128),('F',151,128),('I',205,128)])]
CONTENT = '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/xml"/></Types>'''
RELS = '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''


def three_mf(file, beds, parts):
    """Core 3MF + explicit Bambu/Orca plate membership. No machine-specific G-code."""
    sub=ET.SubElement
    model=ET.Element('model',unit='millimeter',xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
                     **{'xml:lang':'en-US','xmlns:BambuStudio':'http://schemas.bambulab.com/package/2021'})
    for key,val in [('Title','GridDock'),('Designer','Creative Guild Contributors'),('LicenseTerms','MIT'),('BambuStudio:3mfVersion','1')]:
        sub(model,'metadata',name=key).text=val
    objs=sub(model,'resources'); items=sub(model,'build'); config=ET.Element('config')
    def meta(node,key,value): sub(node,'metadata',key=key,value=str(value))
    plates=[]; idx=0
    for pid,(title,rows) in enumerate(beds):
        x0=307.2*(pid%2); y0=-307.2*(pid//2)
        plate=ET.Element('plate'); plates.append(plate)
        meta(plate,'plater_id',pid+1);meta(plate,'plater_name',title);meta(plate,'locked','false')
        occupied=[]
        for key,x,y in rows:
            idx+=1; oid=str(idx); name,m=parts[key]
            low,high=m.bounds+np.array([x,y,0]); assert min(low[:2])>=3 and max(high[:2])<=253
            for lo,hi in occupied: assert np.any((hi[:2]+3<=low[:2])|(high[:2]+3<=lo[:2])),name
            occupied.append((low,high))
            obj=sub(objs,'object',id=oid,type='model',name=name)
            mesh=sub(obj,'mesh'); vs=sub(mesh,'vertices'); fs=sub(mesh,'triangles')
            for vx,vy,vz in m.vertices: sub(vs,'vertex',x=f'{vx:.7f}',y=f'{vy:.7f}',z=f'{vz:.7f}')
            for i,j,k in m.faces: sub(fs,'triangle',v1=str(i),v2=str(j),v3=str(k))
            sub(items,'item',objectid=oid,transform=f'1 0 0 0 1 0 0 0 1 {x+x0} {y+y0} 0',printable='1')
            co=sub(config,'object',id=oid); meta(co,'name',name); meta(co,'extruder',1)
            cp=sub(co,'part',id=oid,subtype='normal_part'); meta(cp,'name',name)
            inst=sub(plate,'model_instance'); meta(inst,'object_id',oid); meta(inst,'instance_id',0); meta(inst,'identify_id',idx+100)
    config.extend(plates)
    with ZipFile(file,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
        z.writestr('[Content_Types].xml',CONTENT); z.writestr('_rels/.rels',RELS)
        for entry,node in [('3D/3dmodel.model',model),('Metadata/model_settings.config',config)]:
            with z.open(entry,'w') as stream: ET.ElementTree(node).write(stream,encoding='utf-8',xml_declaration=True)


def export(root,p):
    for folder in ['parts','plates']: (root/folder).mkdir(exist_ok=True,parents=True)
    (root/'params.json').write_text(json.dumps(p,indent=2)+'\n')
    assert p['lanes']==5, 'The bundled print layout is for five lanes.'
    group=cq.Assembly(name='GridDock'); scene=tm.Scene(); shells=[]; parts={}
    for name,spec in build(p).items():
        print(name,flush=True)
        code=name.split('_')[0]; solid=spec['shape'].val(); assert solid.isValid() and len(solid.Solids())==1
        rgb=bytes.fromhex(spec['color'][1:]); colour=cq.Color(*(v/255 for v in rgb))
        group.add(solid,name=name,color=colour)
        cq.exporters.export(solid,str(root/'parts'/f'{name}.step'))
        verts,faces=solid.tessellate(.01,.1)
        m=tm.Trimesh([v.toTuple() for v in verts],faces,process=True); assert m.is_volume
        # STL loses object boundaries. Separate successive contacting levels by 2 microns.
        layer=0 if code=='A' else 1 if code.startswith('B') else 3 if code in ('D','G') else 2
        shells.append(m.copy().apply_translation([0,0,.002*layer]))
        display=m.copy().apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0])).apply_scale(.001)
        display.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(
            name=name,baseColorFactor=[*rgb,255],roughnessFactor=.54,metallicFactor=0.0))
        scene.add_geometry(display,node_name=name,geom_name=name)
        m.apply_transform(tm.transformations.euler_matrix(*np.radians(spec.get('print_rotate',[0,0,0]))))
        m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]])
        m.export(root/'parts'/f'{name}.stl'); parts[code]=(name,m)
    group.export(str(root/'assembly.step'))
    scene.export(root/'assembly.glb');tm.util.concatenate(shells).export(root/'assembly.stl')
    assert tm.load_mesh(root/'assembly.stl').is_volume
    for i,bed in enumerate(BEDS): three_mf(root/'plates'/f'{i+1:02}_{bed[0]}.3mf',[bed],parts)
    three_mf(root/'parts.3mf',BEDS,parts)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('build'))
    parser.add_argument('--set',action='append',default=[],metavar='KEY=VALUE')
    args=parser.parse_args(); params=PARAMS.copy()
    for override in args.set:
        key,value=override.split('=',1); params[key]=type(params[key])(value)
    export(args.out,params)
