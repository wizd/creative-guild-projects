"""Independent re-import, motion sampling and load screens. MIT. No material certification."""
import json,sys,math,itertools
from pathlib import Path
from studio import tm,rotation,np,mf,cq,SimpleNamespace

def main(out):
    p=SimpleNamespace(**json.loads((out/'src/params.json').read_text()))
    g=9.81; parts={}; mass={}; bygroup={}; verts={}; volerrors=[]
    for f in sorted((out/'parts').glob('*.stl')):
        m=tm.load_mesh(f);s=cq.importers.importStep(str(f.with_suffix('.step'))).val()
        assert m.is_volume and m.body_count==1 and s.isValid() and len(s.Solids())==1
        assert abs(m.bounds[0,2])<1e-4 and m.extents.max()<=220
        volerrors.append(abs(m.volume/s.Volume()-1));parts[f.stem]=round(float(m.volume*.00124),2)
    scene=tm.load_scene(out/'assembly.glb'); sup=cq.importers.importStep(str(out/'assembly.step')).val();assert sup.isValid()
    assert len(sup.Solids())==len(scene.geometry)
    for k,m in scene.geometry.items():
        m=m.copy().apply_scale(1000).apply_transform(rotation(90,[0,0,0],[1,0,0])); assert m.is_volume,k
        density=1.24 if k in parts else 2.70 if 'rail' in k or k in ['H_socket','H_sole','H_plate','H_band','H_brake'] else 1.25 if 'liner' in k or 'gasket' in k or 'pad' in k or k=='C_sole' else 7.85
        kg=m.volume*1e-6*density; mass[k]=[kg,float(m.center_mass[0])]
        verts[k]=m.vertices;bygroup[k]=mf.Manifold(mf.Mesh(np.asarray(m.vertices,dtype=np.float32),np.asarray(m.faces,dtype=np.uint32)))
        assert bygroup[k].status()==mf.Error.NoError
    # Test cross-group pairs during the fold. Rigid internal pairs were tested in studio.py.
    fixed={k:v for k,v in bygroup.items() if k[0] in 'AC'}; moving={k:v for k,v in bygroup.items() if k[0] in 'BH'}
    def bbox(v):return tuple(v.bounding_box())
    detail=[];errs=[]; fboxes={k:bbox(v) for k,v in fixed.items()}
    for angle in range(-180,181,5):
        T=rotation(angle,(p.reach/2,0,0))[:3,:];high=0;count=0
        for key,v in moving.items():
            a=v.transform(T);aa=bbox(a)
            for k,b in fixed.items():
                bb=fboxes[k]
                if any(aa[i+3]<bb[i]+1e-4 or bb[i+3]<aa[i]+1e-4 for i in range(3)):continue
                vol=abs((a^b).volume());count+=1;high=max(high,vol)
                if vol>.01:errs.append([angle,k,key,vol])
        detail.append([angle,count,round(high,6)])
    print('sweep',len(detail),'largest volume',max(v[-1] for v in detail),'hits',errs[:8]);assert not errs
    (out/'checks/fold.json').write_text(json.dumps(dict(columns=['elbow_deg','candidates','max_overlap_mm3'],pairs_per_pose=len(moving)*len(fixed),samples=detail),indent=1))
    total=sum(kg for k,(kg,x) in mass.items() if k[0]!='C');payload=1.2
    M0=payload*g*p.reach/1000;Mself=sum(kg*x*g/1000 for k,(kg,x) in mass.items() if k[0]!='C')
    M=M0+Mself; I=2*p.bar_t*p.bar_h**3/12; L=p.reach; E=69000
    shaft=7.92
    screening=dict(payload_kg=payload,moving_mass_est_kg=total,load_N=payload*g,tip_Nm=M0,arm_Nm=Mself,total_Nm=M,
                   two_rails_I_mm4=I,gross_MPa=M*1000*p.bar_h/(2*I),ideal_tip_only_mm=payload*g*L**3/(3*E*I),
                   two_bearing_force_N=M*1000/(p.H-p.seat_h),pin_couple_N=M*1000/(p.pin_b-p.pin_a),
                   axle_nominal_MPa=32*M*1000/(math.pi*shaft**3),jaw_N_at_25mm=M*1000/25,
                   head_Nm_100mm=payload*g*.1,head_tooth_N_at_15mm=payload*g*.1/.015,
                   printed_g=parts,printed_total_g=sum(parts.values()),step_stl_max_volume_diff_percent=max(volerrors)*100,
                   step_solid_count=len(sup.Solids()),arm_max_z_mm=max(verts[k][:,2].max() for k in verts if k[0] in 'AB'),
                   clear_at_180_mm=p.step_z-p.H-p.lid_t)
    (out/'checks/engineering.json').write_text(json.dumps(screening,indent=2));print(screening)
if __name__=='__main__':main(Path(sys.argv[1]))
