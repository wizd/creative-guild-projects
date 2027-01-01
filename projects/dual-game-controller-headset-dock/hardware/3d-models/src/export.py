"""MIT • Standalone CadQuery exporter and five-plate packer. No cad CLI required."""
import json, sys, math, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET
import cadquery as cq
import trimesh as tm
import numpy as np
from model import PARAMS, build

LAYOUT=[('01_hull',[('chassis',110,110)]),('02_lid',[('deck',110,110)]),
        ('03_spine',[('column_A',62,110),('column_B',153,110)]),
        ('04_saddles',[('cradle_A',110,45),('cradle_B',110,115),('arch',110,182)]),
        ('05_detail',[('drawer',110,47),('lock_A',64,102),('lock_B',156,102),
                      ('lock_cap',64,132),('lock_joint',156,132),('guide_A',68,171),('guide_B',152,171)])]


def colored(mesh,name,color):
    rgb=[int(color[i:i+2],16) for i in (1,3,5)]
    mesh.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgb+[255],roughnessFactor=.6,metallicFactor=0.))
    return mesh


def export(out,p):
    (out/'parts').mkdir(exist_ok=True,parents=True)
    assembly=cq.Assembly(name='DualCharge'); scene=tm.Scene()
    for name,spec in build(p).items():
        body=spec['shape'].val(); assert body.isValid() and len(body.Solids())==1,name
        body.exportStep(str(out/'parts'/f'{name}.step'))
        col=spec['color']; rgb=[int(col[i:i+2],16)/255 for i in (1,3,5)]
        assembly.add(body,name=name,color=cq.Color(*rgb))
        v,f=body.tessellate(.01,.1); m=tm.Trimesh([i.toTuple() for i in v],f)
        assert m.is_volume,name
        gl=colored(m.copy(),name,col); gl.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]))
        scene.add_geometry(gl,geom_name=name,node_name=name)
        m.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate'])))
        m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]])
        m.export(out/'parts'/f'{name}.stl')
    assembly.export(str(out/'assembly.step')); scene.export(out/'assembly.glb')
    (out/'params.json').write_text(json.dumps(p,indent=2))


def write3mf(path,layouts,meshes):
    # Standard Core 3MF, plus plate membership metadata for compatible slicers.
    objects=[]; items=[]; cfg=ET.Element('config'); n=0; boxes=[]
    for i,(title,parts) in enumerate(layouts):
        ox=264*(i%3); oy=-264*(i//3)
        plate=ET.Element('plate'); meta=lambda el,k,v:ET.SubElement(el,'metadata',key=k,value=str(v))
        meta(plate,'plater_id',i+1);meta(plate,'plater_name',title);meta(plate,'locked','false')
        occupied=[]
        for name,x,y in parts:
            n+=1; mesh=meshes[name]; low,high=mesh.bounds+[x,y,0]
            assert min(low[:2])>=5 and min(220-high[:2])>=5 and abs(low[2])<1e-4 and high[2]<=220,name
            for a,b in occupied: assert max(max(low[:2]-b[:2]),max(a[:2]-high[:2]))>=6,name
            occupied.append((low,high)); boxes.append([title,name,*low.tolist(),*high.tolist()])
            v=''.join('<vertex x="%.9g" y="%.9g" z="%.9g"/>'%tuple(row) for row in mesh.vertices.tolist())
            f=''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(row) for row in mesh.faces.tolist())
            objects.append(f'<object id="{n}" type="model" name="{name}"><mesh><vertices>{v}</vertices><triangles>{f}</triangles></mesh></object>')
            items.append(f'<item objectid="{n}" transform="1 0 0 0 1 0 0 0 1 {ox+x} {oy+y} 0"/>')
            obj=ET.SubElement(cfg,'object',id=str(n));meta(obj,'name',name);meta(obj,'extruder',1)
            inst=ET.SubElement(plate,'model_instance');meta(inst,'object_id',n);meta(inst,'instance_id',0);meta(inst,'identify_id',100+n)
        cfg.append(plate)
    doc='<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">DualCharge Rig</metadata><resources>'+''.join(objects)+'</resources><build>'+''.join(items)+'</build></model>'
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/octet-stream"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',doc)
        if len(layouts)>1:
            z.writestr('Metadata/model_settings.config',ET.tostring(cfg))
            z.writestr('Metadata/project_settings.config',json.dumps({'printable_area':['0x0','220x0','220x220','0x220'],'printable_height':'220'}))
    return boxes


def pack(out):
    (out/'plates').mkdir(exist_ok=True); meshes={f.stem:tm.load(f) for f in (out/'parts').glob('*.stl')}
    names=[name for _,group in LAYOUT for name,_,_ in group]; assert sorted(names)==sorted(meshes)
    for m in meshes.values(): assert m.is_volume and m.body_count==1
    for title,parts in LAYOUT: write3mf(out/'plates'/f'{title}.3mf',[(title,parts)],meshes)
    boxes=write3mf(out/'parts.3mf',LAYOUT,meshes)
    (out/'plates'/'layout.json').write_text(json.dumps(dict(bed_mm=[220]*3,columns='plate,part,xmin,ymin,zmin,xmax,ymax,zmax',bounds=boxes),indent=2))


if __name__=='__main__':
    out=Path(sys.argv[1] if len(sys.argv)>1 else 'build')
    if '--pack-only' not in sys.argv:
        p=PARAMS.copy()
        if len(sys.argv)>2: p.update(json.loads(Path(sys.argv[2]).read_text()))
        export(out,p)
    pack(out)
