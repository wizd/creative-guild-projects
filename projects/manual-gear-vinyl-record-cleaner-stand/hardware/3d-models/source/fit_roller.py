"""MIT. python3 -I source/fit_roller.py 12 300 ./local-rollers
Produce one replacement roller in mm. Print twice for the chosen station.
"""
import math, struct, argparse
from pathlib import Path
from collections import Counter
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('station',type=int,choices=[7,10,12]);cli.add_argument('diameter_mm',type=float);cli.add_argument('out',type=Path);a=cli.parse_args()
r=10+(25.4*a.station-a.diameter_mm)/2
if not 9.75<=r<=13:cli.error('Outside the limited trim range of this carriage')
# Edge fillets at the flat tread are approximated with small chamfers.
profile=[(2.25,0),(r-.5,0),(r,.5),(r,10.7),(r-.5,11.2),(2.25,11.2)]
n=128;k=len(profile);vs=[(r+u*math.cos(2*math.pi*j/n),r+u*math.sin(2*math.pi*j/n),z) for j in range(n) for u,z in profile];faces=[]
for i in range(n):
    for j in range(k):
        p=i*k+j;q=(i+1)%n*k+j;t=i*k+(j+1)%k;u=(i+1)%n*k+(j+1)%k;faces.extend([(p,q,u),(p,u,t)])
edges=Counter((v,w) for face in faces for v,w in zip(face,face[1:]+face[:1]));assert all(count==1 and edges[(b,a)]==1 for (a,b),count in edges.items())
raw=bytearray(b'VinylSpin | custom roller | print two | mm'.ljust(80,b' '));raw+=struct.pack('<I',len(faces));vol=0
for face in faces:
    p,q,t=[vs[j] for j in face];x=[a-b for a,b in zip(q,p)];y=[a-b for a,b in zip(t,p)];z=[x[i-2]*y[i-1]-x[i-1]*y[i-2] for i in range(3)];vol+=sum(a*b for a,b in zip(p,z))/6;normal=[v/math.hypot(*z) for v in z];raw+=struct.pack('<12fH',*normal,*p,*q,*t,0)
assert vol>0
a.out.mkdir(exist_ok=True,parents=True);file=a.out/f'C03_{a.station}in_{a.diameter_mm:.2f}mm.stl'
with file.open('xb') as fp:fp.write(raw)
print(f'{file}: OD {r*2:.3f} mm, bore 4.50 mm, width 11.20 mm. Make a pair and dry fit.')
