"""Run after two cad run builds. Args: expanded_dir travel_dir destination."""
import sys,json,itertools,shutil
from pathlib import Path
import cadquery as cq
import trimesh as tr
import numpy as np
from motion import audit

def plates(root,out):
    # Lower left corners on a 256 mm plate. These are for the default size only.
    layout={'case':(10,10),'hub':(83,10),'crown':(156,10),'mast_1':(215,12),
            'mast_2':(215,54),'mast_3':(220,90),'bezel':(207,120),'usb_frame':(215,161)}
    for i in range(3):
        layout.update({f'leg_{i+1}':(10,85+25*i),f'leaf_{i+1}':(10+62*i,163),
                       f'lens_{i+1}':(10+43*i,205),f'dial_{i+1}':(148+26*i,210)})
    scene=tr.Scene(); steps=cq.Assembly(name='CampMast'); total=0
    r=json.load(open(root/'result.json')); assert set(layout)==set(r['parts'])
    for k,(x,y) in layout.items():
        m=tr.load(root/'parts'/(k+'.stl')); assert m.is_volume and m.body_count==1
        m.apply_translation([x-m.bounds[0,0],y-m.bounds[0,1],-m.bounds[0,2]])
        scene.add_geometry(m,node_name=k,geom_name=k); total+=m.volume
        color=bytes.fromhex(r['parts'][k]['color'][1:]);solid=cq.importers.importStep(str(root/'parts'/(k+'.step')))
        assert solid.val().isValid() and len(solid.solids().vals())==1,k
        assert abs(solid.val().Volume()-m.volume)/m.volume<.005,k
        steps.add(solid,name=k,color=cq.Color(*[v/255 for v in color]))
    steps.export(str(out/'assembly.step'))
    for a,b in itertools.combinations(scene.geometry.values(),2):
        sep=np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1]);assert max(sep)>=5,sep
    scene.export(out/'parts.3mf'); loaded=tr.load(out/'parts.3mf',force='scene')
    assert len(loaded.geometry)==len(layout) and loaded.bounds.min()>-.01 and loaded.bounds.max()<=256
    assert all(m.is_volume for m in loaded.geometry.values())
    return {'count':len(layout),'bounds_mm':loaded.bounds.round(3).tolist(),'material_cm3':round(total/1000,3),'layout_mm':layout}

def package(root,fold,out):
    for d in ['renders','src','checks']: (out/d).mkdir(parents=True,exist_ok=True)
    shutil.copytree(root/'parts',out/'parts',dirs_exist_ok=True)
    summary=plates(root,out);summary['motion']=audit(fold)
    for pose,path in [('expanded',root),('folded',fold)]:
        result=json.load(open(path/'result.json')); check=result['check']; assert check['ok']
        (out/'checks'/(pose+'.json')).write_text(json.dumps(check,ensure_ascii=False,indent=2))
        mesh=tr.load(path/'assembly.glb',force='scene'); bb=mesh.bounds
        summary[pose]=dict(xyz_mm=mesh.extents[[0,2,1]].round(3).tolist(),pairs=len(check['fit']),errors=check['errors'],warnings=check['warnings'])
        if pose=='expanded':
            assert abs(bb[0,1])<.01,bb
            shoes=[]; pads=[]
            for i in range(3):
                v=mesh.geometry['leg_'+str(i+1)].vertices; foot=v[v[:,1]<.01][:,[0,2]]
                leg=mesh.geometry['leg_'+str(i+1)]
                pads.append(round(float(leg.area_faces[leg.triangles[:,:,1].max(axis=1)<.01].sum()),3))
                shoes.append(((foot.max(axis=0)+foot.min(axis=0))/2).tolist())
            summary['foot_centers_x_negY']=shoes
            summary['flat_feet_mm2']=pads
            assert min(pads)>100,pads
        else:summary['folded_max_radial_mm']=round(float(max(np.linalg.norm(m.vertices[:,[0,2]],axis=1).max() for m in mesh.geometry.values())),3)
        shutil.copy(path/'sheet.png',out/'renders'/('sheet.png' if pose=='expanded' else 'folded.png'))
        shutil.copy(path/'assembly.glb',out/('assembly.glb' if pose=='expanded' else 'folded.glb'))
    shutil.copy(root/'params.json',out/'src')
    for file in ('model.py','motion.py','package.py','studio.py'):
        src=Path(__file__).with_name(file); dest=out/'src'/file
        if src.exists() and src.resolve()!=dest.resolve(): shutil.copy(src,dest)
    text=json.dumps(summary,indent=2);print(text);(out/'checks'/'verification.json').write_text(text+'\n')
if __name__=='__main__':package(*map(Path,sys.argv[1:]))
