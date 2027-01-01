"""Create 220 mm plate layouts from the print STL set. MIT."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
import sys,itertools,json
import trimesh as tm
import numpy as np
from lxml import etree as et

LAYOUT=[{'C_frame':(62,110),'A_root':(169,50),'B_root':(169,110),'A_end':(169,170)},
        {'A_truss':(80,49),'B_truss':(80,109),'B_end':(65,169),'H_cradle':(183,51),'C_shoe':(182,120)},
        {'A_lid':(110,78),'B_lid':(110,142)},
        {'C_wheel':(68,110),'H_knob':(152,110)}]

def package(items,output,combined=False):
    scene=tm.Scene(); coord={}; assigned=[]; names=[]
    for i,plate in enumerate(items):
        for name,(x,y) in plate.items():
            ob=tm.load_mesh(output/'parts'/(name+'.stl'));ob.apply_translation(-ob.bounds.mean(axis=0));ob.apply_translation([0,0,ob.extents[2]/2])
            coord[name]=(x+(i%2)*264,y-(i//2)*264)
            scene.add_geometry(ob,geom_name=name,node_name=name);assigned.append(i);names.append(name)
    stream=BytesIO(scene.export(file_type='3mf')); model='3D/3dmodel.model'
    with ZipFile(stream) as f: files={k:f.read(k) for k in f.namelist()}
    main=et.fromstring(files[model]);meta=et.Element('config'); objs=[]
    for it in main.findall('.//{*}item'):
        name=it.get('partnumber'); x,y=coord[name]; oid=it.get('objectid');objs.append((oid,name))
        it.set('transform',f'1 0 0 0 1 0 0 0 1 {x} {y} 0');it.set('printable','1')
        o=et.SubElement(meta,'object',id=oid);et.SubElement(o,'metadata',key='name',value=name); et.SubElement(o,'metadata',key='extruder',value='1')
        part=et.SubElement(o,'part',id=oid,subtype='normal_part');et.SubElement(part,'metadata',key='name',value=name)
    for i,plate in enumerate(items):
        pl=et.SubElement(meta,'plate')
        for k,v in [('plater_id',str(i+1)),('plater_name','Studio '+str(i+1)),('locked','false')]:et.SubElement(pl,'metadata',key=k,value=v)
        for oid,n in objs:
            if n not in plate:continue
            m=et.SubElement(pl,'model_instance')
            for k,v in [('object_id',oid),('instance_id','0'),('identify_id',str(100+int(oid)))]:et.SubElement(m,'metadata',key=k,value=v)
    if combined:
        ns=main.nsmap[None]; tag=et.Element('{'+ns+'}metadata',name='Application');tag.text='BambuStudio-01.10.02.76';main.insert(0,tag)
        tag=et.Element('{'+ns+'}metadata',name='Title');tag.text='BoomArm Studio · 220 mm';main.insert(0,tag)
        files['Metadata/model_settings.config']=et.tostring(meta,encoding='UTF-8',xml_declaration=True,pretty_print=True)
        files['Metadata/project_settings.config']=json.dumps(dict(printable_area=['0x0','220x0','220x220','0x220'],printable_height='220',bed_exclude_area=[],nozzle_diameter=['0.4'],filament_colour=['#465665'])).encode()
    files[model]=et.tostring(main,xml_declaration=True,encoding='UTF-8')
    return files

def main(out):
    results=[]; (out/'plates').mkdir(exist_ok=True)
    for i,plate in enumerate(LAYOUT+[None]):
        path=out/('plates/%02d.3mf'%(i+1) if plate else 'parts.3mf')
        files=package([plate] if plate else LAYOUT,out,not plate)
        with ZipFile(path,'w',ZIP_DEFLATED) as z:
            for k,v in files.items(): z.writestr(k,v)
        scene=tm.load_scene(path); parts=scene.dump();assert len(parts)==(len(plate) if plate else sum(map(len,LAYOUT)))
        for m in parts:assert m.is_volume and abs(m.bounds[0,2])<.001
        if plate:
            assert np.all(scene.bounds[0,:2]>=0) and np.all(scene.bounds[1,:2]<=220)
            sep=min(np.max(np.maximum(b.bounds[0,:2]-a.bounds[1,:2],a.bounds[0,:2]-b.bounds[1,:2])) for a,b in itertools.combinations(parts,2));assert sep>8
            results.append(dict(file=path.name,objects=list(plate),bounds=scene.bounds.round(3).tolist(),gap_mm=round(float(sep),2)))
        else:
            for m in parts:
                c=m.bounds.mean(axis=0)[:2]; v=np.array([264 if c[0]>220 else 0,-264 if c[1]<0 else 0]);assert np.all(m.bounds[0,:2]-v>=0) and np.all(m.bounds[1,:2]-v<=220)
    print(results); (out/'checks/plates.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
