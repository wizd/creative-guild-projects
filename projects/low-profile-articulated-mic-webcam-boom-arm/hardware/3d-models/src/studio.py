"""BoomArm Studio | build reference hardware, pose checks and exports. MIT.
Run with cadpython studio.py <source params.json> <delivery folder>.
Fasteners use nominal envelopes with relieved fits, no helix. Desk used for clearance only.
"""
from pathlib import Path
import json,sys,itertools
import numpy as np
import trimesh as tm
import manifold3d as mf
from model import build,box,cyl,yc,hexagon,yhex,cq,SimpleNamespace,ORANGE
from math import pi

BLACK='#192735'; SILVER='#BBC7CE'; IRON='#697B8B'; BRASS='#E3A966'; RUBBER='#243039'

def ring(r,ri,a,b): return cyl(r,a,b).cut(cyl(ri,a-1,b+1))
def yr(r,ri,a,b): return yc(r,a,b).cut(yc(ri,a-1,b+1))
def nut(af,ri,a,b): return hexagon(af,a,b).cut(cyl(ri,a-1,b+1))
def ynut(af,ri,a,b): return yhex(af,a,b).cut(yc(ri,a-1,b+1))
def roundhead(r,a,b,af):
    return cyl(r,a,b).edges('>Z').fillet((b-a)*.5).cut(hexagon(af,(a+b)/2,b+1))
def button(r,a,b,af):
    return roundhead(r,-b,-a,af).rotate((0,0,0),(1,0,0),90)

def hardware(p,put):
    L=p.reach/2; t=p.desk; w=p.W/2; bottom=-t-p.stud_set-p.stud_l
    put('C_pad',box(-33,30,-30,30,0,p.pad).edges('|Z').fillet(4).cut(cyl(11.2,-1,p.pad+1)),RUBBER)
    put('C_sole',cyl(21,-t-p.pad,-t),RUBBER)
    put('C_button',cyl(9,-t-p.stud_set,-t-p.pad-p.cup_h+p.cup_depth),SILVER)
    put('C_screw',cyl(5.95,bottom,-t-p.stud_set).edges().chamfer(.6),SILVER)
    put('C_thread',nut(19,6,-p.gap-10,-p.gap),SILVER)
    put('C_drive',nut(19,6,bottom+p.wheel_lip,bottom+p.wheel_lip+10),IRON)
    n=bottom+p.wheel_lip+p.wheel_h
    put('C_jam',nut(19,6,n,n+10),SILVER)
    for name,x,z in [('A',0,p.arm_z),('B',L,p.arm_z+p.step_z)]:
        def at(k,s,c=IRON): put(name+'_'+k,s.translate((x,0,z)),c)
        low=p.pad-z if name=='A' else -p.step_z
        # Recessed locknut, washer, sleeve and ground shoulder. Shaft remains clear of desk.
        at('axle',cyl(3.96,low+.5,p.H+1.5),SILVER)
        at('cap',roundhead(7,p.H+1.5,p.H+5.9,5),IRON)
        at('upper_shim',ring(6,4.1,p.H,p.H+1.5),SILVER)
        at('lower_shim',ring(6,4.1,-2,0),SILVER)
        at('bush',ring(6,4.1,p.seat_h,p.H-p.seat_h),SILVER)
        at('liner',ring(20,12.5,-2,0),ORANGE)
        at('washer',ring(9,4.25,low+p.m8_depth-1.5,low+p.m8_depth),SILVER)
        at('lock',nut(13,4.1,low+p.m8_depth-8,low+p.m8_depth-1.5),IRON)
        for j,zz in enumerate([0,p.H-p.seat_h]):
            for k,r,u,c in [('inner',6,4,SILVER),('shield',9.25,6.05,BLACK),('outer',11,9.30,SILVER)]:
                recess=.35 if k=='shield' else 0
                at('608_'+str(j)+k,ring(r,u,zz+recess,zz+p.seat_h-recess),c)
        pins=[p.pin_a,p.pin_b,L-p.pin_b,L-p.pin_a]
        for side in [-1,1]:
            v=side*p.bar_y
            rail=box(p.bar_start,L-p.bar_start,v-p.bar_t/2,v+p.bar_t/2,p.bar_z,p.bar_z+p.bar_h)
            for i in pins: rail=rail.cut(yc(3.15,v-p.bar_t,v+p.bar_t,i,p.pin_z))
            at('rail_'+str(side),rail,SILVER)
        for j,i in enumerate(pins):
            def pin(k,s,c): at('tie_'+str(j)+'_'+k,s.translate((i,0,p.pin_z)),c)
            pin('shank',yc(2.97,-w-1.5,55-w-1.5),SILVER)
            pin('cap',button(5.25,-w-4.8,-w-1.5,4),IRON)
            pin('face',yr(6,3.2,-w-1.5,-w),SILVER)
            pin('back',yr(6,3.2,w,w+1.5),SILVER)
            pin('lock',ynut(10,3.1,w+1.5,w+7.5),IRON)
    origin=(p.reach,0,p.arm_z+p.step_z+p.H/2)
    def head(k,s,c=IRON): put('H_'+k,s.translate(origin),c)
    face=p.disc_y-p.m6_washer; rear=p.rim+1.5
    head('stud',yc(2.97,rear-60,rear),SILVER)
    head('bolt',yhex(10,rear,rear+4),IRON)
    head('washer',yr(7,3.2,p.rim,rear),SILVER)
    head('clutch',yr(8,3.2,face,p.disc_y),SILVER)
    head('dialnut',ynut(10,3.1,face-p.grip+1,face-p.grip+p.m6_depth),IRON)
    sy=(p.disc_y-p.split)/2
    def seat(k,s,c=IRON): head(k,s.translate((0,sy,p.shelf+p.shelf_t)),c)
    seat('camera_pin',cyl(3.14,-p.shelf_t,12.7-p.shelf_t),SILVER)
    seat('camera_hex',hexagon(11.1,-p.shelf_t-4,-p.shelf_t),SILVER)
    # Reference swivel with a 22 mm ball, front lock and 1/4-20 socket. All envelope dimensions are procurement limits.
    seat('sole',ring(15,3.3,0,5).edges('>Z').chamfer(.6),BLACK)
    seat('band',cyl(14.4,5,7),ORANGE)
    socket=cyl(15,7,27).edges('>Z').fillet(1.8).cut(cq.Workplane().sphere(11.15).translate((0,0,19))).cut(cyl(9,19,29))
    seat('socket',socket,BLACK)
    seat('pivot',cq.Workplane().sphere(11).union(cyl(4,9,19)).translate((0,0,19)),SILVER)
    seat('plate',cyl(16,38,44).edges().chamfer(.8),BLACK)
    seat('gasket',cyl(14,44,45),RUBBER)
    seat('quarter',cyl(3.14,45,50.5).edges('>Z').chamfer(.35),BRASS)
    seat('lock',yc(3.5,-20,-14,0,18).cut(cyl(15,7,27)),IRON)
    seat('brake',yc(8,-29,-20,0,18).edges().chamfer(.8),ORANGE)
    # Freely interchangeable accessory bushings, exported separately from the installed 1/4 inch configuration.
    for key,diam,h in [('3_8',9.525,9),('5_8',15.875,11)]:
        part=cyl(12,0,8).edges().chamfer(.6).union(cyl(diam/2,8,8+h).edges('>Z').chamfer(.4)).cut(cyl(3.3,-1,6.5))
        seat('adapter_'+key,part.translate((0,0,45)),BRASS)

def mesh(s):
    v,f=s.val().tessellate(.015,.12)
    obj=tm.Trimesh(np.array([i.toTuple() for i in v]),np.asarray(f),process=True)
    obj.update_faces(obj.nondegenerate_faces())
    obj.remove_unreferenced_vertices()
    return obj

def rotation(deg,point,axis=(0,0,1)):
    return tm.transformations.rotation_matrix(deg*pi/180,axis,point)

def matrices(p,base,elbow,pitch,ball=0):
    a=rotation(base,[0,0,0]); b=a@rotation(elbow,[p.reach/2,0,0]); z=p.arm_z+p.step_z+p.H/2
    h=b@rotation(pitch,[p.reach,0,z],[0,1,0]); j=h@rotation(ball,[p.reach,(p.disc_y-p.split)/2,z+p.shelf+p.shelf_t+19],[1,0,0])
    return dict(C=np.eye(4),A=a,B=b,H=h,J=j)
def group(k):
    return 'J' if k in ('H_quarter','H_pivot','H_plate','H_gasket') or k.startswith('H_adapter') else k[0]

def placed(p,meshes,angles,adapt=''):
    M=matrices(p,*angles)
    return {k:s.copy().apply_transform(M[group(k)]) for k,s in meshes.items() if not k.startswith('H_adapter') or k=='H_adapter_'+adapt}

def export_glb(meshes,colors,path):
    scene=tm.Scene()
    for k,s in meshes.items():
        ob=s.copy().apply_transform(rotation(-90,[0,0,0],[1,0,0])).apply_scale(.001)
        metallic=.67 if colors[k] in (SILVER,BRASS,IRON) else .12
        ob.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(baseColorFactor=list(bytes.fromhex(colors[k][1:]))+[255],metallicFactor=metallic,roughnessFactor=.36))
        scene.add_geometry(ob,geom_name=k,node_name=k)
    scene.export(str(path))

def solid(m):
    r=mf.Manifold(mf.Mesh(np.ascontiguousarray(m.vertices,dtype=np.float32),np.ascontiguousarray(m.faces,dtype=np.uint32)))
    assert r.status()==mf.Error.NoError
    return r

def inspect(p,meshes):
    # Use a common rigid frame for each pair to avoid round-off from global yaw.
    fixed={k:solid(v) for k,v in meshes.items()}
    poses=[(0,0,0,0,''),(30,-60,20,10,'3_8'),(90,90,40,-10,'5_8'),(180,-135,0,0,''),(270,165,20,0,''),(0,180,0,0,''),(0,-180,60,10,'5_8'),(360,0,60,-10,'3_8')]
    cache={}; out=[]
    for base,elbow,pitch,ball,ad in poses:
        angles=(base,elbow,pitch,ball); M=matrices(p,*angles)
        keys=[k for k in meshes if not k.startswith('H_adapter') or k=='H_adapter_'+ad]; collisions=[]; tested=0; highest=0.
        # Test rigid groups once and reuse identical local transforms.
        lookup={}
        for g in M:
            for h in M: lookup[g,h]=np.round(np.linalg.inv(M[g])@M[h],9)
        boxes={k:fixed[k].transform(M[group(k)][:3,:]).bounding_box() for k in keys}
        for a,b in itertools.combinations(keys,2):
            aa=boxes[a]; bb=boxes[b]
            if any(aa[i+3]<=bb[i]+1e-7 or bb[i+3]<=aa[i]+1e-7 for i in range(3)): continue
            rel=lookup[group(a),group(b)]; ck=(a,b,rel.tobytes()); tested+=1
            if ck not in cache:cache[ck]=abs((fixed[a]^fixed[b].transform(rel[:3,:])).volume())
            v=cache[ck];highest=max(v,highest)
            if v>.01:collisions.append([a,b,round(v,5)])
        out.append(dict(angles=angles,adapter=ad or '1_4',parts=len(keys),pairs=len(keys)*(len(keys)-1)//2,boolean_candidates=tested,max_volume=round(highest,7),collisions=collisions))
        print(out[-1],flush=True)
    return out

def main(config,out):
    data=json.loads(config.read_text()); p=SimpleNamespace(**data); things=build(data); printed=set(things)
    def put(k,s,c): things[k]=dict(shape=s,color=c)
    hardware(p,put)
    meshes={k:mesh(d['shape']) for k,d in things.items()}; colors={k:d['color'] for k,d in things.items()}
    for k,m in meshes.items(): assert m.is_volume,k
    for k in ['A_rail_1','H_adapter_3_8','H_adapter_5_8']:
        cq.exporters.export(things[k]['shape'],str(out/('reference/'+k+'.step')))
    ass=cq.Assembly(name='BoomArm_105')
    for k,d in things.items():
        if not k.startswith('H_adapter'):ass.add(d['shape'],name=k,color=cq.Color(*(i/255 for i in bytes.fromhex(d['color'][1:]))))
    ass.export(str(out/'assembly.step'))
    export_glb(placed(p,meshes,(0,0,0)),colors,out/'assembly.glb')
    # Desk edge projects 38 mm beyond the pivot. Include it in interference tests only.
    meshes['C_desk']=mesh(box(-38,700,-700,700,-p.desk,0))
    results=inspect(p,meshes)
    desk=[]
    for t in [15,32,55]:
        variant=dict(data,desk=t); q=SimpleNamespace(**variant); frame=meshes['C_frame']; case={'C_frame':frame,'C_desk':mesh(box(-38,700,-500,500,-t,0))}
        def gather(k,s,c,*a):
            if k.startswith('C_'):case[k]=mesh(s)
        from model import clamp
        clamp(q,gather);hardware(q,gather);case.update({k:v for k,v in meshes.items() if k in ['A_lock','A_axle','A_washer']})
        volumes={}
        for k,b in itertools.combinations(case,2):
            ma,mb=case[k],case[b]
            if np.any(ma.bounds[1]<=mb.bounds[0]+1e-7) or np.any(mb.bounds[1]<=ma.bounds[0]+1e-7): continue
            common=abs((solid(ma)^solid(mb)).volume())
            if common>.01: volumes[k+'/'+b]=round(common,6)
        desk.append(dict(desk=t,pressure_shoe_to_jaw=p.gap-t-p.pad-p.cup_h,collisions=volumes))
    print(desk); (out/'checks/poses.json').write_text(json.dumps(dict(threshold_mm3=.01,poses=results,clamp=desk),indent=2))
    assert all(not r['collisions'] for r in results+desk)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
