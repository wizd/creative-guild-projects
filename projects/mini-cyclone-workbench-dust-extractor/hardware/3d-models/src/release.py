"""MIT • CycloneBench 35. Run with Python and CadQuery, no cad CLI required.
python src/release.py rebuild [alternate-params.json]
Print coordinates are bed aligned. STEP and glTF use mm, Z and Y up respectively.
REF_ objects are visual envelopes for purchased components, never sliced.
"""
import sys, json, math, itertools
from pathlib import Path
import numpy as np
import trimesh as tr
import cadquery as cq
from model import PARAMS,build,block,cyl,pose,along_y,point,turned,INK,STEEL,ORANGE,FOG

DARK='#1C2530'; METAL='#95A6B1'; RUBBER='#303B46'

def hardware(p):
    refs={}
    def add(n,s,c=DARK):refs['REF_'+n]=dict(shape=s,color=c)
    a=p['fan_w']; z=p['deck']+p['plenum_h']+p['case_h']+p['flange_t']; h=p['fan_h']; top=z+h+p['grille_h']
    radius=p['fan_cut']/2
    fan=block(a,a,h,z,r=5).cut(cyl(radius,z-1,h+2))
    for i,(x,y) in enumerate(itertools.product([-p['fan_pitch']/2,p['fan_pitch']/2],repeat=2)):
        fan=fan.cut(cyl(p['through']/2,z-1,h+2,x,y))
        screw=cyl(3.9,top,3,x,y).edges('>Z').fillet(.5).cut(cq.Workplane('XY',origin=(x,y,top+1)).polygon(6,3.6).extrude(3))
        add('M4_'+str(i),screw.union(cyl(2,top-35,35,x,y)),METAL)
    add('axial_120',fan)
    rotor=cyl(18,z+4,h-6).edges('>Z').fillet(1)
    for i in range(9):
        blade=cq.Workplane('XY',origin=(0,0,z+h/2)).moveTo(16,-5).threePointArc((34,-8),(54,6)).threePointArc((53,14),(49,19)).threePointArc((31,7),(16,4)).close().extrude(2.5).rotate((0,0,0),(0,0,1),40*i)
        rotor=rotor.union(blade)
    add('rotor_envelope',rotor,'#596671')
    base=p['deck']+p['plenum_h']; rail=p['rail']; mw=p['media']; floor=base+rail+p['slide_seal']; ht=floor+rail+p['pad']
    def seal(w,h,z,inner):return block(w,w,h,z,r=3).cut(block(inner,inner,h+2,z-1,r=3))
    add('tray_seal',seal(mw,p['slide_seal'],base+rail,p['port']),RUBBER)
    add('media_seal',seal(mw,p['pad'],floor+rail,p['port']),RUBBER)
    add('HEPA',block(mw,mw,p['hepa'],ht),'#FFF4D5')
    add('carbon',block(mw,mw,p['carbon'],ht+p['hepa']),'#343841')
    y=-p['head']/2-p['seal']-p['face_t']; mid=base+p['case_h']/2
    for s in [-1,1]:
        x=p['thumb_x']*s
        add('thumb_'+str(s),along_y(4.75,y-4,y,x,mid).edges('<Y').fillet(.6).union(along_y(1.5,y,y+10,x,mid)),DARK)
    fw=p['media']+2*(p['media_gap']+p['drawer_side']+p['drawer_gap']);fy=-p['head']/2-p['seal']/2
    add('door_seal',block(fw+5.2,p['seal'],p['case_h']+3,base,y=fy).cut(block(fw,p['seal']+2,p['case_h']-rail,base+rail,y=fy)),RUBBER)
    add('cup_seal',cyl(p['cup_r']-1.5,p['cap_z']-p['seal'],p['seal']).cut(cyl(p['neck_r']+2,p['cap_z']-2*p['seal'],3*p['seal'])),RUBBER)
    y=p['box_y']-p['box_d']/2-p['panel'];x=p['box_x'];t=p['base_t']; k=t+p['knob_z'];j=t+p['jack_z']
    add('dial',along_y(p['speed_knob']/2,y-14,y-1,x,k).edges('<Y').fillet(1.2),DARK)
    add('dial_bezel',along_y(12.5,y-1,y,x,k),ORANGE)
    add('pointer',block(1.65,.4,7,k+3,x,y-14.2),ORANGE)
    add('control_envelope',block(28,22,26,k-13,x,y+p['panel']+11), '#3E8E83')
    add('DC_socket',along_y(8,y-2.5,y,x,j).union(along_y(5.9,y,y+18,x,j)).cut(along_y(3.4,y-3,y+11,x,j)))
    add('DC_pin',along_y(1,y-2,y+11,x,j),METAL)
    for i in range(p['index_count']):
        angle=math.radians(p['stop_angle']*(2*i/(p['index_count']-1)-1)); R=p['index_radius']
        add('ink_'+str(i),along_y(.8,y+.05,y+.45,x+R*math.sin(angle),k+R*math.cos(angle)),INK)
    here=(-p['eccentric'],p['pivot_y'],p['inlet_z']); r=p['socket_od']/2-p['band_depth']+.08
    z0=p['lip']-p['edge']*2-p['band_width']/2
    for i,a in enumerate([0]+p['angles']):
        if i:here=tuple(u+v for u,v in zip(here,point(a,(0,0,p['pitch']))))
        strap=turned([(r,z0-1.8),(r+1,z0-1.8),(r+1,z0+1.8),(r,z0+1.8)])
        add('tie_'+str(i),pose(strap,a,here),'#E58B48' if i in [0,len(p['angles'])] else '#637987')
    return refs

# One group per bed. Each triplet is part name, low X and low Y, in mm.
BEDS=[ [('cheek_left',12,8),('cheek_right',12,99),('pod',15,197,90)],
       [('plenum',10,10),('inlet',180,12)], [('drawer',12,12)], [('crown',65,65)],
       [('sole',10,10)]+[('link_'+str(i+1),x,y) for i,(x,y) in enumerate([(184,10),(184,71),(184,132),(10,188),(71,188),(132,188)])],
       [('flange',53,53)], [('cup',88,88)],
       [('collar',16,14),('finder',116,16),('bell',20,127),('pull',119,135)],
       [('cyclone',15,13),('dash',162,19),('fascia',22,175)], [('sleeve',53,53)] ]

def plates(folder,meshes):
    allplates=tr.Scene(); done=[]
    for i,bed in enumerate(BEDS):
        row=tr.Scene(); boxes=[]
        for n,x,y,*ang in bed:
            obj=meshes[n].copy()
            if ang:obj.apply_transform(tr.transformations.rotation_matrix(math.radians(ang[0]),[0,0,1]))
            obj.apply_translation(np.array([x,y,0])-obj.bounds[0]);lo,hi=obj.bounds
            assert max(hi)<256 and all(np.any((b[:2]+3<=lo[:2])|(hi[:2]+3<=a[:2])) for a,b in boxes), (i,n,'Repack BEDS')
            boxes.append(obj.bounds);done.append(n)
            row.add_geometry(obj,node_name=n,geom_name=n)
            allplates.add_geometry(obj.copy().apply_translation([270*(i%4),270*(i//4),0]),node_name=n,geom_name=n)
        row.export(folder/'plates'/f'A1_{i+1:02d}.3mf')
    assert sorted(done)==sorted(meshes)
    allplates.export(folder/'parts.3mf')

def release(folder,p):
    for sub in ('src','parts','plates','checks'): (folder/sub).mkdir(exist_ok=True,parents=True)
    (folder/'src/params.json').write_text(json.dumps(p,indent=1))
    printed=build(p); group={**printed,**hardware(p)}; scene=tr.Scene(); assy=cq.Assembly(name='CycloneBench'); flat={}
    for name,part in group.items():
        s=part['shape'].val(); assert s.isValid(),name
        col=part['color'];rgb=[int(col[i:i+2],16)/255. for i in (1,3,5)]; alpha=.42 if name=='cup' else 1.
        assy.add(s,name=name,color=cq.Color(*rgb,alpha))
        verts,faces=s.tessellate(.01,.1); mesh=tr.Trimesh([v.toTuple() for v in verts],faces)
        assert mesh.is_volume,name
        if name in printed:
            a=mesh.copy().apply_transform(tr.transformations.euler_matrix(*np.radians(part['print_rotate'])))
            a.apply_translation([-a.bounds.mean(axis=0)[0],-a.bounds.mean(axis=0)[1],-a.bounds[0,2]])
            flat[name]=a
            a.export(folder/'parts'/(name+'.stl'));cq.exporters.export(s,str(folder/'parts'/(name+'.step')))
        mat=tr.visual.material.PBRMaterial(name=name,baseColorFactor=rgb+[alpha],alphaMode='BLEND' if alpha<1 else 'OPAQUE',doubleSided=True,metallicFactor=.05,roughnessFactor=.46)
        mesh.visual=tr.visual.TextureVisuals(material=mat); mesh.apply_transform(tr.transformations.rotation_matrix(-math.pi/2,[1,0,0]))
        scene.add_geometry(mesh,node_name=name,geom_name=name)
    assy.export(str(folder/'assembly.step'));scene.export(folder/'assembly.glb'); plates(folder,flat)
    print('Printed',len(printed),'reference groups',len(group)-len(printed),'beds',len(BEDS))

if __name__=='__main__':
    p=PARAMS.copy()
    if len(sys.argv)>2:p.update(json.loads(Path(sys.argv[2]).read_text()))
    release(Path(sys.argv[1]),p)
