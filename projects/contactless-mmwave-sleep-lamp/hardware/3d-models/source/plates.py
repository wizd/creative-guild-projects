# SPDX-License-Identifier: MIT
# Run from the project parent with Python 3. Only the build placements change.
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZIP_DEFLATED
import math
root=Path('output')
out=root/'plates_256'
out.mkdir(exist_ok=True)
layouts={'A_body_PETG':{1:(76,76),2:(180,180),4:(200,56),6:(52,202)},'B_carrier_heat_PETG':{3:(128,128)},'C_diffuser_PLA':{5:(128,128)}}
path='3D/3dmodel.model'
ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',ns)
with ZipFile(root/'model.3mf') as source:
    xml=ET.fromstring(source.read(path));docs={int(o.get('id')):o for o in xml.find('{*}resources')}
    assert sorted(i for layout in layouts.values() for i in layout)==sorted(docs)
    for title,layout in layouts.items():
        target=ET.Element(xml.tag,xml.attrib);ET.SubElement(target,'{'+ns+'}metadata',name='Title').text='SleepHalo / 256 mm / '+title
        for node in xml.findall('{*}metadata'):
            if node.get('name')!='Title':target.append(node)
        parts=ET.SubElement(target,'{'+ns+'}resources');build=ET.SubElement(target,'{'+ns+'}build');circles=[]
        for i,(x,y) in layout.items():
            parts.append(docs[i]);ET.SubElement(build,'{'+ns+'}item',objectid=str(i),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
            vertices=docs[i].findall('.//{*}vertex');r=max(math.hypot(float(v.get('x')),float(v.get('y'))) for v in vertices)
            assert min(x,y,256-x,256-y)-r>6 and min(float(v.get('z')) for v in vertices)==0
            assert all(math.hypot(x-ox,y-oy)-r-orr>8 for ox,oy,orr in circles)
            circles.append((x,y,r))
        dest=out/(title+'.3mf')
        with ZipFile(dest,'w',compression=ZIP_DEFLATED) as z:
            for p in ('[Content_Types].xml','_rels/.rels'):z.writestr(p,source.read(p))
            z.writestr(path,ET.tostring(target,encoding='utf-8',xml_declaration=True))
        with ZipFile(dest) as z:
            assert z.testzip() is None
            m=ET.fromstring(z.read(path));assert m.get('unit')=='millimeter'
            for ob in m.find('{*}resources'):assert ET.tostring(ob)==ET.tostring(docs[int(ob.get('id'))])
            assert len(m.find('{*}build'))==len(layout)
        print(title,circles)
