"""Optional two-piece squeeze mould. Place female face up, fill and press core."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import PARAMS, dims, slab, disc, sleeve

def build(p):
    w,d,h,a,k,l,t,top,*_=dims(p)
    r=p['corner']; y=a/2; m=p['tool_border']; f=p['tool_floor']; z=p['drop_z']
    # Parting line at the end of the drip skirt. Match its inner and outer roundovers.
    part=sleeve(p)
    punch=slab(w-t,d-a-t,z,top,0,y,r-t/2).cut(part)
    # The part and punch together form the outside negative.
    full=slab(w+2*m,d-a+2*m,z,h+f,0,y,m/2)
    female=full.cut(part.union(punch))
    core=slab(w+2*m,d-a+2*m,z-f,z,0,y,m/2).union(punch)
    for i in [-1,1]:
        for j in [-1,1]:
            bore=disc(p['tool_pin'],z-f-1,h+f+1,i*(w+m)/2,y+j*(d-a+m)/2)
            female=female.cut(bore); core=core.cut(bore)
        for x in [-w/3,0,w/3]:
            core=core.cut(disc(p['vent'],z-f-1,top+1,x,y+i*((d-a)/2-t/2)))
    return dict(matrix=dict(shape=female,color='#718088',print_rotate=[180,0,0]),
                core=dict(shape=core,color='#c8b499'))
