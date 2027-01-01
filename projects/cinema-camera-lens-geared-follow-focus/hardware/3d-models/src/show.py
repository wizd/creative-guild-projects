"""Render in the original cad-run GLB frame (mm) and export a metre-scale web GLB."""
import sys,json,math
from pathlib import Path
import numpy as np, trimesh as tm, vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
from PIL import Image,ImageFilter,ImageChops
from model import geometry,pol
root=Path(sys.argv[1]);dest=Path(sys.argv[2]);(dest/'renders').mkdir(parents=True,exist_ok=True)
p=json.loads((root/'params.json').read_text());t,D,beta=geometry(p,p['lens']);raw=tm.load(root/'assembly.glb');names=json.loads((root/'result.json').read_text())['parts']
items={};steel='#A3B4C3';oxide='#283441';rubber='#111B28';iris='#168F99';amber='#FA6725';silver='#D1D8E0';brass='#CE9B53'
def matrix(a,axis=(0,0,1)):return tm.transformations.rotation_matrix(math.radians(a),axis)
def put(key,m,c,g,local=True,metal=0):
    if local:m.apply_transform(matrix(-t))
    items[key]=(m,c,g,metal)
for name,m in raw.geometry.items():
    if not name.startswith('tpu_') or name=='tpu_%g'%p['lens']:put(name,m,names[name]['color'],name,False)
def tube(r,z,h,b=0,n=96):
    return (tm.creation.annulus(b,r,h,sections=n) if b else tm.creation.cylinder(r,h,sections=n)).apply_translation([0,0,z+h/2])
def join(*m):return tm.util.concatenate(m)
def move(m,x,y,z=0):return m.apply_translation([x,y,z])
def spin(m,a):return m.apply_transform(matrix(a))
def obj(k,m,c,g,x=0,y=0,mat=.45):put(k,move(m,x,y),c,g,True,mat)
def head(k,g,x,y,z,r,h,color=oxide):
    obj(k,join(tube(r,z,h-.32),tube(r-.27,z+h-.32,.32)),color,g,x,y)
    obj(k+'_socket',tube(r*.51,z+h,.018,n=6),'#0B1019',g,x,y)
for i,a in enumerate(range(0,360,90)):
    x,y=pol(16,a);obj('pin%d'%i,tube(2,-18.5,18),steel,'carrier100',x,y)
    x,y=pol(p['bolt_circle'],a+45);head('case_bolt%d'%i,'arm',x,y,5.5,2.72,3)
for x in [-3.2,3.2]:obj('pointer_bolt'+str(x),tube(2.73,.5,3),steel,'arm',x,-41)
for name,z,g in [('out',-18,'outer_bearing'),('in',1,'inner_bearing')]:
    obj('608_'+name,join(tube(11,z,7,9.3),tube(5.9,z,7,4)),steel,g)
    obj('seal_'+name,tube(9.29,z+.28,6.44,5.91),rubber,g)
hub=tube(4,-18,37).difference([move(tm.creation.box((6,12,30)),6.3,0,5.6),tube(1.65,-19,9),tube(1.65,11,9)],engine='manifold')
obj('hub',hub,steel,'shaft');obj('thrust',join(*[tube(5.6,z,2,4) for z in [-11,-1,8]]),steel,'shaft')
obj('rear_cap',tube(5.5,-19.5,1.5,2.1),steel,'carrier100');obj('rear_screw',tube(3.5,-23.5,4),oxide,'carrier100')
obj('friction',tube(23,9,1,15),'#36444D','arm');obj('facewasher',tube(5.85,19,1,2.1),steel,'front_cap');head('cap','front_cap',0,0,20,3.55,3.9)
for k,a in [('A',p['stop_a']),('B',p['stop_b'])]:
    x,y=pol(p['track'],a);g='stop_'+k
    obj('lock_'+k,tube(1.5,16,10),steel,g,x,y)
    obj('thumb_'+k,join(tube(4.1,26,4.6),tube(3.8,30.6,.32)),oxide,g,x,y)
    obj('knurl_'+k,join(*[move(tube(.28,26.35,3.9,n=12),*pol(4.1,v)) for v in range(0,360,10)]),steel,g,x,y)
    obj('label_disc_'+k,tube(3.35,30.92,.05),rubber,g,x,y)
    # Two hand-drawn filled legends represent optional paint on the thumb screws.
    path=([(-1.3,-1.7),(0,1.7),(1.3,-1.7),None,(-.83,-.5),(.83,-.5)] if k=='A' else [(-1,-1.7),(-1,1.7),(.6,1.7),(1.1,1.3),(1.1,.5),(.6,0),(-1,0),None,(.6,0),(1.18,-.46),(1.18,-1.2),(.68,-1.7),(-1,-1.7)])
    strokes=[]
    for j,b in enumerate(path[1:]):
        a0=path[j]
        if a0 and b:
            dx=b[0]-a0[0];dy=b[1]-a0[1];strokes.append(move(spin(tm.creation.box([math.hypot(dx,dy)+.18,.40,.03]),math.degrees(math.atan2(dy,dx))+t),*pol(math.hypot(a0[0]+b[0],a0[1]+b[1])/2,math.degrees(math.atan2(a0[1]+b[1],a0[0]+b[0]))+t),30.99))
    obj('legend_'+k,join(*strokes),silver,g,x,y,0)
marks=[]
for i in range(p['marks']):
    ln=p['minor'] if i%5 else p['major'];marks.append(spin(move(tm.creation.box([ln-.03,p['line']-.02,.05]),21.85-ln/2,0,21.565),i*360/p['marks']))
obj('ink',join(*marks),oxide,'dial',mat=0)
L=p['arm']; x=33.14
obj('pivot_shim',tube(13.5,-1,1,10.22),oxide,'rail_clamp',0,-L)
obj('lock_washer',tube(5,9,.6,2.1),steel,'lock',0,16.7-L);obj('lock_hex',tube(4.04,14.25,2.8,n=6),steel,'lock',0,16.7-L)
obj('trim_washer',join(tube(5,15.4,.6,2.1),tube(5,-1,1,2.1)),steel,'trim',x,-L);head('trim_bolt','trim',x,-L,16,3.5,4)
for k,s,c in [('cross_screw',tube(2,-18,30),steel),('nut',tube(4.04,-15.3,3.3,2.05,6),steel),('quick',join(tube(4.9,12,8),tube(4.65,20,.45)),amber),('grip',join(*[move(tube(.24,12.4,7.2,n=12),*pol(4.85,v)) for v in range(0,360,10)]),amber)]:obj(k,s.apply_transform(matrix(90,(0,1,0))).apply_translation([0,0,-8]),c,'rail_clamp',0,-L-16)

def rgb(s):return np.array([int(s[k:k+2],16) for k in (1,3,5)])
web=tm.Scene()
for k,(m,c,g,metal) in items.items():
    a=m.copy().apply_scale(.001);a.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=k,baseColorFactor=[*rgb(c),255],metallicFactor=metal,roughnessFactor=.41))
    web.add_geometry(a,node_name=k,geom_name=k)
web.export(dest/'assembly.glb')
# Context only: removable lens and rail dummies. No proprietary surface or lettering.
X,Y=pol(D,beta-t);r=p['lens']/2
def lens(name,m,c,metal=.25):put(name,move(m,X,Y),c,'context',False,metal)
lens('barrel',join(tube(r-.10,-51,29.5),tube(r-.23,-21.5,13),tube(r-.35,-8.5,17)),oxide)
lens('knurl',join(*[move(tube(.42,-45,15,n=10),*pol(r-.10,a)) for a in range(0,360,2)]),'#202936')
lens('bands',join(tube(r+.12,-27,.65),tube(r+.12,-48,1),tube(r-.15,6,.55)),steel,.7)
lens('baffle',join(*[tube(r-.5-i*1.52,8.5,3.6-i*.52,r-2-i*1.52) for i in range(6)]),rubber)
lens('optic',tube(r-9.8,8.5,.36),'#233749',.75)
lens('iris',tube(r-12.2,8.86,.18),'#14222F',.8)
lens('inner',tube(r-16,9.04,.08),'#112131',.8)
# Convex front element for the illustrative barrel.
glass=tm.creation.uv_sphere(radius=1,count=[64,128]);glass.apply_scale([r-12.6,r-12.6,2.7]);glass.apply_translation([0,0,8.82]);lens('glass',glass,'#15354C',.72)
obj('rod',tube(7.5,-78,112,5.75,128),'#66798A','context',0,-L,.7)
obj('rod_edge',tube(7.5,33.97,.05,5.75,128),silver,'context',0,-L)

def render(name,eye,size,explode=None,ctx=False,omit=(),only=None,zoom=1):
    ren=vtk.vtkRenderer();ren.SetBackground(.945,.954,.967);ren.SetBackground2(.80,.843,.88);ren.GradientBackgroundOn()
    win=vtk.vtkRenderWindow();win.OffScreenRenderingOn();win.AddRenderer(ren);win.SetSize(*size);win.SetMultiSamples(0)
    ren.SetUseSSAO(False)
    eye=np.array(eye,dtype=float);eye/=np.linalg.norm(eye);right=np.cross([0,1,0],eye);right/=np.linalg.norm(right);up=np.cross(eye,right)
    xyz=[]
    for key,(m,c,g,metal) in items.items():
        if (not ctx and g=='context') or g in omit or (only and g not in only):continue
        pos=np.array(m.vertices,dtype=float).copy()
        if explode:pos+=explode.get(g,(0,0,0))
        xyz.append(pos);pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(pos,deep=True));poly=vtk.vtkPolyData();poly.SetPoints(pts)
        ca=vtk.vtkCellArray();ca.SetData(3,numpy_to_vtkIdTypeArray(np.asarray(m.faces,dtype=np.int64).flatten(),deep=True));poly.SetPolys(ca)
        norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SetFeatureAngle(38);norm.SplittingOn();norm.ConsistencyOff();norm.ComputePointNormalsOn()
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(norm.GetOutputPort());act=vtk.vtkActor();act.SetMapper(mapper);pr=act.GetProperty();pr.SetColor(*(rgb(c)/255.));pr.SetInterpolationToPhong();pr.SetAmbient(.39);pr.SetDiffuse(.80);pr.SetSpecular(.12+metal*.27);pr.SetSpecularPower(38 if metal else 24)
        if key in ['optic','inner','iris']:pr.SetSpecular(.23);pr.SetSpecularPower(65)
        if key=='glass':
            dx=(pos[:,0]-X)/(r-12.6);dy=(pos[:,1]-Y)/(r-12.6);dr=np.hypot(dx,dy)
            a=np.exp(-((dr-.95)/.23)**2);b=np.exp(-((.32*dx+dy-.46-.32*dx**2)/.16)**2)*np.exp(-((dx+.22)/.65)**4)
            val=np.array([10,20,35])+np.outer(a,[14,33,40])+np.outer(b,[32,53,75])+np.outer(np.exp(-((dx+.35)**2+(dy-.38)**2)/.025),[44,55,55])
            poly.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(val.astype('uint8')),deep=True));mapper.ScalarVisibilityOn();pr.SetSpecular(.05)
        ren.AddActor(act)
    a=np.vstack(xyz);x=a@right;y=a@up;center=right*(x.min()+x.max())/2+up*(y.min()+y.max())/2+eye*np.mean(a@eye)
    scale=max(np.ptp(x)*size[1]/size[0],np.ptp(y))*.56/zoom
    cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(*up);cam.SetPosition(*(center+eye*700));cam.SetFocalPoint(*center);cam.SetParallelScale(scale);ren.ResetCameraClippingRange()
    for xx,yy,zz,power,col in [(-.6,.92,.88,.94,(1,.97,.91)),(.9,.28,.35,.45,(.81,.90,1)),(.1,.8,-1,.82,(.96,.98,1)),(-.45,-1,-.2,.26,(.80,.89,1))]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*(center+300*(right*xx+up*yy+eye*zz)));light.SetFocalPoint(*center);light.SetIntensity(power);light.SetColor(*col);ren.AddLight(light)
    win.Render()
    def grab(z=False):
        w=vtk.vtkWindowToImageFilter();w.SetInput(win);w.ReadFrontBufferOff();w.ShouldRerenderOff()
        if z:w.SetInputBufferTypeToZBuffer()
        w.Update();return vtk_to_numpy(w.GetOutput().GetPointData().GetScalars()).reshape(size[1],size[0],-1)[::-1].copy()
    image=Image.fromarray(grab());depth=grab(True)[:,:,0];mask=Image.fromarray((depth<.999).astype('uint8')*255)
    near,far=cam.GetClippingRange();win.Finalize()
    # A symmetric depth pair cancels a flat surface's slope, independent of viewing angle.
    sub=(size[0]//3,size[1]//3);z=np.array(Image.fromarray(depth).resize(sub,Image.Resampling.NEAREST))*(far-near);oc=np.zeros_like(z)
    for rr in [1,2,4,8,16,26]:
        for phi in np.arange(6)*math.pi/6:
            offset=np.rint([rr*math.cos(phi),rr*math.sin(phi)]).astype(int);a=z-np.roll(z,offset,(0,1));b=z-np.roll(z,-offset,(0,1));radius=rr*2*scale/sub[1]
            oc+=np.maximum(np.arctan2(a,radius)+np.arctan2(b,radius)-.025,0.)*np.exp(-np.minimum(abs(a),abs(b))/9.)
    dark=Image.fromarray(np.uint8(np.clip(oc*3.4,0,120))).filter(ImageFilter.GaussianBlur(.85)).resize(size,Image.Resampling.BILINEAR)
    image=Image.composite(Image.new('RGB',size,(2,6,12)),image,ImageChops.multiply(dark,mask))
    # Soft studio shadow on the neutral backdrop, derived from the rendered silhouette.
    spread=size[1]*.019;shade=Image.new('L',size);shade.paste(mask,(int(spread*.61),int(spread*1.1)));shade=ImageChops.subtract(shade.filter(ImageFilter.GaussianBlur(spread)),mask).point(lambda x:x*.24)
    image=Image.composite(Image.new('RGB',size,(54,71,93)),image,shade)
    image=image.resize((size[0]*2//3,size[1]*2//3),Image.Resampling.LANCZOS);image.save(dest/name);print(name,flush=True)

split={'carrier100':(0,0,-123),'outer_bearing':(0,0,-90),'shaft':(0,0,-44),'inner_bearing':(0,0,11),'arm':(0,0,31),'stator60':(0,0,-2),'sun20':(0,0,-53),'wheel':(0,0,81),'dial':(0,0,128),'bezel':(0,0,128),'index':(0,-8,167),'front_cap':(0,0,156),'rail_clamp':(0,0,-27),'trim':(0,0,69),'lock':(0,0,77)}
for i in range(4):split['planet_'+str(i+1)]=(0,0,-53)
for k in 'AB':split['stop_'+k]=(0,0,156);split['shoe_'+k]=(0,0,102)
if 'preview' in sys.argv:
    render('test.png',(.40,.26,1),(1500,1125),ctx=True);render('split.png',(1.2,.40,.54),(1950,1125),split,omit=('tpu_%g'%p['lens'],))
else:
    render('thumbnail.png',(.40,.26,1),(3072,2304),ctx=True)
    render('renders/assembly.png',(.38,.21,1),(2880,2160))
    render('renders/exploded.png',(1.2,.40,.54),(3456,1944),split,omit=('tpu_%g'%p['lens'],))
    render('renders/planetary.png',(.12,.18,-1),(2400,1800),only=['sun20','stator60','shaft','inner_bearing']+['planet_'+str(i+1) for i in range(4)],zoom=1.0)
    render('renders/controls.png',(0,0,1),(2400,1800),only=['wheel','bezel','dial','front_cap','index','stop_A','stop_B','shoe_A','shoe_B','stator60','carrier100'])
