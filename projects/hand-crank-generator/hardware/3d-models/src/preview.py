"""cadpython src/preview.py BUILD OUTPUT. Reference hardware for the default frame only.
The STL / STEP print set stays free of purchased items. GLB export uses metres.
"""
from pathlib import Path
import json, sys, math as m
import numpy as np, trimesh as tm
from model import cy,cz,cx,box,XY
root,out=map(Path,sys.argv[1:3]); p=json.loads((root/'params.json').read_text()); parts=json.loads((root/'result.json').read_text())['parts']
rot=tm.transformations.rotation_matrix; up=rot(-m.pi/2,[1,0,0]); ref=tm.load(root/'assembly.glb'); geos={}; colors={}; groups={}
for n,mesh in ref.geometry.items():
    geos[n]=mesh.copy().apply_transform(np.linalg.inv(up)); colors[n]=parts[n]['color']; groups[n]=n
steel='#A1B1BE'; silver='#CFDCE2'; brass='#EEAA49'; grey='#34455B'; red='#F44635'; black='#222938'; blue='#4078B8'; dark='#526675'
L=p['module']*(p['driver']+p['driven'])/2; h=p['height']; b=p['inside']/2+p['side_t']; y=p['crank_face']; v=y-p['lever_t']; top=p['top']; e=p['console']; start=(-L,0,h); angle=round(p['angle']*p['driver']/360)*360/p['driver']; phi=m.radians(angle); cc=m.cos(phi); ss=m.sin(phi)
def add(n,obj,c,group):
    if isinstance(obj,tm.Trimesh): mesh=obj
    else:
        vs,fs=obj.val().tessellate(.02,.13);mesh=tm.Trimesh([x.toTuple() for x in vs],fs)
    n='ref_'+n;geos[n]=mesh;colors[n]=c;groups[n]=group

def wire(n,points,r,c,group):
    from scipy.interpolate import make_interp_spline
    arr=np.array(points); t=np.linspace(0,1,len(arr)); path=make_interp_spline(t,arr,k=min(2,len(arr)-1))(np.linspace(0,1,55)); V=[];F=[]; N=12
    prev=np.array([1.,0,0]);
    for j,(a,d) in enumerate(zip(path,np.gradient(path,axis=0))):
        d=d/np.linalg.norm(d); v=np.cross(d,prev); v=v/np.linalg.norm(v); prev=np.cross(v,d)
        for k in range(N):
            th=k*2*m.pi/N; V.append(a+r*(prev*m.cos(th)+v*m.sin(th)))
            if j:
                i=j*N+k; l=j*N+(k+1)%N; F.extend([[i-N,l-N,i],[i,l-N,l]])
    for k in range(1,N-1): F.extend([[0,k+1,k],[-N,k-N,k+1-N]])
    mesh=tm.Trimesh(V,F);mesh.fix_normals();add(n,mesh,c,group)

def sy(n,x,z,base,sign,length,group,r=2.85,t=1.8,washer=0,metal=steel):
    def axial(a,d,R): return cy(x,z,*sorted((base+sign*a,base+sign*d)),R)
    start=.65 if washer else 0
    if washer:add(n+'_washer',axial(0,start,washer).cut(axial(-1,1,1.65)),dark,group)
    head=axial(start,start+t,r).edges().fillet(.38).cut(XY('XZ',origin=(x,base+sign*(start+t+.1),z)).polygon(6,2.8).extrude(sign*1.1))
    add(n,head.union(axial(-length+start,start+.1,1.49)),metal,group)

def sz(n,x,y,base,sign,length,group):
    head=cz(x,y,*sorted((base,base+sign*1.9)),2.85).edges().fillet(.38)
    head=head.cut(XY('XY',origin=(x,y,base+sign*2)).polygon(6,2.8).extrude(-sign*1.1))
    add(n,head.union(cz(x,y,*sorted((base+sign*.1,base-sign*length)),1.49)),steel,group)
for sign in [-1,1]:
    yp=sign*(b-p['side_t']/2)
    for i,x in enumerate(p['feet']): sz('foot%d_%d'%(sign,i),x,yp,p['cb_h'],-1,10,'plinth')
    for i,x in enumerate((e-p['deck_fix'],e+p['deck_fix'])): sz('deck%d_%d'%(sign,i),x,yp,top+p['deck_h'],1,10,'deck')
    for i,(x,z) in enumerate(p['ties']): sy('tie%d_%d'%(sign,i),x,z,b*sign,sign,12,'front' if sign<0 else 'rear')
    sy('ear%d'%sign,L,h+sign*p['ear'],b+p['cage_len'],1,12,'socket')
sy('idler',0,h,-b+p['idler_depth'],-1,10,'front',washer=5)
sy('input',-L,h,y+p['head_depth'],-1,10,'crank',washer=6)
for d,n in [(p['hinge'],'hinge'),(p['hinge']+p['lock'],'lock'),(p['reach'],'handle')]:
    z=h-d*ss; x=-L+d*cc; base=v if n!='handle' else v-p['grip_len']-2*p['shaft_gap']-p['flange']
    sy(n,x,z,base,-1,40 if n=='handle' else 16,'grip_pin' if n=='handle' else 'lever',metal=silver if n!='lock' else brass)
add('set',cx(b+p['cage_len']/2,h,L+12.2,L+18.2,1.48).union(cx(b+p['cage_len']/2,h,L+18.1,L+19.9,2.7)),steel,'socket')
# LED rim below the deck, nut and washer terminals. Wire paths are illustrative.
z=top+p['deck_h'];add('LED_flange',cz(e,0,top-1,top,2.98),'#AF1525','deck');add('LED_red',cz(e,0,top,z+2,2.48).union(XY('XY',origin=(e,0,z+2)).sphere(2.48)),'#FF202A','deck')
for i,sign in enumerate((-1,1)):
    x=e+sign*p['terminal']; metal=brass if i==0 else dark; c=red if i==0 else black
    add('terminal%d'%i,cz(x,0,top-3,z+9,1.5).union(cz(x,0,top-2,top,2.85)),metal,'deck')
    for j,Z in enumerate([z,z+5]):
        add('nut%d_%d'%(i,j),XY('XY',origin=(x,0,Z)).polygon(6,6.35).extrude(2.4).cut(cz(x,0,Z-1,Z+3,1.5)),metal,'deck')
    add('lug%d'%i,cz(x,0,z+2.4,z+2.95,3.5).cut(cz(x,0,z+2,z+3.5,1.5)),silver,'deck')
    wire('lead%d'%i,[(e+sign*1.27,0,top-1),(e+sign*1.27,0,top-6),(x,0,top-6),(x,0,top-2)],.3,steel,'deck')
    if i==0: add('resistor',cx(0,top-6,e-12,e-5,1.15),blue,'deck')

def export(filename):
    scene=tm.Scene()
    for name,obj in geos.items():
        q=obj.copy(); q.apply_transform(up);q.apply_scale(.001);col=colors[name]; rgba=list(bytes.fromhex(col[1:]))+[119 if name in ('front','rear') else 255]
        q.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=name,baseColorFactor=rgba,alphaMode='BLEND' if rgba[-1]<255 else 'OPAQUE',doubleSided=True,metallicFactor=.45 if col in (steel,silver,brass) else .02,roughnessFactor=.32 if name in ('front','rear') else .48))
        scene.add_geometry(q,geom_name=name,node_name=name)
    scene.export(out/filename);print(filename,len(geos),scene.extents*1000)

def motor(flat):
    r=p['flat_motor_d']/2 if flat else p['motor_d']/2; d=25 if flat else 12.4; y0=p['motor_y']; y1=y0+d
    def can(ya,yb,rad):
        s=cy(L,h,ya,yb,rad)
        if flat: s=s.intersect(box(L,y1/2,h,2*r+2,y1+8,p['flat_motor_h']))
        return s
    add('can',can(y0,y1-2,r),silver,'motor');add('endcap',can(y1-2,y1,r-.1),grey,'motor')
    add('shaft',cy(L,h,y0-9,y0,.975),steel,'motor'); add('boss',cy(L,h,y0-2,y0,3.2),brass,'motor');add('back_bush',cy(L,h,y1,y1+1.5,3.6),steel,'motor')
    for i,sign in enumerate((-1,1)):
        x=e+sign*p['terminal']; xx=L+sign*6.2; col=red if i==0 else black
        add('tab%d'%i,box(xx,y1+1.7,h,1.9,3.4,1.2),brass,'motor')
        wire('cable%d'%i,[(xx,y1+3,h),(xx+sign*5,y1+6,h+4),(xx+sign*8,31,h+24),(x+sign*3,24,h+52),(x,23,top+5),(x,15,z+3.7),(x,1.9,z+3.7)],.77,col,'wiring')
motor(True);export('assembly.glb')
for name in list(geos):
    if groups[name] in ('motor','wiring','liner_130'):del geos[name]
motor(False);export('RF300.glb')
(out/'checks'/'groups.json').write_text(json.dumps(groups,indent=2))
