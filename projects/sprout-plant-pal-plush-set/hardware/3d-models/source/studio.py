"""SproutPal | run with Blender 5.3 -b -t 6 -P studio.py -- proof or final. Distances in mm."""
import bpy,math,sys,random,json,bmesh
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
from mathutils import Vector as V
random.seed(40)
final=sys.argv[-1]=='final'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
s.render.engine='CYCLES';s.cycles.samples=18 if final else 5;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2
s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.047
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Apricot daylight');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.85,.9,1,1);s.world.node_tree.nodes['Background'].inputs[1].default_value= .36
out=Path('output').resolve();work=Path('work').resolve();T=pi*2

def color(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def mat(name,h,bump=0,sheen=.15,rough=.78):
    m=bpy.data.materials.new(name);m.diffuse_color=color(h);m.use_nodes=True
    N=m.node_tree.nodes;L=m.node_tree.links;bs=N.get('Principled BSDF');bs.inputs['Base Color'].default_value=color(h);bs.inputs['Roughness'].default_value=rough;bs.inputs['Sheen Weight'].default_value=sheen*.62
    if bump:
        tex=N.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3400;tex.inputs['Detail'].default_value=2.4
        coord=N.new('ShaderNodeTexCoord');L.new(coord.outputs['Object'],tex.inputs['Vector'])
        bu=N.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.46;bu.inputs['Distance'].default_value=bump*.001;L.new(tex.outputs['Fac'],bu.inputs['Height']);L.new(bu.outputs[0],bs.inputs['Normal'])
        if sheen>=.12:
            tint=N.new('ShaderNodeValToRGB');r=tint.color_ramp;r.elements[0].position=.30;r.elements[1].position=.68
            r.elements[0].color=tuple(.64*c for c in color(h)[:3])+(1,);r.elements[1].color=tuple(1.16*c for c in color(h)[:3])+(1,)
            tex.inputs['Scale'].default_value=1780;L.new(tex.outputs['Fac'],tint.inputs[0]);L.new(tint.outputs[0],bs.inputs['Base Color'])
    return m
body=mat('A | Pear sorbet','c2de79',.17,.28);leaf=mat('B | Basil','429659',.16,.24);lime=mat('B | Pea','80be4d',.16,.24);foot=mat('C | Vanilla root','ffdfa0',.16,.23)
clay=mat('D | Fired clay','bf5939',.22);clay2=mat('F | Persimmon','db704b',.22);liner=mat('E | Cinnamon canvas','9a5039',.12);soil=mat('G | Espresso','513124',.15,.12)
eye=mat('Satin | Cacao','361b1b',.07,.03,.48);rose=mat('Satin | Guava','ff8880',.11);ivory=mat('Thread | Custard','fff2c6',.07);gold=mat('Thread | Apricot','ffa928',.07);stem=mat('Thread | Jade','236648',.09);lightgreen=mat('Thread | Lemon','d1eb76',.09)
back=mat('Backdrop','f4d9b9',0,0);seam=mat('Thread | Melon','a4bf57',.08)
def parent(name):
    o=bpy.data.objects.new(name,None);s.collection.objects.link(o);o.empty_display_size=.012;return o
plant=parent('01 • LIFT / Sprout');pot=parent('02 • KEEP / Pot');group=plant;parts=[];fuzz=[]
def mesh(name,xyz,faces,m,inside=False,fluff=False):
    data=bpy.data.meshes.new(name);data.from_pydata([tuple(a*.001 for a in v) for v in xyz],[],faces);data.update()
    if not fluff:
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
        for p in data.polygons:p.use_smooth=True
    o=bpy.data.objects.new(name,data);s.collection.objects.link(o);o.parent=group;data.materials.append(m)
    if group:(fuzz if fluff else parts).append(o)
    return o

def rings(name,fn,m,N=96,M=40,wrap=False,cap=True):
    vs=[fn(i*T/N,j/M) for j in range(M+int(not wrap)) for i in range(N)]
    fs=[(j*N+i,j*N+(i+1)%N,((j+1)%(M+int(not wrap)))*N+(i+1)%N,((j+1)%(M+int(not wrap)))*N+i) for j in range(M) for i in range(N)]
    if cap and not wrap:fs.extend([list(range(N))[::-1],list(range(N*M,N*M+N))])
    return mesh(name,vs,fs,m)
def oval(name,c,r,m,angle=0,N=36):
    def f(a,t):
        b=(t-.5)*(pi-.0002);x=r[0]*sin(a)*cos(b);y=-r[1]*cos(a)*cos(b);z=r[2]*sin(b)
        return c[0]+x*cos(angle)-z*sin(angle),c[1]+y,c[2]+z*cos(angle)+x*sin(angle)
    return rings(name,f,m,N,N//2)
def line(name,pts,r,m,N=8):
    pts=list(map(V,pts));vs=[];fs=[]
    for j,p in enumerate(pts):
        d=(pts[min(len(pts)-1,j+1)]-pts[max(0,j-1)]).normalized();u=d.cross(V((0,1,0))).normalized();v=d.cross(u).normalized()
        radius=r*(.42 if j in (0,len(pts)-1) else 1)
        for i in range(N):
            vs.append(p+radius*(u*cos(T*i/N)+v*sin(T*i/N)))
            if j:fs.append(((j-1)*N+i,(j-1)*N+(i+1)%N,j*N+(i+1)%N,j*N+i))
    fs.extend([list(range(N)),list(range(len(vs)-N,len(vs)))])
    return mesh(name,vs,fs,m)

def pile(obj,count,h):
    # Render-only triangular tufts, sampled by area. Their roots sit slightly below the shell.
    from bisect import bisect_left
    from itertools import accumulate
    data=obj.data;poly=data.polygons;verts=data.vertices;cs=list(accumulate(p.area for p in poly));vs=[];fs=[];R=random.random
    for k in range(count):
        p=poly[bisect_left(cs,R()*cs[-1])];a,b,c,d=[verts[i].co for i in p.vertices[:4]];x=R();y=R();q=1000*((a*(1-x)+b*x)*(1-y)+(d*(1-x)+c*x)*y);n=p.normal
        tan=V((R()-.5,R()-.5,R()-.87));w=n.cross(tan).normalized()*(.041+.063*R());q-=.09*n
        vs.extend([q-w,q+w,q+h*(n*(.44+.64*R())+tan*.68)]);fs.append((3*k,3*k+1,3*k+2))
    mesh('Nap • '+obj.name,vs,fs,obj.data.materials[0],fluff=True)

def bulb(a,t):
    b=(t-.5)*(pi-.0001);r=56*cos(b);ds=(a+pi/4)%(pi/2)-pi/4
    tuck=.83*exp(-((pi/4-abs(ds))*r/1.05)**2);r*=1-tuck/56
    return (r*sin(a),-r*cos(a),83+51*sin(b))
base=rings('A1–4 • Four gores',bulb,body,256,96);pile(base,310000,1.21)
def front(x,z):return -56*sqrt(max(0,1-(x/56)**2-((z-83)/51)**2))
for sign in [-1,1]:
    x=sign*18;z=96;y=front(x,z)
    oval('Embroidered eye',(x,y-.44,z),(4.05,2.1,5.1),eye)
    oval('Catchlight',(x-1.12,y-2.34,z+1.65),(1.14,.39,1.2),ivory,N=24)
    oval('Pinpoint',(x+.95,y-2.47,z-.95),(.44,.22,.44),ivory,N=16)
    x=sign*27;z=88.4
    def patch(a,t):
        b=(t-.5)*(pi-.001);u=x+6.35*sin(a)*cos(b);v=z+3.3*sin(b);return u,front(u,v)-.28-1.14*cos(a)*cos(b),v
    rings('Guava cheek',patch,rose,48,20)
    for off in [-1.6,1.6]:
        u=x+off;line('Cheek stitch',[(u+.64*t,front(u+.64*t,z+t)-1.48,z+t) for t in [-1,-.7,0,.7,1]],.27,ivory)
    for j in [0,1]:
        x=sign*(8+j*4);z=116+j*1.4;oval('Seed fleck',(x,front(x,z)-.4,z),(1.2,.98,2.5-j*.56),ivory,-.36*sign)
pts=[]
for k in range(37):
    t=-1+k/18;x=t*6.6;z=87.6+4.25*t*t;pts.append((x,front(x,z)-.87,z))
line('Chain stitched smile',pts,1.13,eye,14)
for q in [pts[0],pts[-1]]:oval('Smile end',q,(1.04,1,1.05),eye,N=20)
for side in [-1,1]:
    def root(a,t):
        b=(t-.5)*(pi-.001);return side*(17+4*(1-t))+12.1*sin(a)*cos(b),-7+6*t-11.4*cos(a)*cos(b),22+18*sin(b)
    o=rings('C • Root foot',root,foot,64,36);pile(o,18200,.93)
    for ofs in [-3,3]:line('Toe stitch',[(side*20+ofs,-6.2-11.4*sqrt(1-((z-22)/18)**2),z) for z in range(11,17)],.45,gold)

def make_leaf(side):
    ctrl=[V(p) for p in ([(6,0,129),(15,2,165),(39,4,174),(53,-2,162)] if side<0 else [(6,-1,129),(21,-2,154),(45,4,163),(61,-1,148)])]
    def frame(t):
        a,b,c,d=ctrl;u=1-t;P=a*u**3+3*b*t*u*u+3*c*t*t*u+d*t**3;D=((b-a)*u*u+2*(c-b)*t*u+(d-c)*t*t).normalized();W=D.cross(V((0,-1,0))).normalized()*-1;H=D.cross(W).normalized()
        if H.y>0:H=-H
        angle=.4-.68*t;return P,W*cos(angle)+H*sin(angle),H*cos(angle)-W*sin(angle)
    def loc(a,t):
        p,w,h=frame(t);b=(sin(pi*(.11+.88998*t)))**.69
        q=p+w*(sin(a)*b*(17.1 if side<0 else 16.0))+h*b*(cos(a)*9.6+2.05*sin(a)**2-1.1*exp(-(sin(a)*6)**2));q.x*=side;return q
    top=max(loc(i*T/80,j/64).z for i in range(80) for j in range(65));k=((180 if side<0 else 171)-129)/(top-129)
    def surf(a,t):
        q=loc(a,t);q.z=129+(q.z-129)*k;return q
    o=rings('B • Folded basil' if side<0 else 'B • Folded pea',surf,leaf if side<0 else lime,80,64);pile(o,44000,1.0)
    def rib(a,t):return surf(a,t)+V((0,-.34,.12))
    line('Midrib',[rib(0,.06+i*.021) for i in range(40)],.62,lightgreen,10)
    for sign in [-1,1]:
        for t in [.27,.50]:line('Vein',[rib(sign*.76*(j/15),t+.15*j/15) for j in range(16)],.39,lightgreen)
    return round(sum((surf(0,i/100)-surf(0,(i+1)/100)).length for i in range(100)),2)
lengths=[make_leaf(i) for i in [-1,1]];print('Leaf face lengths',lengths)
group=pot
def lathe(name,profile,m,n,ribs=0):
    def f(a,t):
        r,z,k=profile[round(t*len(profile))%len(profile)];r+=k*(.5+.5*cos(a*ribs))**.62
        return r*sin(a),-r*cos(a),z
    return rings(name,f,m,n,len(profile),True)
lathe('D • Wale shell',[(1,0,0),(47,0,0),(49,.45,.15),(50,1.5,.52),(50.4,3,.76),(54,22,.79),(58.5,46,.81),(61.6,62,.5),(61,63,0),(59.6,60,0),(47.6,3,0),(1,3,0)],clay,132*8,132)
oval('D • Base',(0,0,1.5),(48,48,1.5),clay,N=48)
lathe('E • Liner',[(.5,4,0),(45,4,0),(46.7,4.8,0),(58.2,59,0),(60.9,63,0),(62,63,0),(48,2.5,0),(.5,2.5,0)],liner,128)
lathe('F • Turned cuff',[(60.2,46,0),(61.7,45.6,.25),(63,46,.65),(64,47,.82),(64.5,49,.82),(65,60,.85),(64.7,62,.72),(64,63.5,.44),(62.8,64.4,.26),(61,64.2,0),(60,63,0),(58.6,47,0)],clay2,152*8,152)
def soil_ring(a,t):
    v=T*t;g=sin(41*a+.3*sin(7*a));r=54+8*cos(v)+.64*g;z=61.6+(2.8+.97*g)*sin(v)+.8*g
    return r*sin(a),-r*cos(a),z
collar=rings('G • Gathered soil',soil_ring,soil,360,24,True)
collar.shape_key_add(name='Rest');stretch=collar.shape_key_add(name='Occupied')
for i,p in enumerate(stretch.data):
    v=T*(i//360)/24;fac=(57.5+4.5*cos(v))/(54+8*cos(v));p.co.x*=fac;p.co.y*=fac
stretch.value=1
# Running stitch along the returned lip and a small embroidered daisy on the pot.
for i in range(68):
    line('Cuff stitch',[(65.53*sin(a),-65.53*cos(a),50.25+.10*sin(j*pi/4)) for j in range(5) for a in [(i+.14+.17*j)*T/68]],.44,ivory)
def potpos(x,z,h=0):return (x,-sqrt((50+12*z/64+.9+h)**2-x*x),z)
line('Daisy stalk',[potpos(.8*sin(i*.27),11+i) for i in range(17)],.82,stem)
for i in [-1,1]:oval('Daisy leaf',potpos(4.2*i,17+i*.9,.35),(5.0,1.1,2.24),leaf,.52*i)
for i in range(7):
    a=i*T/7;oval('Daisy petal',potpos(5.65*sin(a),29+5.65*cos(a),.5),(2.56,1.17,4.17),ivory,-a)
oval('Daisy centre',potpos(0,29,1.5),(3.8,1.57,3.8),gold)
for i in [-1,1]:
    for j in range(3):
        x=i*(14+3.3*abs(j-1));z=23+j*4;oval('Seed stitch',potpos(x,z,.34),(.86,.78,1.6),ivory,i*(1.55+(j-1)*.64),20)
# A compact glTF keeps the two parent nodes. Detail shaders and individual fibres stay in Blender.
bpy.ops.object.select_all(action='DESELECT')
for o in parts+[plant,pot]:o.select_set(True)
if final:bpy.ops.export_scene.gltf(filepath=str(out/'draped.glb'),use_selection=True,export_format='GLB',export_extras=True)
group=None
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.00005));floor=bpy.context.object;floor.name='Paper cyclorama';floor.data.materials.append(back)
def lamp(name,loc,power,sz,tint):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=sz;d.color=tint;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(V((0,0,.08))-o.location).to_track_quat('-Z','Y').to_euler()
lamp('Softbox • left',(-.29,-.32,.44),4.1,.29,(1,.93,.82));lamp('Bounce • front',(.26,-.27,.23),1.1,.25,(.85,.93,1));lamp('Rim • morning',(.11,.18,.37),4.05,.22,(1,.84,.6))
cam=bpy.data.objects.new('SproutPal • product',bpy.data.cameras.new('Portrait'));s.collection.objects.link(cam);s.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.005

def photo(path,width,height,loc,target,span):
    cam.location=loc;cam.rotation_euler=(V(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span;s.render.resolution_x=width;s.render.resolution_y=height;s.render.filepath=str(path)
    if final and width==1920:
        bpy.context.preferences.filepaths.save_version=0;s.render.filepath='//thumbnail.png';bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'));s.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
photo(out/'thumbnail.png' if final else work/'proof.png',1920 if final else 800,1440 if final else 600,(.072,-.56,.217),(0,0,.087),.291)
stretch.value=0
plant.location=(-.067,0,-.004);pot.location=(.072,.009,0);plant.rotation_euler.z=.12;pot.rotation_euler.z=-.23
photo(out/'renders/lift.png' if final else work/'lift.png',1440 if final else 800,1080 if final else 600,(.02,-.45,.31),(0,0,.073),.322)
