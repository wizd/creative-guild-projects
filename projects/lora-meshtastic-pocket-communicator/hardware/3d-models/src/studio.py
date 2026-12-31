# SPDX-License-Identifier: MIT
"""CPU product photography for MD55-A. Run with cadpython studio.py OUTPUT [draft]."""
import math,sys,json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageColor
from numba import njit
import trimesh as tr
import cadquery as cq
from model import keys,bosses,bore,slab,right,north
out=Path(sys.argv[1]);draft=len(sys.argv)>2
p=json.loads((out/'src/params.json').read_text());sc=tr.load_scene(out/'assembly.glb')
T=20;dark='#18242c';chalk='#f3f4e5';amber='#ffc142';deck='#37616a';paper='#dbe2cd';ink='#202c2b'
fontroot=Path('/usr/share/fonts/truetype/dejavu')

def rgb(c):return ImageColor.getrgb(c)
def sheet(c):return Image.new('RGB',(70*T,120*T),c)
def xy(x,y):return (round((35+x)*T),round((60-y)*T))
def label(im,x,y,text,size,c,style='Sans-Bold',anchor='mm'):
    f=ImageFont.truetype(str(fontroot/('DejaVu'+style+'.ttf')),round(size*T))
    d=ImageDraw.Draw(im);l,t,r,b=d.textbbox((0,0),text,font=f);cx,cy=xy(x,y)
    d.text((cx-(l+r)/2 if anchor=='mm' else cx-l,cy-(b+t)/2),text,c,font=f)
def rect(im,x,y,w,h,c,r=0):
    ImageDraw.Draw(im).rounded_rectangle([xy(x-w/2,y+h/2),xy(x+w/2,y-h/2)],radius=r*T,fill=c)
def line(im,pts,c,w):ImageDraw.Draw(im).line([xy(x,y) for x,y in pts],fill=c,width=round(w*T),joint='curve')
def logo(im,x,y,s,c):
    for i in range(3):
        h=[.55,1,.72][i]*s;rect(im,x+(i-1)*s*.35,y,s*.19,h,c,s*.09)

def art():
    face=sheet(deck);pad=sheet('#162128');glass=sheet('#152327');back=sheet('#384d59')
    label(face,0,49.5,'M E S H D E C K',3.65,chalk)
    label(face,0,44.95,'O F F   G R I D     /     M D  -  5 5',1.65,'#a3c3c6','SansMono-Bold')
    logo(face,-19,49.6,3.25,amber)
    for i in range(3):rect(face,17.8+i*1.22,49.6,.6,1.3+.9*i,'#98b7b8',.24)
    label(face,-16.4,6,'LINK',2.16,chalk,'SansMono-Bold');label(face,2.0,6,'L O R A   /   G N S S',1.57,'#b3c9c7','SansMono-Bold')
    for i in range(5):
        a=27-i*3
        line(face,[(a-.9,4.05),(a+.9,7.95)],amber if i>2 else '#243d47',2.05)
    for i in range(3):rect(face,0,-53.9+3.4*i,30,2.1,'#1d3843',.75)
    label(face,23.8,-54.6,'55',2.55,amber,'SansMono-Bold')
    for i,j,txt,x,y,w in keys(p):
        k={'SH':'↑','DEL':'⌫','SPACE':'SPACE','OK':'OK'}.get(txt,txt)
        hi=txt in ['OK','FN'];fn=txt in ['SH','DEL','123','ALT',',','.']
        col=amber if hi else ('#41545f' if fn else '#23303a')
        rect(pad,x,y,w+.14,p['key_h']+.12,col,1.37)
        h=3.15 if len(k)==1 else (1.8 if len(k)>2 else 2.2)
        label(pad,x,y-(.77 if i==0 else 0),k,h,dark if hi else chalk)
        if i==0:label(pad,x,y+2.15,str((j+1)%10),1.48,amber,'SansMono-Bold')
        if txt in ('F','J'):rect(pad,x,y-2.72,1.75,.28,'#abbdbc',.1)
    rect(glass,0,26,54.6,25.7,'#47504b',1.15);rect(glass,0,26,52.4,24.5,paper,.52)
    rect(glass,0,35.32,52.4,5.62,ink,.33)
    for i in range(4):rect(glass,-23.55+i*1.07,34.1+i*.38,.76,.77+i*.76,paper)
    label(glass,-9.75,35.41,'MESH  /  04',2.52,paper,'SansMono-Bold')
    label(glass,12.4,35.41,'09:41',2.5,paper,'SansMono-Bold');rect(glass,21.2,35.4,5.6,2.75,paper,.33);rect(glass,21.2,35.4,4.94,2.1,ink,.18);rect(glass,20.8,35.4,3.55,1.53,paper);rect(glass,24.28,35.4,.46,1.2,paper)
    label(glass,-23.1,28.17,'RIDGE  07',4.04,ink,'Sans-Bold','lm');label(glass,13.6,28.1,'2 HOPS',2.29,ink,'SansMono-Bold')
    label(glass,-23.1,22.65,'Trail clear. See you at camp.',2.78,ink,'Sans','lm');line(glass,[(-23,19.64),(23,19.64)],ink,.24)
    label(glass,-16.8,16.6,'REPLY',2.53,ink,'SansMono-Bold');label(glass,0,16.6,'MAP',2.53,ink,'SansMono-Bold');label(glass,17.8,16.6,'NEXT',2.53,ink,'SansMono-Bold')
    line(glass,[(-8.5,15.23),(-8.5,18)],ink,.24);line(glass,[(8.5,15.23),(8.5,18)],ink,.24)
    # Viewed through the rear, screen right is minus CAD X.
    label(back,6,31,'+',4.2,'#b2c4c6');label(back,6,-23,'−',4.2,'#b2c4c6');label(back,6,7,'1 × 18650',2.78,chalk,'SansMono-Bold');label(back,6,2,'3.6 V   /   1S',1.9,'#a7bfc1','SansMono-Bold')
    rect(back,6,17,6.6,10.2,'#b2c4c6',.7);rect(back,6,17,5.6,9.2,'#384d59',.4);rect(back,6,22.65,2.9,.78,'#b2c4c6');
    for i in range(3):rect(back,6,14+2.95*i,4.25,2.15,amber,.25)
    label(back,6,-29,'RELEASE',1.78,amber,'SansMono-Bold')
    sos=sheet('#ff5125');usb=sheet('#faba32')
    label(sos,32,11.5,'SOS',2.75,'#491b1b')
    label(usb,-18,11.5,'USB-C',2.6,'#362716','SansMono-Bold')
    return {'sos':sos,'usb_boot':usb,'fascia':face,'keymat':pad,'lens':glass,'hatch':back.transpose(Image.Transpose.FLIP_LEFT_RIGHT)}
tex=art()
for name,im in tex.items():
    if not draft:im.save(out/'reference'/('art_'+name+'.png'))
colors={'chassis':'#283946','fascia':deck,'lens':'#172127','keymat':dark,'lightpipe':'#c9f749','sos':'#ff5026','usb_boot':'#f8ac28','hatch':'#384d59','gps_radome':'#1c2d37'}
geo={};glb=tr.Scene()
for name,raw in sc.geometry.items():
    m=raw.copy();m.apply_transform(tr.transformations.rotation_matrix(np.pi/2,[1,0,0]));geo[name]=m
    m=raw.copy();args={};uv=None
    if name in tex:
        if name in ('sos','usb_boot'):uv=np.c_[.5-m.vertices[:,2]/70,.5+m.vertices[:,1]/120]
        else:uv=np.c_[.5+m.vertices[:,0]/70,.5-m.vertices[:,2]/120]
        args={'baseColorTexture':tex[name],'baseColorFactor':[255]*4}
    else:args={'baseColorFactor':[*rgb(colors[name]),255]}
    m.visual=tr.visual.TextureVisuals(uv=uv,material=tr.visual.material.PBRMaterial(name=name,roughnessFactor=.34 if name=='lens' else .66,metallicFactor=.03,**args))
    glb.add_geometry(m,geom_name=name,node_name=name)
if not draft:glb.export(out/'renders/marked.glb')

def add(name,part,color):
    vv,ff=part.val().tessellate(.02,.14);geo[name]=tr.Trimesh([v.toTuple() for v in vv],ff);colors[name]=color
for i,(x,y) in enumerate(bosses(p)):
    bolt=bore(5.2,22.05,22.9,x,y).edges('>Z').fillet(.18)
    bolt=bolt.cut(cq.Workplane('XY').polygon(6,2.35).extrude(1).translate((x,y,22.32)))
    add('bolt'+str(i),bolt,'#94a3a7')
    add('insert'+str(i),bore(3.7,14.9,19.9,x,y).cut(bore(2.55,14,21,x,y)),'#dfaf62')
add('switch',right(slab(3.6,3.2,28.9,33.85,14.8,11.5,.5).edges('>Z').fillet(.28)),'#ffbf3b')
add('blank',slab(57.4,103.4,19.9,20.7,r=2),'#1b2b2c')
add('barrel',north(bore(6.15,52,62,-13,-11).cut(bore(4.4,59,63,-13,-11))),'#d8a556')
add('core',north(bore(4.3,59,60.8,-13,-11).cut(bore(1.35,58,62,-13,-11))),'#f7ecdb')
add('nut',north(cq.Workplane('XY').polygon(6,9.4).extrude(1.8).translate((-13,-11,54.3)).cut(bore(6.2,54,57,-13,-11))),'#c89a54')
for i in range(7):add('thread'+str(i),north(bore(6.32,56.45+.72*i,56.81+.72*i,-13,-11).cut(bore(6,56+.72*i,57+.72*i,-13,-11))),'#eac17d')

@njit
def rast(pix,F,N,idx,D,I,B):
    h,w=D.shape
    for i in range(len(F)):
        a,b,c=F[i];x,y,z=pix[a];x1,y1,z1=pix[b];x2,y2,z2=pix[c];u=x1-x;v=y1-y;t=x2-x;f=y2-y;den=u*f-v*t
        if den>=-1e-9:continue
        for j in range(max(0,math.ceil(min(y,y1,y2))),min(h,1+math.floor(max(y,y1,y2)))):
            for k in range(max(0,math.ceil(min(x,x1,x2))),min(w,1+math.floor(max(x,x1,x2)))):
                r=((k-x)*f-(j-y)*t)/den;s=((j-y)*u-(k-x)*v)/den
                if r<-.00001 or s<-.00001 or r+s>1.00001:continue
                depth=z+r*(z1-z)+s*(z2-z)
                if depth>D[j,k]:
                    D[j,k]=depth;I[j,k]=idx;B[j,k]=N[i]

@njit
def lighting(D,I,B,base,scale):
    h,w=D.shape
    for y in range(h):
        for x in range(w):
            k=I[y,x]
            if k<0:continue
            nx,ny,nz=B[y,x];z=D[y,x];amb=0.
            for i in range(24):
                a=i*2.39996;d=(.28+((i+.5)/24)**2*5)*scale;dx=round(math.cos(a)*d);dy=round(math.sin(a)*d)
                if x+dx>=w or x+dx<0 or y+dy>=h or y+dy<0:continue
                dz=(D[y+dy,x+dx]-z)*scale
                if dz< -6*scale:continue
                length=math.sqrt(dx*dx+dy*dy+dz*dz)+1e-5
                amb+=max(0.,(nx*dx-ny*dy+nz*dz)/length-.035)/(1.+length/(5.*scale))
            ao=max(.27,1-1.48*amb/24)
            key=max(0.,-.53*nx+.64*ny+.55*nz);fill=max(0.,.91*nx-.05*ny+.40*nz)
            rim=max(0.,.42*nx+.83*ny-.35*nz);q=max(0.,-.303*nx+.359*ny+.882*nz)
            spec=24*q**24+24*rim**8+17*fill**11+15*(1-max(0.,nz))**3
            gain=(.54+.62*key+.24*fill+.21*rim+.09*ny)*ao
            for j in range(3):
                val=base[y,x,j]*gain+spec*ao
                if val>237:val=237+18*(1-math.exp(-(val-237)/24))
                base[y,x,j]=max(0,val)

def unit(q):return np.array(q)/np.linalg.norm(q)
def render(path,cam,roll,mode='front',size=(3200,2400),margin=.86):
    w,h=size
    if draft:w//=2;h//=2
    n=unit(cam);r=unit(np.cross([0,1,0],n));u=np.cross(n,r);a=np.radians(roll)
    mat=np.array([r*np.cos(a)+u*np.sin(a),u*np.cos(a)-r*np.sin(a),n]);items={}
    for name,m in geo.items():
        if mode=='inside' and (name in ('fascia','keymat','lens','lightpipe','blank') or name.startswith('bolt')):continue
        if mode=='rear' and name=='blank':continue
        items[name]=m
    bounds=np.vstack([m.vertices@mat.T for m in items.values()]);mid=(bounds.max(0)+bounds.min(0))/2;scale=margin*min(w/np.ptp(bounds[:,0]),h/np.ptp(bounds[:,1]));wh=np.array([w/2,h*.486,0]);s=np.array([scale,-scale,1]);del bounds
    d=np.full((h,w),-1000,dtype='f');idx=np.full((h,w),-1,dtype=np.int16);norm=np.zeros((h,w,3),'f');base=np.zeros((h,w,3),'f')
    for i,(name,m) in enumerate(items.items()):
        rast((m.vertices@mat.T-mid)*s+wh,m.faces,(m.face_normals@mat.T).astype('f'),i,d,idx,norm)
    for i,(name,m) in enumerate(items.items()):
        arr=np.array(tex[name]) if name in tex else None
        for row in range(0,h,200):
            yy,xx=np.nonzero(idx[row:row+200]==i);yy+=row
            if not len(xx):continue
            col=np.tile(np.array(rgb(colors[name]),'f'),(len(yy),1));loc=(np.c_[(xx-wh[0])/scale,(wh[1]-yy)/scale,d[yy,xx]]+mid)@mat
            x,y,z=loc.T
            if arr is not None:
                if name in ('sos','usb_boot'):
                    sel=x>33.53;u,v=y,z
                else:
                    sel=z>({'keymat':21.48,'fascia':22.12,'lens':22.38,'hatch':0}[name]) if name!='hatch' else z<.32
                    u,v=x,y
                col[sel]=arr[np.clip(np.rint((60-v[sel])*T).astype(int),0,120*T-1),np.clip(np.rint((35+u[sel])*T).astype(int),0,70*T-1)]
                if name=='lens':col+=np.maximum(0,(x+1.2*y-39)*.52)[:,None]
            if name=='chassis':
                col[(z>=18.49)&(z<=19.51)]*=.59
                col[(abs(x)>33.2)&(abs(x)<33.4)&(abs(y)<44)]*=.59
                if mode=='rear':col[(z>.48)&(z<.52)&(abs(x-18)<8)&(abs(y)<24)]=[28,42,48]
            if name.startswith('bolt'):col[z<22.35]*=.26
            if name=='lightpipe':col*=1.13
            base[yy,xx]=col
    lighting(d,idx,norm,base,scale);del norm
    mask=Image.fromarray((idx>=0).astype('uint8')*255);del idx,d
    back=Image.new('RGB',(w,h));rng=np.random.default_rng(55)
    for row in range(0,h,256):
        yy,xx=np.ogrid[row:min(row+256,h),:w];g=1-(.56*xx/w+.44*yy/h)
        bg=np.array([193,207,211])+g[:,:,None]*[53,40,32];back.paste(Image.fromarray(bg.astype('uint8')),(0,row))
    for k,dist,blur in [(.19,(3,6),6),(.17,(1.8,3.2),2.8),(.22,(.7,1.3),1.15)]:
        sh=Image.new('L',(w,h));sh.paste(mask,tuple(round(f*scale) for f in dist));sh=sh.filter(ImageFilter.GaussianBlur(float(blur*scale))).point(lambda t:t*k);back.paste((14,30,42),(0,0,w,h),sh)
    base+=rng.normal(0,1.25,(h,w,1)).astype('f');back.paste(Image.fromarray(base.clip(0,255).astype('uint8')),mask=mask)
    if not draft:back=back.resize((w*3//4,h*3//4),Image.Resampling.LANCZOS)
    back.save(path);print(path,back.size,flush=True)
render(out/'thumbnail.png',[.53,.27,1],32,margin=.85)
render(out/'renders/rear.png',[.63,.48,-1],-24,'rear',(2304,1920))
render(out/'renders/interior.png',[-.55,-.36,1],27,'inside',(2304,1920))
render(out/'renders/front.png',[0,0,1],0,'front',(1840,2880),.9)
