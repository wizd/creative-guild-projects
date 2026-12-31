# Visual check only. Purchased items and the sample PCB are illustrative.
import numpy as np, cadquery as cq, vtk, runpy, trimesh as tm
from vtk.util import numpy_support as vn
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from math import cos, pi
from pathlib import Path
S = runpy.run_path('work/model.py')
p = S['PARAMS']
ren=vtk.vtkRenderer()
window=vtk.vtkEGLRenderWindow()
window.SetOffScreenRendering(True)
window.SetSize(2600,2040)
window.SetAlphaBitPlanes(1)
window.SetMultiSamples(0)
window.AddRenderer(ren)
ren.SetBackground(.94,.96,.96)
ren.SetBackgroundAlpha(0)
ren.SetUseDepthPeeling(True)
ren.SetMaximumNumberOfPeels(15)
ren.SetOcclusionRatio(0)
ren.SetUseSSAO(True)
ren.SetSSAORadius(4.)
ren.SetSSAOBias(.04)
ren.SetSSAOKernelSize(80)
ren.SSAOBlurOn()
cam=ren.GetActiveCamera()
cam.ParallelProjectionOn()
cam.SetViewUp(0,0,1)
ren.AutomaticLightCreationOff()
for origin,power,tint in [((-160,-220,330),.83,(1,.99,.95)),((280,-80,130),.47,(.81,.9,1)), ((-30,180,240),.55,(.87,.98,1))]:
    lamp=vtk.vtkLight()
    lamp.SetLightTypeToSceneLight()
    lamp.SetPosition(*origin)
    lamp.SetColor(*tint)
    lamp.SetFocalPoint(0,0,0)
    lamp.SetIntensity(power)
    ren.AddLight(lamp)


def add(obj,color,alpha=1.,shine=.15,shift=(0,0,0)):
    if isinstance(obj,str):
        m=tm.load_mesh('output/parts/'+obj+'.stl')
        v,t=m.vertices,m.faces
    else:
        if isinstance(obj,cq.Workplane):obj=obj.val()
        v,t=obj.tessellate(.025,.11)
        v=[a.toTuple() for a in v]
    points=vtk.vtkPoints()
    points.SetData(vn.numpy_to_vtk(np.array(v,dtype=np.float64),deep=True))
    cells=vtk.vtkCellArray()
    cells.SetData(3,vn.numpy_to_vtkIdTypeArray(np.array(t,dtype=np.int64).ravel(),deep=True))
    poly=vtk.vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    clean=vtk.vtkCleanPolyData()
    clean.SetInputData(poly)
    norms=vtk.vtkPolyDataNormals()
    norms.SetInputConnection(clean.GetOutputPort())
    norms.SetFeatureAngle(36)
    mapper=vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(norms.GetOutputPort())
    actor=vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetPosition(*shift)
    mat=actor.GetProperty()
    mat.SetColor(*[x/255 for x in bytes.fromhex(color)])
    mat.SetInterpolationToPhong()
    mat.SetAmbient(.22)
    mat.SetDiffuse(.72)
    mat.SetOpacity(alpha)
    mat.SetSpecular(shine)
    mat.SetSpecularPower(32)
    ren.AddActor(actor)
    return actor


def stud(x,y,z):
    ring=cq.Workplane('XY').circle(3.45).extrude(.45).edges('>Z').fillet(.13)
    add(ring,'909FAA',shine=.5,shift=(x,y,z))
    screw=cq.Workplane('XY').workplane(offset=.45).circle(2.9).extrude(1.95).edges('>Z').fillet(.9)
    screw=screw.faces('>Z').workplane().polygon(6,2.5).cutBlind(-1.1)
    add(screw,'B8C4CA',shine=.65,shift=(x,y,z))
    add(cq.Workplane('XY').polygon(6,2.46).extrude(.04),'394957',shift=(x,y,z+1.31))


def gland(x,s):
    def section(z,h,d,d2=0,edges=.15,hexhead=False,tint='303E48'):
        plane=cq.Workplane('XY',origin=(0,0,z))
        piece=plane.polygon(6,d) if hexhead else plane.circle(d/2)
        if d2:piece=piece.circle(d2/2)
        piece=piece.extrude(h)
        if edges:piece=piece.edges().fillet(edges)
        add(piece.rotate((0,0,0),(1,0,0),-s*90),tint,shine=.19,shift=(x,45*s,13.6))
    section(-8,8,12.5,6)
    section(-7.6,4.4,19.2,6,.3,True)
    section(0,1.35,17.7,6,.22,False,'18272F')
    section(1.35,4.25,19.6,6,.38,True)
    section(5.6,4,14.2,6)
    section(9.6,6,19.4,6,.52,True)
    section(15.6,5,16.6,6,1.35)
    section(19.7,1.3,11.6,4.6,.22,False,'121E27')


def capture(name,target,angle,scale):
    cam.SetFocalPoint(*target)
    cam.SetPosition(*np.add(target,angle))
    cam.SetParallelScale(scale)
    ren.ResetCameraClippingRange()
    window.Render()
    grab=vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.SetInputBufferTypeToRGBA()
    grab.ReadFrontBufferOff()
    grab.Update()
    raw=vn.vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(2040,2600,4)[::-1]
    img=Image.fromarray(raw.copy())
    img.save('work/'+name+'.png')
    bg=Image.new('RGB',img.size,'#EDF2F3')
    shadow=Image.new('L',img.size)
    shade=ImageDraw.Draw(shadow)
    outline=S['outline'](128,88,9,0).val()
    pts=[]
    for j in range(200):
        loc=outline.positionAt(j/200).toTuple()
        ren.SetWorldPoint(*loc,1)
        ren.WorldToDisplay()
        a,b,_=ren.GetDisplayPoint()
        pts.append((a+18,2040-b+24))
    shade.polygon(pts,120)
    bg.paste('#143342',(0,0,*img.size),shadow.filter(ImageFilter.GaussianBlur(45)))
    bg.paste(img,(0,0),img.getchannel('A'))
    bg.resize((1560,1224),Image.Resampling.LANCZOS).save('output/renders/'+name+'.png')

add('base','15617A',shine=.07)
free=add(S['seal'](p),'F89B48',shine=.08)
# Show optional contrasting infill at the floor of the engraved legends.
for (x,s),name in zip(S['ports'](p),('R1+2','R3','R4','DC','T','pH')):
    plane=cq.Plane((x,s*(45-p['engrave']+.07),p['legend_z']),xDir=(-s,0,0),normal=(0,s,0))
    for solid in cq.Workplane(plane).text(name,p['letter'],-.08,font='DejaVu Sans',kind='bold',combine=False).solids().vals():
        add(solid,'DFEFF0',shine=.02)
for x,y in S['screws'](p):
    add(cq.Workplane('XY').circle(2.06).circle(1.35).extrude(5.6),'CC9F58',shift=(x,y,30.3))
capture('open',(0,0,17),(116,-210,212),72)
ren.RemoveActor(free)
add(S['seal'](p,True),'F89B48',shine=.08)
for x,s in S['ports'](p):gland(x,s)
board=cq.Workplane('XY',origin=(0,0,10.8)).box(80,60,1.6,centered=(True,True,False)).edges('|Z').fillet(2.)
add(board,'165251',shine=.12)
for x,y in S['board_holes'](p): stud(x,y,12.4)
for x,y in S['screws'](p):
    stud(x,y,40)
    add(cq.Workplane('XY').circle(1.5).extrude(4.1),'99AEB9',shine=.3,shift=(x,y,36))
for i,c in enumerate(['6EF5DC','4BF5E9','86EEFF','55E4F9','FFC159','FFA542']):
    x=(i-2.5)*10
    add(cq.Workplane('XY').box(5,5,1.65).edges('|Z').fillet(.3),'E3EEEE',shift=(x,3,13.225))
    add(cq.Workplane('XY').circle(1.94).extrude(.17),c,shine=.22,shift=(x,3,14.05)).GetProperty().SetAmbient(.68)
    for t in (-1,1):
        for y in (1.35,3,4.65):
            add(cq.Workplane('XY').box(1.15,.83,.13),'CFA365',shift=(x+t*2.72,y,12.47))
add('lid','B2E4F4',.2,.68,(0,0,36))
capture('installed',(0,-3,17),(105,-214,206),87)
window.Finalize()
