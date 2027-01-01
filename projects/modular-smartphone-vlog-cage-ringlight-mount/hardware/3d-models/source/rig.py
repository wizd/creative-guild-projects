"""CamRing Rig / 104 • MIT • Copyright 2026 Creative Guild Contributors
Connections in connections.md. Units millimetres until finish(). Frame A, fork B/C
9 mm, M5×16; jaw D at 16 / E at 26+W, twin 5 mm pins; F on 8 mm M4,
G on twin M4, 6 mm base. Small pads are bonded. Standalone Blender 5.3.
"""
import os,sys,math,json,csv,bpy,bmesh
from math import pi,tau,sin,cos,sqrt,radians
from mathutils import Vector,Matrix
from pathlib import Path
root=Path(__file__).resolve().parents[1]; work=root.parent/'work';work.mkdir(exist_ok=True)
if os.getenv('OVM_BLENDER') and '--studio-helpers' in sys.argv:
    sys.path.insert(0,os.environ['OVM_BLENDER']); import assembly_helpers as ah
else:
    ah=None
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS';bpy.context.preferences.filepaths.save_version=0
W=78.0
parts=[]; joins=[]; cols={}
def group(n):
    global col
    if n not in cols:
        cols[n]=bpy.data.collections.new(n);s.collection.children.link(cols[n])
    col=cols[n]
def mat(name,rgb,metal=0,rough=.35,grain=0,coat=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough;bs.inputs['Coat Weight'].default_value=coat
    if grain:
        t=m.node_tree;g=t.nodes.new('ShaderNodeNewGeometry');g.location=(-900,0);no=t.nodes.new('ShaderNodeTexNoise');no.location=(-680,0);no.inputs['Scale'].default_value=grain;no.inputs['Detail'].default_value=2
        b=t.nodes.new('ShaderNodeBump');b.location=(-380,0);b.inputs['Strength'].default_value=.27;b.inputs['Distance'].default_value=.000065
        for a,x,c,y in [(g,'Position',no,'Vector'),(no,'Fac',b,'Height'),(b,'Normal',bs,'Normal')]:t.links.new(a.outputs[x],c.inputs[y])
    return m
shell=mat('Obsidian | PA satin',(.045,.061,.078),0,.32,4200);rub=mat('Elastomer | graphite',(.013,.018,.024),0,.52,5400);dark=mat('Carbon | smooth',(.009,.012,.016),0,.29);gun=mat('Gunmetal',(.095,.125,.153),1,.27);orange=mat('Tangerine | anodized',(.91,.176,.022),.72,.26);warm=mat('Safety orange',(.95,.132,.009),0,.33);nickel=mat('Nickel',(.57,.61,.65),1,.25);gold=mat('Brass',(.63,.31,.084),1,.32);white=mat('Porcelain | ink',(.8,.87,.9),0,.34);slate=mat('Titanium | Arctic',(.25,.36,.43),.56,.3,6700);glass=mat('Optics | sapphire',(.004,.019,.039),.46,.1,0,.55);blue=mat('Optics | cyan',(.012,.145,.22),.7,.13,0,.35);purple=mat('Iris | violet',(.047,.02,.14),.45,.14,0,.65);black=mat('Pupil',(.001,.002,.005),0,.09,0,.36);cloth=mat('Woven band',(.028,.035,.043),0,.65,2100)
def act(o):
    bpy.context.view_layer.objects.active=o
    return o
def use(o,mod):
    act(o);bpy.ops.object.modifier_apply(modifier=mod.name);return o
def fix(o,limit=False,tri=False):
    bm=bmesh.new();bm.from_mesh(o.data)
    if limit:
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.011)
        bmesh.ops.dissolve_limit(bm,angle_limit=.0002,verts=bm.verts[:],edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.normal_update()
    if tri:bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bm.to_mesh(o.data);bm.free();o.data.update();return o
def mesh(v,f):
    me=bpy.data.meshes.new('stock');me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new('stock',me);col.objects.link(o);return fix(o)
def pt(a,u,v,h):return (u,v,h) if a=='z' else ((u,h,v) if a=='y' else (h,u,v))
def section(a,uv,lo,hi):
    n=len(uv);return mesh([pt(a,x,y,z) for z in (lo,hi) for x,y in uv],[tuple(range(n)),tuple(range(n,n*2))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)])
def rr(a,x,y,w,h,l,t,r=0,n=8,skew=0):
    uv=[]
    for k,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for u in range(n+1 if r else 1):
            q=(k+u/n)*pi/2;v=j*(h/2-r)+r*sin(q);uv.append((x+i*(w/2-r)+r*cos(q)+skew*v,y+v))
    return section(a,uv,l,t)
def cy(a,x,y,l,t,r,n=48):
    if ah:return ah.make_rod('blank',pt(a,x,y,l),pt(a,x,y,t),r,n,col)
    bm=bmesh.new();pairs=[]
    for i in range(n):
        u,v=r*cos(tau*i/n),r*sin(tau*i/n)
        if a=='z':u,v=v,u
        if a=='x':u=-u
        pairs.append(tuple(bm.verts.new(pt(a,x+u,y+v,h)) for h in (l,t)))
    for (lo,hi),(other,up) in zip(pairs,pairs[1:]+pairs[:1]):bm.faces.new((lo,other,up,hi))
    bottom,top=zip(*pairs);bm.faces.new(bottom[::-1]);bm.faces.new(top);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);data=bpy.data.meshes.new('rod');bm.to_mesh(data);bm.free();o=bpy.data.objects.new('rod',data);col.objects.link(o);return o
def ring(a,x,y,l,t,r,bore,n=96):
    v=[pt(a,x+rad*cos(i*tau/n),y+rad*sin(i*tau/n),h) for rad,h in ((r,l),(r,t),(bore,t),(bore,l)) for i in range(n)];return mesh(v,[(j*n+i,j*n+(i+1)%n,(j+1)%4*n+(i+1)%n,(j+1)%4*n+i) for j in range(4) for i in range(n)])
def op(o,c,mode='DIFFERENCE'):
    mod=o.modifiers.new('Machine','BOOLEAN');mod.operation=mode;mod.solver='EXACT';mod.object=c;use(o,mod);bpy.data.objects.remove(c,do_unlink=True);return o
def add(o,c):return op(o,c,'UNION')
def edge(o,b,steps=3):
    if b:
        mod=o.modifiers.new('Edge roll','BEVEL');mod.width=b;mod.segments=steps;mod.limit_method='ANGLE';mod.angle_limit=.63;mod.use_clamp_overlap=True;mod.harden_normals=True;use(o,mod)
    return o
def done(o,name,m,b=0,plate='',steps=3):
    o.name=o.data.name=name;fix(o,True);edge(o,b,steps);fix(o,True,True);o.data.materials.clear();o.data.materials.append(m)
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle()<.72
    if any(not e.is_manifold for e in bm.edges):print('NONMANIFOLD',name)
    bm.to_mesh(o.data);bm.free();o.data.update()
    mod=o.modifiers.new('Flat lands','WEIGHTED_NORMAL');mod.keep_sharp=True;mod.weight=60;use(o,mod)
    if plate:parts.append(o);o['plate']=plate
    return o
def band(o,m,sel):
    o.data.materials.append(m)
    for p in o.data.polygons:
        if sel(*p.center):p.material_index=len(o.data.materials)-1
def link(a,b,axis,n=5):joins.append((a,b,axis,n))
def ink(txt,x,y,z,size,m=white,back=False):
    d=bpy.data.curves.new(txt,'FONT');d.body=txt;d.align_x='CENTER';d.align_y='CENTER';d.space_character=1.14;d.size=size*.001;d.extrude=.000016;d.resolution_u=6;d.materials.append(m);o=bpy.data.objects.new('Ink | '+txt,d);col.objects.link(o);o.location=Vector((x,y,z))*.001;o.rotation_euler=(pi/2,0,pi if back else 0);return o
def shoe(o,x):
    add(o,rr('z',x,0,26,21,139,151,1.5));op(o,rr('z',x,0,18.9,24,145,147.45));op(o,rr('z',x,0,12.9,25,147,155));return o
# Single piece chassis with a continuous back face, bored after bonding the shoe stock.
group('01    /    Chassis')
a=rr('y',0,72.5,218,145,-11,11,11,14);op(a,rr('y',0,72.5,188,113,-15,15,8,12))
edge(a,1.45,4)
for x in (-72,-35,70):shoe(a,x)
for j in (-1,1):
    for z in (12,133):op(a,cy('y',100*j,z,-14,-2.6,3.6,40))
    op(a,rr('x',0,57.25,14,26.5,93*j-18,93*j+18,5))
    for z in (31,116):op(a,cy('y',101.5*j,z,-13,13,3.5))
    for x in (24,32,40,48,56,64,72,80):
        if (x in (48,56,64) and j==1) or (x in (24,32) and j==-1) or (x in (24,32) and j==1):continue
        op(a,rr('y',j*x,8,4.4,8,-13,13,2.1,6,.39*j))
    op(a,cy('z',j*16,0,127,149,2.28));op(a,cy('z',j*15,0,-2,18,1.75));op(a,cy('z',j*15,0,-2,4,3.32))
    op(a,cy('y',j*29,8,4.6,13,2.8))
    for x in (26,44,53,62,81):op(a,cy('y',x*j,137,-13,13,2.45 if x!=53 else 3.18))
for x in (0,55):op(a,cy('z',x,0,-1,10.4,4.8));op(a,cy('z',x,0,9,14,3.46))
for lo,hi in ((-110,-98.6),(98.6,110)):op(a,cy('x',0,78,lo,hi,4.8));op(a,cy('x',0,78,lo-3,hi+3,3.46))
op(a,cy('y',-101,94,-12,-4.6,2.8));op(a,cy('z',0,0,128,146,3.35));op(a,cy('z',0,0,135.6,146,4.04));A=done(a,'A01_Chassis',shell,0,'01',3)
# Sculpted hourglass with fine concentric traction ribs and a broad palm swell.
def grip(x,j):
    stations=[(16,16),(23,16),(25,15),(26,14),(27,14),(28,14.7)]
    for k in range(21):
        for dz,dr in ((0,0),(.35,.47),(.78,.61),(1.19,.47),(1.58,0),(1.95,-.10)):
            z=29+4.2*k+dz;radius=14.4+1.15*cos((z-29)*tau/88)+2.6*math.exp(-((z-70)/23)**2);stations.append((z,radius+dr))
    stations.extend([(117,15.4),(118,14.4),(119,14.4),(120,15.4),(122,16),(129,16)])
    n=64;v=[]
    for z,r in stations:
        for i in range(n):
            th=tau*i/n;dx=cos(th);dy=sin(th);factor=(abs(dx)**2.45+abs(dy)**2.45)**(-1/2.45);v.append((x+r*dx*factor*.94,-1.15+r*dy*factor*1.1,z))
    return mesh(v,[tuple(range(n)),tuple(range(len(v)-n,len(v)))]+[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(stations)-1) for i in range(n)])
for j,sid in ((-1,'L'),(1,'R')):
    group('02    /    Grip '+sid);x=j*157;g=grip(x,j)
    for z in (12,133):
        head=rr('z',x,-2,36,36,z-11.95,z+11.95,9,10);edge(head,1.55,4);add(g,head)
        h=rr('y',j*123,z,65,19,-20,-11,4);op(h,rr('y',j*95,z,15.6,5.6,-22,-9,2.6));op(h,rr('y',j*122,z,21,8,-22,-8,3.7,8,j*.55));edge(h,.62,3);add(g,h)
    op(g,rr('y',j*157,10.7,16,6,-23,19,2.98,8,j*.28));shoe(g,x)
    done(g,('B' if j<0 else 'C')+'01_Palm_'+sid,shell,0,'02');link(A,g,'z');band(g,rub,lambda x,y,z:24.5<z<120.5);band(g,warm,lambda x,y,z:25.2<z<27.7 or 117.7<z<119.8)
    for z in (12,133):
        if ah: xlock=round(ah.world_bounds(A)['x'][1])-9
        else:xlock=100
        t=done(ring('y',j*xlock,z,-10.97,-3,3.58,2.53,48),f'Anchor.M5.{sid}.{z}',gold,.15);link(A,t,'y')
        t=done(cy('y',j*xlock,z,-21,-5,2.48),f'Shaft.M5.{sid}.{z}',nickel,.1);link(g,t,'y');link(A,t,'y')
        done(ring('y',j*100,z,-21,-20,7.6,2.8),f'Shim.{sid}.{z}',gun,.18)
        k=section('y',[(j*100+(8.5+.41*cos(i*tau/4))*cos(i*tau/112),z+(8.5+.41*cos(i*tau/4))*sin(i*tau/112)) for i in range(112)],-27,-21);op(k,cy('y',j*100,z,-28,-24.6,3.5,6));done(k,f'Fork lock.{sid}.{z}',orange,.16);band(k,dark,lambda x,y,zz:abs(x-j*100)<3.55 and abs(z-zz)<3.55 and y<-24)
# Fixed and moving cups.
group('03    /    Focus clamp')
for moving in (False,True):
    z=26+W if moving else 16;h=7 if moving else 6
    seat=rr('z',0,0,46,20,z,z+h,4)
    for j in (-1,1):
        add(seat,rr('z',0,j*8,43,4,z-5 if moving else z+1,z+5 if moving else z+12,1.6))
        if moving:op(seat,cy('z',16*j,0,z+2,z+9,2.1))
        else:op(seat,cy('z',15*j,0,z-1,z+5,1.28))
    if moving:op(seat,cy('z',0,0,z+5,z+8,3.45))
    done(seat,'E01_Pressure' if moving else 'D01_Saddle',shell,0,'03');pad=done(rr('z',0,0,42,11.8,z-2 if moving else 22,z if moving else 24,1.3),'T02_Upper' if moving else 'T01_Lower',warm,.3,'04');link(seat,pad,'x')
    if not moving:link(A,seat,'x')
    for j in (-1,1):
        if moving:
            rod=done(cy('z',16*j,0,z+2,z+57,2),f'Guide.{j}',nickel,.22);link(rod,A,'z');link(rod,seat,'z',4.99)
        else:
            r=cy('z',j*15,0,3.8,20,1.26);add(r,cy('z',15*j,0,1.2,4,2.95));op(r,cy('z',15*j,0,0,3.1,1.55,6));done(r,'Saddle threadformer.'+str(j),gun,.18);link(r,A,'z');link(r,seat,'z',3.9)
# Stock fasteners, thread crests represented by major-envelope lands.
def thumb(name,ax,x,y,low,high,r,m,turns):
    uv=[]
    for i in range(turns*4):
        t=tau*i/(turns*4);rad=r+.38*cos(t*turns);uv.append((x+rad*cos(t),y+rad*sin(t)))
    return done(section(ax,uv,low,high),name,m,.38)
done(ring('z',0,0,136,145,4.02,3.05),'M6 bush',gold,.17)
shaft=done(cy('z',0,0,W+31,W+86,2.97),'Lead.M6x55',gun,.22);link(A,shaft,'z');link(seat,shaft,'z',1.9)
# Generate a continuous helical rib on the visual lead screw; core is separate for service.
def helix():
    count=55*32;v=[]
    for i in range(count+1):
        t=tau*i/32
        for r,dz in ((2.66,.04),(2.985,.31),(2.985,.52),(2.66,.82)):v.append((r*cos(t),r*sin(t),W+31+.985*i/32+dz))
    return mesh(v,[(0,1,2,3),tuple(range(count*4,count*4+4))]+[(k*4+i,k*4+(i+1)%4,(k+1)*4+(i+1)%4,(k+1)*4+i) for k in range(count) for i in range(4)])
# Show the exposed pitch with a reduced core.
for v in shaft.data.vertices:v.co.x*=.896;v.co.y*=.896
done(helix(),'Lead thread | display',nickel)
z=W+86;done(cy('z',0,0,z,z+1.8,9.4),'Dial apron',gun,.35);thumb('Dial | M6','z',0,0,z+1.8,z+10,11,orange,36);done(cy('z',0,0,z+10,z+10.6,8.8),'Dial crown',dark,.25)
group('04    /    Sockets')
for x in (0,55):link(A,done(ring('z',x,0,.15,10.15,4.78,3.16),f'UNC.bottom.{x}',gold,.26),'z')
for j in (-1,1):link(A,done(ring('x',0,78,104*j-5,104*j+5,4.78,3.16),f'UNC.side.{j}',gold,.24),'x')
# Sliding filter arm. A machined M52 female cell seats against the 49 clear stop.
group('05    /    Optics')
fx=-64;fz=80
f=cy('y',fx,fz,-19,-11,31.5,144);edge(f,.78,4);add(f,rr('y',-94.5,89,27,42,-19,-11,6));fix(f,True);op(f,cy('y',fx,fz,-21,-10,24.5,144));op(f,cy('y',fx,fz,-21,-13.5,27.2,144));op(f,rr('y',-101,89,4.6,33,-22,-8,2.29));done(f,'F01_Optical_carriage',shell,0,'03');link(f,A,'z')
cell=done(ring('y',fx,fz,-20.5,-13.5,27,25.75,144),'Cell | M52 x 0.75',gun,.19);link(f,cell,'y');done(ring('y',fx,fz,-21.25,-20.5,28.5,25.75,144),'Cell | witness',orange,.14)
for i in range(4):done(ring('y',fx,fz,-21.25+.75*i,-20.94+.75*i,25.75,25.56,144),'Thread land '+str(i),nickel,.045,steps=1)
for i in range(3):
    x,z=(-101,94) if not i else ((-29,8) if i==1 else (29,8));front=i==0
    nut=done(ring('y',x,z,*((-11,-5) if front else (5,11)),2.78,2.01,48),'M4 receiver.'+str(i),gold,.13);link(A,nut,'y')
    bolt=done(cy('y',x,z,*((-19.6,-5.6) if front else (5.6,17.6)),1.98),'M4 stem.'+str(i),nickel,.1);link(A,bolt,'y')
    done(ring('y',x,z,*((-19.6,-19) if front else (17,17.6)),6.2,2.22,64),'Washer.'+str(i),nickel,.1)
    thumb('Cam dial.'+str(i),'y',x,z,*((-25.6,-19.6) if front else (17.6,23.6)),6.45,gun if front else orange,20)
    if front:link(f,bolt,'y')
# G slides up after releasing two captive knobs. The tray starts above them.
group('06    /    Media sled')
g=rr('y',0,40,82,76,11,17,5.8);add(g,rr('z',0,24.5,72,27,16,21,3));add(g,rr('z',0,35.8,66,4,16,26,1.6))
for j in (-1,1):
    op(g,rr('y',j*29,4,4.65,12.6,9,19,2.3));op(g,rr('y',j*34,46,4.5,23,9,19,2.2));op(g,rr('y',j*19,46,9,34,8,19,4.3,8,j*.2));op(g,rr('y',j*7,46,6,34,8,19,2.9))
done(g,'G01_Media_cradle',shell,0,'03');link(g,A,'x')
for i in (1,2):link(g,bpy.data.objects['M4 stem.'+str(i)],'y')
# Polyester webbing wraps through slots, modeled in tension around a 54 x 13 mm payload.
strap=rr('z',0,20.8,70,21.6,36,56,5.3);op(strap,rr('z',0,20.8,67.2,18.8,35,57,3.9));done(strap,'Hook and loop | 20',cloth,.24);done(rr('z',-11,32.3,38,1.4,36,56,.68),'Loop return',rub,.19)
# Bring the rear web through the back at the slot level, clearing the solid web.
for name in ('Hook and loop | 20',):
    o=bpy.data.objects[name]
    for v in o.data.vertices:
        if v.co.y<15.5:v.co.y-=2.2
# Brand, optical indexing and registration ink are finishing details, not extra plastic.
group('07    /    Pad printing')
ink('CAMRING',0,-11.015,137,5,warm);ink('C R    /    1 0 4',0,-11.015,8,4.3);ink('52',-87,-19.016,100,3.4);ink('MEDIA    /    20',-10,33.016,46,3.2,white,True)
for j in (-1,1):
    ink('L   /   01' if j<0 else 'R   /   02',157*j,-20.016,133,3.8);ink('1/4',101.5*j,-11.016,70,3.2);ink('II',157*j,-20.016,17,3.4,warm)
for i in range(7):ink('—' if i%3==0 else '-',-95.9,-19.016,75+i*3,2.7,warm if i==3 else white)
# Removable demonstration loads. No print data is derived from these.
group('08    /    DEMO    •    phone and SSD')
p=rr('y',0,63,156,78,-4.8,5.15,10,14);edge(p,1.9,5);done(p,'Phone | radiused hull',slate);done(rr('y',0,63,153.2,75.2,5.15,5.65,9),'Phone | bezel',dark,.22);done(rr('y',0,63,149.5,71.5,5.65,5.82,8),'Display | standby',glass,.075)
for ix,(x,z) in enumerate(((-64,80),(-48.7,87.6),(-48.7,71.8))):
    r=8.45 if ix==0 else 7.24
    done(cy('y',x,z,-8,-4.8,r,80),'Ocular.'+str(ix),gun,.49);done(ring('y',x,z,-8.5,-8,r-.32,r-1,80),'Lens rim.'+str(ix),nickel,.13)
    done(cy('y',x,z,-8.3,-8,r-1.02,80),'Lens glass.'+str(ix),glass,.1)
    for k,(r1,r2,m) in enumerate(((.69,.59,blue),(.59,.47,dark),(.47,.36,purple),(.36,.29,blue))):done(ring('y',x,z,-8.43,-8.3,r1*r,r2*r,64),'Coating.%s.%s'%(ix,k),m,.033,steps=1)
    done(cy('y',x,z,-8.45,-8.3,.29*r,48),'Pupil.'+str(ix),black,.05)
done(cy('y',-64,94,-5.45,-4.8,3.2),'Phone | flash',white,.29);done(cy('y',-64,66,-5.45,-4.8,2.35),'Phone | range',dark,.24)
ssd=done(rr('y',0,56,54,70,17,30.2,5),'Media | blank',gun,1.25);band(ssd,slate,lambda x,y,z:z>84);ink('SOLID STATE',0,30.214,72,3.8,white,True);ink('1   T B',0,30.214,65,3.4,warm,True)
# Transform for PBR and export. One BU = one metre. Put pivots at component centres.
obs=[o for o in s.objects if o.type=='MESH'];bpy.context.view_layer.update()
for o in obs:
    mid=sum((Vector(p) for p in o.bound_box),Vector())/8;o.data.transform(Matrix.Scale(.001,4)@Matrix.Translation(-mid));o.location=mid*.001
    if ah:ah.finalize_object(o)
bpy.context.view_layer.update()
if ah:
    audit=ah.audit_transforms();assert audit['ok'];audit['joints']=[ah.check_overlap(a,b,x,(n-.01)*.001) for a,b,x,n in joins];print('Joint exceptions',[j for j in audit['joints'] if not j['ok']]);(work/'fit.json').write_text(json.dumps(audit,indent=2))
for o in obs:
    if not o.get('plate'):continue
    print(o.name,len(o.data.polygons),[round(v*1000,2) for v in o.dimensions])
bpy.ops.wm.save_as_mainfile(filepath=str(work/'01_engineering.blend'))
