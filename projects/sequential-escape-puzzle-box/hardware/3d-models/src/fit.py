"""Dry build. Move each new part from outside the existing assembly."""
from verify import load,intersection,pose
from pathlib import Path
import sys,json,numpy as np
root=Path(sys.argv[1]);p,b=load(root)
summary=[]
def step(label,objects,stationary,delta,count=40):
    peak=0;pair=None
    for u in np.linspace(1,0,count+1):
        for i in objects:
            x=b[i].translate(np.array(delta)*u)
            for j in stationary:
                val=intersection(x,b[j]);
                if val>peak:pair=(i,j);peak=val
    print(label,peak,pair);summary.append(dict(phase=label,parts=objects,against=stationary,offset=delta,positions=count+1,peak_mm3=peak))
step('A1',['foot'],['plinth'],[0,-16,0]);step('A2',['cup'],['plinth','foot'],[0,0,22]);step('B1',['fork'],['frame'],[0,0,-16]);step('B2',['fork','frame'],['cup'],[0,0,26]);step('B3',['deck'],['frame','fork'],[0,0,16]);step('B4',['gravity'],['frame','fork','deck','cup'],[0,0,24]);step('C1',['blade'],['cup','frame','plinth','deck','foot','fork'],[0,-22,0]);step('C2',['mask','tracery'],['plinth','blade','cup','deck','frame'],[0,-18,0]);step('C3',['key'],['fork','frame','deck','cup'],[22,0,0]);step('D1',['dial'],['lid'],[0,0,17]);step('D2',['cam'],['dial','lid'],[0,0,-15]);step('D3',['rose'],['dial'],[0,0,9]);lower=['plinth','cup','frame','mask','blade','key','foot','deck','gravity','fork','tracery'];top=['lid','dial','cam','rose'];step('E1',top,lower,[0,0,15]);step('E2',['stop'],top+lower,[-10,0,0]);step('E3',['north'],top+lower+['stop'],[0,12,0]);step('E4',['south'],top+lower+['stop'],[0,-12,0]);
(root/'checks'/'assembly.json').write_text(json.dumps(summary,indent=2));assert max(s['peak_mm3'] for s in summary)<1e-4
