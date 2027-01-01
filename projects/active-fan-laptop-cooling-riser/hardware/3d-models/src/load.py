"""Static screening only. Run python src/load.py > checks/load.json. MIT."""
from model import *
import json
from pathlib import Path
p=json.loads(Path(__file__).with_name('params.json').read_text());d=SimpleNamespace(**p)
# Single vertical load shared equally between the two sides, no dynamics.
P=5*9.81/2;lever=120;E_p=1500;E_a=69000;bar=135
I_p=(d.rail-d.strip_w)*d.depth**3/12
I_a=3*12**3/12
L=d.span;end=(L-bar)/2
# Piecewise simply supported beam using virtual work. Centered bar approximation.
flex=P/6*(end**3/(I_p*E_p)+((L/2)**3-end**3)/(I_p*E_p+I_a*E_a))
results=dict(load_per_side_N=P,lever_mm=lever,composite_deflection_mm=flex,unreinforced_mm=P*L**3/(48*E_p*I_p),settings={})
for a in d.settings:
    Y,Z,y,z,b=kinematics(d,a);b=radians(b)
    Q=P*lever/(y*sin(b)+(d.axle-z)*cos(b));F=Q*cos(b)
    results['settings'][a]=dict(foot_center_mm=y,brace_N=Q,horizontal_N=F,seat_bearing_MPa=Q/(9.5*d.pin),
        pin_bend_MPa=32*Q*5.25/(pi*d.pin**3),stop_force_N=P*sin(radians(a)),stop_torque_Nm=P*sin(radians(a))*.020)
results['open_per_fan_mm2']=d.vent_sectors*d.vent_sweep/360*pi*sum((d.vent_start+d.vent_pitch*j+d.vent_gap)**2-(d.vent_start+d.vent_pitch*j)**2 for j in range(d.vent_n))
print(json.dumps(results,indent=2))
