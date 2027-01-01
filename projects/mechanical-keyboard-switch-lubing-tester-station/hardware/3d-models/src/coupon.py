"""Optional one-piece fit ladder. Not an assembly part. MIT."""
import cadquery as cq
PARAMS={'nominal':14.,'allowance':.15,'step':.05,'pitch':19.05,'plate':1.5,
        'radius':2.,'extra':7.,'label':3.35,'etch':.25}

def build(p):
    k=p['pitch']; t=p['plate']; e=p['extra']; m=p['nominal']+p['allowance']
    strip=cq.Workplane('XY').box(5*k,k+e,t,centered=(True,True,False)).edges('|Z').fillet(p['radius'])
    for i in range(-2,3):
        q=m+i*p['step']; x=k*i
        strip=strip.cut(cq.Workplane('XY',origin=(x,e/2,-1)).rect(q,q).extrude(t+2))
        tag=cq.Workplane('XY',origin=(x,-k/2,t-p['etch'])).text(f'{q:.2f}',p['label'],1,font='DejaVu Sans',kind='bold',combine=False)
        strip=strip.cut(tag)
    return {'fit_ladder':{'shape':strip,'color':'#16A9A4'}}
