"""MIT • Original, generic display props for lighting renders. No product scans."""
import numpy as np
import trimesh as tm
import cadquery as cq
from math import pi, sin, cos
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy
import vtk


def mesh(s):
    v,f=s.val().tessellate(.03,.15)
    return tm.Trimesh([i.toTuple() for i in v],f)


def block(origin,size,r=0):
    s=cq.Workplane('XY').box(*size)
    if r:s=s.edges().fillet(r)
    return mesh(s).apply_translation(origin)


def disc(x,y,z,r,h,edge=0):
    s=cq.Workplane('XY').circle(r).extrude(h)
    if edge:s=s.edges().fillet(edge)
    return mesh(s).apply_translation((x,y,z))


def ring(x,y,z,R,r):
    return tm.creation.torus(R,r,major_sections=80,minor_sections=20).apply_translation([x,y,z])


def rotate(g,axis,degrees,point=(0,0,0)):
    return g.apply_transform(tm.transformations.rotation_matrix(degrees*pi/180,axis,point))


def loft(grid):
    a,b,_=np.shape(grid); faces=[]
    for i in range(a-1):
        for j in range(b):
            k=(j+1)%b; u=i*b+j; v=i*b+k
            faces.extend([[u,v,v+b],[v+b,u+b,u]])
    for j in range(1,b-1):
        k=(a-1)*b;faces.extend([[0,j+1,j],[k,k+j,k+j+1]])
    g=tm.Trimesh(np.reshape(grid,(-1,3)),faces);g.fix_normals();return g


def headband(rx,rz,z0,hy,thick,limit=1.55,y0=82):
    b=np.linspace(0,2*pi,32,endpoint=False); sn=np.sin(b);cs=np.cos(b)
    Y=y0+hy*np.sign(sn)*abs(sn)**.43; dr=thick*np.sign(cs)*abs(cs)**.43
    return loft([np.column_stack(((rx+dr)*sin(a),Y,z0+(rz+dr)*cos(a))) for a in np.linspace(-limit,limit,124)])


def headset():
    rubber='#202433'; metal='#536581'; trim='#FF6737'; navy='#343D52'; black='#121829'
    out=[(headband(90,103,234,17,3.1),navy),(headband(86.5,99.23,234,15.8,4.2,1.12),rubber)]
    for s in (-1,1):
        out.append((headband(90,103,234,1.0,1.9,1.37,82+s*17),metal))
        def ear(m,c):
            m.apply_scale([1.23,1,1]); rotate(m,[0,1,0],90*s);rotate(m,[0,1,0],s*7)
            m.apply_translation([s*84,82,190]);out.append((m,c))
        ear(ring(0,0,-13,30,11.8),rubber);ear(disc(0,0,-13,27,5,2),black)
        ear(disc(0,0,-3,42,7,2.5),black);ear(disc(0,0,2,41.5,12,5),navy)
        ear(disc(0,0,10,38.5,10,4.8),metal);ear(disc(0,0,17,33,8,3.7),rubber)
        ear(ring(0,0,24,27,1.1),trim);ear(disc(0,0,21,25,5,2.4),navy)
        ear(disc(0,0,24,20,3,1.4),navy)
        out.extend([(block((s*90,82,242),(10,37,34),4.6),black),(block((s*96,82,242),(4,29,22),1.8),metal)])
        for side in (-1,1):
            y=82+side*34; a=block((s*96,y,212),(9,10,61),4)
            rotate(a,[1,0,0],side*21,(s*96,y,212));out.append((a,metal))
            hinge=rotate(disc(0,0,-5,9,12,2),[0,1,0],90*s).apply_translation([s*96,82+side*40,188]);out.append((hinge,navy))
    return out


def body():
    # Smooth implicit union of a rounded bridge and two swept grips.
    step=.85; z,y,x=np.ogrid[-42:27:step,-112:8:step,-88:89:step]
    def smooth(a,b,k):
        h=np.maximum(k-abs(a-b),0);return np.minimum(a,b)-h*h/(4*k)
    a=np.abs(x)-54;b=np.abs(y+25)-11;c=np.abs(z)-2
    field=np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2+np.maximum(c,0)**2)+np.minimum(np.maximum(np.maximum(a,b),c),0)-14
    u=np.clip((-y-24)/54,0,1); xp=47+u*11
    grip=np.sqrt(((abs(x)-xp)/1.05)**2+(y+24+54*u)**2+((z+u*8.55)/1.08)**2)-(21-4*u)
    field=smooth(field,grip,12)
    img=vtk.vtkImageData();img.SetDimensions(*field.shape[::-1]);img.SetSpacing(step,step,step);img.SetOrigin(-88,-112,-42)
    img.GetPointData().SetScalars(numpy_to_vtk(field.astype(np.float32).ravel(),deep=True))
    iso=vtk.vtkFlyingEdges3D();iso.SetInputData(img);iso.SetValue(0,0);iso.Update();data=iso.GetOutput()
    g=tm.Trimesh(vtk_to_numpy(data.GetPoints().GetData()),vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape(-1,3));g.fix_normals();return g


def pad(level,light=False):
    main='#C2D2DD' if light else '#394861'; dark='#151B2B';rubber='#202836'; metal='#71849C'; accent='#FF6930' if light else '#50E8EE'
    out=[(body(),main)]
    for s in (-1,1):
        x=s*27
        for z,r,h,c in [(13,15,5,dark),(16.5,11,4,rubber),(19,5,10,dark),(25,10,5,rubber),(28,8,2.7,dark)]:out.append((disc(x,-42,z,r,h,min(2,h*.44)),c))
        out.append((ring(x,-42,18.2,11.7,.7),accent));out.append((ring(x,-42,30,7.8,.64),rubber))
        out.append((block((s*45,-4,9),(29,9,12),4.2),dark))
        out.append((block((s*14,-19,16),(10,4,2.8),1.3),metal))
    for i,col in enumerate(['#FBA541','#EA5E88','#57DDDF','#ACA1FF']):
        x=49+10*cos(pi/2*i);y=-23+10*sin(pi/2*i)
        out.append((disc(x,y,17,5.2,5,2),dark));out.append((disc(x,y,20,4.3,4,1.5),col))
    for j in (0,90):out.append((rotate(block((-49,-23,21),(9,28,6),2),[0,0,1],j,(-49,-23,21)),rubber))
    out.extend([(disc(0,-26,15,6,4,1.8),dark),(ring(0,-26,18.75,4,.65),accent)])
    for g,c in out:rotate(g,[1,0,0],24).apply_translation([0,-18.5,level+21.2])
    return out


def equipment():
    out=[]
    for z in (98,209):
        for y,r,h,c in [(-4.85,5,11.85,'#192432'),(-9,3.7,4.2,'#98A4AA'),(-9.1,2.5,.2,'#E9A850')]:
            head=rotate(disc(0,0,y,r,h),[1,0,0],-66).apply_translation([0,-10,z+25]);out.append((head,c))
        out.append((rotate(disc(0,0,0,2,16),[1,0,0],-90).apply_translation([0,-4,z+27]),'#161E2B'))
    return out


def peripherals():
    out=[]
    def put(g,c): out.append((g,c))
    # Desk mat, low-profile keyboard, ambient display and vertical slats.
    put(block((-312,-20,1),(420,490,2),.8),'#242C45')
    put(block((-292,-112,8),(340,135,12),5),'#172031')
    put(block((-292,-112,15),(332,127,2),.85),'#58C7FA')
    cap=block((0,0,0),(17.7,17.7,10),2.4)
    for row in range(6):
        for col in range(16):
            x=-434+col*19;y=-161+row*19
            colr='#465779' if row==5 or col==15 else '#2D3955'
            if col==14 and row in (2,3):colr='#FA624D'
            put(cap.copy().apply_translation([x,y,20]),colr)
    put(block((-260,190,170),(490,14,306),6),'#12172A')
    put(block((-260,182,175),(477,3,281),1),'#5860AE')
    for i in range(8):
        x=-68-i*48;bar=block((x,177,190),(13,4,275),1.9)
        put(rotate(bar,[0,1,0],29,(x,177,190)),'#54CAFA' if i%2 else '#B88AFA')
    for i in range(36):
        x=11+17*i;put(block((x,259,218),(12,28,434),4),'#584675' if i%9==0 else '#232940')
    return out
