"""Portable export for machines without the cad-run frontend. Python 3.11+.
Usage: python src/export.py new_build [lens=67] [bore_relief=0.12]
The staging GLB preserves mm as numeric coordinates for the verification routines.
"""
import json,sys,itertools
from pathlib import Path
import numpy as np, trimesh as tm, cadquery as cq, manifold3d as mf
from model import PARAMS,build

def generate(folder,params):
    folder.mkdir(parents=True,exist_ok=False);(folder/'parts').mkdir()
    scene=tm.Scene();specs={};solids={};fit=[]
    for name,item in build(params).items():
        shape=item['shape'].val();assert shape.isValid() and len(shape.Solids())==1,name
        cq.exporters.export(shape,str(folder/'parts'/(name+'.step')))
        v,f=shape.tessellate(.01,.1);m=tm.Trimesh([tuple(point) for point in v],f);assert m.is_volume and m.body_count==1,name
        flat=m.copy();flat.apply_transform(tm.transformations.euler_matrix(*np.radians(item['print_rotate'])))
        flat.apply_translation([-flat.centroid[0],-flat.centroid[1],-flat.bounds[0,2]])
        assert np.max(flat.extents)<256
        flat.export(folder/'parts'/(name+'.stl'));m.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        rgb=bytes.fromhex(item['color'][1:]);m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=list(rgb)+[255]))
        scene.add_geometry(m,geom_name=name,node_name=name);specs[name]={'color':item['color']}
        solids[name]=mf.Manifold(mf.Mesh(np.float32(m.vertices),np.uint32(m.faces)));assert not solids[name].is_empty()
    for a,b in itertools.combinations(solids,2):
        vol=round(float((solids[a]^solids[b]).volume()),3);assert vol<=.001,(a,b,vol)
        fit.append(dict(a=a,b=b,interference_mm3=max(0.,vol)))
    scene.export(folder/'assembly.glb');(folder/'params.json').write_text(json.dumps(params,indent=1))
    (folder/'result.json').write_text(json.dumps(dict(parts=specs,check=dict(ok=True,fit=fit)),indent=1))
    print(len(specs),'solids,',len(fit),'static checks')
if __name__=='__main__':
    params=PARAMS.copy()
    for arg in sys.argv[2:]:
        k,v=arg.split('=',1)
        if k not in params:raise ValueError(k)
        params[k]=json.loads(v)
    generate(Path(sys.argv[1]),params)
