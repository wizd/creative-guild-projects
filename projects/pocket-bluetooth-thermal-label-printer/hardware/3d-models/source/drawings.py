# MIT · Copyright (c) 2026 Creative Guild Contributors
# Python with Pillow. 1:1 board outline and 9-view QA contact sheet.
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math
root=Path(__file__).resolve().parent.parent;work=root.parent/'work'
font=Path('/usr/share/fonts/truetype/liberation');ink='#12333e';accent='#008879';muted='#506974';orange='#ed653d'
def t(x,y,s,sz,c=ink,weight='Bold',anchor='la'):
 f=ImageFont.truetype(str(font/('LiberationSans-'+weight+'.ttf')),sz);d.text((x,y),s,font=f,fill=c,anchor=anchor)
def line(points,color=ink,w=3):d.line(points,color,width=w)
# DXF R12 edges. Coordinates in mm, right-handed, board centre is (0,0).
items=[]
def rec(*flat):items.extend(map(str,flat))
rec(0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1009',9,'$MEASUREMENT',70,1,0,'ENDSEC',0,'SECTION',2,'ENTITIES')
for name,w,h,cy,r in [('BOARD',92,68,0,4.3),('WINDOW',65,29,12,3)]:
 for i in [-1,1]:
  rec(0,'LINE',8,name,10,-w/2+r,20,cy+i*h/2,11,w/2-r,21,cy+i*h/2,0,'LINE',8,name,10,i*w/2,20,cy-h/2+r,11,i*w/2,21,cy+h/2-r)
 for j,(dx,dy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):rec(0,'ARC',8,name,10,dx*(w/2-r),20,cy+dy*(h/2-r),40,r,50,j*90,51,(j+1)*90)
for x in [-42,42]:
 for y in [-30,30]:rec(0,'CIRCLE',8,'NPTH',10,x,20,y,40,1.45)
rec(0,'ENDSEC',0,'EOF');(root/'PCB_outline_mm.dxf').write_text('\n'.join(items)+'\n')
# A4 254 dpi = 10 px/mm
im=Image.new('RGB',(2100,2970),'white');d=ImageDraw.Draw(im)
t(142,120,'LabelSnap BT',87);t(1960,144,'086   /   MECHANICAL   01',38,accent,anchor='ra');line([(142,257),(1958,257)],ink,5)
t(142,320,'Controller board',60);t(142,408,'TOP VIEW     /     DIMENSIONS IN MM     /     PRINT AT 100%     /     A4',32,muted)
X=1050;Y=1030
d.rounded_rectangle((590,690,1510,1370),43,'#e6f4f1',ink,width=3);d.rounded_rectangle((725,765,1375,1055),30,'white',accent,width=3)
for x in [630,1470]:
 for y in [730,1330]:
  d.ellipse((x-14.5,y-14.5,x+14.5,y+14.5),'white',ink,width=2);line([(x-26,y),(x+26,y)],ink,1);line([(x,y-26),(x,y+26)],ink,1)
def dim(a,b,y,ref,label,flip=False):
 def p(x,y):return (y,x) if flip else (x,y)
 for x in (a,b):line([p(x,ref),p(x,y+(-13 if y<ref else 13))],muted,2);line([p(x-9,y+9),p(x+9,y-9)],ink,3)
 line([p(a,y),p(b,y)],ink,2);mi=(a+b)/2;px,py=p(mi,y);d.rectangle((px-37,py-21,px+37,py+21),'white');t(px,py,label,33,ink,anchor='mm')
dim(590,1510,538,683,'92');dim(630,1470,622,718,'84');dim(690,1370,397,582,'68',True);dim(730,1330,497,613,'60',True)
t(1050,886,'65 × 29    R3',44,accent,anchor='mm');t(1050,955,'ROLL CLEARANCE',27,muted,anchor='mm');t(1050,1206,'FRONT   /   -Y',28,anchor='mm')
line([(1470,1330),(1574,1434),(1805,1434)],ink,2);t(1580,1383,'4 × Ø2.90',35);t(1050,1490,'1 : 1',32,accent,anchor='mm');line([(142,1585),(1958,1585)],ink,4)
t(142,1660,'Critical interfaces',53)
for j,(name,spec) in enumerate([('Origin','Board centre, X right, +Y toward hinge. Z from outside of base.'),('Profile','92 × 68, R4.3 corners. Thickness 1.2. Lower face Z4.40.'),('Mounts','X ±42, Y ±30. Four unplated holes. M2.5 tapped bosses.'),('Window','Centre (0, +12), through cut. Keep copper and parts clear.'),('Stock','Ø40 × 58 max. Axis parallel to X, Y12 / Z22.'),('Cell','18650 along X. Centre Y-23 / Z16. Insulate both ends.'),('Prototype','Verify module revision and tolerances before board fabrication.')]):
 y=1785+98*j;line([(142,y-28),(1958,y-28)],'#ccdade',2);t(142,y,name,34);t(560,y,spec,34,ink,'Regular')
line([(142,2630),(642,2630)],ink,4)
for i in range(6):line([(142+i*100,2610),(142+i*100,2650)],ink,4)
t(142,2683,'CHECK  50 mm',29,accent);t(1958,2641,'MECHANICAL OUTLINE ONLY    /    NO COPPER',31,muted,anchor='ra');line([(142,2780),(1958,2780)],ink,3);t(142,2810,'CREATIVE GUILD    /    BATCH 03',29);t(1958,2810,'REV A   •   MIT   •   2026',29,anchor='ra')
im.save(root/'PCB_template_A4.pdf',resolution=254,quality=100,subsampling=0);im.thumbnail((920,1300));im.save(work/'template.png')
if (work/'random.png').exists():
 im=Image.new('RGB',(1580,1530),'#101e25');d=ImageDraw.Draw(im);t(56,43,'LabelSnap BT',55,'#f8f6ef');t(1521,64,'ASSEMBLY REVIEW    /    086',25,'#81e5ca',anchor='ra');line([(56,130),(1524,130)],'#57727a',2)
 for j,(view,title) in enumerate([('top','Top'),('front','Feed slot'),('right','Release + USB-C'),('back','Hinge'),('bottom','Base'),('three_quarter','Closed'),('right','90° travel'),('front','Platen'),('three_quarter','Roll bay')]):
  p=Image.open(work/(('material' if j<6 else 'random')+'_'+view+'.png')).convert('RGB');p=p.crop(p.point(lambda x:255 if x>9 else 0).getbbox());p.thumbnail((438,342),Image.Resampling.LANCZOS);x=54+496*(j%3);y=164+440*(j//3);d.rounded_rectangle([x,y,x+474,y+415],radius=16,fill='black');im.paste(p,(x+237-p.width//2,y+178-p.height//2));t(x+25,y+362,str(j+1).zfill(2),25,'#75e0c3');t(x+80,y+360,title,27,'#ffffff')
 t(56,1484,'01–06    MATERIAL  /  NO PRINT GRAPHICS                         07–09    PART COLOURS  /  OPEN',21,'#cbdde0');im.save(root/'renders/qa_sheet.png')
