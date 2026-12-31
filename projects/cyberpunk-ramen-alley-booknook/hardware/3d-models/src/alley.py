# 36 / layer E, terminal perspective. Sections grow towards the viewer.
E=use(B('ink',3.8,111.2,178.3,181.3,6,218.5))
# night skyline, rising disk and upper buildings
disc('paper',58,176.9,178.6,164,21,72)
for z in [152,157,162]:B('red',39,77,176.45,177.35,z,z+1.2)
for i,h in enumerate([176,196,144,128,114,126,154,192,169]):
 x=7+11.3*i;Y=175.3-.14*(i%3);B(['slate','navy','jade'][i%3],x,x+10.9,Y,178.55,8,h)
 B('ink',x+2,x+9,Y+.3,178.45,h-.6,h+3);B('brass',x+3,x+4,Y+1,178.51,h+2.5,h+11)
 for j in range(0,8):
  z=h-6-8*j
  if z<102:continue
  for t in range(2):
   if random.random()<.32:continue
   B(random.choice(['ice','amber','gold','cold','navy']),x+1.4+4.6*t,x+4.7+4.6*t,Y-.7,Y+.4,z,z+2.5)
flush(E)
for i in range(4):
 r=[11,18,25,32][i];z=[39,47,55,63][i];y=172-3*i;col=['jade','navy','slate','tea'][i];neon=['hot','ice','amber','cold'][i]
 arc(col,60,z,r,5,y,178.65,1,0,pi,44);arc(neon,60,z,r,1.2,y-.8,y+.4,1,0,pi,44)
 for x in [60-r,60+r]:
  B(col,x-2.5,x+2.5,y,178.55,8,z+.08);B(neon,x-.6,x+.6,y-.8,y+.4,9,z+.06)
  for h in [13,28,z-4]:B('brass',x-3.2,x+3.2,y-1.1,y+.6,h,h+2)
for i in range(4):B('slate',43+i*2,77-i*2,158+i*4,178.6,7.65,10+i*2)
for x in [55,59,63]:B('amber',x,x+1.9,174.7,178.6,22,37)
B('red',50,70,174.4,178.6,37.4,41);finish('E_MoonGate','-Y',E,'B',(0,66,8))
# Bar. Front end cap and alley side are both customer-facing.
G=use(B('tea',7,36,28,129,7.4,43,.6));B('cedar',5.5,41,25,131,42,47,.85)
B('brass',6,38,26,130,39.7,42.4,.35);B('ink',6.7,37,27.5,129.6,7.4,11,.3)
for i in range(20):B('wood' if i%3 else 'cedar',35.6,36.9,29+i*5,33.45+i*5,11.4,39.2,.24)
for i in range(6):B('wood' if i%2 else 'cedar',7.8+i*4.7,12+i*4.7,26.9,28.4,11.3,39.3,.2)
for z in [14,35.4]:B('tea',7,36.7,26.3,28.5,z,z+1.75,.2)
B('amber',6.8,39.6,25.7,27.3,40.2,41.4);B('amber',37.6,39,27,129,40.1,41.5)
finish('G_Izakaya',o=G,expl=(-13,-12,1))
for i,y in enumerate([40,74,108]):
 lathe('steel',49,y,[(6.8,7.4),(7.3,8.2),(7,9),(4,10.1),(2,11.3),(2,17),(4.9,17.4),(5.3,18.4),(5.3,19.3),(2,19.7),(2,29),(5,30),(7.6,30),(8,31),(8,32),(7.6,34.6),(6.9,35)],40,['ink','brass','ink','steel','steel','steel','brass','brass','steel','steel','ink','ink','brass','red','lacquer','lacquer']);finish('H%d_Stool'%(i+1),expl=(7,-24,1))
# Porcelain bowls with soft egg, scallions, nori and two timber chopsticks.
for i,y in enumerate([39,76,111]):
 x=30
 lathe('ivory',x,y,[(3,47),(3.2,48.2),(4.6,48.6),(6.7,51.4),(7.6,54),(7.6,54.9),(6.75,54.9),(6.5,54.05)],48,['blue','ivory','ivory','blue','ivory','blue','ivory'])
 cy('soup',x,y,53.7,54.18,6.42);cy('ivory',x-2.35,y-1.1,53.9,54.95,2.48);cy('gold',x-2.4,y-1.12,54.8,55.42,1.35)
 for a,b in [(1,-3),(2.5,-2),(3.5,.3),(-.8,2),(1,1)]:cy('chive',x+a,y+b,53.94,54.78,.72,12)
 B('jade',x-4.3,x-.6,y+2.9,y+4.1,53.85,58.25,.24)
 for j in range(2):rod('cedar',(x+1.7+j*1.6,y+1.8,53.62),(x+6+j*3.1,y+5.6,68.7),.63,12)
 finish('K%d_Shoyu'%(i+1),parent='G',expl=(-14,-12,13))
lathe('steel',19.5,52.2,[(6.1,47),(7.2,47.7),(7.2,58),(7.7,58.3),(7.7,59.3),(6.8,59.5),(5,60.9),(1.4,61.4),(1.4,63),(2.3,63),(2.3,64.3)],48,['steel','chrome','steel','brass','chrome','steel','chrome','ink','ink','ink'])
for y in [43.2,58.6]:B('ink',16.8,22.2,y,y+2.6,55,57.8,.42)
finish('K4_Stockpot',parent='G',expl=(-14,-12,13))
for i,y in enumerate([61,95]):
 B('tea',25,36,y-3,y+3,47,49,.4)
 for x,h,m in [(28,59,'red'),(33,57,'gold')]:lathe(m,x,y,[(2,48.55),(2, h-3),(1.35,h-1.7),(1.35,h),(.8,h+.5)],20,[m,m,'ink','brass'])
 finish('K%d_Spice'%(i+5),parent='G',expl=(-14,-12,13))
# A one-piece backlit storefront, with pierced gaps between curtain tails
L=use(B('tea',5.5,9,28,131,47.4,111,.45))
for i in range(5):
 y=29+20.2*i;B('amber',8.7,10,y,y+19,52,101)
 for j in range(3):B('wood',9.7,11,y+1+j*6.4,y+2.25+j*6.4,51,101)
 for z in [58,74,90]:B('tea',9.6,11.65,y,y+19,z,z+1.3)
for y in [28,126]:B('wood',8.4,16,y,y+4.5,47.4,109,.4)
B('cedar',8.7,28,27.5,132,99,105,.45);B('tea',5.5,35,26,133,104,111,.6)
for i in range(21):
 y=28.5+i*5.05;rod('jade',(6,y,114.4),(36,y,108.2),2.48,18)
B('brass',33,36.5,25.5,134,103,106,.28)
for i in range(5):
 y=28.3+20.2*i;h=[78,77,75,77,78][i];B('noren',25,27.4,y,y+19.25,h,99.6,.56)
 for z in [h+2,h+4.1]:B('gold',27,27.92,y+.6,y+18.5,z,z+.85)
 arc('ivory',y+9.5,90,5.8,1.1,27.1,28,0,n=32)
 for j in range(3):line('ivory',(y+5.9+j*2.7,87.3),(y+7.8+j*2.7,92.8),1.05,27.13,28.1,0)
finish('L_Noren','X',L,'B',(-74,0,0))
# Lobed lanterns / separate wall mounts are integral to the lantern tops
for i,(x,y,z) in enumerate([(18,17.8,86),(18,146,74),(89,128,96)]):
 prof=[(4.3,z-14),(4.3,z-11.6),(5.4,z-11.6)]
 for j in range(11):
  h=-11+j*2.12;r=8.9-.029*h*h;prof.extend([(r,z+h),(r+.38,z+h+.78),(r,z+h+1.56)])
 prof.extend([(4.3,z+12),(4.3,z+14)])
 cols=['ink','brass']+['red' if j%3==0 else 'paper' for j in range(len(prof)-4)]+['ink']
 lathe('ink',x,y,prof,40,cols);cy('brass',x,y,z+13.6,z+19,1.38)
 B('tea',5.5 if i<2 else x-2,x+2 if i<2 else 99.7,y-2,y+2,z+17,z+20,.4)
 finish('M%d_Chochin'%(i+1),'Z',parent='B' if i<2 else 'Q',expl=(-62 if i<2 else 62,-6,0))
# Can dispenser, front panel faces the viewer
J=use(B('red',79,109.5,36,61,7.4,71,1.15));B('ink',80,108.6,35.1,37,8.4,12.5,.4);B('ivory',80.4,108,34.6,36.9,33,68,.6)
B('cold',81.6,107,33.9,35,61.2,66.8,.29)
for j in range(3):
 z=34.6+j*8.65;B('jade',81.7,106.7,34.1,34.9,z,z+8.2)
 B('cold',81.8,106.6,32.2,34.5,z,z+1.1)
 for i in range(5):
  x=84.5+i*4.8;lathe('steel',x,33.44,[(1.6,z+1.36),(1.8,z+2),(1.8,z+5.65),(1.39,z+6.46),(1.39,z+7.33)],16,['steel',['lacquer','gold','mint','blue','ivory'][(j+i)%5],'steel','red']);cy('ivory',x,33.44,z+2.6,z+3.69,1.89,16)
for i in range(5):B('red',84+i*4,86+i*4,33.48,34.32,62.4,65.6)
B('tea',81.4,107.4,34.8,36.3,14,22,.6);B('ink',82.5,106.2,34.2,35.3,15,20,.4);B('brass',82.2,106.6,33.4,35,20,21.2)
B('ink',98,107.7,34.1,36.6,23,31.6,.65);B('cold',99,106.8,33.8,34.8,27.4,30.6);disc('hot',103,33.6,34.6,25.4,1.26)
for i in range(5):B('brass',82+i*2.6,83.2+i*2.6,35,36.6,24,29)
finish('J_Vend','-Y',J,'A',(20,-12,0))
