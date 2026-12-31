# SPDX-License-Identifier: MIT
# SleepHalo / Creative Guild · Blender 5.3, run in a new empty job directory.
# Connection plan in mm. Dry contacts use shared datum planes, never fuse print parts.
# Foot / tray 1, puck / tray 3, PCB / tray 9, shoe / PCB 10.6, wall / tray 11.
# Radar on sloping shoe (0,-50,29.8), USB on pedestal through rear at 20.
# Carrier / wall 48, spreader and shade / carrier 50.5 (5.5 pilot engagement),
# LED PCB / spreader 53.5, LEDs / PCB 55, foil and shade / crown 160.
# See joints.md for retaining methods. Dimensions authored in mm then converted to m.
import bpy,bmesh,math,os,sys,json
from math import sin,cos,tan,pi,radians,sqrt
from mathutils import Vector, Matrix
from pathlib import Path
import numpy as np
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER'])
    import assembly_helpers as ah
    print('DFM',ah.query_design_rules('snap fit wall thickness',1),ah.query_design_rules('FDM wall',1))
else: ah=None
for d in ['work','output','output/renders','output/stl']: Path(d).mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='SleepHalo | Assembly';s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
bpy.context.preferences.filepaths.save_version=0
def coll(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
prints=coll('01   /   Printable shells');inside=coll('02   /   Hardware and envelopes');finish=coll('03   /   Finishes')
def mat(name,color,rough=.45,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1); b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
clay=mat('Oat / ceramic matte',(.57,.405,.275),.48);opal=mat('Opal / warm diffusion',(.92,.74,.51),.42);champ=mat('Champagne / brushed',(.83,.51,.24),.285,1);bronze=mat('Umber / reveal',(.136,.068,.036),.36);ivory=mat('Bone / touch',(.85,.745,.59),.38);ink=mat('Carob / dielectric ink',(.105,.047,.019),.47);slate=mat('Silicone / sole',(.027,.022,.021),.72);al=mat('Satin aluminium',(.65,.685,.695),.31,1);gr=mat('PCB / pine',(.026,.125,.094),.39);gold=mat('Copper / ENIG',(.93,.51,.136),.27,1);led=mat('Phosphor / warm',(.98,.55,.074),.37);black=mat('Carbon / connector',(.019,.024,.025),.47)
def mesh(name,vs,fs,ma,c=inside,recalc=True):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();ob=bpy.data.objects.new(name,me);c.objects.link(ob);me.materials.append(ma)
    if recalc:
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);bm.free()
    return ob
def smooth(o,ang=32):
    bm=bmesh.new();bm.from_mesh(o.data)
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<radians(ang)
    bm.to_mesh(o.data);bm.free();return o
def lathe(name,p,ma,c=inside,n=192,accents=None):
    # Normally traverse outer profile upwards then inner profile downwards.
    vs=[];fs=[];rings=[];indices=[]
    for r,z in p:
        R=[]
        for i in range(n if r else 1):
            a=2*pi*i/n;R.append(len(vs));vs.append((r*cos(a),r*sin(a),z))
        rings.append(R)
    for k,A in enumerate(rings):
        B=rings[(k+1)%len(p)]
        if len(A)==len(B)==1:continue
        for i in range(n):
            j=(i+1)%n;fs.append(tuple(dict.fromkeys((A[i%len(A)],A[j%len(A)],B[j%len(B)],B[i%len(B)]))));indices.append(k)
    o=mesh(name,vs,fs,ma,c)
    if accents:
        for m,parts in accents:
            o.data.materials.append(m)
            for f,k in zip(o.data.polygons,indices):
                if k in parts:f.material_index=len(o.data.materials)-1
    return smooth(o)
def ring(name,ri,ro,z,h,ma,c=inside,n=144):return lathe(name,[(ro,z),(ro,z+h),(ri,z+h),(ri,z)],ma,c,n)
def box(name,loc,dims,ma,c=inside,bev=0):
    if ah:o=ah.make_box(name,loc,tuple(a/2 for a in dims),collection=c);o.data.materials.append(ma)
    else:
        vs=[(loc[0]+x*dims[0]/2,loc[1]+y*dims[1]/2,loc[2]+z*dims[2]/2) for z in [-1,1] for y in [-1,1] for x in [-1,1]];o=mesh(name,vs,[(0,1,3,2),(4,5,7,6),(0,1,5,4),(1,3,7,5),(2,3,6,7),(0,2,6,4)],ma,c)
    o.data.transform(o.matrix_basis);o.matrix_basis=Matrix.Identity(4)
    if bev:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=3,affect='EDGES');bm.to_mesh(o.data);bm.free();smooth(o,27)
    return o
def cut(o,tool):
    mod=o.modifiers.new('Port','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(tool,do_unlink=True)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.012);bm.to_mesh(o.data);bm.free()
    while len(o.data.materials)>1:o.data.materials.pop(index=1)
    return smooth(o,35)
def extrude(name,pts,delta,ma,c=inside):
    n=len(pts);v=pts+[tuple(Vector(p)+Vector(delta)) for p in pts];fs=[tuple(range(n)),tuple(range(n,n*2))]+[(i,(i+1)%n,n+(i+1)%n,i+n) for i in range(n)];return mesh(name,v,fs,ma,c)
def pill(name,w,h,r,y1,y2,ma):
    pts=[]
    for i,(sx,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for j in range(10):
            a=(i+j/9)*pi/2;pts.append((sx*(w/2-r)+r*cos(a),y1,20+sz*(h/2-r)+r*sin(a)))
    return smooth(extrude(name,pts,(0,y2-y1,0),ma))
foot=ring('H01_Silicone',47,55,0,1,slate)
tray=lathe('P01_Keel',[(0,1),(57,1),(58,1.2),(59,1.7),(59.7,2.5),(60,3.45),(62.5,3.45),(63.3,3.65),(64,4.2),(64.3,4.9),(64.3,5.6),(64,6),(65.3,6),(66.5,6.45),(67.55,7.25),(68.2,8.3),(68.62,9.55),(68.75,11),(65.45,11),(65.45,13),(62.5,13),(62.5,11),(57.85,11),(57.85,9),(41.4,9),(41.4,3),(0,3)],clay,prints,256,[(bronze,range(1,6)),(champ,range(6,12))])
weight=ring('H02_Ballast',0,41,3,4,al);pcb=ring('H03_Main_115',0,57.5,9,1.6,gr,inside,192)
a=radians(15);t=tan(a);co=cos(a);si=sin(a);R=lambda z:69-(z-13)*t;I=lambda z:R(z)-1.2/co
wall=lathe('P02_Veil',[(68.75,11),(68.97,11.5),(69.06,12.35),(69,13),(R(48),48),(I(48),48),(I(14.6),14.6),(65.8,13.35),(65.8,11)],clay,prints,320)
cut(wall,pill('_socket',13,7,3.1,60,74,black))
usbp=box('H04_USB_pedestal',(0,52,14.3),(14,10,7.4),black,bev=.35)
usb=box('H05_USB_power_board',(0,53,18.2),(15,14,.4),gr);plug=pill('H06_Type_C',9.3,3.2,1.55,50,67.55,al);cut(plug,pill('_port',8.65,2.58,1.24,60,70,black));tongue=box('H07_USB_tab',(0,63.2,20),(6.4,6.4,.68),black,bev=.1)
# U-shaped shoe. The rear face of either module seats on the two front rails.
yat=lambda z:-50+t*(z-29.8)
shoe=extrude('P04_Cradle',[(-14.5,yat(10.6),10.6),(-14.5,-34,10.6),(-14.5,-34,44),(-14.5,yat(44),44)],(29,0,0),clay,prints)
cut(shoe,box('_harness',(0,-43,32),(15,40,35),black))
N=Vector((0,-co,si));V=Vector((0,si,co));Q=Vector((0,-50,29.8))
def radarbox(name,x,v,n,w,h,d,ma):
    o=box(name,(0,0,0),(w,d,h),ma);o.data.transform(Matrix.Translation(Q+Vector((x,0,0))+V*v+N*n)@Matrix.Rotation(-a,4,'X'));return o
module=radarbox('H08_LD2410B_proxy',0,0,.8,35,7,1.6,gr)
for k in range(4):radarbox('H09_Patch_%02d'%k,-11+k*5.2,0,1.64,3.55,3.55,.08,gold)
radarbox('H10_RF_IC',11,0,2.3,4.7,4.7,1.4,black)
carrier=lathe('P03_Halo',[(56,46),(58.08,46),(58.08,48),(59.65,48),(59.99,48.25),(60,48.55),(59.88,49.12),(59.48,49.73),(58.78,50.2),(57.8,50.5),(52.5,50.5),(52.5,55.55),(52.25,56),(50.4,56),(50.4,50.5),(33,50.5),(33,48),(56,48)],bronze,prints,256,[(champ,range(5,10))])
heat=ring('H11_Spreader',34,49,50.5,3,al);lamp=ring('H12_RGBWW_board',35,48,53.5,1.5,ivory)
chips=[]
for k in range(24):
    q=k*pi/12;ob=box('H13_LED_%02d'%(k+1),(0,0,0),(5,5,1.5),led,bev=.19);ob.data.transform(Matrix.Translation((42*cos(q),42*sin(q),55.75))@Matrix.Rotation(q,4,'Z'));chips.append(ob)
# Crown and touch electrode. No conductor crosses the radar sector.
cap=lathe('P06_Luna',[(25.45,155),(25.45,160),(28.7,160),(29,160.2),(29,160.55),(28.72,161.08),(28.1,161.47),(27.3,161.65),(25.7,161.65),(25.48,161.43),(25.16,161.43),(24.88,161.72),(24.1,162),(0,162),(0,160),(23.6,160),(23.6,155)],ivory,prints,192,[(champ,range(1,9)),(bronze,[9])]);foil=ring('H14_Touch',17,23,159.9,.1,gold)
# Thin non-metallic pad print follows the conical front. Small polar arcs form a lunar mark.
def transfer(name,coords):
    # Project every face onto the exact polygonal cone, clipping along the facet seams.
    bm=bmesh.new();vs=[bm.verts.new((x,-R(z),z)) for x,z in coords];bm.faces.new(vs);bm.normal_update()
    for i in range(-6,7):
        phi=i*pi/160
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.0001,plane_co=(0,0,0),plane_no=(cos(phi),sin(phi),0))
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.016)
    for vtx in bm.verts:
        x,y,z=vtx.co;theta=math.atan2(x,-y);mid=(math.floor(theta*160/pi)+.5)*pi/160
        r=R(z)*cos(pi/320)/cos(theta-mid);vtx.co=(r*sin(theta),-r*cos(theta),z)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    if bm.faces[0].normal.y>0:bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    ex=bmesh.ops.extrude_face_region(bm,geom=bm.faces[:]);bmesh.ops.translate(bm,verts=[v for v in ex['geom'] if isinstance(v,bmesh.types.BMVert)],vec=(0,-.05,0));bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();ob=bpy.data.objects.new(name,me);finish.objects.link(ob);me.materials.append(ink);return ob
r=5.35;dx,dz=2.9,2.15;beta=math.atan2(dz,dx);da=math.acos(math.hypot(dx,dz)/2/r)
coords=[(r*cos(v)-1.15,30+r*sin(v)) for v in np.linspace(beta+da,beta+2*pi-da,53)]+[(dx+r*cos(v)-1.15,30+dz+r*sin(v)) for v in np.linspace(beta+pi+da,beta+pi-da,39)[1:-1]]
transfer('D01_Eclipse',coords)
transfer('D02_Polaris',[(3.8+cos(j*pi/4)*(.6 if j%2 else 1.85),32.7+sin(j*pi/4)*(.6 if j%2 else 2.3)) for j in range(8)])
transfer('D03_Dusk',[(6.9+.64*cos(j*pi/10),29.55+.64*sin(j*pi/10)) for j in range(20)])
# Keep engineering coordinates in metres from here onward.
for o in list(s.objects):o.data.transform(Matrix.Scale(.001,4))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/01_chassis.blend'))
# Twisted diffuser. Exact sampled normal offset, smoothly extinguished pleats at both pilot seats.
sections=[((54.2,50.5),(54.2,52),(54.2,55),(54.2,56.5),3),((54.2,56.5),(54.2,62.5),(72.26,74),(72.26,100),36),((72.26,100),(72.26,125),(50.7,143.2),(31,154.6),42),((31,154.6),(28.5,156.05),(27,156.8),(27,158.5),7),((27,158.5),(27,159),(27,159.5),(27,160),2)]
rings=[]
for p,q,u,v,m in sections:
    for f in np.linspace(0,1,m,endpoint=False):rings.append(sum(np.array(x)*y for x,y in zip([p,q,u,v],[(1-f)**3,3*f*(1-f)**2,3*f*f*(1-f),f**3])))
rings.append((27,160));D=len(rings);W=640;rad,z=np.array(rings).T;rad=rad[:,None];z=z[:,None]
def ease(x):
    k=np.clip(x,0,1);return k*k*(3-2*k)
# Intentional eased helical sweep and broad ridges
phase=.0078*(z-100);theta=np.arange(W)[None,:]*2*pi/W+phase;wave=np.cos(40*(theta-phase));shape=(wave-.13*(2*wave**2-1))/.87
amp=1.74*ease((z-56.5)/17)*ease((154.6-z)/24)*(rad/72.26)**1.55
rr=rad+amp*shape;outer=np.stack((rr*np.cos(theta),rr*np.sin(theta),z+0*rr),axis=2)
du=np.roll(outer,-1,axis=1)-np.roll(outer,1,axis=1);dv=np.gradient(outer,axis=0);nor=np.cross(du,dv);nor/=np.linalg.norm(nor,axis=2,keepdims=True);inner=outer-1.2*nor
# Exact cylindrical sockets
for idx in [0,1,2,3,-1,-2,-3]:inner[idx]=outer[idx]*np.array([(rad[idx,0]-1.2)/rad[idx,0]]*2+[1])
verts=np.concatenate((outer,inner[::-1])).reshape(-1,3)*.001
idx=np.arange(2*D*W).reshape(-1,W);right=np.roll(idx,-1,axis=1);faces=np.stack([idx,right,np.roll(right,-1,axis=0),np.roll(idx,-1,axis=0)],axis=2).reshape(-1,4)
shade=mesh('P05_Silk',verts.tolist(),faces.tolist(),opal,prints,False);me=shade.data;me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
for e in me.edges:
    l,h=e.vertices
    if l//W==h//W and l//W in [0,D-1,D,D*2-1]:e.use_edge_sharp=True
v=me.attributes.new('Rib','FLOAT','POINT');power=1+(.32*wave-.065*(2*wave**2-1))*np.minimum(amp/1.2,1);v.data.foreach_set('value',np.concatenate([power,power[::-1]]).astype('f').ravel());me.update()
print('wall paired normal distance',np.linalg.norm(outer-inner,axis=2).min(),np.linalg.norm(outer-inner,axis=2).max())
if ah:
    for ob in list(s.objects):ah.finalize_object(ob)
    print('TRANSFORMS',ah.audit_transforms());assert ah.audit_transforms()['ok']
    pairs=[(foot,tray),(tray,weight),(tray,pcb),(tray,wall),(pcb,shoe),(shoe,module),(pcb,usbp),(usbp,usb),(usb,plug),(plug,tongue),(wall,carrier),(carrier,heat),(heat,lamp),(carrier,shade),(shade,cap),(cap,foil)]+[(lamp,x) for x in chips]+[(wall,x) for x in finish.objects]
    for x,y in pairs:
        bb=ah.world_bounds(y);check=ah.check_overlap(x,y,'x',min(.005,bb['size'][0]*.95));assert check['ok'],check
    print('checked mating projections',len(pairs))
    assert abs(ah.world_bounds(shade)['size'][0]-.148)<1e-6
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            a3=area.spaces.active;a3.clip_start=.0005;a3.region_3d.view_distance=.34;a3.region_3d.view_location=(0,0,.081);a3.shading.color_type='MATERIAL';a3.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/02_assembly.blend'))
