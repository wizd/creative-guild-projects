"""Blender product study. Run from release root. Geometry in mm, glTF in m."""
import bpy,sys,json,math,os
from math import pi,cos,sin,sqrt,exp,atan2
from mathutils import Vector
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
opened='open' in args;draft='draft' in args
size=next((x for x in args if x in ('S','M','L')),'M')
sizes=json.loads(Path(__file__).with_name('sizes.json').read_text());w,d,h,R=sizes[size]
W,D,H=w+16,d+16,h+28;A=W/2;B=D/2;Z=H/2;P=36 if size=='S' else 44
sim=json.loads(Path('qa',size,'sim_report.json').read_text()); puff=(sim['inflated_dims_mm'][2]-H)*.5
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=3 if draft else 14;sc.cycles.max_bounces=4;sc.cycles.use_denoising=True
sc.render.resolution_x=960 if draft else 2048;sc.render.resolution_y=540 if draft else 1152;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Softbox');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0.80,0.88,1,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.42
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.001

def mat(name,hexcol,rough=.65,metal=0,fiber=0):
    c=tuple((v/255)**2.2 for v in bytes.fromhex(hexcol))+(1,);m=bpy.data.materials.new(name);m.diffuse_color=c;m.use_nodes=True
    n=m.node_tree.nodes;link=m.node_tree.links.new;shader=n['Principled BSDF'];shader.inputs['Base Color'].default_value=c;shader.inputs['Roughness'].default_value=rough;shader.inputs['Metallic'].default_value=metal
    if fiber:
        shader.inputs['Sheen Weight'].default_value=.16
        noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.5;noise.inputs['Detail'].default_value=2
        coord=n.new('ShaderNodeTexCoord');link(coord.outputs['Object'],noise.inputs['Vector']);bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=fiber;link(noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs['Normal'],shader.inputs['Normal'])
    return m
shell=mat('Tidal nylon','187476',.52,0,.23);edge=mat('Seam petrol','104855',.58,0,.17);navy=mat('Ink binding','11283A',.65,0,.18);thread=mat('Sea glass thread','80B5AD');orange=mat('Persimmon','F67533',.52,0,.13);ocean=mat('Webbing','194356',.66,0,.34);liner=mat('Sand fleece','EDDBB9',.9,0,.4);elastic=mat('Blue elastic','236569',.76,0,.28);metal=mat('Brushed nickel','9FABB2',.29,.86);dark=mat('Gunmetal','273343',.34,.62);zipmat=mat('Reverse coil','3C5161',.45);ground=mat('Bone studio','E7E4DB',.88);gold=mat('Thread amber','FFB354');net=mat('Mesh','122B38',.75)
parts=[];lid=[];top=False

def reg(o,m):
    if m:o.data.materials.append(m)
    parts.append(o)
    if top:lid.append(o)
    return o

def mesh(name,vs,fs,m,smooth=True):
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update();ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob)
    if smooth:
        for f in data.polygons:f.use_smooth=True
    return reg(ob,m)

def box(name,loc,dims,m,b=.5):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);ob=bpy.context.object;ob.name=name;ob.dimensions=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mod=ob.modifiers.new('Soft edge','BEVEL');mod.width=b;mod.segments=4;mod.harden_normals=True
    return reg(ob,m)

def lines(name,paths,rad,m,res=1):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=rad;c.bevel_resolution=res;c.use_fill_caps=True
    for pts in paths:
        if len(pts)<2:continue
        s=c.splines.new('POLY');s.points.add(len(pts)-1);s.points.foreach_set('co',[v for p in pts for v in (*p,1)])
    o=bpy.data.objects.new(name,c);sc.collection.objects.link(o);return reg(o,m)

def rr(a,b,r,n=18):
    return [(cx+r*cos((t+i/n)*pi/2),cy+r*sin((t+i/n)*pi/2)) for t,(cx,cy) in enumerate([(a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)]) for i in range(n+1)]

def loop(z,add=0):
    p=[(x,y,z) for x,y in rr(A+add,B+add,R+add,32)];return p+[p[0]]

def strip(name,rings,m,cap=False):
    vs=sum(rings,[]);n=len(rings[0]);fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(rings)-1) for j in range(n)]
    if cap:fs+=[tuple(range(n-1,-1,-1)),tuple(range(len(vs)-n,len(vs)))]
    return mesh(name,vs,fs,m)

def cushion(name,a,b,r,z,t,m):
    rings=[[(x,y,z+v*t) for x,y in rr(a-u,b-u,r-u)] for u,v in ((1.4,-.5),(.2,-.35),(0,0),(.2,.35),(1.4,.5))];ob=strip(name,rings,m,True)
    for f in ob.data.polygons[-2:]:f.use_smooth=False

def sd(x,y):
    u,v=abs(x)-A+R,abs(y)-B+R
    return R-sqrt(max(u,0)**2+max(v,0)**2)-min(max(u,v),0)

def surface(x,y):
    dist=max(0,sd(x,y));f=min(1,dist/9);s=abs(sin(pi*(x+y)/P)*sin(pi*(x-y)/P));return H+.16+f**.48*(.72+3.95*s**.48+puff)

def quilt():
    nx,ny=int(W/1.05),int(D/1.05);vs=[];fs=[]
    for j in range(ny+1):
        y=D*j/ny-B;ex=A-R+sqrt(max(0,R*R-max(abs(y)-B+R,0)**2))
        for i in range(nx+1):
            x=ex*(2*i/nx-1);vs.append((x,y,surface(x,y)))
            if i and j:
                p=len(vs)-1;fs.append((p-nx-2,p-nx-1,p,p-1))
    mesh('01 / Quilted shell',vs,fs,shell)
    stitches=[]
    for k in range(-11,12):
        for sign in [-1,1]:
            for i in range(-75,75):
                x=i*2.35;y=sign*x+k*P
                if sd(x,y)<4:continue
                pts=[]
                for t in [0,.6,1.3]:
                    xx=x+t;yy=y+t*sign
                    pts.append((xx,yy,surface(xx,yy)+.82))
                stitches.append(pts)
    lines('Lockstitch / quilt',stitches,.22,thread,1)

def net_pocket():
    mw,mh=(64 if size=='S' else 108),d-19;x1=A-18;x0=x1-mw;y0=-mh/2;y1=mh/2
    def z(x,y):return H+5.7+.95*cos((x-(x0+x1)/2)*pi/mw)*cos(y*pi/mh)
    paths=[]
    for sign in [-1,1]:
        for j in range(-28,29):
            pts=[]
            for i in range(mw+1):
                x=x0+i;y=sign*(i-mw/2)*1.25+j*5.6
                if y0<=y<=y1:pts.append((x,y,z(x,y)))
            if len(pts)>1:paths.append(pts)
    lines('12 / Stretch mesh',paths,.55,net)
    for x in [x0,x1]:box('Mesh margin',(x,0,H+4.75),(4,mh+3,4.6),navy,1.8)
    box('Mesh foot',((x1+x0)/2,y0,H+4.75),(mw+3,4,4.6),navy,1.8)
    box('Fold over elastic',((x0+x1)/2,y1-3,H+6.25),(mw+4,9,3),orange,1.3)
    lines('Mesh bartacks',[[(x,y1-5,H+7.8),(x+1.6,y1-5,H+7.8)] for x in range(int(x0),int(x1)-1,3)],.18,gold)

def wall(sign):
    t=[(0,3.7),(.45,4),(.97,6),(1.45,10),(1.6,14),(1.45,Z-7),(.7,Z-3),(0,Z)]
    rings=[loop(Z+sign*v,u)[:-1] for u,v in t];strip('05 / Rail',rings[::sign],shell,False)
    rings=[loop(Z+sign*v,u)[:-1] for u,v in [(-.7,3.5),(-2,5),(-2.6,Z-2)]];strip('Brushed lining',rings[::-sign],liner)
    lines('Felled rim',[loop(Z+sign*(Z-1),.2)],1.92,edge)
    lines('Welt',[loop(Z+sign*(Z-3.6),1.04)],.47,thread)
    strip('Reverse tape',[loop(Z+sign*z,u)[:-1] for u,z in [(0,.1),(1,1),(1.3,4),(1.55,6.5),(1.1,7.4)]][::sign],navy)
    lines('Rail stitching',[[(x,-B-1.9,Z+sign*8.4),(x+1.9,-B-1.9,Z+sign*8.4)] for x in range(int(-A+R),int(A-R-2),3)],.19,thread)
    teeth=[];p=loop(Z,1.4)
    for a,b in zip(p,p[1:]):
        if a[1]>B and b[1]>B and abs(a[0]-b[0])>20:continue
        v=Vector(b)-Vector(a);n=max(1,round(v.length/2.25))
        for i in range(n):
            c=Vector(a)+v*(i/n);teeth.append([tuple(c+Vector((0,0,sign*1.65))),tuple(c+v.normalized()*.55+Vector((0,0,sign*.35)))])
    lines('Recessed coil',teeth,.68,zipmat,1)
    cushion('Fleece panel',A-.8,B-.8,R-1,Z+sign*(Z-4),8,liner)
    if sign<0:
        cushion('Base',A,B,R,1,3,shell)
        lines('09 / Fleece zip guard',[loop(Z-1,-4)],2.35,liner)
    else:quilt();net_pocket()

def sliders():
    for sign in (-1,1):
        x=-W*.095+sign*8;y=-B-4;z=Z
        box('Slider',(x,y,z),(15,5.5,10.5),dark,2.4);box('Bail',(x,y-3,z),(7,4,5),metal,1.9)
        coords=[(x+sign*(3+a),y-6-b*.33,z-b) for a,b in [(0,0),(4,1),(7,6),(5,8),(1,6),(-1,2),(0,0)]]
        lines('Pull lugs',[coords],1.35,metal,2)
        vec=Vector((sign*.67,-.42,-.9)).normalized();o=Vector(coords[3]);looppts=[o+vec*t+Vector((sign*v,0,.74*v)) for t,v in [(0,0),(3,2),(21,2.5),(24,1),(24,-1),(21,-2.5),(3,-2),(0,0)]]
        lines('Cord / tangerine',[looppts],1.52,orange,3)
        b=box('Pull grip',o+vec*17,(8,4,17),orange,1.85);b.rotation_euler=vec.to_track_quat('Z','Y').to_euler()

def accessories():
    x=-A+R+26;y=B+9;z=Z-(16 if opened else 3)
    box('Tab',(x,y,z),(20,29,4),ocean,1.6)
    lines('D ring',[[ (x+xx,y+yy,z) for xx,yy in [(-11,8),(11,8),(11,14)]+[(11*cos(t*pi/24),14+11*sin(t*pi/24)) for t in range(25)]+[(-11,8)]]],1.9,metal,3)
    if opened:return
    path=[(x,y+23,z),(x-16,y+29,z),(x-27,y+30,z-2),(x-50,y+30,z-6),(x-72,y+24,z-17),(-A-53,B+2,5),(-A-67,B-25,1.5),(-A-68,B-59,1.5),(-A-58,B-75,1.5),(-A-45,B-74,1.5),(-A-35,B-53,2),(-A-33,B-21,4),(-A-30,B+2,12),(x-52,y+21,z-8),(x-32,y+27,z-2),(x-22,y+28,z)]
    lines('Swivel',[[path[0],path[1],path[2]]],3.6,metal,3)
    from mathutils.geometry import interpolate_bezier
    ctr=[Vector(p) for p in path[2:]];path=[]
    for i in range(len(ctr)-1):
        a,b=ctr[i:i+2];c=ctr[max(0,i-1)];e=ctr[min(i+2,len(ctr)-1)];path.extend(interpolate_bezier(a,a+(b-c)/6,b-(e-a)/6,b,10)[:-1])
    vs=[];fs=[];edges=[[],[]]
    for i,p in enumerate(path):
        v=path[min(i+1,len(path)-1)]-path[max(0,i-1)];n=v.cross(Vector((0,0,1))).normalized()
        for j,s in enumerate([-1,1]):vs.append(p+n*10*s);edges[j].append(p+n*8*s+Vector((0,0,.85)))
        if i:fs.append((i*2-2,i*2-1,i*2+1,i*2))
    ob=mesh('16 / Wrist loop',vs,fs,ocean);ob.modifiers.new('Woven','SOLIDIFY').thickness=1.35;lines('Selvedge',edges,.4,orange)

def inside():
    a=(w-6)/2;b=(d-12)/2;z=Z+3
    box('Hinge',(0,b+8,z-2),(64,32,1.6),edge)
    cushion('10 / Screen leaf',a,b,12,z,5,liner)
    line=[(x,y,z+1) for x,y in rr(a,b,12)];lines('Leaf binding',[line+[line[0]]],2.4,edge)
    for i in range(6):
        x=(i-2.5)*22
        if i in (0,2,3,5):
            box('Blank carrier',(x,2,z+4),(19,31,2.6),dark,1.2);box('Index',(x,12,z+5.4),(13,5,.3),[orange,thread,gold,thread,orange,gold][i],.15)
        box('Pocket',(x,-3,z+6.1),(21.97,22,2.4),elastic,1.15)
    lines('Slot mouths',[[(-66,8,z+7),(66,8,z+7)]],.76,edge)
    lines('Six divisions',[[(x,y,z+7.4),(x,y+1.6,z+7.4)] for x in range(-66,67,22) for y in range(-13,7,3)],.23,thread)
    lines('Base stop',[[(-66,-13,z+7.5),(66,-13,z+7.5)]],.52,edge)
wall(-1);accessories();top=True;wall(1);top=False
if not opened:sliders()
else:
    for sign in (-1,1):box('Parked slider',(sign*(A-R+5),B+2,Z-1),(14,5,8),dark,2)
    box('Back hinge',(0,B,Z-3),(W-2*R-32,5,17),edge,2)
if opened:
    inside();pivot=bpy.data.objects.new('Hinge pivot',None);sc.collection.objects.link(pivot);pivot.location=(0,B,Z);bpy.context.view_layer.update()
    for ob in lid:ob.parent=pivot;ob.matrix_parent_inverse=pivot.matrix_world.inverted()
    pivot.rotation_euler.x=-math.radians(108)
else:box('Back bridge',(0,B+.6,Z),(W-2*R-32,3,H-3),edge,1.4)
bpy.context.view_layer.update()
if not draft:
    bpy.ops.object.select_all(action='DESELECT');root=bpy.data.objects.new('DeckCozy '+size,None);sc.collection.objects.link(root)
    for ob in list(sc.objects):
        if ob!=root and not ob.parent:ob.parent=root
        ob.select_set(True)
    root.scale=(.001,)*3;bpy.context.view_layer.update();sc.unit_settings.scale_length=1
    path='model_open.glb' if opened else 'model.glb'
    bpy.ops.export_scene.gltf(filepath=str(Path(path).resolve()),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_cameras=False,export_lights=False,export_extras=False)
    root.scale=(1,)*3;sc.unit_settings.scale_length=.001
bpy.ops.mesh.primitive_plane_add(size=5000,location=(0,0,-1));bpy.context.object.data.materials.append(ground)
center=Vector((0,36,84) if opened else (-21,0,Z-2));cam=bpy.data.cameras.new('Catalog');cam.type='ORTHO';cam.ortho_scale=(596 if opened else 450)*W/276;obj=bpy.data.objects.new('Catalog',cam);sc.collection.objects.link(obj);sc.camera=obj;obj.location=center+Vector((178,-470,352) if opened else (225,-510,416));obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
for name,xyz,power,wide,color in [('Key',(-255,-215,440),3200000,355,(1,.89,.74)),('Sky',(240,-135,290),1250000,300,(.78,.92,1)),('Edge',(45,250,295),2700000,235,(1,.96,.89))]:
    light=bpy.data.lights.new(name,'AREA');light.energy=power*.72;light.shape='DISK';light.size=wide;light.color=color;l=bpy.data.objects.new(name,light);sc.collection.objects.link(l);l.location=xyz;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
name=('interior' if opened else 'hero');sc.render.filepath=str(Path('renders',name+'_draft.png' if draft else name+'.png').resolve())
if not draft:
    sc.render.filepath='//renders/'+name+'.png';bpy.ops.wm.save_as_mainfile(filepath=str(Path('open.blend' if opened else 'scene.blend').resolve()))
bpy.ops.render.render(write_still=True)
