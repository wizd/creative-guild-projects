"""Repack the exported STL set, verify STEP, hardware envelopes and flag travel.
Run with cadpython src/verify.py PATH_TO_BUILD (from the release root).
"""
import itertools, json, sys, math
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
from model import slab,disc,along_x,mounts,corners

root=Path(sys.argv[1]).resolve(); parts=root/'parts'
result=root/'validation'; result.mkdir(exist_ok=True)
param=root/'params.json'
p=json.loads((param if param.exists() else root/'src/params.json').read_text())
step={}; checks={}; beds={}
for unit in ('all','field','dock'):
    scene=tm.Scene(); x=y=8; top=0; rectangles=[]
    for file in sorted(parts.glob('*.stl')):
        name=file.stem; field=name.startswith('field') or name=='window_pattern'
        if unit!='all' and (unit=='field')!=field: continue
        m=tm.load(file); a,b,c=m.extents
        if x+a>248: x=8; y=top+8
        assert y+b<248 and min(m.bounds[0,2],0)>-1e-4
        m.apply_translation([x,y,0]-m.bounds[0]); rectangles.append([name,x,y,x+a,y+b]); x+=a+8; top=max(top,y+b)
        scene.add_geometry(m,geom_name=name,node_name=name)
        if unit=='all':
            s=cq.importers.importStep(str(file.with_suffix('.step'))).val()
            assert m.is_volume and m.body_count==1 and s.isValid() and len(s.Solids())==1
            dev=abs(m.volume/s.Volume()-1)*100
            assert dev<.25
            checks[name]=dict(stl_mm3=round(m.volume,3),step_mm3=round(s.Volume(),3),percent_diff=round(dev,5))
            step[name]=s.translate((p['separation']/2*(1 if field else -1),0,0))
    out=root/('parts.3mf' if unit=='all' else unit+'.3mf');scene.export(out)
    read=tm.load_scene(out); bounds=[m.bounds for m in read.dump()]
    assert len(bounds)==len(rectangles)
    for i,j in itertools.combinations(bounds,2):
        assert np.max(np.maximum(i[0,:2]-j[1,:2],j[0,:2]-i[1,:2]))>7.99
    beds[unit]=dict(count=len(bounds),limits=read.bounds.round(3).tolist(),rectangles=np.round([r[1:] for r in rectangles],3).tolist(),names=[r[0] for r in rectangles])

# Fixtures follow nominal purchased-part limits. Test in each local frame.
def pcb(unit,z):
    w,d,t=p[unit+'_pcb']; s=slab(w,d,z,z+t)
    for x,y in mounts(p,unit):s=s.cut(disc(x,y,z-1,z+t+1,p['clear']))
    return s

def box(x0,x1,y0,y1,z0,z1): return slab(x1-x0,y1-y0,z0,z1,x=(x0+x1)/2,y=(y0+y1)/2)
field={k:v for k,v in step.items() if k.startswith('field_') or k=='window_pattern'}
dock={k:v for k,v in step.items() if k not in field}
fixtures={}; tests={}
def add(group,name,part):
    s=part.val(); touched={}
    for n,obj in group.items():
        v=s.intersect(obj).Volume(); touched[n]=round(v,6)
        if v>.0001: print('collision',name,n,v)
    group[name]=s; fixtures[name]=s; tests[name]=touched

add(field,'field_board',pcb('field',p['box_h']-p['cap_t']-p['field_pcb'][2]))
for i,sign in enumerate((-1,1)):
    add(field,'AA_'+str(i),along_x(-25.25,25.25,sign*p['aa_pitch']/2,p['aa_axis'],14.5))
for i,(x,y) in enumerate(corners(p['magnet_dx']/2,p['magnet_dy']/2)):
    add(field,'magnet_'+str(i),disc(x,y,0,3,10))
add(field,'tof_package_and_board',box(-7,7,-19.3,-16.3,8,16))
add(field,'thin_radio',box(-8,8,-2.5,2.5,18.5,20.4))
add(dock,'dock_board',pcb('dock',p['plinth']+p['pcb_lift']))
add(dock,'servo',box(10.25,29.25,-16,4,16.5,25.5))
add(dock,'servo_neck',along_x(29.25,32.5,-11,21,7.8))
add(dock,'usb_c',box(-4.75,4.75,22,31,9.1,12.5))
add(dock,'reset_switch',box(-10,-4,-2,4,9.1,16.1))
add(dock,'led_board',box(-15,15,-29.7,-26.7,22.2,30.2))
# Exact STEP extents and triangle sweep; handheld accessories and screws excluded.
def ext(g):
    b=cq.Compound.makeCompound(list(g.values())).BoundingBox()
    return np.round([b.xlen,b.ylen,b.zlen],4).tolist()
body={k:v for k,v in dock.items() if k in step and k!='signal_flag'}
field_dim=ext({k:field[k] for k in field if k in step}); body_dim=ext(body)
assert np.allclose(field_dim,[72,48,24]) and np.allclose(body_dim,[64,64,38])
verts=np.array([v.toTuple() for v in step['signal_flag'].tessellate(.005,.02)[0]])
y,z=p['pivot_y'],p['pivot_z']; trace=[]
for angle in range(91):
    a=math.radians(angle); c=math.cos(a); s=math.sin(a)
    yy=(verts[:,1]-y)*c+(verts[:,2]-z)*s+y; zz=(verts[:,2]-z)*c-(verts[:,1]-y)*s+z
    trace.append([angle,yy.min(),yy.max(),zz.min(),zz.max()])
trace=np.array(trace); assert trace[:,3].min()>2.99 and verts[:,0].min()-p['dock_w']/2>1.99
stroke={}
for name in ('reset_key','key_keeper'):
    q=dock[name].translate((0,0,-.8));stroke[name]=round(q.intersect(dock['dock_hood']).Volume(),6)
assert not any(stroke.values())
# Supply an editable reference-only STEP. It is separate from printable parts.
assy=cq.Assembly(name='MailGuard')
for k,v in step.items():
    shift=(-1 if k.startswith('field') or k=='window_pattern' else 1)*p['separation']/2
    assy.add(v.translate((shift,0,0)),name=k)
assy.export(str(root/'assembly.step'))
for k,v in fixtures.items():
    shift=(-1 if k in field else 1)*p['separation']/2
    assy.add(v.translate((shift,0,0)),name='KEEP_OUT_'+k,color=cq.Color(.25,.54,.67,.6))
assy.export(str(result/'fit_reference.step'))
metrics=dict(checks=checks,beds=beds,fixture_overlap_mm3=tests,stroke_overlap_mm3=stroke,field_mm=field_dim,dock_mm=body_dim,
             raised_dock_mm=ext(dict(body,flag=step['signal_flag'])),flag_sweep_columns=['deg_from_vertical','y_min','y_max','z_min','z_max'],
             flag_sweep_mm=trace.round(4).tolist(),max_y=round(trace[:,2].max(),4),min_z=round(trace[:,3].min(),4))
(result/'verification.json').write_text(json.dumps(metrics,indent=2))
print(field_dim,body_dim,metrics['raised_dock_mm'],metrics['max_y'],metrics['min_z'],beds['all']['limits'],max(i['percent_diff'] for i in checks.values()))
assert all(abs(v)<.0001 for record in tests.values() for v in record.values())
