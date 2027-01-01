"""MIT · Creative Guild Contributors 2026. Standalone export and clearance checks.
Usage: python kit.py DEST [params.json]. Model solids are printable. Other solids
are integration envelopes only. Screw threads are represented by root cylinders.
"""
from pathlib import Path
from itertools import combinations
import sys, json, math
import numpy as np
import trimesh as tm
import cadquery as cq
import model as m
from model import disc,rr,part,stand

HARDWARE=dict(probe_d=3.,nut_af=5.5,nut_t=2.4,lug=.4,seal_t=.16,film_w=17.,film_h=12.,
              screw_root=1.92,puck_screw=10.,flat_head=5.,hub_screw=16.,pan_d=4.8,pan_t=1.8,
              speaker_d=23.,speaker_h=12.,led_d=32.,led_h=3.,usb_w=9.,usb_h=3.3,usb_setback=.7,
              usb_l=10.,hub_filter_w=55.,hub_filter_h=27.,pcb_corner=3.)
STEEL='#B9C8CF'; DARK='#192F40'; GOLD='#E8AC50'; GREEN='#157269'; SEA='#04B8AD'; RUBBER='#293B47'

def hardware(p,h=HARDWARE):
    parts={}
    def add(name,s,col): parts[name]=part(s,col)
    def hub(name,s,col): add('gw_'+name,stand(s,p),col)
    g=p['ground']; f=g+p['floor']; z=p['pcb_z']; t=p['height']; e=p['eps']
    pcb=disc(p['pcb_d'],z,z+p['pcb_t'])
    for j,(x,y) in enumerate(m.mounts(p),1):
        pcb=pcb.cut(disc(p['pcb_hole'],z-e,t,x,y))
        D=h['flat_head']; d=h['screw_root']; top=t-(p['countersink']-D)/2
        # Conical 90-degree flat head with cruciform drive.
        root=top-(D-d)/2
        bolt=disc(d,top-h['puck_screw'],root+e,x,y).union(cq.Solid.makeCone(d/2,D/2,top-root,(x,y,root)))
        for l,w in ((2.7,.60),(.60,2.7)):
            bolt=bolt.cut(cq.Workplane('XY',origin=(x,y,top)).box(l,w,1.1))
        add('lid_screw_'+str(j),bolt,STEEL)
    for j,(x,y) in enumerate(m.pins(p),1):
        pcb=pcb.cut(disc(p['pin_via'],z-e,t,x,y))
        end=t-p['dish_depth'];add('drip_'+str(j),disc(p['pin_d'],end-p['pin_length'],end,x,y),GOLD)
    sy=p['sound_y']; pcb=pcb.cut(disc(p['sound_via'],z-e,t,0,sy))
    add('sensor_pcb',pcb,GREEN)
    add('puck_piezo',disc(p['buzzer_d'],z-p['buzzer_h'],z,0,sy),DARK)
    r=t-p['roof'];add('puck_eptfe',rr(h['film_w'],h['film_h'],1.,r-h['seal_t'],r,0,sy),DARK)
    for j,(x,y) in enumerate(m.feet(p),1):add('foot_'+str(j),disc(p['foot_d'],0,g,x,y),RUBBER)
    for j,(x,y) in enumerate(p['probe_xy'],1):
        probe=disc(p['flange_d'],p['probe_gap'],g,x,y).edges('<Z').fillet(.12)
        add('M3_probe_'+str(j),probe.union(disc(h['probe_d'],g-e,g+p['probe_length'],x,y)),STEEL)
        nut=cq.Workplane('XY',origin=(x,y,f+h['lug'])).polygon(6,h['nut_af']*2/math.sqrt(3)).extrude(h['nut_t'])
        add('M3_nut_'+str(j),nut.cut(disc(h['probe_d'],f,t,x,y)),STEEL)
        add('M3_lug_'+str(j),m.ring(p['flange_d'],p['probe_hole'],f,f+h['lug']).translate((x,y,0)),GOLD)
    # Equivalent compressed section of the O-ring. Volume conserved at installed pitch.
    gd=p['groove_depth']; pcd=p['groove_pcd']; cs=p['gasket_cs']
    eq=cs**2*(p['gasket_id']+cs)/pcd/gd
    gasket=(cq.Workplane('XZ').moveTo(pcd/2,p['split']-gd/2).ellipse(eq/2,gd/2)
            .revolve(360,(0,0),(0,1)))
    add('face_seal',gasket,'#1FC6B4')
    a=p['hub_pcb_z']; b=a+p['hub_pcb_t']; top=p['depth']-p['wall']
    board=rr(p['hub_pcb_w'],p['hub_pcb_h'],h['pcb_corner'],a,b)
    for j,(x,y) in enumerate(m.hub_mounts(p),1):
        board=board.cut(disc(p['pcb_hole'],0,b+e,x,y)); seat=p['head_depth']
        fastener=disc(h['pan_d'],seat-h['pan_t'],seat,x,y).edges('<Z').fillet(.45)
        for l,w in ((2.7,.6),(.6,2.7)):
            fastener=fastener.cut(cq.Workplane('XY',origin=(x,y,seat-h['pan_t'])).box(l,w,1.1))
        hub('screw_'+str(j),fastener.union(disc(h['screw_root'],seat-e,seat+h['hub_screw'],x,y)),STEEL)
    hub('pcb',board,GREEN)
    x=p['hub_w']/2-h['usb_setback']; y=p['port_y']; u=p['port_z']
    port=cq.Workplane('YZ',origin=(x,y,u)).slot2D(h['usb_w'],h['usb_h']).extrude(-h['usb_l'])
    port=port.cut(cq.Workplane('YZ',origin=(x+e,y,u)).slot2D(8.3,2.6).extrude(-6.5))
    hub('type_c',port,STEEL)
    hub('tongue',cq.Workplane('XY',origin=(x-3.5,y,u)).box(5.9,6.6,.65),DARK)
    hub('leds',disc(h['led_d'],b,b+h['led_h'],0,p['light_y']),SEA)
    hub('piezo',disc(h['speaker_d'],b,b+h['speaker_h'],0,p['wave_y']),DARK)
    cloth=rr(h['hub_filter_w'],h['hub_filter_h'],2.,top-h['seal_t'],top,0,p['wave_y'])
    for x,y in m.hub_mounts(p):
        if y<0:cloth=cloth.cut(disc(p['hub_post']+1.,b,top+e,x,y))
    hub('mesh',cloth,DARK)
    return parts

def cells(p,li=False):
    d=p['li_d' if li else 'aaa_d']; l=p['li_l' if li else 'aaa_l']
    z=p['ground']+p['floor']+p['cell_pad']+d/2
    ys=[0] if li else [-p['aaa_pitch']/2,p['aaa_pitch']/2]
    return {('li_' if li else 'aaa_')+str(i+1):part(cq.Workplane('YZ',origin=(-l/2,y,z)).circle(d/2).extrude(l),
        '#528CD4' if li else '#F0AF50') for i,y in enumerate(ys)}

def mesh(s):
    v,f=s.val().tessellate(.01,.10)
    return tm.Trimesh([tuple(i) for i in v],f,process=True)

def rgba(col):return list(bytes.fromhex(col[1:]))+[255]

def inspect(parts):
    sol={n:k['shape'].val() for n,k in parts.items()};boxes={k:v.BoundingBox() for k,v in sol.items()}
    bad={};tested=0;vol=0
    for n,s in sol.items():assert s.isValid() and len(s.Solids())==1,n
    for a,b in combinations(sol,2):
        ua,ub=boxes[a],boxes[b]
        if any(min(getattr(ua,k+'max'),getattr(ub,k+'max'))-max(getattr(ua,k+'min'),getattr(ub,k+'min'))<1e-5 for k in 'xyz'):continue
        v=sol[a].intersect(sol[b]).Volume();tested+=1;vol=max(vol,v)
        if v>1e-5:bad[a+' / '+b]=v
    return dict(solids=len(parts),pairs=math.comb(len(parts),2),bbox_candidates=tested,max_overlap_mm3=vol,conflicts=bad)

def export(p,dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);folder=dest/'parts';folder.mkdir(exist_ok=True)
    ref=dest/'reference';ref.mkdir(exist_ok=True)
    printables=m.build(p);common={**printables,**hardware(p)}; specs={**common,**cells(p)}
    checks={}
    for li in (False,True):
        pack=cells(p,li);k='14500' if li else '2xAAA'
        check=inspect({**common,**pack});checks[k]=check
        check['distances_mm']={n:round(min(s['shape'].val().distance(common[n]['shape'].val()) for s in pack.values()),4) for n in ['sensor_pcb','puck_base','puck_piezo','M3_probe_1','M3_probe_2','M3_probe_3']}
        print(k,check,flush=True)
    (ref/'fit.json').write_text(json.dumps(checks,indent=2)+'\n')
    assert not any(v['conflicts'] for v in checks.values())
    scene=tm.Scene(); plate=tm.Scene();assembly=cq.Assembly(name='AquaGuard')
    # Each printed piece is recentered. Plate coordinates are positive A1 millimetres.
    slots=dict(puck_base=(49,60),puck_lid=(130,60),touch_pad=(200,26),hub_back=(49,152),
               hub_face=(139,152),light_lens=(211,131),light_mask=(211,180))
    for n,s in specs.items():
        shape=s['shape'];col=rgba(s['color']);assembly.add(shape,name=n,color=cq.Color(*[x/255 for x in col[:3]]))
        tri=mesh(shape)
        if n in printables:
            cq.exporters.export(shape,str(folder/(n+'.step')))
            q=tri.copy();q.apply_transform(tm.transformations.rotation_matrix(math.radians(s['print_rotate'][0]),[1,0,0]))
            q.apply_translation([-q.bounds.mean(axis=0)[0],-q.bounds.mean(axis=0)[1],-q.bounds[0,2]])
            q.export(folder/(n+'.stl'));q.apply_translation([*slots[n],0]);q.units='mm'
            plate.add_geometry(q,geom_name=n,node_name=n)
        tri.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]));tri.apply_scale(.001)
        tri.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=col,
            metallicFactor=.68 if s['color'] in (GOLD,STEEL) else 0.,roughnessFactor=.36 if s['color'] in (GOLD,STEEL,SEA) else .54))
        scene.add_geometry(tri,geom_name=n,node_name=n)
    for a,b in combinations(plate.geometry.values(),2):
        assert (np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0]) < -3).any(), 'Adjust plate spacing'
    assert plate.bounds.min()>-.001 and plate.bounds.max()<=256
    scene.export(dest/'assembly.glb');plate.export(dest/'parts.3mf')
    assembly.export(str(ref/'assembly.step'))
    for name in ['sensor_pcb','gw_pcb','M3_probe_1','drip_1']:
        cq.exporters.export(specs[name]['shape'],str(ref/(name+'.step')))
    cq.exporters.export(cells(p,True)['li_1']['shape'],str(ref/'14500_envelope.step'))
    (ref/'parameters.json').write_text(json.dumps(dict(model=p,reference=HARDWARE),indent=2)+'\n')
    for k in ['parts.3mf','assembly.glb']:
        obj=tm.load_scene(dest/k);print(k,len(obj.geometry),obj.bounds)

if __name__=='__main__':
    params=dict(m.PARAMS)
    if len(sys.argv)>2:params.update(json.loads(Path(sys.argv[2]).read_text()))
    export(params,sys.argv[1])
