"""cadpython src/render.py OUTPUT. Studio stills rendered from the exported GLB files."""
import os
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow')
from pathlib import Path
import math as m,sys,json,numpy as np,trimesh as tm,vtk
from vtk.util import numpy_support as ns
from PIL import Image,ImageDraw,ImageFont,ImageFilter
vtk.vtkObject.GlobalWarningDisplayOff(); out=Path(sys.argv[1]); group=json.loads((out/'checks/groups.json').read_text()); p=json.loads((out/'src/params.json').read_text()); renderdir=out/'renders'
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; mono='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'; zh='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def unit(a):return np.array(a)/np.linalg.norm(a)
def extract(which):
    meshes=tm.load(out/(which+'.glb')).geometry; result={}
    for name,q in meshes.items():
        q.apply_transform(tm.transformations.rotation_matrix(m.pi/2,[1,0,0])); q.apply_scale(1000);result[name]=q
    return result

def actor(ren,mesh,col,alpha,edge):
    pts=vtk.vtkPoints();pts.SetData(ns.numpy_to_vtk(np.ascontiguousarray(mesh.vertices),deep=True)); cells=vtk.vtkCellArray(); cells.SetData(3,ns.numpy_to_vtkIdTypeArray(np.ascontiguousarray(mesh.faces.ravel()),deep=True));data=vtk.vtkPolyData();data.SetPoints(pts);data.SetPolys(cells)
    normals=vtk.vtkPolyDataNormals();normals.SetInputData(data);normals.SetFeatureAngle(36);normals.SplittingOn(); normals.ConsistencyOn()
    mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(normals.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mapper);pr=a.GetProperty();pr.SetColor(*col);pr.SetOpacity(alpha);pr.SetInterpolationToPhong();pr.SetAmbient(.33);pr.SetDiffuse(.75);pr.SetSpecular(.19);pr.SetSpecularPower(35);ren.AddActor(a)
    if edge:
        edges=vtk.vtkFeatureEdges();edges.SetInputData(data);edges.FeatureEdgesOn();edges.SetFeatureAngle(43);edges.ManifoldEdgesOff();edges.NonManifoldEdgesOff();edges.ColoringOff()
        mp=vtk.vtkPolyDataMapper();mp.SetInputConnection(edges.GetOutputPort());mp.ScalarVisibilityOff();a=vtk.vtkActor();a.SetMapper(mp);ap=a.GetProperty();ap.SetColor(.12,.29,.37) if alpha<1 else ap.SetColor(.08,.14,.21);ap.SetLineWidth(1.35);ap.SetOpacity(.75 if alpha<1 else .32);ap.LightingOff();ren.AddActor(a)

def render(id,which,cam,title,cn,subtitle,mode):
    meshes=extract(which); exploded=mode=='explode'; folded=mode=='fold'; bare=mode=='train'; items={}
    for n,q in meshes.items():
        k=group[n]
        if exploded:
            if k=='wiring' or n.startswith('ref_') and k not in ['motor','deck']:continue
            q.apply_translation(dict(front=(0,-57,0),rear=(0,62,0),wheel=(0,-27,0),cluster=(0,13,0),pinion=(12,16,0),plinth=(0,0,-28),deck=(0,34,42),crank=(0,-91,0),lever=(0,-109,0),roller=(0,-119,0),grip_pin=(0,-136,0),socket=(0,86,0),liner_130=(0,110,0),motor=(0,146,0),drive_D=(0,82,0),idler_pin=(0,87,0)).get(k,(0,0,0)))
        if folded and k in ('lever','roller','grip_pin'):
            phi=m.radians(p['angle']);pivot=[-63+p['hinge']*m.cos(phi),0,75-p['hinge']*m.sin(phi)];q.apply_transform(tm.transformations.rotation_matrix(m.pi,[0,1,0],pivot))
        if bare and k not in ('wheel','cluster','pinion','motor','drive_D','idler_pin'):continue
        items[n]=q
    W,H=2000,1340; ss=1.5; f=unit(cam);r=unit(np.cross([0,0,1],f));u=np.cross(f,r); vtx=np.vstack([x.vertices for x in items.values()]);xx=vtx@r;yy=vtx@u;span=max((np.ptp(xx))/(W-195),np.ptp(yy)/(H-(420 if bare else 315)));center=r*(xx.min()+xx.max())/2+u*((yy.min()+yy.max())/2+span*(20 if bare else 63))+f*np.mean(vtx@f)
    def project(xyz):
        v=np.array(xyz)-center; return (round(W/2+v@r/span),round(H/2-v@u/span))
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(int(W*ss),int(H*ss));win.SetMultiSamples(0);win.SetAlphaBitPlanes(1);ren=vtk.vtkRenderer();win.AddRenderer(ren);ren.SetBackground(1,1,1);ren.SetBackgroundAlpha(0);ren.SetUseDepthPeeling(1);ren.SetMaximumNumberOfPeels(18);ren.SetOcclusionRatio(.001)
    for n,q in items.items():
        c=q.visual.material.baseColorFactor[:3]/255; transparent=n in ('front','rear');alpha=(.46 if exploded else .34) if transparent else 1.
        if transparent:c=np.array([.40,.78,.89])
        actor(ren,q,c,alpha,not n.startswith('ref_'))
    camera=ren.GetActiveCamera();camera.ParallelProjectionOn();camera.SetFocalPoint(*center);camera.SetPosition(*(center+f*850));camera.SetViewUp(*u);camera.SetParallelScale(H*span/2);ren.ResetCameraClippingRange()
    for pos,intens in [((-.4,.6,1),.84),((1,.15,.3),.38),((-.5,.8,-1),.52)]:
        light=vtk.vtkLight();light.SetPosition(*(center+550*(pos[0]*r+pos[1]*u+pos[2]*f)));light.SetFocalPoint(*center);light.SetIntensity(intens);ren.AddLight(light)
    win.Render();grab=vtk.vtkWindowToImageFilter();grab.SetInput(win);grab.SetInputBufferTypeToRGBA();grab.ReadFrontBufferOff();grab.Update();raw=ns.vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(int(ss*H),int(ss*W),4)[::-1].copy();win.Finalize()
    # Undo premultiplied alpha on transparent edges.
    alpha=raw[:,:,3].astype(float); sel=(alpha>0)&(alpha<255);raw[sel,:3]=np.minimum(255,raw[sel,:3]*255./alpha[sel,None]).astype(np.uint8)
    image=Image.fromarray(raw).resize((W,H),Image.Resampling.LANCZOS);bg=Image.new('RGB',(W,H),'#F5F7F6');dr=ImageDraw.Draw(bg)
    if not bare:
        shadow=Image.new('L',bg.size);z=-28 if exploded else 0
        ImageDraw.Draw(shadow).polygon([project((x,y,z)) for x,y in [(-126,-42),(94,-42),(94,42),(-126,42)]],fill=80)
        for i in [6,26]:bg.paste('#67808C',mask=shadow.filter(ImageFilter.GaussianBlur(i)))
    bg.paste(image,mask=image.getchannel('A'));navy='#163044'; teal='#00867D'
    def text(pos,txt,face,size,color=navy,anchor='lt'):dr.text(pos,txt,font=ImageFont.truetype(face,size),fill=color,anchor=anchor)
    dr.rounded_rectangle((70,52,156,138),16,fill=navy);text((113,94),'06',font,42,'#FFB128','mm');text((181,52),'CREATIVE GUILD    /    OPEN HARDWARE',mono,23,teal);text((180,91),title,font,49)
    text((W-70,64),cn,zh,35,navy,'rt'); text((W-70,118),subtitle,mono,21,teal,'rt');dr.line((70,177,W-70,177),fill='#B8C9CE',width=2)
    if bare:
        for x,lt,bt in [(-63,'A    /    72 T','1x'),(0,'B    /    12 + 72 T','6x'),(63,'C    /    12 T','36x')]:
            px,py=project((x,0,75)); text((px,1210),lt,mono,27,navy,'mt');text((px,1252),bt,font,34,teal,'mt')
    bg.save(renderdir/(id+'.png'));bg.thumbnail((900,605));bg.save(renderdir/(id+'_small.png'))

render('hero','assembly',(.52,-1,.42),'Hand-crank dynamo','手摇发电机   /   教学模型','01    ASSEMBLY    /    130','main')
render('reverse','RF300',(.48,1,.33),'Motor and terminals','电机卡座与接线柱','02    REAR    /    RF-300','rear')
render('exploded','assembly',(.99,-.66,.49),'Assembly order','分解视图   /   省略外接线与安装螺钉','03    EXPLODED    /    130','explode')
render('folded','assembly',(-.18,-1,.13),'Folded handle','收纳状态   /   拔出定位螺钉后翻转半圈','04    FOLDED    /    180 DEG','fold')
render('train','assembly',(.06,-1,.12),'Two-stage transmission','两级增速   /   每摇一圈，电机转三十六圈','05    DRIVE    /    M1.5','train')
