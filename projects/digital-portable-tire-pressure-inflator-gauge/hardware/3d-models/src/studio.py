"""MIT. CPU studio render of the CAD assembly. The LCD graphics, paint fill and
metal coupler are illustrative and do not become printable solids.
Usage: python -I src/studio.py . hero 1920  (also: back, layers)
"""
from pathlib import Path
import sys,os,json,math
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
import trimesh as tm
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from numba import njit
from scipy.ndimage import gaussian_filter
root=Path(sys.argv[1]);style=sys.argv[2];width=int(sys.argv[3]); high=width>=1600
p=json.loads((root/'src/params.json').read_text())
angle=np.deg2rad(p['tilt']);s,c=np.sin(angle),np.cos(angle)

def faceplate():
    im=Image.new('RGB',(1200,1200),(6,18,28));q=ImageDraw.Draw(im)
    ice='#EFFFFF';cyan='#53EDFD';gold='#FFB334'
    def text(pos,txt,size,color):
        f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size)
        q.text(pos,txt,anchor='mm',font=f,fill=color)
    text((205,112),'AUTO',114,cyan)
    q.rounded_rectangle((895,63,1104,161),radius=16,outline=ice,width=12)
    q.rectangle((1105,89,1122,135),fill=ice)
    for i in range(3):q.rounded_rectangle((923+54*i,86,968+54*i,138),6,fill=cyan)
    q.line((35,234,1165,234),fill='#3D6072',width=6)
    text((587,509),'32.5',446,ice)
    text((590,816),'P S I',124,cyan)
    q.rounded_rectangle((34,950,1166,1169),47,fill='#133443')
    text((240,1060),'SET',126,ice);text((793,1060),'35.0',170,gold)
    return np.array(im)

def unit(x):return np.array(x)/np.linalg.norm(x)
def axes(view,roll=0):
    z=unit(view);x=unit(np.cross([0.,1.,0.],z));y=np.cross(z,x)
    a=np.deg2rad(roll);return np.array([x*np.cos(a)+y*np.sin(a),x*np.sin(a)-y*np.cos(a),z])

@njit(fastmath=True)
def raster(v,faces,w,h):
    depth=np.full((h,w),-1.e6,np.float32);index=np.full((h,w),-1,np.int32)
    for i in range(len(faces)):
        a,b,c=faces[i];x,y,z=v[a];u,t,d=v[b];e,f,g=v[c]
        left=max(0,math.ceil(min(x,u,e)));right=min(w-1,math.floor(max(x,u,e)))
        up=max(0,math.ceil(min(y,t,f)));down=min(h-1,math.floor(max(y,t,f)))
        u-=x;t-=y;d-=z;e-=x;f-=y;g-=z;det=u*f-t*e
        if det>=-1e-10:continue
        for yy in range(up,down+1):
            for xx in range(left,right+1):
                b1=((xx-x)*f-(yy-y)*e)/det;b2=((yy-y)*u-(xx-x)*t)/det
                if b1>=-1e-8 and b2>=-1e-8 and b1+b2<=1.00000001:
                    val=z+d*b1+g*b2
                    if val>depth[yy,xx]:depth[yy,xx]=val;index[yy,xx]=i
    return depth,index

@njit(fastmath=True)
def lightmap(mat,shadow,pos,norm,step,sums,kind):
    half=shadow.shape[0]*.5
    for i in range(len(pos)):
        nx,ny,nz=norm[i];k=mat[2,0]*nx+mat[2,1]*ny+mat[2,2]*nz
        if k<.03:continue
        x,y,z=pos[i]
        u=int(half+.5+step*(x*mat[0,0]+y*mat[0,1]+z*mat[0,2]));v=int(half+.5+step*(x*mat[1,0]+y*mat[1,1]+z*mat[1,2]))
        l=x*mat[2,0]+y*mat[2,1]+z*mat[2,2]
        delta=shadow[v,u]-l
        sums[i,kind*2]+=k;sums[i,kind*2+1]+=k*(delta<.09+.62/step/k)

def metal():
    # Turned reference fitting with a dark seal and wrench flats, for the photo only.
    for name,profile,segments in [('seal',[(5,0),(9,0),(9,.65),(5,.65),(5,0)],80),
                  ('flats',[(4,.65),(8.6,.65),(9.65,1.3),(9.65,4.6),(8.7,5.2),(4,5.2),(4,.65)],6),
                  ('coupler',[(3.6,5.2),(6.5,5.2),(6.5,6.4),(7.4,6.6),(7.8,7.1),(7.8,8.2),(7.35,8.4),(7.35,8.8),(7.8,9),(7.8,11.6),(7.45,11.8),(7.45,12.2),(7.8,12.4),(7.8,13.4),(7.25,14),(5.45,14),(5,13.5),(5,11.4),(4,11.4),(3.6,11.1),(3.6,5.2)],96)]:
        mesh=tm.creation.revolve(np.array(profile),sections=segments)
        mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi/2,[1,0,0]));mesh.apply_translation([p['port_x'],p['height']/2,p['port_d']]);yield name,mesh

colors={'cover':'FFA810','tray':'394657','divider':'72808A','grip':'232932','guard':'242A32','keeper':'303844',
        'bezel':'222D39','lamp':'E6F9FF','power':'FF501D','glass':'0A1725','badge':'1F2A35','seal':'202530',
        'coupler':'D7A658','flats':'E9B758','pump':'839098','battery':'198888','board':'387967'}
scene=tm.load(root/'assembly.glb');objects=dict(scene.geometry)
view,roll=[-.48,.42,1],36
if style=='hero':objects.update(metal())
if style=='back':view,roll=[-.7,-.52,-1],-36
if style=='layers':
    view,roll=[1.52,.78,.81],12
    for name in ['pump','battery']:
        m=tm.creation.box(p[name]);m.apply_translation([0,p[name+'_y'],p[name+'_d']+p[name][2]/2]);objects[name]=m
    pcb=tm.creation.box([p['pcb_w'],p['pcb_h'],p['pcb_t']]);pcb.apply_translation([0,p['pcb_y'],p['split']+p['post_h']+p['pcb_t']/2]);objects['board']=pcb
meshes=[];names=[];labels=[];albedo=[]
for k,obj in objects.items():
    name=k.split('_')[0]; v=obj.copy()
    if style=='layers':
        dz={'tray':0,'lamp':0,'grip':0,'guard':0,'pump':0,'battery':0,'divider':67,'board':87,'bezel':168,'glass':179,'keeper':177}.get(name,140)
        v.apply_translation([0,0,dz])
    meshes.append(v);names.append(k);labels.extend([len(names)-1]*len(v.faces));albedo.append(list(bytes.fromhex(colors.get(name,'354454'))))
mesh=tm.util.concatenate(meshes);labels=np.array(labels);V=mesh.vertices-mesh.bounds.mean(0);F=np.array(mesh.faces)
W=width*3//2 if high else width;H=W*3//4 if style!='layers' else W*9//16
mat=axes(view,roll);P=V@mat.T
scale=min(W*.9/np.ptp(P[:,0]),H*.865/np.ptp(P[:,1]));off=np.array([W/2,H*.481])-(P[:,:2].min(0)+P[:,:2].max(0))*.5*scale
P[:,:2]=P[:,:2]*scale+off
Z,I=raster(P,F,W,H);yy,xx=np.where(I>=0);fid=I[yy,xx];idx=labels[fid];norm=mesh.face_normals[fid].astype('f')
pos=(np.c_[(xx-off[0])/scale,(yy-off[1])/scale,Z[yy,xx]]@mat).astype('f')
V=np.array(V);light=np.zeros((len(pos),4),np.float32)
key=unit(-.22*mat[0]-.89*mat[1]+1.52*mat[2]);rng=np.random.default_rng(88)
res=1850 if high else 1080;step=(res-4)/(np.linalg.norm(V,axis=1).max()*2)
for k,reps in enumerate(([48,20] if high else [22,8])):
    for j in range(reps):
        v=(j+.5)*2/reps-1;r=np.sqrt(1-v*v);theta=j*2.399963;L=np.array([r*np.cos(theta),r*np.sin(theta),v]);L=L if k==0 else key+.37*L
        sh=axes(L);q=V@sh.T;q[:,:2]=q[:,:2]*step+res/2
        shadow,_=raster(q,F,res,res);lightmap(sh,shadow,pos,norm,step,light,k)
ambient=light[:,1]/np.maximum(.001,light[:,0]);vis=light[:,3]/np.maximum(.001,light[:,2])
# Filter the light samples on each visible object while preserving silhouettes.
for j in range(len(names)):
    mask=idx==j
    if not np.any(mask): continue
    y,x=yy[mask],xx[mask];x=x-x.min();y=y-y.min()
    buf=np.zeros((y.max()+1,x.max()+1),np.float32);buf[y,x]=1
    for array,extent in [(ambient,.0028),(vis,.004)]:
        buf[y,x]=1;den=gaussian_filter(buf,H*extent)[y,x];buf[y,x]=array[mask]
        array[mask]=.15*array[mask]+.85*gaussian_filter(buf,H*extent)[y,x]/den
# Surface response in linear light. Long softboxes produce edge highlights.
col=np.array(albedo,dtype='f')[idx]/255;paint=np.zeros(len(idx),bool)
xyz=pos+mesh.bounds.mean(0).astype('f');X,Y,D=xyz.T
for k in ['plus','minus','mode','power','badge']:
    level=p['key_d']-p['engrave'] if k!='badge' else p['face']+p['slack']-p['letter_depth']
    paint|=(idx==names.index(k))&(np.abs(D-level)<.003)&(norm[:,2]>.999)
col[paint]=[.93,.97,.99];amb=(.23+.21*np.maximum(0,-norm@mat[1].astype('f'))+.13*(norm@mat[2].astype('f')))*ambient**1.65
kd=np.maximum(0,norm@key.astype('f'))*vis
L=(amb+kd*.91+.10*ambient+.035)
R=2*(norm@mat[2].astype('f'))[:,None]*norm-mat[2].astype('f');refl=R@mat.astype('f').T
sx,sy,sz=refl.T
soft=np.exp(-((sx+.68)**2*7+(sy+.46)**2*3+(sz-.58)**2*5))+.74*np.exp(-((sx-.85)**2*14+(sy+.4)**2*1.6+(sz+.2)**2*6))+.47*np.exp(-((sy-.9)**2*4+(sz+.38)**2*6))
fres=(1-np.clip(norm@mat[2].astype('f'),0,1))**4
spec=(.066*soft+.037*fres+.003)*ambient**2
rgb=col**2.2*L[:,None]+spec[:,None]*np.array([.87,.94,1.],dtype='f')
if 'coupler' in names:
    met=np.isin(idx,[names.index('flats'),names.index('coupler')]);u=(sx*.8+sy*.48+sz*.5)[met]
    bands=.2+.55*(.5+.5*np.cos(u*12))**3+1.6*np.exp(-((u+.34)*13)**2)+1.2*np.exp(-((u-.86)*8)**2)
    rgb[met]=((col[met]**1.9*bands[:,None]+.24*soft[met,None])*ambient[met,None]**2+.02)
if style=='hero':
    mask=idx==names.index('glass');tx=X[mask];ty=(Y[mask]-p['screen_y'])*c+(D[mask]-p['depth']+p['bezel_h']*.5*np.tan(angle))*s
    tex=faceplate();a=((tx/27.65+.5)*1200).astype(int);b=((.5-ty/27.65)*1200).astype(int)
    pix=tex[b.clip(0,1199),a.clip(0,1199)].astype('f')/255
    pix[(abs(tx)>13.825)|(abs(ty)>13.825)]=[.026,.054,.087]
    flare=.008+.038*np.exp(-((tx-ty*.55+14)/9)**2)+.022*(tx-ty*.55<-9)
    rgb[mask]=pix**2.2+flare[:,None]*np.array([.53,.78,1])
noise=rng.normal(0,1.95,(len(idx),1)).astype('f');noise[(idx==names.index('glass'))|paint]*=.15
surface=np.clip(255*np.maximum(0,rgb)**(1/2.2)+noise,0,255).astype('uint8')
# A soft contact shadow from the actual silhouette on the studio sweep.
matte=Image.fromarray((I>=0).astype(np.uint8)*255);sh=np.zeros((H,W),np.float32)
for blur,dx,dy,amt in [(.04,.014,.052,.21),(.014,.004,.019,.17),(.005,0,.006,.14)]:
    if style=='layers':amt*=.25
    layer=Image.new('L',(W,H));layer.paste(matte,(int(dx*H),int(dy*H)));sh+=np.asarray(layer.filter(ImageFilter.GaussianBlur(blur*H)))*amt
bg=np.empty((H,W,3),np.uint8);base=(1-np.linspace(0,1,H,dtype='f')[:,None])*.65+np.linspace(0,1,W,dtype='f')[None,:]*.35
for i,(a,b) in enumerate([(213,249),(222,251),(229,252)]):bg[:,:,i]=np.clip(a+(b-a)*base-sh,0,255)
bg[yy,xx]=surface
im=Image.fromarray(bg).resize((width,int(H*width/W)),Image.Resampling.LANCZOS)
im.save(root/('thumbnail.png' if style=='hero' else 'renders/'+style+'.png'))
