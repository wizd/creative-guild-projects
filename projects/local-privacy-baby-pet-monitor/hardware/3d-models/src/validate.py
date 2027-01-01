"""Recheck the neutral CAD export, pack the A1 layout, test the independent joints. MIT."""
from pathlib import Path
import json, sys, itertools
import numpy as np
import trimesh as tm
import manifold3d as mf
import cadquery as cq

root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True)
params=json.loads((root/'params.json').read_text()); P=params
assert P['open_fraction']==1 and P['pan_pose']==0 and P['tilt_pose']==0
geo=tm.load(root/'assembly.glb').geometry
pos={}; plate=tm.Scene(); asm=cq.Assembly(name='NurseryGuard'); dims={}; solids={}
# Rows of printable parts, no automatic resizing. Units mm.
rows=[['base','turntable','cap'],['halo','grip','pebble'],['mask','carrier','left','collar','shutter','trunnion']]
for y,row in zip([46,128,199],rows):
    x=9
    for name in row:
        mesh=tm.load(root/'parts'/f'{name}.stl'); dx,dy,dz=mesh.extents
        pos[name]=(x+dx/2,y); x+=dx+6
pos.update(right=(154,233),probe_roof=(202,231))
mat=json.loads((root/'result.json').read_text())['parts']
for name,g in geo.items():
    cad=cq.importers.importStep(str(root/'parts'/f'{name}.step')).val(); assert cad.isValid() and len(cad.Solids())==1
    col=bytes.fromhex(mat[name]['color'][1:]); asm.add(cad,name=name,color=cq.Color(*(c/255 for c in col)))
    bb=cad.BoundingBox(); dims[name]=[round(i,5) for i in (bb.xlen,bb.ylen,bb.zlen)]; solids[name]=cad
    mesh=tm.load(root/'parts'/f'{name}.stl'); assert mesh.is_volume and mesh.body_count==1 and g.is_volume
    assert abs(mesh.volume/cad.Volume()-1)<.01, name
    mesh.apply_translation(np.r_[pos[name],0]-np.r_[mesh.bounds.mean(axis=0)[:2],mesh.bounds[0,2]])
    plate.add_geometry(mesh,node_name=name,geom_name=name)
    g.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]))
print('plate',plate.bounds)
assert plate.bounds[0].min()>-1e-5 and plate.bounds[1].max()<256
for n,m in itertools.combinations(plate.geometry,2):
    a,b=plate.geometry[n].bounds,plate.geometry[m].bounds
    assert np.max(np.maximum(a[0]-b[1],b[0]-a[1]))>3.5,(n,m,a,b)
plate.export(out/'parts.3mf'); asm.export(str(out/'assembly.step'))
reload=tm.load(out/'parts.3mf'); assert len(reload.geometry)==len(geo) and np.allclose(reload.bounds,plate.bounds)
stack=cq.Compound.makeCompound(list(solids.values())); env=stack.BoundingBox()
bbox=[round(t,5) for t in [env.xlen,env.ylen,env.zlen]]
assert bbox==[P['diameter'],P['diameter'],P['height']],bbox
M={n:mf.Manifold(mf.Mesh(np.asarray(g.vertices,dtype='f'),np.asarray(g.faces,dtype='uint32'))) for n,g in geo.items()}
assert all(v.status()==mf.Error.NoError for v in M.values())
h=P['height']-P['ball_r']; s=P['slide']
results={'exact_xyz_mm':bbox,'cad_dimensions_mm':dims,'packed_bounds_mm':plate.bounds.round(4).tolist(),'count':len(M)}
for label,steps in [('tilt',np.linspace(-35,35,15)),('pan',np.linspace(-120,120,25)),('slider',np.linspace(0,1,11))]:
    data=[]
    for a in steps:
        if label=='tilt':
            def tilt(n): return M[n].translate((0,0,-h)).rotate((a,0,0)).translate((0,0,h))
            pairs=[(tilt('pebble'),M['left']),(tilt('pebble'),M['right']),(tilt('trunnion'),M['right'])]
            floor_gap=min(tilt(n).bounding_box()[2] for n in ('pebble','carrier','mask','shutter'))-P['deck_z']-P['deck_t']
            assert floor_gap>.5, (a,floor_gap)
        elif label=='pan': pairs=[(M['turntable'].rotate((0,0,a)),M['cap'])]
        else:
            blade=M['shutter'].translate(((a-1)*s,0,0));pairs=[(blade,M[n]) for n in ('carrier','mask')]
        hit=max(max(0,(a1^a2).volume()) for a1,a2 in pairs); assert hit<.002,(label,a,hit)
        row={'at':round(float(a),5),'largest_overlap_mm3':round(hit,8)}
        if label=='tilt': row['deck_gap_mm']=round(floor_gap,4)
        data.append(row)
    results[label]=data; print(label,len(data),max(r['largest_overlap_mm3'] for r in data),flush=True)
# Prove geometric coverage with the CAD throat extruded through the blade thickness.
b=-P['face_at']-P['back_t']-P['running'];t=P['blade_t'];ap=P['aperture']/2
beam=cq.Solid.makeCylinder(ap,t,(0,b,h),(0,-1,0))
closed=solids['shutter'].translate((-s,0,0)); op=solids['shutter']
results['open_obstruction_mm3']=round(beam.intersect(op).Volume(),7)
results['closed_uncovered_mm3']=round(beam.cut(closed).Volume(),7)
assert results['open_obstruction_mm3']==results['closed_uncovered_mm3']==0
# Purchased component envelopes, excluding leads. Test at the nominal coordinates.
card=cq.Workplane('XY',origin=(0,0,P['pcb_z'])).circle(P['pcb_d']/2).extrude(P['pcb_t']).val()
pitch=P['pcb_pcd']/np.sqrt(8)
for x in (-pitch,pitch):
    for y in (-pitch,pitch):card=card.cut(cq.Solid.makeCylinder(1.4,4,(float(x),float(y),10)))
weight=cq.Workplane('XY',origin=(0,0,4.35)).circle(21.5).circle(10).extrude(5).val()
cam=cq.Workplane('XY').box(21,1.6,21).translate((0,-13,h)).val()
for x in (-8,8):
    for z in (-8,8):cam=cam.cut(cq.Solid.makeCylinder(1.1,4,(x,-15,h+z),(0,1,0)))
barrel=cq.Solid.makeCylinder(6,8.6,(0,-13.8,h),(0,-1,0))
probe=cq.Workplane('XY').box(10,6,3.5).translate((0,31,6.45)).val()
plug=cq.Workplane('XY').box(11,15,5).edges('|Y').fillet(2).translate((0,38.5,15.15)).val()
results['purchased_envelope_overlap_mm3']={}
pan=cq.Solid.makeCylinder(5,9,(-15.5,0,13.5)).fuse(cq.Solid.makeCylinder(.75,1,(-15.5,0,22.5)),cq.Solid.makeCylinder(4,2.2,(-15.5,0,23.5)))
tilt=cq.Solid.makeCylinder(5,15,(38,0,h),(1,0,0)).fuse(cq.Workplane('YZ',origin=(34.4,0,h)).polygon(6,4.,circumscribed=True).extrude(3.6).val())
nut=cq.Workplane('XY',origin=(0,0,4.3)).polygon(6,11.11,circumscribed=True).circle(3.175).extrude(5.56).val()
volumes=dict(PCB=card,steel=weight,camera=cam,barrel=barrel,probe=probe,plug=plug,pan_drive=pan,tilt_drive=tilt,tripod_nut=nut)
for i,(u,v) in enumerate(itertools.product([-1,1],repeat=2)):
    volumes['IR_'+str(i)]=cq.Solid.makeCylinder(2.5,7,(u*P['ir_x'],-26,h+v*P['ir_z']),(0,1,0))
for label,obj in volumes.items():
    hit=sum(obj.intersect(item).Volume() for item in solids.values()); print(label,hit); assert hit<.001
    results['purchased_envelope_overlap_mm3'][label]=round(hit,8)
    asm.add(obj,name='REF_'+label,color=cq.Color(.83,.39,.24) if 'drive' in label else cq.Color(.14,.45,.44))
for first,second in itertools.combinations(volumes,2):
    assert volumes[first].intersect(volumes[second]).Volume()<.001,(first,second)
asm.export(str(out/'interface-fit.step'))
(out/'verification.json').write_text(json.dumps(results,indent=2))
print(bbox,'all passed')
