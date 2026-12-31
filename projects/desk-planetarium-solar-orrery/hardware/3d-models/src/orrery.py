# Upper works, all bolts are fixed in arm, only bushes rotate
col('03 | Annual bridge');plate=5;layer=4
car=hull(circ(20)+circ(12,102)+circ(6,102,-17)+circ(14,-58));
slot1=strap(-51,-26,5);slot2=strap(25,35,4);slot3=strap(55,71,4)
arm=slab('13_Bridge',car,[circ(12.25),circ(3.125,45),circ(3.125,81),circ(2,102),slot1,slot2,slot3],55,6,'Old',C,bev=.36,top='Lapis')
# Drop weight ends over the calendar. Golden needle lies above the engraved longitude scale.
turn('14_Balance',[(0,38),(9,38),(12.5,40),(12.5,42),(11.8,43),(11.8,49),(13,50),(13,53),(11,55),(0,55)],['Old','Old','Pale','Old','Nut','Old','Pale','Auric','Old','Old'],C,-58,bev=.32)
slab('15_Index',[(-79,0),(-60,-5),(-54,-5),(-54,5),(-60,5)],[],61,2,'Pale',C,bev=.14,rel=[([[[(-76,0),(-63,-1.6),(-63,1.6)]]],.5,'Vermilion')]);pipe('16_Jewel',3.8,0,63,2,'Vermilion',C,-58,bev=.78)
for i,(x,height,p) in enumerate([(45,25,A),(81,32,B)]):
 pipe('17%d_Arbor'%i,3,0,55,height,'Steel',C,x);pipe('18%d_Shoe'%i,5.85,3.25,61,3,'Pale',p);pipe('19%d_Collar'%i,6.35,3.25,69,5,'Old',p)
pipe('20_Earth_shoe',4.7,2,61,3,'Pale',C,102);pipe('21_Bridge_pier',4.4,0,61,9,'Old',C,102,-17)
layer=5;col('04 | Involute train');fix=gear('22_Fixed_72',72,1,0,12.125,64,5,'Auric',None,(8,17,30))
g1=gear('23_Orbit_18',18,1,pi/18,3.25,64,5,'Pale',A);g2=gear('24_Day_24',24,1,0,3.25,64,5,'Auric',B);g3=gear('25_Day_18',18,1,pi/18,1.875,64,5,'Pale',E)
pipe('26_Solar_shoe',14.7,12.25,69,5,'Old',S)
slab('27_Guide_bridge',hull(circ(6,102)+circ(5,102,-17)),[circ(2,102)],70,3,'Lapis',C,bev=.28)
layer=6;sunwheel=gear('28_Solar_36',36,1,pi/36,12.25,74,5,'Old',S);a54=gear('29_Doubler_54',54,1,0,3.25,74,5,'Auric',A,(6,9,21));b18=gear('30_Reverse_18',18,1,pi/18,3.25,74,5,'Pale',B)
pipe('31_Moon_shoe',7.35,5.25,73,8,'Old',L);pipe('32_Reverse_link',6.6,3.25,79,2,'Old',B)
for i,(x,z) in enumerate([(45,80),(81,86.55)]):
 pipe('33%d_Arbor_cap'%i,4.9,0,z,1.8,'Pale',C,x,bev=.36);pipe('34%d_Cabochon'%i,2.2,0,z+1.8,1.3,'Ink',C,x,bev=.45)
layer=7;b21=gear('35_Phase_21',21,1,0,3.25,81,5,'Auric',B);e21=gear('36_Lunar_21',21,1,0,5.25,81,5,'Pale',L);pipe('37_Lunar_neck',7.15,5.25,86,4,'Old',L)
if ah:
 for a,b in [(fix,g1),(a54,sunwheel),(a54,b18),(b21,e21),(g2,g3)]:print('Mesh',ah.check_overlap(a,b,'z',.00499))
# Telescopic centre, stator ends within the hollow neck. Two-colour bands are integral.
turn('38_Solar_drum',[(12.25,79),(16,79),(16,81),(15,82),(14,83),(14,91),(15,92),(15,94),(13.5,95),(13.5,97.35),(12.25,97.35)],['Old','Pale','Auric','Old','Ink','Old','Pale','Old','Auric','Old','Old'],S,bev=.18)
pipe('39_Deck',13.5,3,97.35,2.65,'Auric',S,bev=.32)
col('05 | Tellurium');layer=8
# Curved housing with tangent bore. A straight TPU blank is printed for the flexible drive.
span=(128-tz)/cos(T)-16.34
def guide(name,r,inner,z0,last,m,spindle=False):
 q=Solid();seg=64;zvals=[(0,z0,0),(0,96,0)]+[(-13*(1-cos(T*j/20)),96+13*sin(T*j/20),T*j/20) for j in range(1,21)]+[(ty-last*sin(T),tz+last*cos(T),T)]
 def point(i,R,j):
  y,z,t=zvals[i];a=tau*j/seg;return (R*cos(a),y+R*sin(a)*cos(t),z+R*sin(a)*sin(t))
 prof=[(i,r) for i in range(len(zvals))]+([(i,inner) for i in reversed(range(len(zvals)))] if inner else [(len(zvals)-1,0),(0,0)])
 for (i,rr),(ii,rr2) in zip(prof,prof[1:]+prof[:1]):
  for j in range(seg):q.face([point(i,rr,j),point(i,rr,j+1),point(ii,rr2,j+1),point(ii,rr2,j)],m)
 return q.put(name,C,(102,0,0),.09,not spindle)
guide('41_Crook',5,2,73,span,'Old');drive=guide('42_Flex_INSTALLED',1.75,0,55,span+32.68,'Ink',True);drive['straight_length_mm']=41+T*13+span+32.68
pipe('43_Polar_stop',3.1,1.875,-16.34,.45,'Pale',G,bev=.08)
# Cross-pole globes, print on equatorial flats. UVs are continuous through their common seam.
def globe(num,R,r,parent,ma,Z=0,N=128):
 for sign,suf in [(-1,'S'),(1,'N')]:
  path=[(r,Z)]+[(R*cos(a),Z+sign*R*sin(a)) for a in [acos(r/R)*j/40 for j in range(41)]]
  o=turn(str(num)+suf+'_'+ma,path,ma,parent,n=N);me=o.data
  uv=me.uv_layers.new(name='Chart')
  for poly in me.polygons:
   inds=list(poly.loop_indices);pts=[me.vertices[me.loops[i].vertex_index].co for i in inds];u=[.5+atan2(b,a)/tau for a,b,_ in pts]
   if max(u)-min(u)>.5:u=[a+1 if a<.5 else a for a in u]
   for i,a,pt in zip(inds,u,pts):uv.data[i].uv=(a,.5+asin(max(-1,min(1,(pt.z/M-Z)/R)))/pi)
  o['equator_down']=sign
layer=9;globe(44,16,1.875,G,'World');pipe('45_North',2.65,0,16.34,1.72,'Auric',G,bev=.45)
# Moon hand has a through-bore and a radial slot, star at its tip
layer=8
slab('46_Moon_hand',strap(0,40,7.2,4.45),[circ(5.25),circ(1.625,40),strap(12,32,1.6)],90,3,'Auric',L,bev=.24,top='Pale');
turn('47_Moon_staff',[(0,90),(1.5,90),(1.5,93),(3.85,93),(3.85,94.7),(2.28,96.7),(1.87,117.8),(2.75,119.2),(2.75,121.758),(1.5,121.758),(1.5,134.242),(0,134.242)],['Old','Old','Auric','Pale','Old','Pale','Old','Auric','Old','Old','Pale','Old'],L,40,bev=.095)
moon=axis('Luna',40,0,128,L);layer=9;globe(48,6.45,1.625,moon,'Pearl',N=80);pipe('49_Luna_cap',2,0,6.242,1.1,'Pale',moon,bev=.32)
# Standing annulus with integral flat feet and crown. Frame is printable on its face.
col('06 | Heliostat');plate=6;layer=8
outer=[(x,max(-33,min(34.5,y))) for x,y in circ(35.8,n=240) if -33<y<34.5];outer=hull(outer+rect(0,-32,27,2)+rect(0,33.5,18,2));inner=hull([(x,y) for x,y in circ(32.5,n=240) if -29.5<y<31]+rect(0,-28.5,26,2)+rect(0,30,17,2))
marks=[[circ(.57,*polar(34.12,i*pi/36),n=12)] for i in range(72) if abs(sin(i*pi/36))<.9]
slab('50_Meridian',outer,[inner],-2.25,4.5,'Auric',S,(0,0,133),.15,[(marks,.44,'Ink')],'Pale',Matrix.Rotation(pi/2,3,'X'))['lay_flat']=True
turn('51_Sun_key',[(0,103.5),(7.5,103.5),(6,104.6),(2.5,105.11),(2.5,161.25),(0,161.25)],'Old',S,bev=.11)
layer=9;globe(52,28,2.625,S,'Sun',133,160)
# Gilt enamel lines on actual hemi facets
for o in objs:
 if o.name.startswith('52'):
  me=o.data;me.materials.append(mats['Auric']);me.materials.append(mats['Pale'])
  for f in me.polygons:
   i=f.index//160
   if i in (1,7,20,34,35,36,37,38,39,40):f.material_index=1 if i!=7 else 2
   if 1<i<35 and f.index%10==0:f.material_index=1
pipe('53_Solar_crown',4.2,0,161.25,2.75,'Auric',S,bev=.46)
turn('54_Finial',[(0,167.5),(6,167.5),(6,169.4),(3.5,170.4),(2.5,172),(3.65,174),(3.3,176),(0,181)],['Old','Auric','Old','Pale','Auric','Old','Pale','Old'],S,bev=.21)
sc.frame_set(1);bpy.context.view_layer.update()
if ah:print('Transforms',ah.audit_transforms())
bpy.ops.wm.save_as_mainfile(filepath=str(W/'02_orrery.blend'))
