"""Orthographic product images, transparent cutaways and assembly sheets from GLB."""
from pathlib import Path
import sys,os,math,json
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
import numpy as np
from verify import load,pose,trials
vtk.vtkObject.GlobalWarningDisplayOff()
root=Path(sys.argv[1]);dst=root/'renders';dst.mkdir(exist_ok=True);p,base=load(root)
colors={k:x['color'] for k,x in json.loads((root/'checks/result.json').read_text())['parts'].items()}
palette={'#182F45':'#203850','#157778':'#148889','#E9AB52':'#FFBE60','#60D1B5':'#61d8b0','#DE6542':'#e96041'}
colors={k:palette[v] for k,v in colors.items()}
def rgb(st):return np.array([int(st[i:i+2],16) for i in (1,3,5)])/255

def actor(m,col,alpha):
    mm=m.to_mesh(); xyz=np.array(mm.vert_properties[:,:3],dtype=np.float64);f=mm.tri_verts
    poly=vtk.vtkPolyData();points=vtk.vtkPoints();points.SetData(numpy_to_vtk(xyz,deep=True));poly.SetPoints(points)
    faces=vtk.vtkCellArray();faces.SetData(3,numpy_to_vtkIdTypeArray(np.array(f,dtype='i8').ravel(),deep=True));poly.SetPolys(faces)
    norm=vtk.vtkPolyDataNormals();norm.SetInputData(poly);norm.SetFeatureAngle(28);norm.SplittingOn()
    mp=vtk.vtkPolyDataMapper();mp.SetInputConnection(norm.GetOutputPort());ac=vtk.vtkActor();ac.SetMapper(mp)
    prop=ac.GetProperty();prop.SetColor(*rgb(col));prop.SetOpacity(alpha);prop.SetInterpolationToPhong();prop.SetAmbient(.25);prop.SetDiffuse(.76);prop.SetSpecular(.21 if col==colors['dial'] else .065);prop.SetSpecularPower(27);return ac

def scene(objs,dir,ctr,span,sz,ghost=(),color=None,ao=False):
    ren=vtk.vtkRenderer();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(*sz);win.SetAlphaBitPlanes(1);win.SetMultiSamples(0);win.AddRenderer(ren);ren.SetBackground(1,1,1);ren.SetBackgroundAlpha(0)
    if ghost:ren.SetUseDepthPeeling(1);ren.SetMaximumNumberOfPeels(12);ren.SetOcclusionRatio(0)
    for n,m in objs.items():
        if m.is_empty():continue
        alpha=ghost.get(n,1) if isinstance(ghost,dict) else .125 if n in ghost else 1
        col=('#839ab2' if alpha<1 else (color or {}).get(n,colors[n]));ren.AddActor(actor(m,col,alpha))
    cam=ren.GetActiveCamera();cam.ParallelProjectionOn();cam.SetParallelScale(span/2);cam.SetFocalPoint(*ctr)
    D=np.array(dir,dtype=float);D/=np.linalg.norm(D);U=np.array((0,1,0) if abs(D[2])>.998 else (0,0,1));R=np.cross(U,D);R=R/np.linalg.norm(R);U=np.cross(D,R)
    cam.SetPosition(*(D*450+ctr));cam.SetViewUp(*U);ren.ResetCameraClippingRange();ren.AutomaticLightCreationOff()
    for vec,intensity,co in [((-.55,-.65,1.1),1.04,(1,.95,.86)),((.94,-.32,.26),.48,(.79,.92,1)),((.23,.95,.78),.51,(.76,.9,1)),(D,.26,(1,1,1))]:
        lt=vtk.vtkLight();lt.SetPosition(*(np.array(vec)*380+ctr));lt.SetFocalPoint(*ctr);lt.SetColor(*co);lt.SetIntensity(intensity);ren.AddLight(lt)
    if ao:
        ren.SetUseSSAO(True);ren.SetSSAORadius(4.2);ren.SetSSAOBias(.065);ren.SetSSAOKernelSize(64);ren.SetSSAOBlur(True)
    win.Render();gr=vtk.vtkWindowToImageFilter();gr.SetInput(win);gr.SetInputBufferTypeToRGBA();gr.ReadFrontBufferOff();gr.Update();arr=vtk_to_numpy(gr.GetOutput().GetPointData().GetScalars()).reshape(sz[1],sz[0],4)[::-1].copy();win.Finalize()
    def project(x):return tuple((np.array([sz[0]/2,sz[1]/2])+np.array([R@(np.array(x)-ctr),-U@(np.array(x)-ctr)])*sz[1]/span).round().astype(int))
    return Image.fromarray(arr),project

def hero(objs,out,dir,ctr,span,size):
    im,project=scene(objs,dir,ctr,span,size,ao=True);w,h=size
    y,x=np.ogrid[0:h,0:w];a=np.clip(1-((x/w-.35)**2+(y/h-.28)**2),0,1)
    bg=Image.fromarray(np.uint8(np.array([176,193,200])+(np.array([252,247,233])-[176,193,200])*a[...,None]))
    for bl,dx,dy,op in [(46,17,3,90),(11,3,0,92),(3,0,0,86)]:
        mask=Image.new('L',size);ImageDraw.Draw(mask).polygon([project([u+dx,v+dy,0]) for u,v in [(-47,-47),(47,-47),(47,47),(-47,47)]],fill=op)
        bg.paste('#182634',(0,0,w,h),mask.filter(ImageFilter.GaussianBlur(bl*w/1900)))
    bg.paste(im,(0,0),im.getchannel('A'));bg=bg.resize((w//2,h//2),Image.Resampling.LANCZOS)
    arr=np.array(bg,dtype=float);arr+=np.random.default_rng(48).normal(0,.75,(*arr.shape[:2],1));Image.fromarray(np.uint8(arr.clip(0,255))).save(out)

def states():
    curr={};d={0:base}
    for n,change,_,_ in trials(p,base):
        curr.update(change);d[int(n[:2])]=pose(p,base,**curr)
    return d
if __name__=='__main__':
    hero(base,root/'thumbnail.png',(.74,-1,.88),(0,0,46),195,(3840,2880))
    hero(states()[7],dst/'open.png',(.46,-1,1.38),(33,0,54),203,(3600,2400))
