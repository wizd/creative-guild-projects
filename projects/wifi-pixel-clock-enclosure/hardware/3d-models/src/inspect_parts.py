"""Read and verify the published files, including mock electronic component fits."""
from pathlib import Path
import json, itertools
import trimesh as tm
import numpy as np
import manifold3d as mf
import cadquery as cq
from math import sin,cos,radians
root=Path(__file__).resolve().parent.parent
p=json.loads((root/'src/params.json').read_text())
scene=tm.load_scene(root/'assembly.glb')
parts=scene.geometry
check={}
for name,mesh in parts.items():
    base=root/'parts'/name
    stl=tm.load_mesh(base.with_suffix('.stl'))
    step=cq.importers.importStep(str(base.with_suffix('.step'))).val()
    packed=tm.load_scene(base.with_suffix('.3mf')).to_mesh()
    assert step.isValid() and len(step.Solids())==1, name
    assert stl.is_volume and mesh.is_volume and packed.is_volume and stl.body_count==1
    assert abs(stl.bounds[0,2])<1.e-4
    assert np.allclose(packed.extents,stl.extents,atol=0.001)
    assert max(abs(t.volume/step.Volume()-1) for t in (mesh,stl,packed))<0.001
    box=step.BoundingBox()
    assert np.allclose([box.xlen,box.zlen,box.ylen],mesh.extents,atol=0.002)
    if name=='diffuser_frame':
        assert mesh.euler_number==2-2*int(p['count'])**2
    check[name]={'step_mm3':round(step.Volume(),2),'solid':True,'stl_mm':stl.extents.round(3).tolist(),'3mf_valid':True,
                 'volume_difference_percent':round(100*abs(stl.volume/step.Volume()-1),6)}
    print(name,check[name],flush=True)
for filename in [root/'parts.3mf',*sorted((root/'plates').glob('*.3mf'))]:
    plate=tm.load_scene(filename)
    if filename.name=='parts.3mf':
        assert len(plate.geometry)==len(parts)
    else:
        assert max(plate.extents)<=256 and plate.bounds.min()>=-1.e-4 and plate.bounds.max()<=256
    assert all(g.is_volume for g in plate.geometry.values())
    check[filename.name]=[len(plate.geometry),plate.extents.round(3).tolist()]

def man(mesh):
    result=mf.Manifold(mf.Mesh(np.asarray(mesh.vertices,np.float32),np.asarray(mesh.faces,np.uint32)))
    assert result.status()==mf.Error.NoError
    return result

models={name:man(mesh) for name,mesh in parts.items()}
back=-p['depth']/2
z=back+p['back']+p['tape']
board_top=-back-p['lip']-p['lens']-p['grid']
board=board_top-p['pcb']
def box(w,h,t,x,y,z):
    return mf.Manifold.cube((w,h,t)).translate((x-w/2,y-h/2,z))
things={'pcb':box(p['matrix'],p['matrix'],p['pcb'],0,0,board)}
for name in ('esp','power'):
    things[name]=box(*p[name],*p[name+'_pos'],z)
# conservative square 12 x 12 body including nut zone, 23 deep, 8.0 mm round barrel
side=p['size']/2-p['wall']
things['jack_body']=box(p['jack_len'],p['jack_body'],p['jack_body'],side-p['jack_len']/2,p['jack_z'],back+p['jack_d']-p['jack_body']/2)
things['jack_thread']=mf.Manifold.cylinder(p['wall']+2,4,4,64).rotate((0,90,0)).translate((side,p['jack_z'],back+p['jack_d']))
n=int(p['count']);pitch=p['matrix']/n
things['LEDs']=mf.Manifold.compose([box(p['led'],p['led'],p['led_h'],(i-(n-1)/2)*pitch,(j-(n-1)/2)*pitch,board_top) for i,j in itertools.product(range(n),repeat=2)])
# compressible pads are omitted here. Test a screw core up to the pilot and its head.
for x,y in itertools.product([-p['screw_xy'],p['screw_xy']],repeat=2):
    sh=mf.Manifold.cylinder(p['joint']-p['recess'],1.5,1.5,48).translate((x,y,back+p['recess']))
    hd=mf.Manifold.cylinder(2.5,3,3,48).translate((x,y,back+p['recess']-2.5))
    things[f'screw_{x}_{y}']=hd+sh
vols={}
for (name,a),(other,b) in itertools.combinations({**models,**things}.items(),2):
    vol=abs((a^b).volume())
    assert vol<0.01,(name,other,vol)
    vols[name+' / '+other]=round(vol,6)
check['intersections_mm3']=vols
angle=radians(p['tilt'])
# In desktop pose the foot bottom is horizontal. Check contact width and nominal projected COM.
up=np.array([0,cos(angle),sin(angle)])
hor=np.array([0,sin(angle),-cos(angle)])
for name in ['stand_left','stand_right']:
    v=parts[name].vertices
    heights=v@up
    contact=v[heights<heights.min()+0.001]@hor
    assert np.ptp(contact)>70
    check[name]['foot_contact_mm']=round(float(np.ptp(contact)),2)
    check[name]['floor']=round(float(heights.min()),3)
    check[name]['support']=[round(float(contact.min()),2),round(float(contact.max()),2)]
    assert contact.min()<0<contact.max()
assert check['stand_left']['floor']==check['stand_right']['floor']
check['case_w_h_d_mm']=np.ptp(np.vstack([parts[n].vertices for n in parts if 'stand' not in n]),axis=0).round(3).tolist()
check['desk_w_h_d_mm']=np.ptp(np.vstack([m.vertices for m in parts.values()])@np.array([[1,0,0],up,hor]).T,axis=0).round(3).tolist()
print('Checked pairs:',len(vols),'maximum overlap mm3:',max(vols.values()),'desk dimensions:',check['desk_w_h_d_mm'])
(root/'checks/verification.json').write_text(json.dumps(check,indent=2))
