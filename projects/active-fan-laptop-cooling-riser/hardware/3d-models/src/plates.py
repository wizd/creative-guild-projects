"""3MF Core package, four 220 mm beds. No machine G-code. MIT."""
from pathlib import Path
import json,sys,itertools,zipfile
import xml.etree.ElementTree as ET
import trimesh as tm
import numpy as np

# Center X, center Y, rotate 90 degrees about Z. All locations relative to own bed.
PACK=[('Frame',[('yoke',110,110,0)]),
      ('Air',[('plenum',110,83,0),('filter_front',110,166,0),('filter_rear',110,192,0)]),
      ('Chassis',[('wing',110,58,0),('rack_L',110,122,1),('rack_R',110,158,1)]),
      ('Links',[('stay_L',84,77,1),('stay_R',84,102,1),('stop_L',176,72,0),('stop_R',176,102,0),
                ('key_FL',62,142,0),('key_FR',94,142,0),('key_BL',126,142,0),('key_BR',158,142,0),('phone_leaf',80,34,0),('phone_prop',133,32,0)])]
CORE='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
TYPE='http://schemas.openxmlformats.org/package/2006/content-types'
REL='http://schemas.openxmlformats.org/package/2006/relationships'

def put(e,tag,**kw):return ET.SubElement(e,tag,{k:str(v) for k,v in kw.items()})
def xml(e):return ET.tostring(e,encoding='utf-8',xml_declaration=True)

def make(root):
    root=Path(root);(root/'plates').mkdir(exist_ok=True);(root/'checks').mkdir(exist_ok=True)
    names=[q[0] for _,row in PACK for q in row];assert sorted(names)==sorted(p.stem for p in (root/'parts').glob('*.stl'))
    report={};objs={}
    for title,arr in PACK:
        bounds={}
        for name,x,y,rot in arr:
            m=tm.load(root/'parts'/(name+'.stl'));assert m.is_volume and m.body_count==1
            if rot:m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[0,0,1]))
            m.apply_translation([x-m.bounds[:,0].mean(),y-m.bounds[:,1].mean(),-m.bounds[0,2]])
            lo,hi=m.bounds;assert min(lo[:2])>=3 and max(hi[:2])<=217 and hi[2]<220
            for a,b in bounds.values():assert np.max(np.maximum(lo[:2]-b[:2],a[:2]-hi[:2]))>=4
            bounds[name]=m.bounds;objs[name]=m
        report[title]={n:b.round(3).tolist() for n,b in bounds.items()}
    def save(dst,plates):
        types=ET.Element('Types',xmlns=TYPE);rels=ET.Element('Relationships',xmlns=REL)
        for k,t in [('rels','application/vnd.openxmlformats-package.relationships+xml'),('model','application/vnd.ms-package.3dmanufacturing-3dmodel+xml'),('config','application/xml')]:put(types,'Default',Extension=k,ContentType=t)
        put(rels,'Relationship',Target='/3D/3dmodel.model',Id='rel0',Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel')
        model=ET.Element('model',{'unit':'millimeter','xml:lang':'en-US','xmlns':CORE});cfg=ET.Element('config')
        put(model,'metadata',name='Title').text='AeroCool Stand | '+', '.join(t for t,arr in plates)
        put(model,'metadata',name='Designer').text='Creative Guild Contributors'
        put(model,'metadata',name='LicenseTerms').text='MIT'
        res=put(model,'resources');build=put(model,'build');counter=0
        allp=[]; expected=[]
        for j,(title,arr) in enumerate(plates):
            offset=np.array([264*(j%2),-264*(j//2),0]);entries=[]
            for name,x,y,rot in arr:
                counter+=1; entries.append(counter);m=objs[name]
                obj=put(res,'object',id=counter,name=name,type='model');mesh=put(obj,'mesh');vs=put(mesh,'vertices');fs=put(mesh,'triangles')
                for xyz in m.vertices:put(vs,'vertex',**dict(zip('xyz',('%.8f'%k for k in xyz))))
                for i,k,l in m.faces:put(fs,'triangle',v1=i,v2=k,v3=l)
                put(build,'item',objectid=counter,transform='1 0 0 0 1 0 0 0 1 '+' '.join(map(str,offset)))
                expected.append(m.bounds+offset)
                co=put(cfg,'object',id=counter);put(co,'metadata',key='name',value=name);put(co,'metadata',key='extruder',value=1)
                part=put(co,'part',id=counter,subtype='normal_part');put(part,'metadata',key='name',value=name)
            allp.append((title,entries))
        for j,(title,entries) in enumerate(allp,1):
            pl=put(cfg,'plate')
            for k,v in [('plater_id',j),('plater_name',title),('locked','false')]:put(pl,'metadata',key=k,value=v)
            for i in entries:
                instance=put(pl,'model_instance')
                for k,v in [('object_id',i),('instance_id',0),('identify_id',i)]:put(instance,'metadata',key=k,value=v)
        with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as z:
            for k,e in [('[Content_Types].xml',types),('_rels/.rels',rels),('3D/3dmodel.model',model),('Metadata/model_settings.config',cfg)]:z.writestr(k,xml(e))
        test=tm.load(dst,force='scene');result=list(test.dump());assert len(result)==len(expected)
        for m in result:
            assert m.is_volume and any(np.allclose(m.bounds,b,atol=.001) for b in expected)
        print(dst,len(result),'valid volumes')
    for i,row in enumerate(PACK,1):save(root/'plates'/('%02d-%s.3mf'%(i,row[0])),[row])
    save(root/'parts.3mf',PACK);(root/'checks'/'layout.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':make(sys.argv[1])
