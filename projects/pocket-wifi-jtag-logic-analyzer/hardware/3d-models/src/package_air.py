"""Postprocess two cad run directories. Usage: cadpython src/package_air.py build blank out
The mechanical references are simplified design gauges, not production component drawings.
MIT, 2026 Creative Guild Contributors.
"""
from pathlib import Path
import sys, itertools, json, shutil
import numpy as np
import trimesh as tm
import cadquery as cq
import manifold3d as mf
from model import block,disc,graphics,pin_grid

PALETTE=dict(ink='#12263A',orange='#FC571C',paper='#F7FBFE',gold='#FFBD65',panel='#1D344A',
             tray='#223245',cover='#E2E9ED',hood='#1A293A',key='#FF671F',cable_clip='#354A61',
             power='#20EDB0',wifi='#33BFFF',trigger='#FFAA21')

def mesh(obj):
    if isinstance(obj,cq.Workplane):obj=obj.val()
    v,f=obj.tessellate(.008,.12)
    return tm.Trimesh([p.toTuple() for p in v],f)

def references(p):
    x=p['jack_x']; y=-p['width']/2; z=p['pcb_z']; t=z+p['pcb_t']; mid=t+p['jack_h']/2
    pcb=block(0,0,p['board_x'],p['board_y'],z,t,1.)
    both=(-1,1); mx=p['mount_x']/2; my=p['mount_y']/2
    for i,j in itertools.product(both,repeat=2):pcb=pcb.cut(disc(i*mx,j*my,p['pcb_hole'],z-1,t+1))
    for s in both:
        yield 'magnet_'+str(s),disc(s*p['magnet_x'],p['magnet_y'],p['magnet_d'],p['magnet_skin'],p['magnet_skin']+p['magnet_t']),'#B3BBC3'
        # Major thread is omitted inside tapped plastic. A 2.0 mm core gauges pilot depth.
        screw=cq.Workplane('XY').newObject([cq.Solid.makeCone(2.5,1.25,1.25,(s*mx,my,.25))])
        screw=screw.union(disc(s*mx,my,2.5,1.48,t-.03)).union(disc(s*mx,my,2.,t-.1,12.25))
        for a,b in ((.56,2.8),(2.8,.56)):screw=screw.cut(block(s*mx,my,a,b,0,.95))
        yield 'screw_'+str(s),screw.translate((0,0,-.03)),'#A7B4BE'
    pins=[]
    for n,px,pz in pin_grid(p):
        py=-10.1+ (n%2)*p['pitch']; tip=y+.65
        pcb=pcb.cut(disc(px,py,1.12,z-1,t+1))
        leg=block(px,py,.64,.64,z-.9,pz+.32)
        pin=block(px,(tip+py)/2,.64,py-tip,pz-.32,pz+.32).edges('<Y').chamfer(.14)
        pins.append(pin.union(leg).val())
    yield 'PCB',pcb,'#136C69'
    yield 'pins',cq.Compound.makeCompound(pins),'#F0B448'
    for i in range(3):yield 'led_'+str(i),block(p['led_x']+p['led_pitch']*i,p['led_y'],1.6,.8,t,t+p['led_h']),'#FFE5A5'
    u=p['button_x']; v=p['button_y']
    switch=block(u,v,6.,6.,t,t+3.6,.5).union(disc(u,v,3.5,t+3.5,t+p['switch_h']))
    yield 'switch',switch,'#343B46'
    end=p['length']/2-.18; uz=t+p['usb_axis']; uy=p['usb_y']
    def shell(dx,w,h,r):return block(end-dx/2,uy,dx,w,uz-h/2,uz+h/2).edges('|X').fillet(r)
    port=shell(10.,9.1,3.4,1.63).cut(shell(7.1,8.45,2.78,1.34).translate((.1,0,0)))
    yield 'type_c',port,'#ADBAC8'
    yield 'tongue',shell(6.33,6.55,.68,.31).translate((-.55,0,0)),'#18222D'
    yield 'socket_back',shell(.12,8.45,2.78,1.34).translate((-6.88,0,0)),'#0B1220'
    face=y-p['plug_gap']; end=face-p['shoulder']; rear=face-p['plug_depth']; front=y+6.65
    plug=block(x,(rear+end)/2,p['plug_w'],end-rear,mid-3.65,mid+3.65,.32)
    plug=plug.union(block(x,(rear+front)/2,16.95,front-rear,mid-2.98,mid+2.98).edges('|Y').fillet(.25))
    plug=plug.union(block(x,(front+end)/2,4.,front-end,mid+2.8,mid+4.18))
    for n,px,pz in pin_grid(p):plug=plug.cut(block(px,y+1,1.1,13.,pz-.55,pz+.55))
    yield 'IDC10',plug,'#192535'
    # Compressed ribbon section under the bar, not the whole harness.
    for i in range(10):
        a=p['cable_t']-p['rib']; strip=block(x+(i-4.5)*1.27,rear-a/2,1.265,a,mid-7.7,mid+3.25).edges('|Z').fillet(.28)
        yield 'wire_%02d'%i,strip,'#E54E2A' if i==0 else '#95A5B2'

def artwork(p,out):
    a,b=p['length'],p['width']; z=p['height']; result={}
    start=f'<svg xmlns="http://www.w3.org/2000/svg" width="{a}mm" height="{b}mm" viewBox="0 0 {a} {b}">\n<g transform="translate({a/2} {b/2}) scale(1 -1)" fill-rule="evenodd">\n'
    x=p['panel_x']; y=p['panel_y']; w=p['panel_w']; h=p['panel_h']
    panel=block(x,y,w,h,z+.002,z+.014,1.85)
    art=[('panel',panel.val())]+list(graphics(p))
    for c,obj in art:
        # The colour elements are thin visualization layers and never included in the printable set.
        result.setdefault(c,[]).append(mesh(obj))
    svg=mono=start
    for c,obj in art:
        for f in obj.Faces():
            if f.geomType()!='PLANE' or f.normalAt().z<.99999:continue
            d=''
            for wire in f.Wires():
                pts=wire.sample(.002)[0]
                d+='M'+' '.join('%.4f,%.4f'%(v.x,v.y) for v in pts)+'Z'
            svg+=f'<path fill="{PALETTE[c]}" d="{d}"/>\n'
            if c!='panel':mono+=f'<path fill="black" d="{d}"/>\n'
    for name,source in [('panel_color',svg),('laser',mono)]:
        (out/'artwork'/f'{name}.svg').write_text(source+'</g>\n</svg>\n')
    return {k:tm.util.concatenate(v) for k,v in result.items()}

def pack(folder,target):
    orig=tm.load(folder/'parts.3mf'); scene=tm.Scene()
    layout={'tray':(83,102),'cover':(173,102),'key':(126,150),'hood':(96,150),'power':(147,150),'wifi':(165,150),'trigger':(183,150),'cable_clip':(61,150)}
    for name,m in orig.geometry.items():
        a,b=layout[name]; m.apply_translation([a-m.bounds[:,0].mean(),b-m.bounds[:,1].mean(),-m.bounds[0,2]])
        scene.add_geometry(m,node_name=name,geom_name=name)
    scene.export(str(target)); saved=tm.load(str(target)); boxes=[v.bounds for v in saved.geometry.values()]
    assert len(boxes)==len(layout) and all(v.is_volume for v in saved.geometry.values())
    assert np.max(saved.bounds)<256 and np.min(saved.bounds)>-1e-5
    for u,v in itertools.combinations(boxes,2):assert np.max(np.maximum(u[0,:2]-v[1,:2],v[0,:2]-u[1,:2]))>7
    return saved.bounds.round(4).tolist()

def to_man(m):
    man=mf.Manifold(mf.Mesh(np.array(m.vertices,np.float32),np.array(m.faces,np.uint32)))
    assert man.status()==mf.Error.NoError
    return man

def audit(models):
    ms={n:to_man(m) for n,m in models.items()}; hits={}; maxvol=0
    for a,b in itertools.combinations(ms,2):
        v=abs((ms[a]^ms[b]).volume());maxvol=max(maxvol,v)
        if v>.0001:hits[a+'/'+b]=round(v,6)
    print('collision',hits,flush=True)
    return dict(bodies=len(ms),pairs=len(ms)*(len(ms)-1)//2,max_overlap_mm3=round(maxvol,7),above_0_0001_mm3=hits)

def preview(models,colors,path):
    scene=tm.Scene(); up=tm.transformations.rotation_matrix(-np.pi/2,[1,0,0])
    for n,base in models.items():
        m=base.copy(); m.apply_transform(up); m.apply_scale(.001)
        rgba=np.array([int(colors[n][i:i+2],16)/255 for i in (1,3,5)])**2.2
        metallic=n.startswith(('magnet','screw','type_c','pins'))
        mat=tm.visual.material.PBRMaterial(name=n,baseColorFactor=[*rgba,1.],roughnessFactor=.32 if metallic else .57,metallicFactor=.62 if metallic else 0.)
        m.visual=tm.visual.TextureVisuals(material=mat); scene.add_geometry(m,geom_name=n,node_name=n)
    scene.export(str(path))

def main(build,blank,out):
    p=json.loads((build/'params.json').read_text()); colors=PALETTE.copy(); report={}
    for d in ('checks','artwork','alternative','parts','renders','src'):(out/d).mkdir(exist_ok=True,parents=True)
    for name,folder,target in [('marked',build,out/'parts.3mf'),('plain',blank,out/'alternative/parts_plain.3mf')]:
        check=json.loads((folder/'result.json').read_text())['check']; assert check['ok']
        (out/'checks'/f'{name}.json').write_text(json.dumps(check,indent=2));report[name+'_bed_mm']=pack(folder,target)
    models={}; asm=cq.Assembly(name='AirProbe')
    for src in sorted((build/'parts').glob('*.step')):
        n=src.stem; obj=cq.importers.importStep(str(src)); assert obj.val().isValid()
        asm.add(obj,name=n,color=cq.Color(colors[n]));models[n]=mesh(obj)
    for n,obj,c in references(p):
        colors[n]=c; models[n]=mesh(obj); asm.add(obj,name='REF_'+n,color=cq.Color(c))
    report['static_fit']=audit(models)
    assert not report['static_fit']['above_0_0001_mm3']
    report['body_bounds_mm']=tm.util.concatenate([models[n] for n in ('tray','cover','hood','key','power','wifi','trigger')]).bounds.round(4).tolist()
    report['inserted_bounds_mm']=tm.util.concatenate(list(models.values())).bounds.round(4).tolist()
    (out/'checks/assembly.json').write_text(json.dumps(report,indent=2))
    asm.export(str(out/'assembly.step'))
    models.update(artwork(p,out));preview(models,colors,out/'assembly.glb')
    print(report)

if __name__=='__main__':main(*(Path(s) for s in sys.argv[1:]))
