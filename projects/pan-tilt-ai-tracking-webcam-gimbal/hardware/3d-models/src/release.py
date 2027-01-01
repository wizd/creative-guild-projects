"""Portable CadQuery export. Run with the desired release folder as argument."""
from pathlib import Path
import json,sys,math
import numpy as np, trimesh as tm, cadquery as cq
from model import PARAMS,build
from hardware import references,move,group
from verify import mesh

def color(s):return list(bytes.fromhex(s[1:]))
def scene(parts):
    sc=tm.Scene()
    for k,o in parts.items():
        m=mesh(o['shape']); rgb=color(o['color']); metal=.72 if k[0].isalpha() or k.startswith('10') else .09
        if k=='T_glass':metal=.36
        m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=k,baseColorFactor=rgb+[255],metallicFactor=metal,roughnessFactor=.16 if k=='T_glass' else .38))
        m.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]));m.apply_scale(.001)
        sc.add_geometry(m,node_name=k,geom_name=k)
    return sc

def plate(root,printed):
    sc=tm.Scene(); parts=root/'parts';parts.mkdir(exist_ok=True)
    x=y=10; row=0; stock={}
    for k,o in sorted(printed.items()):
        name=parts/(k+'.stl')
        if not name.exists():
            m=mesh(o['shape']);m.apply_transform(tm.transformations.euler_matrix(*np.radians(o['print_rotate'])))
            m.apply_translation(-m.bounds[0])
            m.export(name);cq.exporters.export(o['shape'],str(parts/(k+'.step')))
        m=tm.load(name); dx,dy,dz=m.extents
        assert m.is_volume and len(m.split())==1 and m.bounds[0,2]>-.001
        if x+dx>246:x=10;y+=row+8;row=0
        m.apply_translation(np.array([x,y,0])-m.bounds[0]);m.units='mm'
        sc.add_geometry(m,node_name=k,geom_name=k)
        stock[k]={'origin_mm':[round(x,3),round(y,3),0],'size_mm':m.extents.round(3).tolist(),'solid_g_1.24':round(m.volume*.00124,3)}
        x+=dx+8; row=max(dy,row)
    assert y+row<246
    sc.export(root/'parts.3mf'); (root/'checks'/'plate.json').write_text(json.dumps(stock,indent=2))
    loaded=tm.load_scene(root/'parts.3mf'); assert len(loaded.geometry)==len(printed)
    print('Plate',len(printed),loaded.bounds,'solid mass',sum(v['solid_g_1.24'] for v in stock.values()))

def export(root):
    root.mkdir(exist_ok=True,parents=True);(root/'checks').mkdir(exist_ok=True)
    regular=build(PARAMS);adapter=build(dict(PARAMS,usb_mode=True))
    plate(root,regular|adapter)
    asm=cq.Assembly(name='TrackCam_AI');allparts=regular|references()
    for k,v in allparts.items():
        asm.add(v['shape'],name=k,color=cq.Color(*(i/255 for i in color(v['color']))))
    asm.export(str(root/'assembly.step'))
    scene(allparts).export(root/'assembly.glb')
    scene(adapter|references(usb=True)).export(root/'usb_fit.glb')
    scene(move(allparts,tilt=-90)).export(root/'privacy.glb')
    scene(move(allparts,pan=30,tilt=12,fold=75)).export(root/'monitor.glb')
    print('STEP bodies',len(cq.importers.importStep(str(root/'assembly.step')).solids().vals()),'GLB',tm.load_scene(root/'assembly.glb').bounds)
if __name__=='__main__':export(Path(sys.argv[1]))
