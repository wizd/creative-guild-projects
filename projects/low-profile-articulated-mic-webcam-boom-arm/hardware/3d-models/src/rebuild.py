"""Open-source rebuild entry point, independent of the optional cad command. MIT."""
import sys, json, shutil
from pathlib import Path
import ezdxf
import studio, plates, validate, model
from studio import cq,tm,np,SimpleNamespace

def drilling(out,data):
    p=SimpleNamespace(**data); L=p.reach/2; length=L-2*p.bar_start
    doc=ezdxf.new('R2010');doc.units=ezdxf.units.MM; space=doc.modelspace()
    space.add_lwpolyline([(0,0),(length,0),(length,p.bar_h),(0,p.bar_h)],close=True)
    for x in [p.pin_a,p.pin_b,L-p.pin_b,L-p.pin_a]:space.add_circle((x-p.bar_start,p.pin_z-p.bar_z),3.15)
    f=out/'reference/rail_1to1.dxf';doc.saveas(f);audit=ezdxf.readfile(f).audit();assert not audit.has_errors

def build_all(out,config,render=False):
    data=json.loads(config.read_text()); values=model.build(data)
    for path in ['parts','src','checks','reference','plates','renders']:(out/path).mkdir(parents=True,exist_ok=True)
    (out/'src/params.json').write_text(json.dumps(data,indent=2))
    for k,d in values.items():
        s=d['shape'];assert s.val().isValid() and len(s.solids().vals())==1
        cq.exporters.export(s,str(out/'parts'/(k+'.step')))
        m=studio.mesh(s);m.apply_transform(tm.transformations.euler_matrix(*np.radians(d['print_rotate']),axes='sxyz'))
        a,b=m.bounds;m.apply_translation([-(a[0]+b[0])/2,-(a[1]+b[1])/2,-a[2]])
        m.export(out/'parts'/(k+'.stl'))
    studio.main(config,out);plates.main(out);validate.main(out);drilling(out,data)
    if render:
        from views import show
        for k in ['hero','working','exploded','folded','extended','routing','detail']:show(out,k)

if __name__=='__main__':
    src=Path(__file__).resolve().parent
    if len(sys.argv)<2:raise SystemExit('python src/rebuild.py NEW_FOLDER [parameters.json] [--render]')
    out=Path(sys.argv[1]);config=Path(sys.argv[2]) if len(sys.argv)>2 and sys.argv[2]!='--render' else src/'params.json'
    if out.exists() and any(out.iterdir()):raise SystemExit('Choose an empty destination.')
    build_all(out,config,'--render' in sys.argv)
