"""CC40 visual prototype. Run after pressure.py, with 02_seams.blend loaded."""
import bpy,math,numpy as np,json,sys,os
from math import sin,cos,pi
from mathutils import Vector,Matrix
from pathlib import Path
C=bpy.context;sc=C.scene;O=bpy.data.objects; base=O['PlushBody'];argv=sys.argv[sys.argv.index('--')+1:];mode=argv[0] if argv else 'test'
U=np.array(json.load(open('work/pressure.json')))+[0,6,0];grid=np.array(json.load(open('work/grid.json')))
# Assembly scene in metres, dimensions below in mm.
C.preferences.filepaths.save_version=0;sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS';sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=6
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.16
sc.world=bpy.data.worlds.new('Cream bounce');sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.78,.84,1,1);sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.42
pile=[];rng=np.random.default_rng(39)
def material(name,h,fuzz=True):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');rgb=[(int(h[i:i+2],16)/255)**2.2 for i in [0,2,4]]
    m.diffuse_color=(*rgb,1);bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=.8
    if fuzz:
        bs.inputs['Sheen Weight'].default_value= .16;bs.inputs['Sheen Roughness'].default_value=.7
        t=nt.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=1820;t.inputs['Detail'].default_value=2.2
        tex=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tex.outputs['Object'],t.inputs[0]);b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value= .68;b.inputs['Distance'].default_value= .00054;nt.links.new(t.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],bs.inputs['Normal'])
    return m
car=material('01 | Burnt sugar','C3793E');cream=material('02 | Oat milk','F3CB96');coffee=material('03 | Chestnut','8F5037');ear=material('04 | Cocoa','63382C');paw=material('05 | Toffee','A46140');ink=material('06 | Embroidery','321F21',False);pink=material('07 | Peach','F39A75');gold=material('08 | Pomelo','FF9900');green=material('09 | Bay leaf','629442');vein=material('10 | Midrib','B4C960');cloth=material('11 | Unbleached cotton','F0DBB9'); zipmat=material('12 | Nylon','AB7551',False);ground=material('Studio | duck egg','BCD6CE',False)
def link(name,V,F,m,furry=False):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata((np.array(V)*.001).tolist(),[],F);mesh.update();o=O.new(name,mesh);C.collection.objects.link(o);mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
    if furry:pile.append(o)
    return o
def sph(name,c,r,m,powr=1,rot=(0,0,0),fruit=False,furry=True):
    from mathutils import Euler
    T=np.array(Euler(rot).to_matrix());n=64;k=36;F=[];V=[]
    def exp(q):return math.copysign(abs(q)**powr,q)
    for i in range(k+1):
        a=pi*i/k;z=-exp(cos(a));s=exp(sin(a))
        for j in range(n):
            b=2*pi*j/n;f=1-.04*(.5+.5*cos(4*b))**8 if fruit else 1
            v=[s*exp(cos(b))*f,s*exp(sin(b))*f,z*(1-.2*math.exp(-s*s*15)) if fruit else z]
            V.append((T@(np.array(v)*r))+c);l=i*n+j;h=i*n+(j+1)%n
            if i:F.append((l-n,h-n,h,l))
    return link(name,V,F,m,furry)
def cord(name,pts,r,m,rad=None):
    curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.bevel_depth=r*.001;curve.bevel_resolution=3;curve.use_fill_caps=True
    s=curve.splines.new('POLY');s.points.add(len(pts)-1)
    for i,p in enumerate(pts):s.points[i].co=(*[a*.001 for a in p],1);s.points[i].radius=rad[i] if rad is not None else 1
    o=O.new(name,curve);C.collection.objects.link(o);curve.materials.append(m);return o
# Keep the actual cloth surface and its UV seams. A shallow pinch represents stitch take-up.
me=base.data;me.materials.clear();me.materials.append(car);me.materials.append(cream)
for p in me.polygons:
    p.material_index=int(p.index<47*48 and 19<=p.index%48<=30);p.use_smooth=True
for v in me.vertices:v.co=(U[v.index]*.001)
me.update();N=np.array([v.normal[:] for v in me.vertices]);seam=set(k for e in me.edges if e.use_seam for k in e.vertices)
for i in seam:me.vertices[i].co-=Vector(N[i])*.00125
sub=base.modifiers.new('Nap under tension','SUBSURF');sub.levels=2;sub.render_levels=2;pile.append(base)
# low, broad muzzle with twin seed nostrils
sph('M | padded muzzle',(0,-176,78),(61,30,42),coffee,.83,(-.07,0,0))
def face(x,z):return -176-30*max(.01,1-abs(x/61)**(2/.83)-abs((z-78)/42)**(2/.83))**(.83/2)+.07*(z-78)
for s in [-1,1]:
    sph('N | seed nostril',(s*20,face(20,94)-.5,94),(4.3,2.8,7.2),ink,.95,(0,-s*.55,0),furry=False)
    ts=np.linspace(0,1,30);cord('N | smile',[(s*23*t,face(23*t,74-6*sin(pi*t)-4*t)-.8,74-6*sin(pi*t)-4*t) for t in ts],1.65,ink,[1-.62*t**6 for t in ts]);
    for i in range(3):
        x=32+8*(i%2)+2*(i//2);z=81-7*(i//2);sph('N | whisker knot',(s*x,face(x,z)-.8,z),(1.2,1.3,1.2),ear,furry=False)
    sph('E | round ear',(s*62,-84,158),(21,12,23),coffee,.95,(-.22,s*.42,s*.35));sph('E | lining',(s*65,-93.6,159),(14,5.4,16),ear,.98,(-.22,s*.42,s*.35))
    def skin(y,z):
        arr=[]
        for j in range(7,16):
            R=U[grid[:,j]];arr.append([np.interp(y,R[:,1],R[:,a]) for a in [2,0]])
        zz,xx=np.array(arr)[::-1].T;return np.interp(z,zz,xx)
    ts=np.linspace(-1,1,41);eye=[]
    for t in ts:
        y=-133+15*t;z=107+4.2*t*t-.5*t;eye.append((s*(skin(y,z)+1),y,z))
    cord('I | sleepy satin stitch',eye,2.45,ink,[1-.75*t**8 for t in ts])
    for i in [-1,0,1]:
        cord('I | blush',[(s*(skin(-125+i*5+t,96+t*1.45)+.9),-125+i*5+t,96+t*1.45) for t in np.linspace(-1.5,1.5,9)],1.5,pink)
    for y in [-117,124]:
        cx=s*(80 if y<0 else 81);sph('P | soft paw',(cx,y,15),(28,43,23),paw,.84,(-.04,0,-s*.12));sph('P | pad',(cx,y+5,-6.6),(16,18,3),cream)
        for i in [-1,0,1]:
            sph('P | toe pad',(cx+i*11,y-18,-5),(4.2,6,2.3),cream)
            cord('P | toe stitch',[(cx+i*9-s*5,y-43.6+1.42*i*i-1.05*s*i+.85*(2*t-1)**2,10+12*t) for t in np.linspace(0,1,10)],.95,ear)
cord('N | centre',[(0,face(0,z)-.7,z) for z in np.linspace(74,88,15)],1.55,ink)
# Hidden opening on the midline
Z=U[grid[:,24]]
for s in [-1,1]:cord('Z | welt',[(s*2,y,np.interp(y,Z[:,1],Z[:,2])-.25) for y in np.linspace(-87,113,64)],1.85,cream)
cord('Z | coil',[(0,y,np.interp(y,Z[:,1],Z[:,2])-.1) for y in np.linspace(-87,113,64)],1,zipmat);sph('Z | pull',(0,105,np.interp(105,Z[:,1],Z[:,2])-2),(4,10,1.6),zipmat,furry=False)
# Four-sector pomelo and a folded leaf
sph('Y | hidden snap',(0,-100,170.5),(7,7,2),ear,furry=False);sph('Y | citrus',(0,-100,195),(32,32,28),gold,.95,fruit=True)
cord('Y | stem',[(0,-100,215),(0,-100,223),(3,-99,227)],3,green)
V=[];F=[];rib=[]
for i,t in enumerate(np.linspace(0,1,31)):
    for j,q in enumerate(np.linspace(-1,1,11)):
        w=14*sin(t*pi)**.72;v=(2+47*t+q*w*.15,-100+6*t+q*w,222+9*sin(pi*t)-5*t+abs(q)*w*.27-q*w*.38);V.append(v)
        if j==5:rib.append(np.array(v)+[0,0,.8])
        k=i*11+j
        if i*j:F.append((k-12,k-1,k,k-11))
leaf=link('L | leaf',V,F,green,True);leaf.modifiers.new('Leaf backing','SOLIDIFY').thickness=.002;cord('L | midrib',rib,1,vein)
# GLB includes thread curves converted to polygons. Geometry remains editable in the .blend.
bpy.ops.object.select_all(action='DESELECT');
for o in list(sc.objects):
    if o.type=='CURVE':o.select_set(True);C.view_layer.objects.active=o
bpy.ops.object.convert(target='MESH');bpy.ops.object.select_all(action='SELECT')
# Fit the nominal presentation to the brief without altering the raw pressure file.
# Apply the same correction to all shell details. The fruit merely follows the snap.
assembled=[o for o in sc.objects if not o.name.startswith(('L |','Y |'))]
C.view_layer.update(); graph=C.evaluated_depsgraph_get()
xyz=np.array([tuple(v.co) for o in assembled for v in o.evaluated_get(graph).data.vertices]);nom=np.array([.220,.400,.180]);fit=nom/np.ptp(xyz,axis=0)
anchor=-.009;shift=anchor*(1-fit[2]);xf=Matrix.Diagonal((*fit,1.));xf[2][3]=shift
for o in sc.objects:
    o.data.transform(xf if o in assembled else Matrix.Translation((0,-.100*(fit[1]-1),.1705*(fit[2]-1)+shift)))
    o.data.update()
C.view_layer.update();sc['nominal_fit_xyz']=fit.tolist();sc['unfitted_dimensions_mm']=(1000*np.ptp(xyz,axis=0)).tolist()
if mode!='test':
    Path('output/engineering/assembly_fit.json').write_text(json.dumps(dict(raw_xyz_mm=sc['unfitted_dimensions_mm'].to_list(),fit_xyz=fit.tolist(),target_xyz_mm=(nom*1000).tolist(),method='Presentation fit at assembly, cosmetic only. Keep raw simulated shell as calibration reference.'),indent=2))
    bpy.ops.export_scene.gltf(filepath=os.path.abspath('output/draped.glb'),export_format='GLB',use_selection=True,export_apply=True,export_texcoords=True)
# Seeded short microfibres sampled on the evaluated faces. Exclude studio props and GLB.
def fibres(o):
    obj=o.evaluated_get(C.evaluated_depsgraph_get());m=obj.data;m.calc_loop_triangles();P=np.array([x.co[:] for x in m.vertices]);T=np.array([x.vertices[:] for x in m.loop_triangles]);norm=np.array([x.normal[:] for x in m.vertices]);a,b,c=P[T].transpose(1,0,2);A=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    count=int(A.sum()*(520000 if mode=='test' else 1950000));idx=rng.choice(len(T),count,p=A/A.sum());bary=rng.dirichlet([1,1,1],count)[:,:,None];pt=(P[T[idx]]*bary).sum(axis=1);n=(norm[T[idx]]*bary).sum(axis=1);r=rng.normal(size=pt.shape);t=np.cross(n,r);t/=np.maximum(1e-7,np.linalg.norm(t,axis=1)[:,None]);d=n+r*.28+[0,.35,-.24];h=rng.uniform(.00048,.00142,(count,1));pt-=n*.00017
    V=np.stack([pt-t*.000089,pt+t*.000089,pt+h*d],axis=1).reshape(-1,3);me=bpy.data.meshes.new('Velour');me.vertices.add(len(V));me.vertices.foreach_set('co',V.astype('f').ravel());me.loops.add(len(V));me.loops.foreach_set('vertex_index',np.arange(len(V),dtype='i'));me.polygons.add(count);me.polygons.foreach_set('loop_start',np.arange(0,len(V),3,dtype='i'));me.update();
    for mat in m.materials:me.materials.append(mat)
    if len(m.materials)>1:me.polygons.foreach_set('material_index',np.array([x.material_index for x in m.loop_triangles],dtype='i')[idx]);
    f=O.new('Pile | '+o.name,me);C.collection.objects.link(f);f.visible_shadow=False
for ob in pile:fibres(ob)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.009));floor=C.object;floor.name='Set | matte floor';floor.data.materials.append(ground)
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,w,size,c in [((.28,-.46,.71),6.2,.53,(1,.88,.75)),((-.42,-.12,.35),2.0,.46,(1,.94,.83)),((.05,.45,.56),4.5,.35,(1,.95,.86))]:
    light=bpy.data.lights.new('Softbox','AREA');light.shape='DISK';light.energy=w;light.size=size;light.color=c;o=O.new('Softbox',light);C.collection.objects.link(o);o.location=loc;aim(o,(0,0,.07))
cam=O.new('Product',bpy.data.cameras.new('Product'));C.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.001
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.render.image_settings.file_format='PNG';sc.render.resolution_percentage=100
views={'hero':((.84,-.70,.435),(0,-.009,.086),.525),'side':((1,-.05,.22),(0,-.005,.098),.51),'front':((.12,-1,.18),(0,-.02,.102),.39),'bottom':((.27,-.26,-1),(0,-.004,.075),.555),'back':((-.72,.83,.49),(0,.0,.092),.52)}
for key,(loc,t,span) in views.items():
    if mode=='test' and key!='hero':continue
    cam.location=loc;aim(cam,t);cam.data.ortho_scale=span;floor.hide_render=key=='bottom';sc.render.film_transparent=key=='bottom';sc.render.resolution_x=800 if mode=='test' else (1920 if key=='hero' else 1200);sc.render.resolution_y=sc.render.resolution_x*3//4;sc.cycles.samples=4 if mode=='test' else (14 if key=='hero' else 7)
    sc.render.filepath=os.path.abspath('work/test.png' if mode=='test' else ('output/thumbnail.png' if key=='hero' else 'output/renders/'+key+'.png'))
    if key=='hero' and mode!='test':
        sc.render.filepath='//thumbnail.png';bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('output/scene.blend'),compress=True,relative_remap=False)
    bpy.ops.render.render(write_still=True)
