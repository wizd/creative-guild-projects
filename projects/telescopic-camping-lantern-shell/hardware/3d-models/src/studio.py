"""CampMast offscreen product photographs. Pass the output folder as argv[1].
Hardware is visual reference only. Angles are rotations of exported meshes.
"""
from pathlib import Path
import sys,json,math
import numpy as np
import trimesh as tr
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from motion import hardware
root=Path(sys.argv[1]); dest=root/'renders';p=json.load(open(root/'src/params.json'))
steel='#95A6A5'; coal='#17252A'; white='#FFF5CA'; orange='#FF8029'; pine='#235657'

def mat(k):
    if k.startswith('lens'): return white
    if k.startswith(('bezel','leg','usb','dial')):return orange
    if k.startswith(('case','leaf')):return pine
    if k.startswith(('mast_1','mast_2')):return '#ADBFBC'
    return '#25343C'

def rot(m,axis,deg,pivot=(0,0,0)):
    return m.apply_transform(tr.transformations.rotation_matrix(np.radians(deg),axis,pivot))

def cylinder(radius,h,at,axis):
    m=tr.creation.cylinder(radius=radius,height=h,sections=88)
    m.apply_transform(tr.geometry.align_vectors([0,0,1],axis));return m.apply_translation(at)

def load(raised,tilt,metal=True):
    scene=tr.load(root/('assembly.glb' if raised else 'folded.glb')); items={}
    for name,m in scene.geometry.items():
        m=rot(m,[1,0,0],90); items[name]=(m,mat(name))
        if name.startswith(('leaf','lens')):
            a=math.radians(120*(int(name[-1])-1)); x=p['pivot_r']; z=p['crown_z']+(sum(p['travel'])+p['leg_reach']-p['leg_z'] if raised else 0)
            rot(m,[-math.sin(a),math.cos(a),0],(90 if raised else 0)-tilt,[x*math.cos(a),x*math.sin(a),z])
    if not metal:return items
    lift=p['leg_reach']-p['leg_z'] if raised else 0
    rise=sum(p['travel']) if raised else 0
    for k,v in hardware(p,raised).items():
        if k.startswith(('cob','nut','pack','pcb')): continue
        d=v.to_mesh();m=tr.Trimesh(d.vert_properties[:,:3],d.tri_verts,process=False); h=lift
        if k.startswith(('head_axis','optic')):h+=rise
        if k.startswith('bolt') and raised:h+=sum(p['travel'][:int(k[-1])])
        items['HW_'+k]=(m.apply_translation([0,0,h]),white if k=='optic' else steel)
    for i,(r,h,x,col) in enumerate([(7.15,1.35,-31.,coal),(5.8,.8,-31.9,'#879590'),(4.95,.85,-32.,coal),(1.15,.35,-32.46,orange)]):
        items['HW_button'+str(i)]=(cylinder(r,h,[x,0,p['switch_z']+lift],[1,0,0]),col)
    items['HW_socket']=(tr.creation.box([1,12.2,5.9]).apply_translation([-27,0,p['pcb_z']+lift]),coal)
    items['HW_tab']=(tr.creation.box([3,7.2,.85]).apply_translation([-28.4,0,p['pcb_z']+lift]),steel)
    return items

def render(items,az,el,height,wid=None,pad=12,ao=0):
    ca,sa=np.cos(np.radians(az)),np.sin(np.radians(az)); ce,se=np.cos(np.radians(el)),np.sin(np.radians(el))
    view=np.array([ce*ca,ce*sa,se]); right=np.array([-sa,ca,0]); up=np.cross(view,right)
    basis=np.array([right,up,view]); v=np.vstack([m.vertices for m,c in items.values()])@basis.T
    lo,hi=v.min(0),v.max(0);center=(lo+hi)*.5; dx,dy,dz=hi-lo
    scale=(height-pad*2)/dy
    if wid:scale=min(scale,(wid-pad*2)/dx)
    width=int(dx*scale+pad*2)+1 if not wid else wid
    focus=center@basis
    rw=vtk.vtkRenderWindow();rw.SetOffScreenRendering(1);rw.SetMultiSamples(0);rw.SetAlphaBitPlanes(1);rw.SetSize(width,height)
    ren=vtk.vtkRenderer();rw.AddRenderer(ren);ren.SetBackground(.95,.96,.94);ren.SetBackgroundAlpha(0);ren.AutomaticLightCreationOff()
    for name,(m,color) in items.items():
        pd=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(m.vertices),deep=1));pd.SetPoints(pts)
        cells=vtk.vtkCellArray();cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(m.faces.ravel(),dtype=np.int64),deep=1));pd.SetPolys(cells)
        norm=vtk.vtkPolyDataNormals();norm.SetInputData(pd);norm.SetFeatureAngle(36);norm.SplittingOn();norm.ComputePointNormalsOn();norm.ConsistencyOff()
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(norm.GetOutputPort());actor=vtk.vtkActor();actor.SetMapper(mapper);prop=actor.GetProperty()
        rgb=np.array(list(bytes.fromhex(color[1:])))/255;prop.SetColor(*rgb);prop.SetInterpolationToPhong();prop.SetAmbient(.32);prop.SetDiffuse(.82)
        spec=.45 if name.startswith(('mast','HW_')) else .18
        prop.SetSpecular(spec);prop.SetSpecularPower(35 if spec>.4 else 22)
        if color==white:prop.SetAmbient(.92);prop.SetDiffuse(.24);prop.SetSpecular(.05)
        ren.AddActor(actor)
    for vec,intensity,color in [((-4,5,4),1.04,(1,.964,.90)),((4,0,2),.47,(.83,.94,1.)),((2,4,-4),1.02,(1.,1.,.97)),((-3,-1,-2),.42,(.8,.91,1.))]:
        light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*(focus+np.array(vec)@basis*100));light.SetFocalPoint(*focus);light.SetColor(*color);light.SetIntensity(intensity);ren.AddLight(light)
    cam=ren.GetActiveCamera();cam.SetPosition(*(focus+view*1500));cam.SetFocalPoint(*focus);cam.SetViewUp(*up);cam.ParallelProjectionOn();cam.SetParallelScale(height/scale/2);cam.SetClippingRange(1500-dz/2-1,1500+dz/2+1)
    if ao:ren.UseSSAOOn();ren.SetSSAORadius(ao);ren.SetSSAOBias(.12);ren.SetSSAOKernelSize(96);ren.SSAOBlurOn()
    rw.Render(); grab=vtk.vtkWindowToImageFilter();grab.SetInput(rw);grab.SetInputBufferTypeToRGBA();grab.ReadFrontBufferOff();grab.Update()
    arr=vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(height,width,4)[::-1].copy();grab.SetInputBufferTypeToZBuffer();grab.Modified();grab.Update()
    depth=vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(height,width)[::-1].copy()*(dz+2)
    rw.Finalize()
    # Symmetric depth differences darken recessed corners and ignore planar slopes.
    from scipy.ndimage import gaussian_filter
    shade=np.zeros_like(depth)
    for i in range(6):
        angle=i*np.pi/6; maximum=np.zeros_like(depth)
        for rad in [.55,1.7,3.8,8.5]:
            off=np.rint([np.sin(angle)*rad*scale,np.cos(angle)*rad*scale]).astype(int)
            a=depth-np.roll(depth,off,axis=(0,1));b=depth-np.roll(depth,-off,axis=(0,1))
            horizon=lambda x:x/np.sqrt(rad*rad+x*x)*np.clip(1-abs(x)/46,0,1)
            maximum=np.maximum(maximum,(horizon(a)+horizon(b))*np.minimum(1,5/np.maximum(5,np.maximum(abs(a),abs(b)))))
        shade+=maximum/6
    oc=np.clip(1-gaussian_filter(shade,2.2)*.49,.44,1)
    arr[:,:,:3]=(arr[:,:,:3]*oc[:,:,None]).astype('uint8')
    def proj(pt):
        x,y,_=(np.array(pt)@basis.T-center)*scale
        return width/2+x,height/2-y
    return Image.fromarray(arr),proj,scale

def shadow(bg,center,rad,blur,alpha):
    x,y=center;w,h=rad
    m=Image.new('L',bg.size);ImageDraw.Draw(m).ellipse((x-w,y-h,x+w,y+h),fill=alpha)
    bg.paste((29,43,42),mask=m.filter(ImageFilter.GaussianBlur(blur)))

def cover():
    W,H=2048,1536
    y,x=np.mgrid[0:H,0:W].astype('float32');z=1-((x/W-.26)**2+(y/H-.32)**2)
    bg=Image.fromarray(np.uint8(np.clip(np.stack([209+36*z,216+31*z,212+27*z],axis=2),0,255)))
    for raised,tilt,az,el,cx,btm,h in [(True,117,227,11,.48,.91,.86),(False,0,207,22,.173,.87,.615),(False,162,175,13,.815,.854,.712)]:
        obj=load(raised,tilt);im,proj,scale=render(obj,az,el,int(h*H*1.6));s=1/1.6;im=im.resize((round(im.width*s),round(im.height*s)),Image.Resampling.LANCZOS)
        f=lambda v:np.array(proj(v))*s
        origin=np.array([cx*W,btm*H])-f([0,0,0]);xy=lambda v:tuple(origin+f(v))
        r=scale*s; b=np.array(xy([0,0,0]));shadow(bg,b+(50,6),(87*r if raised else 39*r,10*r),22,50)
        if raised:
            for i in range(3):
                t=math.radians(120*i);pt=xy([104.6*math.cos(t),104.6*math.sin(t),0]);shadow(bg,pt,(16*r,3*r),6,120)
        else:shadow(bg,b,(30*r,30*math.sin(math.radians(el))*r),7,165)
        bg.paste(im,tuple(map(round,origin)),im)
    bg.save(root/'thumbnail.png')

def plate():
    paper=(243,244,238);ink=(24,58,59);soft=(82,102,101);accent=(202,83,16)
    canvas=Image.new('RGB',(2400,1600),paper);draw=ImageDraw.Draw(canvas)
    def write(x,y,text,size,col=ink,bold=False):
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
        draw.text((x,y),text,font=font,fill=col,anchor='lt')
    write(92,73,'CampMast',72,ink,True);write(620,105,'EXPLODED VIEW    /    PRINTED PARTS',29,soft,True)
    write(1954,104,'GUILD     02  /  37',30,ink,True)
    draw.line((92,188,2308,188),fill=ink,width=3)
    def frame(group,x,y,w,h,az,el):
        img,_,_=render(group,az,el,h*2,w*2)
        img=img.resize((w,h),Image.Resampling.LANCZOS);canvas.paste(img,(x,y),img)
    def split(items,keys):return {k:items[k] for k in keys}
    def radial(m,i,shift,dz):
        a=math.radians(i*120);m.apply_translation([shift*math.cos(a),shift*math.sin(a),dz])
    obj=load(True,90,False)
    for i in range(3):radial(obj['leg_'+str(i+1)][0],i,22,-14)
    obj['case'][0].apply_translation([0,0,47]);obj['usb_frame'][0].apply_translation([-28,0,47])
    frame(split(obj,['leg_1','leg_2','leg_3','hub','case','usb_frame']),56,316,834,966,218,21)
    for i in range(3):
        k=str(i+1);obj['mast_'+k][0].apply_translation([0,0,i*41]);dial=obj['dial_'+k][0];radial(dial,i+.5,26,41*(i-1))
    frame(split(obj,['mast_'+str(i) for i in range(1,4)]+['dial_'+str(i) for i in range(1,4)]),951,310,430,1000,137,17)
    for i in range(3):
        radial(obj['leaf_'+str(i+1)][0],i,22,0);radial(obj['lens_'+str(i+1)][0],i,22,-36)
    obj['bezel'][0].apply_translation([0,0,32]);head=split(obj,['crown','bezel']+[prefix+str(i) for prefix in ('leaf_','lens_') for i in range(1,4)])
    frame(head,1438,332,895,943,218,33)
    for x,num,title,a,b in [(94,'01','Base & legs','case   /   usb_frame   /   hub','leg_1–3'),(942,'02','Telescope','mast_1–3','dial_1–3'),(1470,'03','Lighting head','bezel   /   crown   /   leaf_1–3','lens_1–3')]:
        write(x,242,num,37,accent,True);write(x+77,241,title,39,ink,True)
        write(x,1334,a,27,ink);write(x,1387,b,27,ink)
    draw.line((92,1468,2308,1468),fill=(175,189,185),width=2)
    write(92,1510,'20 PIECES     /     12 GEOMETRIES',24,soft,True);write(1468,1510,'Groups shown at independent scales',24,soft)
    canvas.save(dest/'exploded.png')

def detail():
    paper=(237,239,232);bg=Image.new('RGB',(2000,1120),paper)
    for i,ang in enumerate([90,180]):
        group=load(False,ang,True)
        top={k:v for k,v in group.items() if k.startswith(('crown','bezel','leaf_','lens_','HW_head','HW_optic'))}
        img,_,_=render(top,160 if i else 211,20 if i else -42,2030,1810);img=img.resize((905,1015),Image.Resampling.LANCZOS)
        bg.paste(img,(52+i*995,48),img)
    bg.save(dest/'head.png')

if __name__=='__main__':
    cover();plate();detail()
