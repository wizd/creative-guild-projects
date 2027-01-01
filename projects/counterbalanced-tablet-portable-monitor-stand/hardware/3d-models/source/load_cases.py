# MIT. SI masses and torques. All dimensions in mm. Change allowances after weighing the prototype.
import math,csv
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'checks';out.mkdir(exist_ok=True)
L=math.hypot(96,134);g=9.81;R=(2/3)*(18**3-3.3**3)/(18**2-3.3**2);mu=.28;preload=850
T=2*mu*preload*R/1000
# 2.15 kg steel at -7. Minimum additional fixed mass assumed .65 kg at +10.
# Use foot centrelines only. Group arm mass conservatively with its CG in front of the pedestal.
restore=(2.15*(101+7)+.65*(101-10))*g/1000
rows=[]
for angle in [45,50,math.degrees(math.atan2(134,96)),55,60,65,70]:
 x=L*math.cos(math.radians(angle));dx=x-96
 for head,device,xcg,extra,hcg in [('75',1.5,195,.65,136),('Slide',1.5,205,.85,150)]:
  overturn=g/1000*(device*max(0,xcg+dx-101)+extra*max(0,hcg+dx-101)+.35*max(0,20+dx/2-101))
  lift=g*x/1000*(device+extra+.35/2);pitch=g/1000*(device*(xcg-101)+extra*(hcg-101))
  rows.append([head,*[round(t,4) for t in (angle,xcg+dx,L*math.sin(math.radians(angle))+130,restore,overturn,restore/overturn,lift,pitch,T,T/lift,T/pitch)]])
with (out/'static.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow('head,angle_deg,device_x_mm,roll_z_mm,restore_Nm,overturn_Nm,tip_ratio,lift_Nm,pitch_Nm,friction_Nm,lift_ratio,pitch_ratio'.split(','));w.writerows(rows)
print(*rows,sep='\n')
