"""Local orthographic studio renderer with area-light shadow maps, MIT.
Run: python studio.py OUT [width]. Reads assembly.glb and folded.glb.
"""
from pathlib import Path
import sys, vtk, numpy as np, trimesh as tm
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy, numpy_to_vtkIdTypeArray
from PIL import Image
from scipy.ndimage import gaussian_filter

def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
def dot(v,n):return (v*n).sum(-1)

def studio(root,fold,eye,filename,W,aspect,under=False):
    scene=tm.load(root/('folded.glb' if fold else 'assembly.glb'))
    r=vtk.vtkRenderer(); win=vtk.vtkRenderWindow();win.SetOffScreenRendering(True);win.SetMultiSamples(0);win.AddRenderer(r)
    r.SetBackground(0,0,0);cam=r.GetActiveCamera();cam.ParallelProjectionOn()
    actors=[];points=[]
    for name,m in scene.geometry.items():
        vv=m.vertices[:,[0,2,1]]*[1000,-1000,1000]; points.append(vv)
        p=vtk.vtkPoints();p.SetData(numpy_to_vtk(vv,deep=True))
        ca=vtk.vtkCellArray();ca.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*len(m.faces)+1,3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(m.faces.reshape(-1).astype(np.int64),deep=True))
        poly=vtk.vtkPolyData();poly.SetPoints(p);poly.SetPolys(ca)
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(poly);actor=vtk.vtkActor();actor.SetMapper(mapper)
        col=m.visual.material.baseColorFactor[:3].copy()
        if name.startswith('impeller'): col=np.array([137,181,187])
        actor.GetProperty().LightingOff();actor.GetProperty().SetColor(*(col/255)); r.AddActor(actor)
        nn=m.face_normals[:,[0,2,1]]*[1,-1,1]
        actors.append((poly,mapper,actor,np.clip(nn*127+128,0,255).round().astype('uint8')))
    points=np.vstack(points);C=(points.max(0)+points.min(0))/2
    def coords(v):
        v=unit(np.asarray(v)); right=unit(np.cross([0,0,1],v));up=np.cross(v,right)
        return np.array([right,up,v])
    def look(B,ctr,height,w,h):
        cam.SetPosition(*(ctr+B[2]*700));cam.SetFocalPoint(*ctr);cam.SetViewUp(*B[1]);cam.SetParallelScale(height/2);cam.SetClippingRange(100,1300);win.SetSize(w,h);win.Render()
    def grab(z=False):
        fl=vtk.vtkWindowToImageFilter();fl.SetInput(win);fl.ReadFrontBufferOff();fl.ShouldRerenderOff()
        if z: fl.SetInputBufferTypeToZBuffer()
        fl.Update(); w,h=win.GetSize(); arr=vtk_to_numpy(fl.GetOutput().GetPointData().GetScalars()).copy()
        return arr.reshape(h,w) if z else arr.reshape(h,w,3)
    B=coords(eye);E=B[2];H=round(W/aspect);P=points@B.T;mid=(P.max(0)+P.min(0))/2; ctr=mid@B
    height=max(np.ptp(P[:,0])/aspect,np.ptp(P[:,1]))*1.13
    look(B,ctr,height,W,H); raw=grab(); depth=grab(True);obj=depth<.9999
    for poly,mapper,actor,normal in actors:
        poly.GetCellData().SetScalars(numpy_to_vtk(normal,deep=True)); mapper.SetScalarModeToUseCellData();mapper.SetColorModeToDirectScalars();actor.GetProperty().SetColor(1,1,1)
    win.Render();N=unit((grab()[obj].astype(float)-128)/127).astype('f');N[dot(N,E)<0]*=-1
    rows,cols=np.nonzero(obj)
    xyz=ctr+(cols[:,None]+.5-W/2)*B[0]*height/H+(rows[:,None]+.5-H/2)*B[1]*height/H+(600-1200*depth[obj,None])*E
    # Cast soft shadows on the object and on a lower-resolution virtual floor.
    small=3; gh,gw=H//small,W//small
    sy,sx=np.mgrid[:gh,:gw];Q=ctr+((sx+.5)*W/gw-W/2)[...,None]*B[0]*height/H+((sy+.5)*H/gh-H/2)[...,None]*B[1]*height/H
    Q-=Q[...,2,None]*E/E[2];q=Q.reshape(-1,3);shadow=np.zeros(len(q));occ=np.zeros(len(xyz));light=np.zeros(len(xyz));spec=light.copy()
    nlights=32; size=1280; field=560; key=unit(np.array([-.47,-.48,1.]));KB=coords(key)
    for j in range(nlights):
        t=j*2.39996323;rad=np.sqrt((j+.5)/nlights)
        L=unit(key+.72*rad*(np.cos(t)*KB[0]+np.sin(t)*KB[1]))
        A=coords(L);look(A,C,field,size,size);D=600-grab(True)*1200
        def lit(sample):
            x,y,z=((sample-C)@A.T).T
            ix=np.clip((x*size/field+size/2).astype(np.int32),0,size-1);iy=np.clip((y*size/field+size/2).astype(np.int32),0,size-1)
            return (z+.36>=D[iy,ix])|(abs(x)>field/2)|(abs(y)>field/2)
        shadow+=lit(q)/nlights
        visible=lit(xyz+N*.28); nl=np.maximum(0,N@L); light+=visible*nl/nlights
        spec+=visible*np.maximum(0,N@unit(E+L))**42/nlights
    win.Finalize()
    # Small-scale contact occlusion from depth comparisons along the visible hemisphere.
    Z=600-1200*depth
    for j in range(24):
        theta=j*2.39996323;radius=(.45+10*((j+.5)/24)**1.45)*H/height
        dx=round(np.cos(theta)*radius);dy=round(np.sin(theta)*radius)
        dz=Z[np.clip(rows+dy,0,H-1),np.clip(cols+dx,0,W-1)]-Z[obj]
        u=(B[0]*dx+B[1]*dy)*height/H
        dist=np.sqrt((u*u).sum()+dz*dz)+1e-6
        occ+=np.clip((N@u+dz*(N@E))/dist-.06,0,1)*np.exp(-dist/12)/24
    albedo=(raw[obj]/255.)**2.15
    side=unit(np.array([.84,.35,.12])); rim=unit(np.array([-.3,.9,.5]));glint=np.maximum(0,N@unit(E+rim))**28
    fill=.39+.24*np.maximum(0,N[:,2])+.18*np.maximum(0,N@side)+.25*np.maximum(0,N@rim)
    ao=np.exp(-3.2*occ); diffuse=(fill+.81*light)*ao
    metal=(raw[obj]==[166,183,197]).all(axis=1)
    sheen=(spec*.125+glint*.083+.055*(1-np.maximum(0,N@E))**3)*ao*(1+metal*4)
    pix=albedo*diffuse[:,None]+sheen[:,None]*[.93,.98,1.0];pix=np.minimum(pix,.82)+.18*(1-np.exp(-np.maximum(pix-.82,0)/.23))
    sh=gaussian_filter(1-shadow.reshape(gh,gw),1.55);sh=np.asarray(Image.fromarray(sh.astype('f')).resize((W,H),Image.Resampling.BICUBIC))
    ii,jj=np.ogrid[0:H,0:W];bg=1-.046*(ii/H)-.04*((jj/W-.48)**2)-(.225*sh if not under else 0)
    img=(bg[...,None]*np.array([249,251,253])).clip(0,255).astype('uint8');img[obj]=np.clip(255*pix**(1/2.15),0,255).astype('uint8')
    image=Image.fromarray(img[::-1]);image.save(root/filename);print(filename,image.size,flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1]);w=int(sys.argv[2]) if len(sys.argv)>2 else 2400
    studio(root,False,[.52,-1,.73],'thumbnail.png',w,16/9)
    studio(root,True,[.61,-1,.48],'renders/folded.png',w,16/9)
    studio(root,False,[.8,-1,.44],'renders/working.png',w,16/9)
    studio(root,False,[.38,-1,-1.1],'renders/underside.png',w,16/9,True)
