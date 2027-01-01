"""Machine only. M4 x 0.7 tapped both ends, depth 8. STEP shows tap drills.
Z=0 is the fixed arm's planetary face. The handwheel points to positive Z.
"""
import cadquery as cq
PARAMS={'radius':4.,'bottom':-18.,'length':37.,'to_flat':3.30,'flat_length':28.4,'pilot':3.3,'depth':9.0,'break_edge':.20}
def build(p):
    z=p['bottom'];r=p['radius'];L=p['length'];h=p['flat_length'];d=p['depth']
    rod=cq.Workplane('XY',origin=(0,0,z)).circle(r).extrude(L).edges('%CIRCLE').chamfer(p['break_edge'])
    mill=cq.Workplane('XY',origin=(p['to_flat']+r,0,z+L-h)).box(2*r,3*r,h+1,centered=(True,True,False))
    rod=rod.cut(mill)
    for start in [z-1,z+L-d]:
        rod=rod.cut(cq.Workplane('XY',origin=(0,0,start)).circle(p['pilot']/2).extrude(d+1))
    return {'input_shaft':{'shape':rod,'color':'#91A4B7'}}
if __name__=='__main__':
    import sys
    cq.exporters.export(build(PARAMS)['input_shaft']['shape'],sys.argv[1])
