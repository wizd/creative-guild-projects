"""Make a millimetre 1:1 board outline and NPTH layout from the interface file. Python 3."""
from pathlib import Path
import json,math
base=Path('output');p=json.loads((base/'MECHANICAL_INTERFACE.json').read_text())['pcb'];a=p['width']/2;b=p['height']/2;r=p['corner_R'];c=p['mounts'];data=[]
def codes(*pairs):
 for key,value in pairs:data.extend([str(key),str(value)])
codes((0,'SECTION'),(2,'HEADER'),(9,'$ACADVER'),(1,'AC1015'),(9,'$INSUNITS'),(70,4),(9,'$MEASUREMENT'),(70,1),(0,'ENDSEC'),(0,'SECTION'),(2,'TABLES'),(0,'TABLE'),(2,'LAYER'),(70,2))
for n,col in [('BOARD',7),('NPTH',3)]:codes((0,'LAYER'),(2,n),(70,0),(62,col),(6,'CONTINUOUS'))
codes((0,'ENDTAB'),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES'))
centres=[(a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)];d=[(1,0),(0,1),(-1,0),(0,-1),(1,0)]
for i,(x,y) in enumerate(centres):
 u,v=d[i+1];s,t=centres[(i+1)%4]
 codes((0,'ARC'),(8,'BOARD'),(10,x),(20,y),(30,0),(40,r),(50,90*i),(51,90*(i+1)),(0,'LINE'),(8,'BOARD'),(10,x+r*u),(20,y+r*v),(30,0),(11,s+r*u),(21,t+r*v),(31,0))
for x,y in c['centers']:codes((0,'CIRCLE'),(8,'NPTH'),(10,x),(20,y),(30,0),(40,c['board_hole_d']/2))
codes((0,'ENDSEC'),(0,'EOF'));path=base/'PCB_66x98.dxf';path.write_text('\n'.join(data)+'\n',encoding='ascii')
raw=path.read_text().splitlines();entities=[]
for code,value in zip(raw[::2],raw[1::2]):
 if code=='0':entities.append({'type':value})
 else:entities[-1][int(code)]=value
holes=[(float(e[10]),float(e[20]),2*float(e[40])) for e in entities if e['type']=='CIRCLE'];assert holes==[(x,y,c['board_hole_d']) for x,y in c['centers']]
path=[]
for e in entities:
 if e['type']=='ARC':path.append([(float(e[10])+float(e[40])*math.cos(math.radians(float(e[i]))),float(e[20])+float(e[40])*math.sin(math.radians(float(e[i])))) for i in (50,51)])
 if e['type']=='LINE':path.append([(float(e[i]),float(e[i+10])) for i in (10,11)])
assert len(path)==8 and all(math.dist(path[i-1][1],path[i][0])<1e-8 for i in range(8));print('PCB: closed, 4 arcs + 4 lines, holes',holes)
