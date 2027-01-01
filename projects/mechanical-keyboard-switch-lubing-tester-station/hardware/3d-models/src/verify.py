"""Digital acceptance tests against exported geometry. Run: python src/verify.py ."""
import sys, json, itertools
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh as tm
import manifold3d as mf
from model import grid,box,cyl

root=Path(sys.argv[1]); p=json.loads((root/'src/params.json').read_text()); folder=root/'parts'
models={f.stem:cq.importers.importStep(str(f)).val() for f in sorted(folder.glob('*.step'))}
assert all(v.isValid() and len(v.Solids())==1 for v in models.values())
scene=tm.load(root/'assembly.glb'); mm={}
for name,solid in models.items():
    mesh=tm.load(folder/(name+'.stl')); assert mesh.is_volume and mesh.body_count==1
    assert abs(mesh.volume/solid.Volume()-1)<.002
    a=scene.geometry[name].copy(); a.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
    mm[name]=mf.Manifold(mf.Mesh(a.vertices.astype('float32'),a.faces.astype('uint32')))
    assert mm[name].status()==mf.Error.NoError
    assert np.max(np.abs(a.bounds[0]-np.array(solid.BoundingBox().center.toTuple())+a.extents/2))<.02

def overlap(a,b):
    c=a^b
    assert c.status()==mf.Error.NoError
    return round(abs(c.volume()),7)

def envelope(part,tool):
    s=tool.val(); base=models[part]; vi=base.intersect(s).Volume()
    assert vi<1e-6,(part,vi)
    return dict(gap_mm=round(base.distance(s),6),overlap_mm3=round(vi,8))

report={'solids':len(models),'step_stl_vol_rel_limit':.002,'assembly_pairs':[], 'holes':[], 'dies':{},'lever_motion':{},'hardware':{}}
for a,b in itertools.combinations(mm,2):
    v=overlap(mm[a],mm[b]); assert v<.0001,(a,b,v)
    report['assembly_pairs'].append([a,b,v])
H=p['height']; t=p['plate']; m=p['mx']; u=H-p['dock']+p['test_h']
for test,part,body,top in [(False,'matrix','deck',H),(True,'tester_plate','tester',u)]:
    for x,y in grid(p,test):
        gauge=box(x,y,top-t-8,m,m,9+t)
        gap=envelope(part,gauge); assert abs(gap['gap_mm']-p['allowance']/2)<1e-6
        cavity=envelope(body,gauge); assert cavity['gap_mm']>.1
        # Determine actual opposing wall distances separately on each axis via STEP intersection of a ray.
        dims=[]
        for axis in [(1,0,0),(0,1,0)]:
            vals=[]
            for sign in [-1,1]:
                o=cq.Vector(x,y,top-t/2); d=cq.Vector(*axis)*sign
                faces=models[part].facesIntersectedByLine(o,d,direction='AlongAxis')
                vals.append(min(f.distance(cq.Vertex.makeVertex(*o.toTuple())) for f in faces))
            dims.append(round(sum(vals),6))
        assert all(abs(q-(m+p['allowance']))<1e-6 for q in dims)
        report['holes'].append(dict(part=part,xy=[x,y],size=dims,bore=gap,well=cavity))

py=p['pivot_y']; axis=H+p['contact']+p['arm_h']/2; mid=p['opener_x']+p['opener_pitch']/2
rod=cq.Workplane('YZ',origin=(mid-28,py,axis)).circle(1.5).extrude(56)
for part in ['mx_arm','box_arm','hinge']:report['hardware'][part+'_pin']=envelope(part,rod)
for i,mode in enumerate(['mx','box']):
    x=p['opener_x']+i*p['opener_pitch']; y=p['opener_y']; base=H+p['head_h']
    # Gauge above support plane. Leg windows and elastic deformation are not represented.
    die=envelope(mode,box(x,y,base+.5,m,m,6)); assert abs(die['gap_mm']-(p['jaw_in']-m/2))<1e-6
    report['dies'][mode]=dict(core=die,seat=envelope(mode,box(x,y,base,m,m,5)),
                             pin_bundle=envelope(mode,box(x,y,base-7,11,11,7)),
                             cross=envelope(mode+'_arm',box(x,y,H+p['contact']-.1,4.2,4.2,5)))
    name=mode+'_arm'; samples=[]
    for angle in range(0,91,2):
        a=mm[name].translate((0,-py,-axis)).rotate((angle,0,0)).translate((0,py,axis))
        v=max(overlap(a,mm[b]) for b in ['hinge','stop','mx','box','tester_plate','dial','collet','box_arm' if i==0 else 'mx_arm'])
        assert v<.0001,(name,angle,v)
        samples.append([angle,v])
    report['lever_motion'][mode]=samples
for part,x,y,base,off in [('caddy',p['bin_x'],p['bin_y'],H-p['bin_dock'],p['bin_mag']),('tester',p['test_x'],p['test_y'],H-p['dock'],p['test_mag'])]:
    for side in (-1,1):
        for name,z in [('deck',base-2.075),(part,base+.075)]:
            report['hardware'][f'{part}_{side}_{name}']=envelope(name,cyl(x+side*off,y,z,3.,2.))
for j in range(2):
    x=p['brush_x']+j*p['brush_step'];y=p['brush_y']
    brush=cyl(x,y,H-16,3.,40).rotate((x,y,H),(x,y+1,H),p['brush_angle'])
    report['hardware']['brush'+str(j)]=envelope('deck',brush)
report['hardware']['jar']=envelope('deck',cyl(p['pot_x'],p['pot_y'],H-p['pot_drop']+.1,15.,25))
report['pawl_at_rest_mm']=round(models['pawl'].distance(models['dial']),6)
# The pawl must deflect during rotation. Sample the minimum outward shift of a rigid tip over one pitch.
X,Y=p['wheel_x'],p['wheel_y']; travel=[]
for angle in np.linspace(0,360/p['teeth'],46):
    gear=mm['dial'].translate((-X,-Y,0)).rotate((0,0,float(angle))).translate((X,Y,0))
    lo,hi=0.,1.5
    for j in range(12):
        test=(lo+hi)/2
        if overlap(gear,mm['pawl'].translate((0,test,0)))>1e-7: lo=test
        else:hi=test
    travel.append([round(float(angle),3),round(hi,3)])
report['index_deg_tip_shift_mm']=travel
report['peak_tip_shift_mm']=max(v for a,v in travel)
assert .1<report['peak_tip_shift_mm']<1
print('PASS',len(models),'STEP/STL/GLB,',len(report['assembly_pairs']),'pairs,', len(report['holes']),'holes, dies',report['dies'],'pawl',report['pawl_at_rest_mm'],report['peak_tip_shift_mm'])
(root/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
