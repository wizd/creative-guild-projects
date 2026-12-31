"""Per-type 3MFs, machine-readable checklist and re-import tests. MIT."""
import sys,csv,json
from wood import *
import trimesh as tr
out=Path(sys.argv[1]);target=out/'3d_print'/'single';target.mkdir(exist_ok=True)
p=json.loads((out/'assembly/cad-check.json').read_text())['params'];q=json.loads((out/'assembly/verification.json').read_text());D=shapes(p)
with (out/'assembly/BOM.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    w=csv.writer(fp);w.writerow(['工艺','编号','名称或文件','数量','包络尺寸 mm','实体单重 g'])
    for i,loops in D.items():
        a,b=np.ptp(loops[0],axis=0);w.writerow(['3 mm 椴木',f'{i:02}',labels[i-1],q['wood_qty'][str(i)],f'{a:.2f} × {b:.2f} × {p["board"]}',''])
    for n,num in q['plate']['qty'].items():
        path=out/'parts'/n;s=cq.importers.importStep(str(path.with_suffix('.step'))).val();m=tr.load_mesh(path.with_suffix('.stl'));assert s.isValid() and len(s.Solids())==1 and m.is_volume and abs(s.Volume()/m.volume-1)<.001
        m.units='mm';sc=tr.Scene();sc.add_geometry(m,node_name=n,geom_name=n);dst=target/(n+'.3mf');sc.export(dst);assert np.allclose(tr.load_scene(dst).extents,m.extents)
        w.writerow(['PLA',n,n+'.stl',num,' × '.join(f'{v:.2f}' for v in m.extents),round(s.Volume()*.00124,2)])
    for n,num,s in [('钢珠',10,'Ø16'),('半牙螺栓',1,'M3 × 45'),('防松螺母',1,'M3'),('平垫片',2,'M3')]:w.writerow(['外购','',n,num,s,''])
