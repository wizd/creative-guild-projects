"""MIT. Offline product illustration from assembly.glb. CPU raster, sampled skylight,
procedural studio reflections, surface graphics and simulated display. No network assets.
Run cadpython src/studio.py . thumbnail.png 2560 2 [inside]
"""
from pathlib import Path
import sys,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit,prange
import trimesh as tm
from math import sqrt,cos,sin,pi,exp,atan2


def artwork():
    def font(s,b=True): return ImageFont.truetype('DejaVuSans'+('-Bold' if b else '')+'.ttf',s)
    w='#F2F8FF'; dim='#B2C8DE'; accent='#00A4C7'
    lcd=Image.new('RGBA',(1200,900),'#081423'); d=ImageDraw.Draw(lcd)
    d.polygon([(98,53),(45,143),(85,143),(67,200),(146,98),(103,98),(133,53)],fill=accent)
    d.text((171,124),'Total output',w,font(81),anchor='lm')
    d.text((1144,124),'PD',dim,font(76),anchor='rm')
    d.text((30,345),'108.0',w,font(296),anchor='lm',stroke_width=1)
    d.text((1146,391),'W',w,font(148),anchor='rm')
    d.line((60,540,1140,540),'#345366',5)
    for i,v in enumerate([65,27,12,4]):
        x=54+282*i
        d.text((x,620),'C'+str(i+1),dim,font(72),anchor='lm')
        d.text((x,751),str(v)+'W',w,font(87),anchor='lm')
        d.rounded_rectangle((x,837,x+231,865),9,'#213A50'); d.rounded_rectangle((x,837,x+231*v/65,865),6,accent)
    face=Image.new('RGBA',(4480,1416));d=ImageDraw.Draw(face)
    for i in range(4):
        d.text((3080,168+i*360),'C'+str(i+1),'#D4DBE5',font(109),anchor='mm')
    d.line((2240,246,2240,1170),'#435061',13)
    d.text((2570,668),'140',w,font(207),anchor='mm')
    d.text((2570,849),'W A T T','#C2D0DD',font(69),anchor='mm')
    roof=Image.new('RGBA',(2480,1640));d=ImageDraw.Draw(roof)
    for i in (0,63):
        d.polygon([(1540+i,904),(1580+i,904),(1632+i,809),(1592+i,809)],'#D46725')
    d.text((1720,855),'DockPower','#303E4F',font(81),anchor='lm')
    d.text((1718,958),'D E S K T O P    /    1 4 0','#566074',font(37),anchor='lm')
    return tuple(np.array(a) for a in (lcd,face,roof))


def unit(x): return np.array(x)/np.linalg.norm(x)

def view(az,el):
    a,b=np.radians([az,el]); z=np.array([sin(a)*cos(b),-cos(a)*cos(b),sin(b)])
    x=unit(np.cross([0,0,1],z));return np.array([x,np.cross(z,x),z])


def gather(base,inside):
    scene=tm.load_scene(base/'assembly.glb');tri=[]; normals=[]; ids=[]
    names=['hood','tray','fascia','dial','Lens','Lightpipe','USB','Tongue','IPS','Main','Al','IO','Encoder','M3','Fan','XT60','DC']
    for name,m in scene.geometry.items():
        if inside and name in ('hood','fascia','dial'):continue
        m.apply_transform(tm.transformations.rotation_matrix(pi/2,[1,0,0]))
        m.merge_vertices(merge_norm=True,merge_tex=True)
        ti=m.triangles; fn=m.face_normals.copy(); idx=m.faces
        # Smooth tiny tessellation facets without rounding a hard machined edge.
        vn=m.vertex_normals[idx]; n=fn[:,None,:].repeat(3,axis=1)
        keep=np.sum(vn*n,axis=2)>.991; n[keep]=vn[keep]
        tri.append(ti); normals.append(n); ids.extend([names.index(name.split('_')[0])]*len(ti))
    return np.vstack(tri).astype('f'),np.vstack(normals).astype('f'),np.array(ids,np.int32)

@njit
def raster(uv,tri,norm,ids,zmap,buf,shadow):
    h,w=zmap.shape
    for j in range(len(uv)):
        x,y,z=uv[j,0]; xa,ya,za=uv[j,1];xb,yb,zb=uv[j,2]
        a=xa-x;b=ya-y;c=xb-x;d=yb-y; det=a*d-b*c
        if det>=-1e-8: continue
        il=max(0,math.ceil(min(x,xa,xb)));ir=min(w-1,int(max(x,xa,xb)))
        for iy in range(max(0,math.ceil(min(y,ya,yb))),min(h-1,int(max(y,ya,yb)))+1):
            for ix in range(il,ir+1):
                u=((ix-x)*d-(iy-y)*c)/det;v=((iy-y)*a-(ix-x)*b)/det
                t=1.-u-v
                if min(u,v,t)<-1e-6: continue
                tz=t*z+u*za+v*zb
                if tz<=zmap[iy,ix]:continue
                zmap[iy,ix]=tz
                if shadow:continue
                for k in range(3):
                    buf[iy,ix,k]=t*tri[j,0,k]+u*tri[j,1,k]+v*tri[j,2,k]
                    buf[iy,ix,k+3]=t*norm[j,0,k]+u*norm[j,1,k]+v*norm[j,2,k]
                buf[iy,ix,6]=ids[j]+1

@njit(parallel=True)
def irradiance(buf,dir,sm,scale,ao):
    h,w=buf.shape[:2];m=len(sm)
    for i in prange(h):
        for j in range(w):
            if not buf[i,j,6]:continue
            x,y,z,a,b,c=buf[i,j,:6];z-=22
            f=a*dir[2,0]+b*dir[2,1]+c*dir[2,2]
            if f<.055:continue
            ix=int(m/2+.5+(x*dir[0,0]+y*dir[0,1]+z*dir[0,2])*scale)
            iy=int(m/2+.5-(x*dir[1,0]+y*dir[1,1]+z*dir[1,2])*scale)
            dist=sm[iy,ix]-(x*dir[2,0]+y*dir[2,1]+z*dir[2,2])
            ao[i,j,0]+=f
            if dist<.045+.082/f: ao[i,j,1]+=f

@njit(inline='always')
def smooth(x):
    x=max(0.,min(1.,x));return x*x*(3.-2.*x)

@njit(inline='always')
def decal(tex,x,y,r,g,b):
    h,w=tex.shape[:2];i=int(y*h);j=int(x*w)
    if 0<=j<w and 0<=i<h:
        q=tex[i,j,3]/255.
        return r*(1-q)+q*tex[i,j,0],g*(1-q)+q*tex[i,j,1],b*(1-q)+q*tex[i,j,2]
    return r,g,b

@njit(parallel=True)
def shader(buf,ao,mat,span,dist,center,tex1,tex2,tex3,seed,p,inside):
    h,w=buf.shape[:2];out=np.zeros((h,w,3),np.uint8)
    eye=mat[2]*dist+center
    for i in prange(h):
        for j in range(w):
            x,y,z,nx,ny,nz,idx=buf[i,j];noise=seed[i%601,j%797]
            if not idx:
                u=(j-w/2.)*span/w; v=(h/2.-i)*span/w
                ray_z=u*mat[0,2]+v*mat[1,2]-dist*mat[2,2];t=-eye[2]/ray_z
                sx=eye[0]+t*(u*mat[0,0]+v*mat[1,0]-dist*mat[2,0]);sy=eye[1]+t*(u*mat[0,1]+v*mat[1,1]-dist*mat[2,1])
                edge=sqrt(max(0.,abs(sx)-58.)**2+max(0.,abs(sy)-37.)**2)-4.
                cast=sqrt(max(0.,abs(sx-8)-49)**2+max(0.,abs(sy-8)-30)**2)-9
                bg=224+14.*i/h-24*j/w-12*(j/w-.45)**2+noise*1.8
                bg-=92*exp(-max(0.,edge+.4)*.74)+53*exp(-max(0.,edge+.2)*.13)+66*exp(-max(0.,cast+.5)**2/450)
                r,g,b=bg-6,bg+1,bg+7
            else:
                idx=int(idx)-1
                fac=1/sqrt(nx*nx+ny*ny+nz*nz);nx*=fac;ny*=fac;nz*=fac
                vx=eye[0]-x;vy=eye[1]-y;vz=eye[2]-z;mag=sqrt(vx*vx+vy*vy+vz*vz);vx/=mag;vy/=mag;vz/=mag
                ndv=max(0.,nx*vx+ny*vy+nz*vz); rx=2*nx*ndv-vx;ry=2*ny*ndv-vy;rz=2*nz*ndv-vz
                fres=(1-ndv)**4
                sky=(ao[i,j,1]+.02)/(ao[i,j,0]+.02)
                light=.3+.3*max(0.,nz)+.36*max(0.,-.48*nx-.57*ny+.67*nz)+.17*max(0.,.9*nx+.34*ny+.2*nz)
                key=exp(-((rx+.52)**2*8+(rz-.5)**2*6))*max(0.,-ry)
                strip=exp(-((ry-.35-rx*.32)**2*24+(rz-.76)**2*5))*max(0.,rz)
                rim=exp(-((rx-.45)**2+(ry-.82)**2)*20)
                spec=47*key+39*strip+60*rim+fres*45
                if idx==0 or idx==10:
                    finish=18*math.cos((x+y*.72)/37)+noise*3+2*sin(y*51)+1.2*sin(y*17)
                    tone=186*light+spec+finish
                    r=tone-8;g=tone+2;b=tone+13
                    if nz>.99 and z>43.99:r,g,b=decal(tex3,x/124+.5,.5-y/82,r,g,b)
                elif idx==1:
                    r,g,b=26*light+spec*.26,36*light+spec*.26,48*light+spec*.26
                elif idx==2 or idx==4:
                    v=(z-p[0])*p[1]+(y-p[2])*p[3]
                    glint=smooth((v-x*.36-2)/7)*9+smooth((v-x*.36-9)/7)*9+spec*.18
                    r,g,b=13+glint,20+glint,32+glint
                    if idx==4 and ny<-.9:
                        r,g,b=decal(tex1,(x-p[4])/p[5]+.5,.5-v/p[6],r,g,b);r+=.21*glint;g+=.25*glint;b+=.35*glint
                        sky=1.
                    elif idx==2 and ny<-.94:
                        r,g,b=decal(tex2,x/112+.5,.5-v/34.5,r,g,b)
                elif idx==3:
                    dy=y-p[7];dz=z-p[8];rd=sqrt(dy*dy+dz*dz);ang=atan2(dz,dy)
                    satin=cos(ang*2-.5)*.2+cos(ang*4+.35)*.09+cos(ang*8)*.045+noise*.035+.04*cos(61*rd)
                    q=.6+light*.32+satin*nx
                    r,g,b=247*q+spec*.52,137*q+spec*.55,54*q+spec*.55
                    if x<61.6 and rd<10:r,g,b=50.,32.,20.
                elif idx==5:
                    r,g,b=85.,237.,255.;sky=.97
                elif idx==6 or idx==13:
                    q=68+light*118+spec*1.8+noise*3
                    if idx==6 and ny>-.9:q*=.56
                    r,g,b=q*.98,q,q*1.055
                elif idx==7:
                    r,g,b=146*light+spec,171*light+spec,192*light+spec
                elif idx==9 or idx==11:r,g,b=22*light,98*light,97*light
                elif idx==15:r,g,b=212*light,107*light,33*light
                else:r,g,b=20*light+spec*.3,25*light+spec*.3,32*light+spec*.3
                gain=.13+.87*sky**.68
                r=r*gain;g=g*gain;b=b*gain
            out[i,j,0]=min(255,max(0,r));out[i,j,1]=min(255,max(0,g));out[i,j,2]=min(255,max(0,b))
    return out


def main():
    base=Path(sys.argv[1]);target=Path(sys.argv[2]);size=int(sys.argv[3]);ss=int(sys.argv[4]);inside=len(sys.argv)>5
    h=size*9//16*ss;w=size*ss
    tri,n,ids=gather(base,inside);mat=view(27,19) if not inside else view(-24,58)
    center=np.array([0,0,17.]) if not inside else np.array([0,0,14.]);dist=445.;span=188 if not inside else 226
    buf=np.zeros((h,w,7),np.float32); depth=np.full((h,w),-1e5,'f');uv=(tri-center)@mat.T
    uv[:,:,:2]*=np.array([w/span,-w/span])*dist/(dist-uv[:,:,2:]);uv[:,:,:2]+=[w/2,h/2]
    raster(uv.astype('f'),tri,n,ids,depth,buf,False)
    ao=np.zeros((h,w,2),'f'); sm=np.empty((1680,1680),'f');scale=len(sm)/170
    steps=36 if w<2400 else 72
    for i in range(steps):
        dirs=view(137.50776*i,math.degrees(math.asin(1.8*(i+.5)/steps-.8))).astype('f')
        uv=(tri-np.array([0.,0.,22.],dtype='f'))@dirs.T; uv[:,:,:2]*=[scale,-scale];uv[:,:,:2]+=len(sm)/2
        sm.fill(-1e5);raster(uv,tri,n,ids,sm,buf,True);irradiance(buf,dirs,sm,scale,ao)
    p=json.loads((base/'MECHANICAL_INTERFACE.json').read_text());f=p['face'];k=p['parameters']
    par=np.array([f['origin'][2],f['V'][2],f['origin'][1],f['V'][1],k['ips_x'],k['glass_w'],k['glass_h'],k['wheel_y'],k['wheel_z']])
    tex=artwork(); out=shader(buf,ao,mat,span,dist,center,*tex,np.random.default_rng(140).normal(size=(601,797)),par,inside)
    Image.fromarray(out).resize((size,size*9//16),Image.Resampling.LANCZOS).save(target)
if __name__=='__main__':main()
