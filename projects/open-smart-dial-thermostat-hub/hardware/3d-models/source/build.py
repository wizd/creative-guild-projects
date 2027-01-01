# Copyright 2026 Creative Guild Contributors, MIT
# Connection plan: see CONNECTIONS.md. d planes 0/4.4/7.6/12.6/13.1/24.45/24.8/28.
# Separate dry contacts, no solid interference. Dimensions in mm before final conversion.
import bpy,bmesh,math,sys,os,json
from pathlib import Path
from mathutils import Vector, Matrix
from math import sin,cos,pi,radians
src=Path(__file__).resolve().parent
root=Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else src.parent
root.mkdir(exist_ok=True,parents=True); tmp=root.parent/'work';tmp.mkdir(exist_ok=True)
(root/'validation').mkdir(exist_ok=True)
sys.path.insert(0,os.environ.get('OVM_BLENDER','/opt/app/skills/blender-studio/scripts'))
try:import assembly_helpers as ah
except ImportError:ah=None
if ah: print('Design rule matches',ah.query_design_rules('snap fit wall thickness')['count'])
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS';bpy.context.preferences.filepaths.save_version=0
cols={}
for k,n in zip('ABCDETF',['Wall dock','Carrier & sensing','Control board','Rotating assembly','Optical stack','Optional trim','Daylight studio']):
    cols[k]=bpy.data.collections.new(k+'  /  '+n);s.collection.children.link(cols[k])
def rgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def material(n,h,metal=0,rough=.38):
    m=bpy.data.materials.new(n); m.diffuse_color=rgb(h);p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=rgb(h);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;return m
def shader(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bronze=material('Champagne | satin','D9BE9D',1,.295); shine=material('Diamond cut | highlight','F6DDC0',1,.155);dark=material('Graphite | PC','252A2C',0,.38); charcoal=material('Soot | sliding stock','11171C',0,.46);metal=material('Nickel','BFC4C8',1,.27);gold=material('Gold | contact','F3BD61',1,.24);board=material('Solder mask | juniper','185653');face=material('Obsidian | lacquer','172128',0,.235);ir=material('Near IR | wine smoke','0E090F',0,.11);ceramic=material('Porcelain','DBD5C6');scr=material('IPS | optical bond','09131A',0,.16)
img=bpy.data.images.load(str(src/'dial.png'));img.pack();img.filepath='//source/dial.png';tx=scr.node_tree.nodes.new('ShaderNodeTexImage');tx.image=img;tx.location=(-530,180);p=shader(scr);scr.node_tree.links.new(tx.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=2.1;p.inputs['Specular IOR Level'].default_value=.245
items={};checks=[]
def obj(n,v,f,m=None):
    mesh=bpy.data.meshes.new(n);mesh.from_pydata(v,[],f);mesh.update();o=bpy.data.objects.new(n,mesh);cols[n[0] if m else 'F'].objects.link(o)
    if m:mesh.materials.append(m);items[n]=o
    return o
def normal(o,tri=False):
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);
    if tri:bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='FIXED',ngon_method='BEAUTY')
    bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update();return o
def apply(o,mod):
    with bpy.context.temp_override(active_object=o,object=o,selected_objects=[o],selected_editable_objects=[o]):assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=mod.name)
    return o
def bevel(o,b=.2,segs=3):
    if b:
        md=o.modifiers.new('Radius','BEVEL');md.width=b;md.segments=segs;md.limit_method='ANGLE';md.angle_limit=.55;apply(o,md)
    return o
def extrude(n,pts,a,b,m=None,bev=0):
    l=len(pts);o=obj(n,[(x,y,d) for d in [a,b] for x,y in pts],[tuple(reversed(range(l))),tuple(range(l,2*l))]+[(i,(i+1)%l,(i+1)%l+l,i+l) for i in range(l)],m);return bevel(o,bev)
def rect(n,x,y,w,h,a,b,m=None,r=0,bev=0):
    pts=[]
    for i,(u,v) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for j in range(9 if r else 1):
            t=(i+j/8)*pi/2;pts.append((x+u*(w/2-r)+r*cos(t),y+v*(h/2-r)+r*sin(t)))
    return extrude(n,pts,a,b,m,bev)
def disc(n,r,a,b,m=None,x=0,y=0,N=96,bev=0):return extrude(n,[(x+r*cos(i*2*pi/N),y+r*sin(i*2*pi/N)) for i in range(N)],a,b,m,bev)
def turn(n,profile,m,N=256,flute=False):
    v=[];f=[]
    for pt in profile:
        r,z=pt[:2];amp=pt[2] if len(pt)>2 else 0
        for i in range(N):
            a=i*2*pi/N;rr=r-amp*[0,.035,.48,.95,1,.95,.48,.035][i%8];v.append((rr*cos(a),rr*sin(a),z))
    for j in range(len(profile)):
        for i in range(N):
            a=j*N;i2=(i+1)%N;b=(j+1)%len(profile)*N;f.append((a+i,a+i2,b+i2,b+i))
    return normal(obj(n,v,f,m))
def ring(n,ri,ro,a,b,m,N=192):return turn(n,[(ri,a),(ro,a),(ro,b),(ri,b)],m,N)
def cut(o,q):
    md=o.modifiers.new('Machine','BOOLEAN');md.operation='DIFFERENCE';md.solver='MANIFOLD';md.object=q;apply(o,md);bpy.data.objects.remove(q,do_unlink=True)
    while len(o.data.materials)>1 and not o.data.materials[-1]:o.data.materials.pop(index=len(o.data.materials)-1)
    return o
def holes(o,xy,r,a,b,N=48):
    for x,y in xy:cut(o,disc('cut',r,a,b,None,x,y,N))
    return o
def end(o):return ah.world_bounds(o)['z'][1] if ah else max(v.co.z for v in o.data.vertices)
def seat(o,q,axis='z',minimum=-.00001):
    if ah:
        res=ah.check_overlap(o,q,axis,minimum);checks.append(res);assert res['ok'],res
mount=[(-30,0),(30,0)];mags=[(x,y) for x in [-19,19] for y in [-17,17]];keys=[(-26,8),(23,-10)]
dock=disc('A01_Dock',38.6,0,4.4,dark,N=256,bev=.58);holes(dock,mount,2.3,-1,5);holes(dock,mount,4.6,1.9,6);holes(dock,mags,4.15,2.35,5);holes(dock,keys,1.6,2.2,5);cut(dock,rect('cut',0,0,22,12,-1,6,r=1))
base=end(dock);tray=disc('B01_Tray',39.6,base,7.6,dark,N=256,bev=.44);holes(tray,mags,4.15,4,5.45);holes(tray,keys,1.75,4,8);cut(tray,rect('cut',0,0,26,16,4,8,r=1.4));seat(dock,tray)
for i,(x,y) in enumerate(mags):
    mag=disc('A1%d_N52'%i,4,2.4,base,metal,x,y,64,.1);cap=disc('B1%d_Keeper'%i,4,base,5.4,metal,x,y,64,.1);seat(mag,cap);seat(dock,mag,'x',5);seat(tray,cap,'x',5)
for i,(x,y) in enumerate(keys):
    pin=disc('A2%d_Index'%i,1.5,2.2,7.2,metal,x,y,48,.2);seat(dock,pin,'z',2.19);seat(pin,tray,'z',2.79)
terminal=rect('A02_Terminal',0,0,21.6,11.6,.32,4.4,board,1,.15);flange=rect('A03_Header',0,0,25.4,15.4,4.4,7.8,dark,1,.25);seat(terminal,flange);seat(dock,flange)
for i,x in enumerate([-7.5,-2.5,2.5,7.5]):
    cut(terminal,disc('cut',1.84,-1,1.7,None,x,0,48));bolt=disc('A3%d_Clamp'%i,1.63,.5,1.7,gold,x,0,48,.12);cut(bolt,rect('cut',x,0,4,.55,0,.99));seat(terminal,bolt)
socket=rect('C02_Receptacle',0,0,13,5,8.15,14.5,charcoal,.55,.22)
for i,x in enumerate([-3.81,-1.27,1.27,3.81]):
    holes(socket,[(x,0)],.62,7.5,12.2,32);probe=disc('A4%d_Pin'%i,.5,7.8,11.6,gold,x,0,32,.095);seat(probe,flange);seat(probe,socket,'z',3.44)
vent=turn('B02_Breathing_collar',[(37.5,end(tray)),(39.6,7.6),(40.4,8.05),(40.4,11.3),(41.72,11.72),(41.95,11.96),(41.95,12.6),(37.5,12.6)],dark,288);seat(vent,tray)
# Radial capsule cutters, their axes follow the local wall normal.
for i in range(36):
    q=rect('slot',0,9.55,4.85,2.32,36,42,r=1.1);q.data.transform(Matrix.Rotation(i*pi/18,4,'Z')@Matrix.Rotation(pi/2,4,'X'));cut(vent,q)
head=rect('B03_Hall_pair',0,39.78,5.4,1.94,11.95,12.6,board,.28,.05);cut(vent,rect('cut',0,39.78,5.7,2.2,11.95,14,r=.32));seat(head,vent);cut(vent,rect('flex',0,37.8,3.4,2.4,11.61,12.45))
sleeve=ring('B04_Journal',36.5,38.25,12.6,24.8,dark,288);seat(sleeve,vent)
washer=ring('B05_Thrust_rear',41.15,41.85,12.6,13.1,charcoal,288);seat(vent,washer)
upper=ring('D03_Thrust_front',38.82,39.67,24.45,24.7,charcoal,288)
baffle=extrude('B06_Thermal_fence',[(-9,-35.1),(-7.6,-35.1),(-7.6,-25.5),(7.6,-25.5),(7.6,-35.1),(9,-35.1),(9,-24),(-9,-24)],7.6,14.2,ceramic,.16);seat(baffle,tray);cut(baffle,rect('tail',0,-24.8,3.7,3.7,12.9,15.2))
probe=rect('B07_Sensor_island',0,-31,12,7.6,7.6,8.6,board,.65,.08);seat(probe,tray);seat(probe,rect('B08_RH',0,-32.8,2.5,2.5,8.6,9.7,metal,.15,.075));seat(baffle,rect('B09_Insulator',0,-29.9,17,10.5,14.2,14.5,ceramic,.35))
control=disc('C01_PCB_72',36,14.5,16.1,board,N=256,bev=.13);seat(socket,control)
for i,(x,y) in enumerate([(-29,-12),(29,12),(-18,26),(18,-26)]):
    post=disc('B2%d_Spacer'%i,2.45,7.6,14.5,ceramic,x,y,48,.14);seat(post,tray);seat(post,control)
mountlcd=ring('C03_Panel_cradle',25,28.5,16.1,22.9,charcoal);cut(mountlcd,rect('cut',0,27,16,10,15,24));seat(mountlcd,control)
chip=rect('C04_Controller',0,3,18,24,16.1,19.3,metal,1,.32);seat(chip,control)
for i,x in enumerate([-16,16]):seat(control,rect('C1%d_IC'%i,x,-4,6.8,9,16.1,17.8,charcoal,.32,.12))
irt=rect('C05_Optical_baffle',0,-32,11.4,4.6,16.1,24.8,charcoal,1,.14);seat(irt,control)
screen=disc('C06_IPS',28.8,22.9,26.5,charcoal,N=256,bev=.18);seat(mountlcd,screen)
rot=turn('D01_Fluted_bezel',[(38.7,13.1),(39,13.1),(39,14.3),(41,14.3),(41,13.1),(42.15,13.1),(42.7,13.58),(42.91,13.96),(43,14.42),(43,14.67,.055),(43,15.04,.33),(43,15.37,.37),(43,25.3,.37),(43,25.61,.32),(43,25.99,.045),(43,26.22),(42.96,26.64),(42.8,27.09),(42.55,27.45),(42.19,27.77),(41.79,27.94),(41.45,28),(40.48,28),(40.05,27.60),(40.05,24.45),(38.7,24.45)],bronze,144*8)
rot.data.materials.append(shine)
for f in rot.data.polygons:
    if f.index//1152 in (5,21,22):f.material_index=1
track=ring('D02_Encoder_96P',39.1,40.9,13.1,14.3,charcoal,384);seat(rot,track);seat(rot,washer);seat(rot,upper)
cap=turn('E01_Fascia',[(29.1,24.8),(39.55,24.8),(39.75,25.0),(39.75,27.16),(39.65,27.46),(39.42,27.69),(39.04,27.79),(27.34,27.79),(27,27.5),(27,26.5),(29.1,26.5)],face,384);seat(cap,sleeve);seat(cap,screen);seat(cap,irt)
cut(cap,rect('cut',0,-32,10.6,3.25,24,29,r=1.6));cap.data.materials.append(bronze)
for f in cap.data.polygons:
    if 27.501<f.center.z<27.789 and f.center.xy.length<27.4:f.material_index=1
win=rect('E02_IR_pass',0,-32,10.34,3.02,24.8,27.75,ir,1.48,.16);seat(win,irt)
lens=disc('E03_Cover_glass',26.9,26.5,27.66,face,N=384,bev=.15);seat(lens,screen);lens.data.materials.append(scr);uv=lens.data.uv_layers.new(name='Optical')
for f in lens.data.polygons:
    if f.normal.z>.995:f.material_index=1
    for l in f.loop_indices:
        v=lens.data.vertices[lens.data.loops[l].vertex_index].co;uv.data[l].uv=(.5+v.x/53.34,.5+v.y/53.34)
for i,(w,h) in enumerate([(90,90),(78,120)]):
    trim=rect(['T01_86_trim','T02_US_trim'][i],0,0,w,h,-4,0,ceramic,6,.65);holes(trim,mount,2.3 if not i else 1.65,-5,1);cut(trim,rect('cut',0,0,24,14,-5,1,r=2));seat(trim,dock)
    if i:holes(trim,[(0,41.67),(0,-41.67)],2.35,-5,1);holes(trim,[(0,41.67),(0,-41.67)],4.55,-2.5,1)
# units + fixed orientation for native and web scenes
M=Matrix(((.001,0,0,0),(0,0,-.001,0),(0,.001,0,0),(0,0,0,1)))
for n,o in items.items():
    if ah:ah.finalize_object(o)
    normal(o,True);me=o.data;bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(0)<radians(33)
    if n=='D01_Fluted_bezel':
        for e in bm.edges:
            if min(v.co.xy.length for v in e.verts)>42.59 and min(v.co.z for v in e.verts)>14.2 and max(v.co.z for v in e.verts)<26.3:e.smooth=True
    assert all(v.is_manifold for v in bm.verts) and bm.calc_volume(signed=True)>0,n
    bm.to_mesh(me);bm.free();me.transform(M);me.update()
    if n[0]=='T':o.hide_render=True;o.hide_set(True)
if ah:
    audit=ah.audit_transforms();assert audit['ok'];(root/'validation'/'seats.json').write_text(json.dumps(dict(units='mm',projections=checks,transforms=audit),indent=2))
for m in list(bpy.data.meshes):
    if m.users==0:bpy.data.meshes.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=str(tmp/'01_assembly.blend'))
print('built',len(items),'solids')
