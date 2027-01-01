"""Rebuild from CadQuery or package the results of cad run. MIT, Creative Guild 2026."""
import argparse, json, shutil, itertools, math
from pathlib import Path
import numpy as np
import cadquery as cq
import trimesh as tm
import model as M


def mesh(s):
    v,f=s.tessellate(0.01,0.1)
    return tm.Trimesh([a.toTuple() for a in v], f)


def prepare(out,p,build=None):
    for folder in ['parts','plates','checks','src','sets']:
        (out/folder).mkdir(exist_ok=True,parents=True)
    if build:
        p.update(json.loads((build/'params.json').read_text()))
        shutil.copytree(build/'parts',out/'parts',dirs_exist_ok=True)
        (out/'renders').mkdir(exist_ok=True)
        shutil.copyfile(build/'sheet.png',out/'renders/sheet.png')
        result=json.loads((build/'result.json').read_text())['check']
        assert not result['errors'] and all(abs(j['interference_mm3'])<1e-6 for j in result['fit'])
        (out/'checks/cad.json').write_text(json.dumps(result,indent=2))
    else:
        for n,part in M.build(p).items():
            shape=part['shape'].val()
            shape.exportStep(str(out/'parts'/f'{n}.step'))
            m=mesh(shape)
            if part.get('print_rotate'):
                m.apply_transform(tm.transformations.euler_matrix(*np.deg2rad(part['print_rotate'])))
            m.apply_translation([-m.bounds.mean(axis=0)[0],-m.bounds.mean(axis=0)[1],-m.bounds[0,2]])
            m.export(out/'parts'/f'{n}.stl')
    (out/'src/params.json').write_text(json.dumps(p,indent=2))


def area_layout(rows,models,target,stl=None,gap=6):
    heights=[max(models[key].extents[1] for key in row) for row in rows]
    y=(256-sum(heights)-gap*(len(rows)-1))/2
    scene=tm.Scene()
    for row,h in zip(rows,heights):
        x=(256-sum(models[n].extents[0] for n in row)-gap*(len(row)-1))/2
        for n in row:
            m=models[n].copy()
            m.apply_translation([x,y+(h-m.extents[1])/2,0]-m.bounds[0]); x=m.bounds[1,0]+gap
            scene.add_geometry(m,node_name=n,geom_name=n)
        y+=h+gap
    scene.export(str(target))
    read=tm.load_scene(target); models=read.dump()
    assert len(models)==sum(map(len,rows)) and np.all(read.bounds[0]>=-1e-5) and np.all(read.bounds[1]<=256)
    for a in models:
        assert a.is_volume and abs(a.bounds[0,2])<1e-5
    for a,b in itertools.combinations(models,2):
        assert np.max(np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1]))>=gap-0.001
    if stl:
        tm.util.concatenate(models).export(stl)
        check=tm.load_mesh(stl)
        assert check.is_volume and len(check.split())==len(models)
    return {'n':len(models),'bounds_mm':read.bounds.round(3).tolist(),'min_box_spacing_mm':gap}


def inspect_fit(p,shapes):
    x=p['spread_x']; f=p['front']; y=p['rear']; h=p['floor']+p['tag_h']+p['axial_gap']; top=h+p['lid']
    test={}; pairs={}
    def volume(a,b):
        if not a.BoundingBox().wrapped.IsOut(b.BoundingBox().wrapped):
            return sum(abs(s.Volume()) for s in a.intersect(b).Solids())
        return 0.
    for n,m in itertools.combinations(shapes,2):
        v=volume(shapes[n],shapes[m]); pairs[n+' / '+m]=round(v,8)
        assert v<1e-6,(n,m,v)
    for k,origin in enumerate([(-x,y),(-x,f),(x,f),(x,y)]):
        shells=[s.translate((-origin[0],-origin[1],0)) for n,s in shapes.items() if n.startswith(M.NAMES[k])]
        def gauge(label,obj):
            v=sum(volume(s,obj.val()) for s in shells); test[M.NAMES[k]+' '+label]=round(v,8)
            assert v<1e-6,(label,v)
        gauge('tracker',M.disk(p['tag_d'],p['floor'],p['tag_h']))
        for i,(u,v) in enumerate(M.bolts(k,p)):
            # A smooth shank through the cover only. Thread-forming pilot engagement is intentional.
            face=top+(p['mask_h'] if k==2 and v>0 else 0)
            screw=M.disk(2.5,h,face-h-1.25,u,v).union(cq.Solid.makeCone(1.25,2.5,1.25,(u,v,face-1.25)))
            gauge('screw_head_and_shank_'+str(i),screw)
            gauge('pilot_'+str(i),M.disk(p['pilot_d']-0.01,h-p['pilot_depth'],p['pilot_depth'],u,v))
        if k==0:
            for sign in (-1,1):
                gauge('sleeve_'+str(sign),M.disk(p['sleeve_od'],0,top,0,sign*p['cage_pitch']/2))
        if k==1:
            for sign in (-1,1):
                for width in [20,p['web_width']]:
                    gauge('strap_'+str(width)+'_'+str(sign),M.slab(p['web_t'],width,0,-1,top+2,sign*p['slot_x']))
        if k==2:
            gauge('card_and_PET',M.slab(p['card_stock_w'],p['card_stock_l'],p['card_corner'],top-p['card_depth'],p['card_stack'],y=p['card_y']))
            gauge('cable_end',M.disk(5.0,-1,top+2,0,p['loop_y']))
            gauge('zip_tie',M.slab(4.8,1.5,0,-1,top+2,y=p['loop_y']))
        if k==3:
            for i,(u,v) in enumerate(M.corners(p['mag_xy'],p['mag_xy'])):
                gauge('magnet_'+str(i),M.disk(p['mag_nom_d'],p['mag_floor'],p['mag_nom_h'],u,v))
            inner=(p['ring_id']+p['ring_cs']-p['gland_w'])/2
            gauge('gland_free_space',M.annulus(inner+0.01,p['gland_w']-0.02,h-p['gland_depth'],p['gland_depth']))
    return {'step_pair_overlap_mm3':pairs,'gauge_overlap_mm3':test}


def package(out,p):
    models={}; shapes={}; data={}; rows=[]; glb=tm.Scene(); assembly=cq.Assembly(name='TagArmor')
    for k,prefix in enumerate(M.NAMES):
        row=[]; subset=cq.Assembly(name=prefix)
        for path in sorted((out/'parts').glob(prefix+'_*.step')):
            n=path.stem; row.append(n)
            shape=cq.importers.importStep(str(path)).val(); m=tm.load_mesh(path.with_suffix('.stl'))
            assert shape.isValid() and len(shape.Solids())==1 and m.is_volume and len(m.split())==1
            assert abs(m.volume/shape.Volume()-1)<0.001
            shapes[n]=shape; models[n]=m
            rgb=('#222F3E' if n.endswith('base') else '#F6A83E' if n.endswith('shield') else M.COLORS[k])
            color=cq.Color(rgb); subset.add(shape,name=n,color=color); assembly.add(shape,name=n,color=color)
            a=mesh(shape); a.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0])); a.apply_scale(.001)
            a.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=list(bytes.fromhex(rgb[1:]))+[255],metallicFactor=0.,roughnessFactor=.55))
            glb.add_geometry(a,node_name=n,geom_name=n)
        rows.append(row)
        subset.export(str(out/'sets'/f'{prefix}.step'))
        data[prefix]=area_layout([row],models,out/'plates'/f'{prefix}.3mf',out/'sets'/f'{prefix}.stl')
    assembly.export(str(out/'assembly.step')); glb.export(str(out/'assembly.glb'))
    assert len(tm.load_scene(out/'assembly.glb').geometry)==9
    for path in [out/'assembly.step',*sorted((out/'sets').glob('*.step'))]:
        reloaded=cq.importers.importStep(str(path)).val()
        assert reloaded.isValid() and len(reloaded.Solids())==(9 if path.stem=='assembly' else len(rows[M.NAMES.index(path.stem)]))
    data['kit']=area_layout([rows[0]+rows[2],rows[1]+rows[3]],models,out/'parts.3mf',out/'parts.stl')
    report=inspect_fit(p,shapes); report['plates']=data
    (out/'checks/verification.json').write_text(json.dumps(report,indent=2))
    print('Verified',len(shapes),'parts,',len(report['step_pair_overlap_mm3']),'pairs,',len(report['gauge_overlap_mm3']),'gauges.',data)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('out',type=Path); ap.add_argument('--build',type=Path); ap.add_argument('--params',type=Path)
    args=ap.parse_args(); p=M.PARAMS.copy()
    if args.params: p.update(json.loads(args.params.read_text()))
    prepare(args.out,p,args.build); package(args.out,p)
