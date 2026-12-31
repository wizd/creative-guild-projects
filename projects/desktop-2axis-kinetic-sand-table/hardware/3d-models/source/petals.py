# Additional in-travel geometric path, no motor timing or step counts. MIT 2026 Creative Guild Contributors
import csv, math
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'petals.csv'
with out.open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['sample','rho_mm','theta_unwrapped_deg','x_mm','y_mm'])
    prev=None;maximum=0
    for i in range(6*720+1):
        turns=i/720;a=math.tau*turns;r=38+6.5*turns+6*math.sin(12*a+.34*turns)
        assert 0<=r<=88
        pt=(r*math.cos(a),r*math.sin(a));maximum=max(maximum,math.dist(pt,prev or pt));prev=pt
        writer.writerow([i,round(r,5),i*.5,round(pt[0],5),round(pt[1],5)])
    print('longest chord',maximum)
