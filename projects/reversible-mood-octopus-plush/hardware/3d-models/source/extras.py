from pathlib import Path
import json,numpy as np,csv
D=Path('output/patterns');m=json.loads((D/'pattern_manifest.json').read_text())
for i in [0,6]:
    p=m['pieces'][i];svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 66" width="120mm" height="66mm">','<title>'+p['id']+' / front, eye midpoint 60 33 mm</title>','<g id="stitch_art">'];marks=[]
    for g in p['plot_geometry']:
        if g['layer'] not in [4,11,18]:continue
        xy=np.array(g['points'])*[1,-1]+[60,-75];pts=' '.join('%.4f,%.4f'%tuple(q) for q in xy)
        if g['layer']==4:
            if abs(np.linalg.norm(xy[1]-xy[0])-4)<1e-6 and np.all(xy>0) and np.all(xy<[120,66]):marks.append(f'<polyline points="{pts}" fill="none" stroke="#007772" stroke-width="0.25"/>')
            continue
        if g['closed']:
            col=('#fa6985' if i else '#ee506c') if g['layer']==18 else '#fff8ee' if np.ptp(xy[:,0])<6 else '#24162d';svg.append(f'<polygon points="{pts}" fill="{col}"/>')
        else:
            w=4.7 if len(xy)==3 else 4;svg.append(f'<polyline points="{pts}" fill="none" stroke="#24162d" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
    assert len(marks)==6;svg.extend(['</g>','<g id="registration_only" visibility="hidden">',*marks,'</g></svg>']);(D/(p['id']+'_embroidery.svg')).write_text('\n'.join(svg))
with open('output/BOM.csv','w',encoding='utf-8-sig',newline='') as file:
    w=csv.writer(file);w.writerow(['项','物料或工序','规格或部位','每只数量','单位','假设单价（元）','金额（元）']);cost=0
    for i,(item,s,q,u,price) in enumerate([('樱粉水晶超柔','P01–06 / 1.6 m / 260 g/m²',.22,'m',17),('深紫水晶超柔','P07–12 / 1.6 m / 260 g/m²',.22,'m',17),('7D 三维中空 PP 棉','两壳夹层薄铺',24,'g',.02),('7D 三维中空 PP 棉','八足各 2 g',16,'g',.02),('绣花及辅料','两面含绣线、衬、膜与机时',2,'面',.65),('缝线及零耗','涤纶线、标记等',1,'份',.42),('加工','裁剪、车缝、装棉、藏针、整理，批量假设',12,'分钟',.4),('简包装','小袋',1,'只',.2)],1):w.writerow([i,item,s,q,u,price,'%.2f'%(q*price)]);cost+=q*price
    w.writerow(['','目标合计','未税，未计寄送、起订、打样、检测及版费','','','','%.2f'%cost]);assert abs(cost-15)<1e-6
