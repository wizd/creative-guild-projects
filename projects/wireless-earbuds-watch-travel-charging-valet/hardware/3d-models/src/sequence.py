"""Opening instructions, rendered from rigid CAD transforms. Run after pack.py."""
from pathlib import Path
import sys
import math
import trimesh as tm
from PIL import Image
from model import PARAMS,layout
from studio import load,render


def run(dest):
    root=Path(dest);out=root/'renders';p=PARAMS;fy,fz,ry,rz,fr,sr,length,beta=layout(p)
    strip=Image.new('RGB',(2400,450),'white')
    for i,(front,back,flip) in enumerate([(125,0,0),(125,beta,0),(125,beta,beta-180),(65,beta,beta-180)]):
        scene=load(root/'folded.glb')
        def pivot(n,y,z,theta):scene[n].apply_transform(tm.transformations.rotation_matrix(math.radians(theta),[1,0,0],[0,y,z]))
        for n in ('face','halo'):pivot(n,fy,fz,front)
        pivot('wing',ry-p['watch_s'],rz,flip)
        for n in ('stay','watch_pin','wing'):pivot(n,ry,rz,-back)
        if i==3:scene['lock_pin']=load(root/'assembly.glb')['lock_pin']
        png=out/f'opening-{i+1}.png';render(scene,png,[1,-.24,.33],600,40,1.15,.84)
        with Image.open(png) as im:strip.paste(im,(i*600,0))
    strip.save(out/'opening.png')

if __name__=='__main__':run(sys.argv[1])
