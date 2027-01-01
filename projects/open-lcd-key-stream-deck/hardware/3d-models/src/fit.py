# SPDX-License-Identifier: MIT
"""Re-import the actual STEP files and test both display configurations. Units mm."""
from pathlib import Path
from itertools import combinations
import cadquery as cq
import json,sys
from model import pcb_centres,locks,frame,slope,cylinder,rounded


def box(w,d,h,x,y,z):
    return cq.Workplane('XY').box(w,d,h,centered=(True,True,False)).translate((x,y,z))


def gauges(p):
    pcb=box(p['pcb_w'],p['pcb_h'],p['pcb_t'],0,p['pcb_y'],p['seat'])
    for x,y in pcb_centres(p):
        pcb=pcb.cut(cylinder(x,y,p['seat']-1,p['pcb_hole'],p['pcb_t']+2))
    ballast=rounded(0,0,p['ballast_w'],p['ballast_h'],p['seam']-p['pocket']+.15,p['ballast_t'],1.)
    bottom=-p['wall']-p['bond']
    panel=slope(box(p['screen_w'],p['screen_h'],p['screen_t'],0,p['run']/2,bottom-p['screen_t']),p)
    tiles=[slope(box(p['module_w'],p['module_h'],p['module_t'],i*p['pitch_x'],
                     p['run']/2+j*p['pitch_s']/2,bottom-p['module_t']),p)
           for i in (-1,0,1) for j in (-1,1)]
    tiled=cq.Compound.makeCompound([q.val() for q in tiles])
    usb=box(10,7,4,0,39.3,p['usb_z']-2)
    plug=box(14,14,6,0,49.8,p['usb_z']-3)
    return dict(pcb=pcb.val(),weight=ballast.val(),usb=usb.val(),plug=plug.val(),ips=panel.val(),six=tiled)


def main(root):
    params=root/'params.json'
    if not params.exists(): params=root/'src/params.json'
    p=json.loads(params.read_text())
    solids={path.stem:cq.importers.importStep(str(path)).val() for path in sorted((root/'parts').glob('*.step'))}
    assert len(solids)==15 and all(s.isValid() and len(s.Solids())==1 for s in solids.values())
    cluster=cq.Compound.makeCompound(list(solids.values()))
    bb=cluster.BoundingBox()
    size=[round(v,6) for v in (bb.xlen,bb.ylen,bb.zlen)]
    assert size==[p['width'],p['depth'],p['height']],size
    jigs=gauges(p)
    pairs={}
    def measure(a,b,left,right):
        gap=left.distance(right)
        vol=left.intersect(right).Volume() if gap<1e-5 else 0.
        pairs[a+'/'+b]={'gap_mm':round(gap,5),'overlap_mm3':round(vol,6)}
        print(a,b,pairs[a+'/'+b])
    for k,g in jigs.items():
        for n in ('hood','tray','lens_5','bezel'): measure(k,n,g,solids[n])
    for (a,x),(b,y) in combinations(jigs.items(),2):
        if (a,b)!=('ips','six'):measure(a,b,x,y)
    # Minimum-height M2.5 screw heads, 4.8 x 1.6, and a 6 mm OD driver envelope.
    for i,(x,y) in enumerate(pcb_centres(p)):
        measure('head'+str(i),'hood',cylinder(x,y,p['seat']+p['pcb_t'],4.8,1.6).val(),solids['hood'])
    # Full travel of the PCB and rear receptacle as the tray goes up.
    travel=box(10,7,p['usb_z']+2,0,39.3,0).val()
    measure('socket_vertical_sweep','hood',travel,solids['hood'])
    measure('pcb_vertical_sweep','hood',box(p['pcb_w'],p['pcb_h'],p['seat']+p['pcb_t'],0,p['pcb_y'],0).val(),solids['hood'])
    for name in ('ips','six'):
        for dz in (-5,-2,-1,-.5,-.25,-.1):
            measure(name+str(dz),'hood',jigs[name].translate((0,0,dz)),solids['hood'])
    for k in ('ips','six'):
        for j in range(1,7):measure(k,'lens_'+str(j),jigs[k],solids['lens_'+str(j)])
    # Measure actual straight-through extents on the panel's middle plane, independent of lens geometry.
    mask=solids['bezel'].translate((0,-p['toe'],-frame(p)[1])).rotate((0,0,0),(1,0,0),-p['tilt'])
    face=max(mask.Faces(), key=lambda f:f.Area())
    apertures=[]
    for loop in face.innerWires():
        b=loop.BoundingBox()
        apertures.append([round(v,5) for v in (b.center.x,b.center.y,b.xlen,b.ylen)])
    assert len(apertures)==6 and all(r[2:]==[p['key']]*2 for r in apertures)
    print(size,apertures)
    folder=root/'reference';folder.mkdir(exist_ok=True)
    for name,shape in jigs.items(): cq.exporters.export(shape,str(folder/(name+'.step')))
    cq.exporters.export(cluster,str(root/'assembly.step'))
    ok=all(m['overlap_mm3']<1e-5 for m in pairs.values())
    (folder/'fit.json').write_text(json.dumps(dict(ok=ok,size_mm=size,windows_x_s_w_h=sorted(apertures),checks=pairs),indent=2))
    assert ok


if __name__=='__main__': main(Path(sys.argv[1]))
