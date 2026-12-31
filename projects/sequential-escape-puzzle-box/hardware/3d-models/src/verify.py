"""Read assembled geometry from the delivered GLB. Test nominal paths and counterfactual locks.
Usage: python verify.py ROOT where ROOT contains assembly.glb and [src/]params.json.
"""
import sys, json, itertools
from pathlib import Path
import numpy as np
import trimesh as tr
import manifold3d as md

def load(root):
    root=Path(root); file=root/'params.json'
    p=json.loads((file if file.exists() else root/'src'/file.name).read_text())
    scene=tr.load(root/'assembly.glb'); base={}
    for name,m in scene.geometry.items():
        m.apply_transform(tr.transformations.rotation_matrix(np.pi/2,[1,0,0]));m.merge_vertices()
        a=md.Manifold(md.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
        assert a.status()==md.Error.NoError, (name,a.status())
        base[name]=a
    return p,base

def bend(fork,p,stroke):
    # A fixed-guided approximation. The root can float toward +Y as the strip bends.
    if stroke==0:return fork
    bs=p['beamStart']; end=p['joinY']; L=end-bs
    block=md.Manifold.cube((25,end+45,p['shelf']+p['clearance']+p['beamH']+.35)).translate((26,-45,0))
    leaf=fork^block; other=fork-block
    takeup=.6*stroke**2/L
    def warp(v):
        w=v.copy();s=np.clip((v[:,1]-bs)/L,0,1)
        w[:,0]+=stroke*s*s*(3-2*s)
        w[:,1]+=takeup*(1-10*s**3+15*s**4-6*s**5)
        return w
    # Right anchor is taller than the flexure. Include it in the floating component.
    anchor=md.Manifold.cube((25,bs+45,100)).translate((26,-45,0))
    leaf=(leaf+ (other^anchor)).refine_to_length(2).warp_batch(warp)
    return leaf+ (other-anchor).translate((stroke,0,0))

def pose(p,b,foot=0,dx=0,down=0,angle=0,pull=0,insert=None,stroke=0,tilt=0,cover=0):
    a=b.copy();h=p['size']/2
    a['foot']=b['foot'].translate((foot,0,0));a['blade']=b['blade'].translate((dx,0,-down))
    for k in ('cam','dial','rose','lid','index'):
        if k in a:a[k]=b[k].rotate((0,0,0 if k in ('lid','index') else -angle)).translate((cover,0,0))
    if insert is None:a['key']=b['key'].translate((pull,0,0))
    else:a['key']=b['key'].translate((insert-2*h,p['port'],-p['toolDrop']))
    a['fork']=bend(b['fork'],p,stroke);a['gravity']=b['gravity'].translate((0,tilt,0))
    return a

def intersection(a,b):
    aa=a.bounding_box();bb=b.bounding_box()
    if any(aa[i+3]<=bb[i]+1e-6 or bb[i+3]<=aa[i]+1e-6 for i in range(3)):return 0.
    test=a^b
    assert test.status()==md.Error.NoError,test.status()
    return max(test.volume(),0.)

def trials(p,b):
    H=p['throw'];off=p['tail']+p['size']/2; total=p['dropA']+p['incline']+p['dropB']
    return [('01',{'foot':p['footTravel']},['foot'],32),('02a',{'down':p['dropA']},['blade'],8),
            ('02b',{'dx':p['dogleg'],'down':total-p['dropB']},['blade'],20),('02c',{'down':total},['blade'],20),
            ('03',{'angle':90},['cam','dial','rose'],90),('04',{'pull':24},['key'],48),
            ('05a',{'insert':off},['key'],18),('05b',{'insert':off+H,'stroke':H},['key','fork'],32),
            ('06',{'tilt':p['shift']},['gravity'],26),('07',{'cover':p['openTravel']},['lid','cam','dial','rose','index'],73)]

def verify(root):
    p,b=load(root);h=p['size']/2; a=p['well']/2; r=p['depth'];d=p['deck'];kw={};out=[]
    probe=md.Manifold.cube((2*a,2*a,r)).translate((-a,-a,d-r))
    print('Cavity intrusions',[(k,intersection(obj,probe)) for k,obj in b.items() if intersection(obj,probe)>.0001])
    assert all(intersection(obj,probe)<.0001 for obj in b.values())
    for tag,end,movers,count in trials(p,b):
        pairs=[(i,j) for i in movers if i in b for j in b if j not in movers or (i<j and tag=='05b')]
        peak={}; checked=0
        for u in np.linspace(0,1,count+1):
            params={**kw,**{k:kw.get(k,0)*(1-u)+val*u for k,val in end.items()}}
            stage=pose(p,b,**params)
            for i,j in pairs:
                amt=intersection(stage[i],stage[j]);checked+=1
                if amt>peak.get((i,j),(0,0))[0]:peak[i,j]=(amt,u)
        kw.update(end)
        issues=[(i,j,round(amt,6),round(float(u),4)) for (i,j),(amt,u) in peak.items() if amt>1e-4]
        print(tag,count+1,checked,'collisions',issues,flush=True)
        out.append(dict(step=tag,poses=count+1,tests=checked,max_mm3=max([v[0] for v in peak.values()]+[0]),issues=issues))
    # Explicit probes. Each omits the previous action, all other conditions nominal.
    wrong=[('02','blade','foot',dict(down=2,dx=p["dogleg"]*(2-p["dropA"])/p["incline"])),('03','cam','blade',dict(angle=22.5)),
           ('04','key','cam',dict(pull=3,angle=45)),('05','fork','key',dict(stroke=2)),
           ('06','gravity','fork',dict(tilt=3)),('07','lid','gravity',dict(cover=2))]
    locks=[]
    for tag,i,j,state in wrong:
        obj=pose(p,b,**state);vol=intersection(obj[i],obj[j]);print('blocked',tag,i,j,vol)
        locks.append(dict(step=tag,pair=[i,j],test=state,mm3=vol))
    opened=md.Manifold.cube((2*a,2*a,20)).translate((-a,-a,d));print('opening',[(k,intersection(obj,opened)) for k,obj in stage.items() if intersection(obj,opened)>.0001]);assert all(intersection(obj,opened)<1e-4 for obj in stage.values())
    # Coupled return driven by the bottom wedge; travel includes the free approach.
    reset=[];peak=0
    for drop in np.linspace(p['dropA']+p['incline']+p['dropB'],0,71):
        dx=p['dogleg']*np.clip((drop-p['dropA'])/p['incline'],0,1)
        foot=p['bladeHalf']+dx-p['footL']-p['rampRun']+(drop-p['clearance'])*p['rampRun']/p['rampRise']
        obj=pose(p,b,foot=foot,dx=dx,down=drop)
        peak=max(peak,max(intersection(obj[k],o) for k in ('foot','blade') for j,o in obj.items() if j!=k))
        reset.append(float(foot))
    print('Ramp reset',max(reset),min(reset),peak);assert peak<.0001 and max(reset)<p['footTravel']
    over=pose(p,b,**{**kw,'cover':p['openTravel']+1})
    contact=intersection(over['lid'],over['south']);print('Overtravel',contact);assert contact>0
    result=dict(paths=out,locks=locks,overtravel_mm3=contact,reset=dict(samples=len(reset),peak_mm3=peak),passes=all(not x['issues'] for x in out) and all(x['mm3']>0 for x in locks))
    Path(root,'motion.json').write_text(json.dumps(result,indent=2));assert result['passes']
if __name__=='__main__':verify(sys.argv[1])
