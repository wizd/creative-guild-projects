"""MIT | Creative Guild. Run after cad run. Input: build dir, output: release dir.
Uses the reference PCB and purchased-part envelopes for revision 1 only.
"""
from pathlib import Path
import json, sys, itertools, math
import trimesh as tm
import numpy as np
import cadquery as cq
import manifold3d as mf
import model as md

src,dst=map(Path,sys.argv[1:3]); (dst/'checks').mkdir(parents=True,exist_ok=True)
p=json.loads((src/'params.json').read_text()); cad=json.loads((src/'result.json').read_text())
assert cad['ok'] and len(cad['parts'])==10
report={}
# Arrange actual print meshes on a single plate with space for brims.
locs=dict(tray=(64,84),fascia=(192,84),glass=(40,151),keymat=(102,151),rocker=(150,151),
          bearing_L=(186,139),bearing_R=(205,139),cap_A=(187,162),cap_B=(217,162),cap_USB=(186,186))
plate=tm.Scene(); assembly=cq.Assembly(name='RoastProbe'); bodies={}; local={}
for name,(x,y) in locs.items():
    part=tm.load(src/'parts'/f'{name}.stl'); assert part.is_volume and part.body_count==1
    part.apply_translation([x,y,0]); plate.add_geometry(part,geom_name=name,node_name=name)
    shape=cq.importers.importStep(str(src/'parts'/f'{name}.step')).val()
    assert shape.isValid() and len(shape.Solids())==1
    bodies[name]=shape; local[name]=shape.rotate(md.O,md.AX,-90)
    clr=cad['parts'][name]['color']; rgb=[int(clr[i:i+2],16)/255 for i in [1,3,5]]
    assembly.add(shape,name=name,color=cq.Color(*rgb))
assembly.export(str(dst/'assembly.step'))
plate.export(dst/'parts.3mf'); plate=tm.load(dst/'parts.3mf',force='scene')
parts=plate.dump(); assert len(parts)==len(locs) and all(m.is_volume and abs(m.bounds[0,2])<1e-4 for m in parts)
gaps=[np.max(np.maximum(a.bounds[0,:2]-b.bounds[1,:2],b.bounds[0,:2]-a.bounds[1,:2])) for a,b in itertools.combinations(parts,2)]
assert min(gaps)>6 and np.min(plate.bounds[0,:2])>=0 and np.max(plate.bounds[1,:2])<=256
report['plate']={'bounds':plate.bounds.round(4).tolist(),'min_box_separation_mm':round(float(min(gaps)),3),'objects':len(parts)}
box=cq.Compound.makeCompound(list(local.values())).BoundingBox(); report['closed_uvw']=[round(v,4) for v in (box.xlen,box.ylen,box.zlen)]
assert np.allclose(report['closed_uvw'],[118,64,26]); assert len(cq.importers.importStep(str(dst/'assembly.step')).val().Solids())==10
# Clearance gauges, all in local coordinates. Not production electronics.
board=md.rr(103.4,51.4,4,12,1.6)
for x,y in itertools.product((-48,48),(-22,22)):
    board=board.cut(md.cyl(2.9,11,4,x,y))
gauges={'board':board,'display':md.rr(56,30,1,15,5,-20,0),'axle':md.cross(2,-21,42,10.5,3.2),
        'usb':md.rr(6.5,12,0,14.25,4,48.25,0).union(md.rr(4,9,0,14.55,3.4,53,0))}
for n,x in enumerate((-25,25)):
    j=md.rr(7,10,0,13.65,5.2,x,20.9)
    nose=cq.Workplane('XZ',origin=(x,28.25,16.25)).circle(2.5).extrude(2.6)
    gauges['socket_'+str(n)]=j.union(nose)
for n,(name,x,y,*_) in enumerate(md.keys(p)):
    gauges['switch_'+name]=md.rr(5,5,.25,13.6,2.5,x,y)
for n,(x,y) in enumerate(itertools.product((-41,41),(-12.5,12.5))):
    gauges['magnet_'+str(n)]=md.cyl(10,.4,3,x,y)
for n,y in enumerate((21.4,26.4)):
    gauges['probe_'+str(n)]=md.cross(3,-44,100,y,2.95)
ref=cq.Assembly(name='Gauges'); hits={}
for name,g in gauges.items():
    ref.add(g.val().rotate(md.O,md.AX,90),name=name)
    for k,shape in local.items():
        if not g.val().BoundingBox().isInside(shape.BoundingBox()):
            a,b=g.val().BoundingBox(),shape.BoundingBox()
            if any(getattr(a,i+'max')<=getattr(b,i+'min')+1e-6 or getattr(b,i+'max')<=getattr(a,i+'min')+1e-6 for i in 'xyz'): continue
        volume=g.val().intersect(shape).Volume()
        if volume>1e-5: hits[name+' / '+k]=volume
for (name,g),(other,h) in itertools.combinations(gauges.items(),2):
    vol=g.val().intersect(h.val()).Volume()
    if vol>1e-5: hits[name+' / '+other]=vol
report['gauges']={'names':list(gauges),'positive_intersections_mm3':hits}; print(report,flush=True)
ref.export(str(dst/'checks'/'reference_only.step'))
# Animation-free articulation proof. Rotate the exported meshes in local space.
scene=tm.load(src/'assembly.glb'); items=scene.geometry
assert len(items)==10
M={}
for name,m in items.items():
    assert m.is_volume
    M[name]=mf.Manifold(mf.Mesh(m.vertices.astype(np.float32),m.faces.astype(np.uint32)))
    assert M[name].status()==mf.Error.NoError
pairs={f'{a} / {b}':abs((M[a]^M[b]).volume()) for a,b in itertools.combinations(M,2)}
assert len(pairs)==45 and max(pairs.values())<1e-5
report['closed_pair_overlap_mm3']=pairs
ax=np.array([0,p['pivot_v'],p['pivot_d']]); arm=M['rocker'].translate(-ax)
def rotated(deg): return arm.rotate((float(deg),0,0)).translate(ax)
angles=np.linspace(0,p['angle'],91); vols=[]
for a in angles:
    moving=rotated(a); vols.append(sum(abs((moving^M[k]).volume()) for k in ('tray','bearing_L','bearing_R')))
extra=abs((rotated(p['angle']+1)^M['tray']).volume())
report['swing']={'axis':ax.tolist(),'from_deg':0,'to_deg':p['angle'],'step_deg':float(angles[1]),'samples':len(angles),'max_overlap_mm3':max(vols),'overtravel_1deg_mm3':extra,'stop_depth':md.stop_depth(p)}
# Equate minimum signed heights of open stand and case on a flat table.
foot=rotated(p['angle']).to_mesh().vert_properties[:,:3].astype(float)
shell=np.vstack([m.vertices for n,m in items.items() if n!='rocker'])
l,h=0,math.pi/2
for i in range(55):
    mid=(l+h)/2; norm=[0,math.cos(mid),math.sin(mid)]
    if (foot@norm).min()>(shell@norm).min(): l=mid
    else: h=mid
report['table']={'face_above_horizontal_deg':90-math.degrees(mid),'table_normal':norm,'height_origin_mm':float(-(shell@norm).min()),'rear_foot':foot[np.argmin(foot@norm)].tolist(),'front_contact':shell[np.argmin(shell@norm)].tolist()}
print(report['swing'],report['table']); (dst/'checks'/'validation.json').write_text(json.dumps(report,indent=2))
assert not hits and max(vols)<1e-4 and extra>.001
