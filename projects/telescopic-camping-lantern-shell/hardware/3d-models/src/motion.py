"""Pose sweep from the travel assembly, including proxy hardware (mm)."""
from pathlib import Path
import sys, json, itertools, math
import manifold3d as mf
import numpy as np
import trimesh as tr
M=mf.Manifold

def read(path):
    scene=tr.load(path,force='scene'); out={}
    for name,m in scene.geometry.items():
        shape=M(mf.Mesh(vert_properties=m.vertices.astype('float32'),tri_verts=m.faces.astype('uint32')))
        assert shape.status()==mf.Error.NoError,name
        out[name]=shape.rotate((90,0,0))
    return out

def rz(m,angle): return m.rotate((0,0,angle))
def cyl(r,h,x,y,z,axis='z'):
    return M.cylinder(h,r,r,64).rotate({'z':(0,0,0),'x':(0,90,0),'y':(-90,0,0)}[axis]).translate((x,y,z))

def spin(m,angle,x,z):
    return m.translate((-x,0,-z)).rotate((0,angle,0)).translate((x,0,z))

def cube(w,d,h,x,y,z):return M.cube((w,d,h),True).translate((x,y,z))

def hardware(p,open_legs):
    h=p['hub_h']; z=p['leg_z']; x=p['leg_r']; H=p['crown_z']; A=p['pivot_r']; R=p['body_d']/2
    w,d,l=p['holder']; a,b,c=p['pcb']; out={}
    out['pack']=cube(w,d,l,0,0,h+l/2+p['holder_gap'])
    out['pcb']=cube(a,b,c,-R+p['panel_depth']+a/2,0,p['pcb_z'])
    out['button']=cyl(6,14,-R,0,p['switch_z'],'x')
    out['optic']=cyl(8,8,0,0,p['top_z']-p['torch_depth']+.1)
    out['nut']=M.cylinder(5.6,11.15/math.sqrt(3),11.15/math.sqrt(3),6).translate((0,0,h-p['nut_depth']+.1))
    for i,angle in enumerate(p['key_angles']):
        phi=i*120; ht=([p['seat_top']]+p['tube_top'])[i]-p['collar_h']/2
        start=p['tube_r'][i]-p['key_depth']+.03
        out['bolt'+str(i)]=rz(cyl(2,10,start,0,ht,'x')+cyl(3.5,4,start+10,0,ht,'x'),angle)
        out['mag'+str(i)]=rz(cyl(5,3,p['mag_r'],0,.2),phi)
        out['leg_axis'+str(i)]=rz(cyl(1.5,24,x,-12,z,'y')+cyl(2.75,2,x,-12,z,'y')+cyl(3.15,3,x,10,z,'y'),phi)
        out['head_axis'+str(i)]=rz(cyl(1.5,24,A,-12,H,'y')+cyl(2.75,2,A,-12,H,'y')+cyl(3.15,3,A,10,H,'y'),phi)
        out['cob'+str(i)]=rz(cyl(p['cob_d']/2,3,A-p['blade_t']/2+2.5,0,H-(p['blade_l']+p['blade_shoulder'])/2,'x'),phi)
        if open_legs: out['peg'+str(i)]=rz(cyl(1,26,x+p['detent_x'],-13,z+p['detent_z'],'y'),phi)
    return out

def audit(path):
    p=json.load(open(path/'params.json')); parts=read(path/'assembly.glb'); HW=hardware(p,False)
    conflicts={}; counts={}; max_vol={}; bb=lambda m:np.array(m.bounding_box()).reshape((2,3))
    def check(tag,m,n):
        counts[tag]=counts.get(tag,0)+1
        a,b=bb(m),bb(n)
        if np.any((a[0]>b[1])|(b[0]>a[1])):return
        v=abs((m^n).volume()); max_vol[tag]=max(max_vol.get(tag,0),v)
        if v>.001:conflicts.setdefault(tag,[]).append(round(v,5))
    items={**parts,**HW}
    for (k,m),(j,n) in itertools.combinations(items.items(),2):
        if j in HW:check(k+'/'+j,m,n)
    for deg in np.linspace(0,p['spread'],30):
        leg=spin(parts['leg_1'],deg,p['leg_r'],p['leg_z'])
        for label in ['hub','case','leg_axis0','leg_2','leg_3']:
            check('swing/'+label,leg,items[label])
    peg=hardware(p,True)['peg0']
    for label,mesh in [('hub',parts['hub']),('leg',leg),('bolt',HW['leg_axis0'])]:check('peg/'+label,peg,mesh)
    for deg in range(0,181,5):
        for key in ['leaf_1','lens_1','cob0']:
            part=spin(items[key],-deg,p['pivot_r'],p['crown_z'])
            for label in ['crown','mast_2','mast_3','mast_1','case','dial_1','dial_2','dial_3','head_axis0','leaf_2','leaf_3']:
                check('tilt/'+key+'/'+label,part,items[label])
    for i in range(3):
        for offset in np.linspace(0,p['travel'][i],15):
            mast=parts['mast_'+str(i+1)].translate((0,0,offset))
            check('stroke'+str(i),mast,HW['bolt'+str(i)])
            check('sleeve'+str(i),mast,parts['case' if i==0 else 'mast_'+str(i)])
    return dict(pairs=sum(counts.values()),leg_samples=30,tilt_samples=37,stroke_samples=15,max_intersection_mm3=max(max_vol.values()),conflicts=conflicts)
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1])),indent=2))
