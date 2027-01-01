"""MagVent Pro · nominal vent assembly sections cut from the delivered GLB. MIT."""
from pathlib import Path
import sys,numpy as np,trimesh as tm,json
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]);sc=tm.load_scene(root/'assembly.glb');p=json.loads((root/'src/params.json' if (root/'src/params.json').exists() else root/'params.json').read_text())
# Draw in local coordinates. Orthogonal cuts through the axis expose flats and crests separately.
meshes=[q.copy().apply_transform(tm.transformations.rotation_matrix(np.pi,[1,0,0])) for q in sc.geometry.values()][:7]
colors=['#435c71','#5d7389','#f8a24c','#314658','#ed752b','#a8beca','#66899c']
ink='#1f3445';w=2400;img=Image.new('RGB',(w,1740),'#edf1f3');pen=ImageDraw.Draw(img)
def text(x,y,s,size=34,bold=False,fill=ink):
    font=ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
    pen.text((x,y),s,font=font,fill=fill,anchor='lm')
text(86,76,'MAGVENT  PRO     /     96',43,True);text(1520,76,'VENT ASSEMBLY      •      AXIAL CUTS',34,True)
for k in (0,1):
    top=152+k*733;bottom=top+699
    pen.rounded_rectangle((62,top,w-62,bottom),radius=22,fill='white')
    title=['A     /     HOOK  &  LOUVER','B     /     SCREW  &  THUMBWHEEL'][k]
    text(104,top+55,title,33,True);text(1030,top+55,['Centre plane    X = 0','Centre plane    Z = 0'][k],28)
    scale=12 if k==0 else 15.6
    cx=402 if k==0 else 445;cy=top+386
    box=(85,top+92,1570,bottom-12)
    def point(z,r):return (round(cx+scale*z),round(cy+scale*r))
    tmp=Image.new('RGB',img.size,'white');draw=ImageDraw.Draw(tmp)
    for m,col in zip(meshes,colors):
        cut=m.section(plane_normal=np.eye(3)[k],plane_origin=np.eye(3)[k]*.001)
        if cut is None:continue
        loops=[[point(j[2],j[1-k]) for j in seg] for seg in cut.discrete]
        def area(seq):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(seq,seq[1:])))*.5
        for pts in sorted(loops,key=area,reverse=True):draw.polygon(pts,fill=col,outline=ink,width=2)
    for sign in [-1,1]:
        r=(p['seal_id']+p['seal_cs'])/2;rs=p['seal_cs']/2;z=((p['ball_d']/2+rs)**2-r**2)**.5
        draw.ellipse([point(z-rs,sign*r-rs),point(z+rs,sign*r+rs)],fill='#10212d')
    if k==0:
        g=p['guide_t']+p['guide_start'];u=g+p['pad'];length=p['min_depth']+p['extension']
        draw.rectangle([point(g,3.7),point(u,7.7)],fill=ink)
        draw.rounded_rectangle([point(u,2.9),point(u+length-.2,5.3)],radius=7,fill='#52ad9b')
        draw.line([point(u,8),point(u,16)],fill=ink,width=2);draw.line([point(u+length,9),point(u+length,16)],fill=ink,width=2)
        draw.line([point(u,15),point(u+length,15)],fill=ink,width=2)
        for b in [u,u+length]:draw.ellipse([point(b-.4,14.6),point(b+.4,15.4)],fill=ink)
    for x in range(111,1540,33):draw.line((x,cy,x+19,cy),width=2,fill='#889caa')
    img.paste(tmp.crop(box),box)
    if k==0:text(*point(u+length/2-4.3,18),f'{length:g} mm',27,True)
    lines=[['01   Vented head','03   Lock collar','04   Ball and yoke','07   Wing plate','       Silicone O-ring','       Louver sample'],['05   Captive dial','06   Flat-sided hook','       Single-start RH','       3 mm per turn','       12 mm travel','       14–26 mm reach']][k]
    keys=[[0,2,3,6,7,8],[4,5,-1,-1,-1,-1]][k]
    for i,(s,j) in enumerate(zip(lines,keys)):
        y=top+150+i*81
        if j>=0:pen.rounded_rectangle((1630,y-15,1662,y+17),6,fill=(colors+['#10212d','#52ad9b'])[j])
        text(1690,y,s,32,i<2)
text(82,1666,'Nominal geometry  /  Fasteners omitted  /  Section B crosses both helical drive surfaces.',31)
img.save(root/'renders/section.png')
