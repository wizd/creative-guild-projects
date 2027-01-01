"""Optional hardware-envelope regression for the stock 340 mm model. No thread form on purchased M5 hardware."""
import json,sys
from pathlib import Path
import numpy as np, trimesh, manifold3d as mf
root=Path(sys.argv[1]); M=mf.Manifold
g={n:M(mf.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32))).rotate((90,0,0)) for n,m in trimesh.load(root/'assembly.glb').geometry.items()}
def test(shape):
    volumes={n:abs((shape^m).volume()) for n,m in g.items()}
    assert max(volumes.values())<.0001,volumes
    return max(volumes.values())
result={}
for x in (-142,-20,20,142):
    arm=abs(x)>100; length=30 if arm else 20;bottom=-208 if arm else -198
    for y in (37,89):
        # Leave 0.01 mm of axial separation at the nominally coincident cone.
        # Different mesh facet counts otherwise cause false positives at contact.
        top=-186.39; end=top-length
        head=M.cylinder(2.5,2.5,5,96).translate([x,y,top-2.5]);shaft=M.cylinder(length-2.5,2.5,2.5,96).translate([x,y,end])
        washer=M.cylinder(1,5,5,96).translate([x,y,bottom-1]);nut=M.cylinder(5,4.7,4.7,6).translate([x,y,bottom-6])
        result['bolt_%s_%s'%(x,y)]={'max_common_mm3':test(head+shaft+washer+nut),'thread_beyond_nut_mm':round(bottom-6-end,2)}
for z in [-209,-159,-109,-59]:result['magnet_'+str(z)]=test(M.cylinder(3,6,6,96).rotate((90,0,0)).translate([226,36,z]))
for i in range(5):
    c=M.cylinder(200,2.75,2.75,96).rotate((0,90,0)).translate([-100,7.65,-148-(i+.5)*8.8]);result['cable_'+str(i)]=test(c)
(root/'checks').mkdir(exist_ok=True);(root/'checks'/'hardware.json').write_text(json.dumps(result,indent=2));print(result)
