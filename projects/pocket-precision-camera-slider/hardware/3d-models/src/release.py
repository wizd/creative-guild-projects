"""Desktop exporter for MacroRail. All design dimensions in mm. GLB in metres.
Run python release.py --out export [--params params.json] [--extended].
"""
from pathlib import Path
import argparse, json, math
import numpy as np
import trimesh as tm
import model as M
from model import cyl,box,hexagon,along_x,bevel
import cadquery as cq

STEEL='#9EABB8'; RUBBER='#192632'; BRASS='#DEAA57'; WHITE='#E6EEF4'

def mesh(shape):
    vs,fs=shape.tessellate(.01,.1)
    return tm.Trimesh([v.toTuple() for v in vs],fs,process=True)

def ring(x,y,z,d,h,b):
    return cyl(x,y,z,d/2,h).cut(cyl(x,y,z-.1,b/2,h+.2))

def cap(x,y,z,d,h,af):
    return bevel(cyl(x,y,z,d/2,h),'>Z',.3).cut(hexagon(x,y,z+h*.5,af,h))

def hardware(p):
    """Purchased stock envelopes, threads represented by bores or pilot diameters."""
    out={}
    def add(name,shape,color=STEEL): out['ref_'+name]=(mesh(shape),color)
    L=p['length']; t=p['rail_top']; z=p['deck']; b=p['bed_z']; a=p['ledge']; ch=a+2*p['pad']+p['phone']; top=ch+p['cap']; y=p['back_y']; high=a+p['spine_h']
    P,B,R,A=M.transmission(p); cy=-p['half']-p['ded']*p['mn']-R; g=p['gap']; f=p['friction']; u=z+f+p['dial_h']; j=p['hex_h']; base=t+g
    add('axle',hexagon(0,cy,j-4,8,4).fuse(cyl(0,cy,j,2.5,45)))
    add('lower_thrust',ring(0,cy,base-p['washer'],15.5,p['washer'],12.5),WHITE)
    add('drag',ring(0,cy,z,18,f,12.5),RUBBER)
    add('dial_washer',ring(0,cy,u,10,1,5.3))
    add('locknut',bevel(hexagon(0,cy,u+1,8,5),'>Z',.45).cut(cyl(0,cy,u,2.52,7)))
    add('camera',ring(0,0,b-10,p['bush'],10,6.35),BRASS)
    for i in range(1+p['extended']): add('tripod'+str(i),ring(i*L,0,0,p['bush'],10,6.35),BRASS)
    for i,s in enumerate((-1,1)):
        off=i*L*p['extended']; x=s*(L/2-p['stop'])+off
        add('bumper'+str(i),cap(x,0,t,5.5,3,2.5).fuse(cyl(x,0,t-8,1.24,8)))
        add('lining'+str(i),box(0,s*p['tape_y'],t,p['sled_w']-2,6,g+p['tape_slot']),WHITE)
        ax=p['fixed_x']; yy=s*p['jaw_y']; zz=z+p['jaw_z']; seat=p['land']
        add('draw'+str(i),along_x(ax-22,yy,zz,4,22).fuse(cap(0,0,0,7,4,3).rotate((0,0,0),(0,1,0),90).translate((ax,yy,zz))))
        add('jaw_insert'+str(i),along_x(seat-7,yy,zz,p['pilot4'],7).cut(along_x(seat-8,yy,zz,4.05,9)),BRASS)
        add('rod'+str(i),cyl(s*p['rod_x'],y,ch+p['rod_embed']-p['rod_l'],p['rod_d']/2,p['rod_l']))
        add('cushion'+str(i),box(0,-6,a if i==0 else ch-p['pad'],32,17,p['pad'],1.5),RUBBER)
        x=s*(L/2-p['end_offset'])+off; low=-p['stand_h']
        for k,v in enumerate((-1,1)):
            tag=str(2*i+k); fy=v*p['foot_y']; q=low-p['lift']-p['shoe_h']+j; yy=v*p['bolt_y']
            add('stud'+tag,hexagon(x,fy,q-4,8,4).fuse(cyl(x,fy,q,2.5,16)))
            add('rubber'+tag,cyl(x,fy,q-j-2,8,2),RUBBER)
            add('leg_insert'+tag,ring(x,fy,-8,p['pilot5'],8,5.06),BRASS)
            add('anchor'+tag,cap(0,0,0,7,4,3).rotate((0,0,0),(1,0,0),180).translate((x,yy,low)).fuse(cyl(x,yy,low,2,20)))
            add('anchor_insert'+tag,ring(x,yy,p['key_h'],p['pilot4'],7,4.05),BRASS)
            if p['extended']:
                mid=L/2+s*p['end_offset']
                add('joint'+tag,cap(0,0,0,7,4,3).rotate((0,0,0),(1,0,0),180).translate((mid,yy,0)).fuse(cyl(mid,yy,0,2,10)))
                add('joint_insert'+tag,ring(mid,yy,p['key_h'],p['pilot4'],7,4.05),BRASS)
    end=top+p['knob_h']-j
    add('clamp_screw',hexagon(0,y,end,8,4).fuse(cyl(0,y,end-p['screw_l'],2.5,p['screw_l'])))
    add('clamp_insert',ring(0,y,high-8,p['pilot5'],8,5.06),BRASS)
    return out

# Corner positions on a 256 mm bed. Components retain individual names.
LAYOUT={'rail':(10,9),'beam0':(11,64),'beam1':(41,64),'cradle':(73,64),'sled':(119,64),'jaw':(162,65),
        'crown':(187,65),'pinion':(214,65),'dial':(162,106),'thumb':(202,108),
        'foot0':(75,143),'foot1':(101,143),'foot2':(127,143),'foot3':(153,143), 'bridge':(12,65)}

def pack(target,items):
    scene=tm.Scene(); checked=[]
    for name,m in items.items():
        m=m.copy(); x,y=LAYOUT[name]; m.apply_translation(np.array([x,y,0])-m.bounds[0]); lo,hi=m.bounds
        assert max(hi)<256 and m.is_volume and m.body_count==1, name
        assert all(np.any((lo[:2]-b[:2])>=3) or np.any((a[:2]-hi[:2])>=3) for a,b in checked),name
        checked.append((lo,hi)); scene.add_geometry(m,geom_name=name,node_name=name)
    scene.export(str(target))

def glb(target,items):
    sc=tm.Scene()
    for name,(m,c) in items.items():
        m=m.copy(); m.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0])); m.apply_scale(.001)
        rgb=[int(c[i:i+2],16) for i in [1,3,5]]+[255]
        metal=c in (STEEL,BRASS)
        m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgb,metallicFactor=.65 if metal else .04,roughnessFactor=.31 if metal else .52))
        sc.add_geometry(m,geom_name=name,node_name=name)
    sc.export(str(target))

def export(path,p,cache=None):
    path=Path(path); path.mkdir(parents=True,exist_ok=True); (path/'parts').mkdir(exist_ok=True)
    pieces={}; printset={}; assy=cq.Assembly(name='MacroRail'); ext=p['extended']
    if cache:
        info=json.loads((cache/'result.json').read_text()); assert info['ok'] and info['params']==p
        original=tm.load(cache/'assembly.glb',force='scene')
        keys=info['parts']
    else: keys=M.build(p)
    for name,spec in keys.items():
        if cache:
            s=cq.importers.importStep(str(cache/spec['step'])).val(); m=original.geometry[name].copy()
            m.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[1,0,0])); pm=tm.load(cache/spec['stl'])
        else:
            s=spec['shape']; m=mesh(s); pm=m.copy(); pm.apply_transform(tm.transformations.euler_matrix(*np.radians(spec['print_rotate'])))
            x,y,z=pm.bounds.mean(axis=0); pm.apply_translation([-x,-y,-pm.bounds[0,2]])
        assert s.isValid() and len(s.Solids())==1 and pm.is_volume,name
        pieces[name]=(m,spec['color']); assy.add(s,name=name,color=cq.Color(spec['color']))
        if not ext or name=='bridge':
            printset[name]=pm
            if cache:
                import shutil
                for kind in ('stl','step'): shutil.copy2(cache/spec[kind],path/spec[kind])
            else:
                pm.export(str(path/'parts'/(name+'.stl'))); cq.exporters.export(s,str(path/'parts'/(name+'.step')))
        if ext and name=='rail_B': printset['rail']=pm
    pack(path/('extension.3mf' if ext else 'parts.3mf'),printset)
    assy.export(str(path/'assembly.step')); glb(path/'assembly.glb',{**pieces,**hardware(p)})
    (path/'params.json').write_text(json.dumps(p,indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True,type=Path);parser.add_argument('--cache',type=Path);parser.add_argument('--params',type=Path);parser.add_argument('--extended',action='store_true');args=parser.parse_args()
    p=M.PARAMS.copy()
    if args.params: p.update(json.loads(args.params.read_text()))
    if args.extended: p['extended']=1
    export(args.out,p,args.cache)
