"""BiasSync TV | MIT | render a 4:3 product plate from assembly.glb.
Run: cadpython -I src/studio.py . 2048. Added accessories are visual proxies only.
VTK provides orthographic normals and depth maps. CPU shading, area shadows and bloom.
"""
import sys,math
from pathlib import Path
import vtk, numpy as np, trimesh as tm, cadquery as cq
from vtk.util import numpy_support as ns
from PIL import Image, ImageFilter, ImageDraw, ImageFont
D=Path(sys.argv[1]);W=int(sys.argv[2]);H=W*3//4;exploded='--exploded' in sys.argv
F=np.float32
vtk.vtkObject.GlobalWarningDisplayOff();vtk.vtkLogger.SetStderrVerbosity(vtk.vtkLogger.VERBOSITY_ERROR)
scene=tm.load_scene(D/'assembly.glb'); meshes=[]
def xyz(x):return np.array(x,dtype=F)
def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True).clip(.0001)
def rgb(h):return xyz(list(bytes.fromhex(h)))/255
def geo(n):
    m=scene.geometry[n].copy();m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[1,0,0]));return m

def insert(m,col,loc=(0,0,0),angle=0,mode=0):
    m.apply_transform(tm.transformations.rotation_matrix(np.radians(angle),[0,0,1]));m.apply_translation(loc)
    meshes.append((m,rgb(col),mode))
def box(dim,pos,rad=0):
    if not rad:return tm.creation.box(dim).apply_translation(pos)
    a=cq.Workplane('XY').box(*dim).edges().fillet(rad).val();v,f=a.tessellate(.025,.14)
    return tm.Trimesh([k.toTuple() for k in v],f).apply_translation(pos)
def drum(pos,h,r):return tm.creation.cylinder(radius=r,height=h,sections=64).apply_translation(pos)
def main(m,col,mode=0):insert(m,col,(-48,11,6.65),-21,mode)
for name,c in [('shell','455675'),('cover','BECFE0'),('lead_A','1E2A42'),('lead_B','1E2A42'),('dock','52668C'),('optic','0CE4E0')]:
    main(geo(name),c,1 if name=='optic' else 0)
# Fasteners, PCB and inset connector references
main(box((73,43,1.6),(0,0,9.2)),'16283A')
for x in (-33,33):
    for y in (-18,18):
        main(drum((x,y,23.55),.78,2.57),'526077',6)
        for a in [-1,1]:main(box((3.1,.66,.06),(0,0,0)).apply_transform(tm.transformations.rotation_matrix(.78*a,[0,0,1])).apply_translation((x,y,23.95)),'101929')
main(box((12,4,6),(-12,-23,11.8),1.4),'899EB7',6)
main(box((10,1,4.4),(-12,-24.9,11.8),.47),'080A16')
main(box((7.4,1,.85),(-12,-25.2,11.8),.3),'93ACCC')
for r,y,c in [(4.8,-24.0,'8196AE'),(4.05,-24.3,'101528'),(1.05,-24.5,'C99C64')]:
    main(drum((0,0,0),2,r).apply_transform(tm.transformations.rotation_matrix(1.570796,[1,0,0])).apply_translation((12,y,14)),c,6)
for i,(x,y,a,mode) in enumerate([(34,29,27,2),(81,-11,-25,3)]):
    insert(geo('foot_1').apply_translation([34,57,0]),'5B7092',(x,y,0),a)
    insert(box((19.85,9.85,91),(0,0,51.5),1.5),'FFFFFF',(x,y,0),a,mode)
    insert(box((20.05,10.05,2.4),(0,0,96.9),1.1),'91A4C4',(x,y,0),a)
insert(geo('corner_1').apply_translation([134,111,0]),'5DC2C5',(-90,-80,0),7)
for i,(x,y) in enumerate([(-21,-60),(47,-76)]):
    a=169
    insert(geo('rail_1').apply_translation([34,-111,0]),'93ADCE',(x,y,0),a)
    def slope(m):return m.apply_transform(tm.transformations.rotation_matrix(-np.pi/4,[1,0,0])).apply_translation([0,0,8.269])
    insert(slope(box((59.6,11.85,.66),(0,0,.33),.2)),'D5D7E4',(x,y,0),a)
    for j in range(-3,4):
        b=j*8.3
        insert(slope(box((5,5,1.5),(b,0,1.4),.45)),'F9ECFC',(x,y,0),a)
        insert(slope(drum((b,0,2.20),.16,1.99)),'FFFFFF',(x,y,0),a,4+i)
        for t in (-1,1):insert(slope(box((1.1,2.4,.2),(b+3.4,t*3.1,.75))),'C6986C',(x,y,0),a,6)
insert(box((900,900,2),(0,0,-1)),'111730',mode=7)
if exploded:
    meshes=meshes[-1:]
    for nm,dist,col in [('dock',6.65,'58759D'),('shell',25,'7893AF'),('lead_A',43,'263B55'),('lead_B',43,'263B55'),('cover',84,'BED2E0'),('optic',97,'1FD7C7')]:
        place=(18,0,0) if nm.startswith('lead') else (0,0,0)
        insert(geo(nm).apply_translation(place),col,(-23,0,dist),-25)
    ref=cq.importers.importStep(str(D/'reference'/'pcb_gauge.step')).val()
    verts,tris=ref.tessellate(.01,.1)
    insert(tm.Trimesh([v.toTuple() for v in verts],tris),'28B293',(-23,0,51.6),-25)
ren=vtk.vtkRenderer();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetMultiSamples(0);win.AddRenderer(ren)
cam=ren.GetActiveCamera();cam.ParallelProjectionOn(); actors=[]
for i,(m,col,mode) in enumerate(meshes):
    pts=vtk.vtkPoints();pts.SetData(ns.numpy_to_vtk(np.ascontiguousarray(m.vertices),deep=True))
    ca=vtk.vtkCellArray();ca.SetData(3,ns.numpy_to_vtkIdTypeArray(np.ascontiguousarray(m.faces.flatten(),np.int64),deep=True))
    data=vtk.vtkPolyData();data.SetPoints(pts);data.SetPolys(ca)
    sn=vtk.vtkPolyDataNormals();sn.SetInputData(data);sn.SetFeatureAngle(34);sn.SplittingOn();sn.Update();pd=sn.GetOutput()
    normals=ns.vtk_to_numpy(pd.GetPointData().GetNormals());pd.GetPointData().SetScalars(ns.numpy_to_vtk(np.uint8(np.round(normals*127+128)),deep=True))
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(pd);mapper.ScalarVisibilityOff()
    actor=vtk.vtkActor();actor.SetMapper(mapper);prop=actor.GetProperty();prop.LightingOff();prop.SetColor((i+1)/255,0,0)
    actors.append(actor);ren.AddActor(actor)
assert len(actors)<255

def camera(d,w,h,span,center):
    d=unit(xyz(d));right=unit(np.cross([0,0,1],d)).astype(F);up=np.cross(d,right)
    win.SetSize(w,h);cam.SetFocalPoint(*center);cam.SetPosition(*(center+d*500));cam.SetViewUp(*up);cam.SetParallelScale(span*h/w*.5);cam.SetClippingRange(200,800);win.Render()
    return right,up,d

def read(z=False):
    f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.ReadFrontBufferOff();f.ShouldRerenderOff()
    if z:f.SetInputBufferTypeToZBuffer()
    f.Update();im=f.GetOutput();w,h,_=im.GetDimensions();a=ns.vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h,w,-1)[::-1].copy()
    return 300-600*a[:,:,0] if z else a
span=238.;center=xyz([0,0,18/.76]);
if exploded:span=246.;center=xyz([0,0,61])
R,U,V=camera([0,-.84,.48] if exploded else [0,-.76,.65],W,H,span,center)
ids=read()[:,:,0];Z=read(True)
for act in actors:act.GetMapper().ScalarVisibilityOn()
win.Render();norm=read();modes=np.array([0]+[m[2] for m in meshes])[ids];albedo=xyz([[0,0,0]]+[m[1] for m in meshes])[ids]
# Soft contact shadows through an ensemble of directional depth maps.
samples=[];S=896;scale=S/342
for i in range(20):
    a=i*2.4;r=.78*((i+.5)/20)**.5
    dr=[-.43+r*math.cos(a),-.35+r*math.sin(a),1]
    if i>=14:dr=[math.cos(a),math.sin(a),.34]
    rot=camera(dr,S,S,342,xyz([0,0,0]));samples.append((rot,read(True)))
win.Finalize()
img=np.zeros((H,W,3),F);glow=img.copy();rng=np.random.default_rng(82)
colors=[['11E5FE','4687FF','A34CFF','FF6DAF'],['FF468E','FF7D58','FFB76D','FFDD9E'],['15EEFA','3F80FF','8746FF','F54CAB'],['F34295','FF785E','FFB651','FFF18D']]
def ramp(t,k):
    return np.stack([np.interp(t,[0,.35,.7,1],v) for v in xyz([rgb(c) for c in colors[k]]).T],-1).astype(F)
def dot(arr,b):return arr[...,0]*b[0]+arr[...,1]*b[1]+arr[...,2]*b[2]
for row in range(0,H,128):
    sl=slice(row,min(H,row+128));j,i=np.mgrid[sl,0:W].astype(F)
    pos=center+R*((i+.5-W/2)*span/W)[...,None]+U*((H/2-j-.5)*span/W)[...,None]+Z[sl,...,None]*V
    n=unit((norm[sl].astype(F)-128)/127);base=albedo[sl];tag=modes[sl];X,Y,T=pos.transpose(2,0,1)
    shadow=np.zeros_like(X);contact=shadow.copy();p=pos+n*.34
    for (right,up,d),depth in samples:
        sx=(dot(p,right)*scale+S/2).astype(int).clip(0,S-1);sy=(S/2-dot(p,up)*scale).astype(int).clip(0,S-1)
        dz=depth[sy,sx]-dot(p,d);weight=(dot(n,d)>.07)
        shadow+=weight*(dz>.27);contact+=weight*np.exp(-np.abs(dz)*.16)*(dz>.24)
    sh=(1-shadow/24)**1.3*(1-contact/26)
    base=base**2;res=base*xyz([.13,.16,.24]);gl=glow[sl];metal=(tag==6)
    for vec,clr,amp,power in [((-.6,-.54,1),'EDF5FF',1.02,38),((1,-.6,.24),'FFACCA',.52,28),((.2,1,.46),'4989FF',.99,25),((-.88,.3,.3),'2CEAFF',.85,42)]:
        L=unit(xyz(vec));diff=dot(n,L).clip(0,1);B=unit(V+L);spec=dot(n,B).clip(0,1)**power
        res+=(base*diff[...,None]+(spec*(.048+.32*metal))[...,None])*rgb(clr)*amp
    res*=sh[...,None]
    # Local coloured bounce on the pedestals, countertop and enclosure edges.
    for x,y,z,c,s,amp in [(34,31,34,'147CFF',36,.86),(81,-11,35,'FF4856',34,.86),(-60,79,4,'225CCA',61,.42),(108,62,18,'B032CD',48,.36),(-21,-60,14,'3068FF',22,.45),(47,-76,14,'FF4970',20,.35)]:
        if exploded:break
        delta=xyz([x,y,z])-pos;dist=np.sum(delta*delta,axis=-1);ray=(n*delta).sum(axis=2)/np.sqrt(dist+.01)
        res+=rgb(c)**2*(amp*np.exp(-dist/(s*s))*ray.clip(0,1)*(.4+.6*sh))[...,None]*(.34+base)
    for mode in [1,2,3,4,5]:
        mask=tag==mode
        if not mask.any():continue
        if mode==1:col=rgb('15F9EA')*(.78+.22*n[mask,2,None])
        else:
            t=(T[mask]-26)/70 if mode<4 else (X[mask]+(50 if mode==4 else -18))/55
            col=ramp(t,mode-2)
        edge=dot(n[mask],V).clip(0,1)[:,None]
        res[mask]=(col**2*(.68+edge*1.04)+.045*edge**2)*(1 if mode<4 else 2.45)
        gl[mask]=col**2*(1 if mode<4 else 10)
    img[sl]=res*(1-.29*((i/W-.5)**2+(j/H-.5)**2))[...,None]
# Blur at reduced resolution to avoid allocating full-size float pyramids.
def bloom(scale):
    from scipy.ndimage import gaussian_filter
    def blur(a):
        small=Image.fromarray(a).resize((576,432),Image.Resampling.BOX)
        return np.asarray(Image.fromarray(gaussian_filter(np.asarray(small),scale*.75)).resize((W,H),Image.Resampling.BILINEAR))
    return np.stack([blur(c) for c in glow.transpose(2,0,1)],-1)
for size,amp in [(2.2,.25),(8,.18),(26,.17),(65,.16)]:img+=amp*bloom(size)
img=(img/(.96+.37*img))**.5;img+=rng.normal(0,.004,(H,W,1)).astype(F)
canvas=Image.fromarray(np.uint8((img*255).clip(0,255)))
draw=ImageDraw.Draw(canvas);fontdir=Path('/usr/share/fonts/truetype/dejavu')
def text(x,y,s,f,name,color):
    font=ImageFont.truetype(str(fontdir/('DejaVuSans'+name+'.ttf')),round(W*f));draw.text((int(W*x),int(H*y)),s,font=font,fill=color,anchor='lt')
if exploded:
    text(.718,.078,'BiasSync TV',.032,'-Bold','#FFFFFF')
    text(.72,.145,'CONTROLLER   /   01',.014,'-Bold','#66DDCF')
    for k,(name,desc,xy) in enumerate([('Sensor window','OPTIC', [23,0,121]),('Top cover','COVER', [38,0,106]),('Board gauge','74 × 44 × 1.6 mm',[35,0,61]),('Cable keys','LEAD A + B',[60,-8,57]),('Lower tray','SHELL',[39,0,28]),('Slide plate','DOCK',[54,0,5])]):
        a=-np.radians(25);x,y,z=xy;pt=xyz([x*np.cos(a)-y*np.sin(a)-23,y*np.cos(a)+x*np.sin(a),z])-center
        px,py=W*(.5+pt@R/span),H*.5-W*(pt@U/span);yy=(.237+.12*k)*H;tw=W*.707;d=W*.0033
        draw.line([(px,py),(W*.651,py),(W*.692,yy),(tw,yy)],fill='#B3D6ED',width=max(1,W//760))
        draw.ellipse((px-d,py-d,px+d,py+d),fill='#6AFFEC',outline='#1B3049',width=1)
        text(.72,yy/H-.012,name,.019,'-Bold','#E6F3FF');text(.721,yy/H+.026,desc,.012,'','#80D4DA')
    canvas.save(D/'renders'/'exploded.png');sys.exit(0)
text(.065,.086,'BiasSync TV',.058,'-Bold','#F3F7FF')
text(.069,.185,'R G B I C    /    A M B I E N T   L I G H T',.012,'-Bold','#86E8F6')
canvas.save(D/'thumbnail.png');canvas.resize((960,720),Image.Resampling.LANCZOS).save(D/'renders'/'preview.png')
