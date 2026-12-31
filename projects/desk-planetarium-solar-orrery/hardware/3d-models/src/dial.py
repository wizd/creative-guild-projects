# Hand-built single weight alphabet, coordinates in a 5 by 7 em.
letters={
'A':'00 17 47 50 40 34 14 10|25 26 36 35',
'B':'00 07 47 56 54 44 53 51 40|14 16 36 45 34|11 13 33 42 31',
'C':'10 01 06 17 47 56 55 45 36 26 15 12 21 31 42 52 51 40',
'D':'00 07 37 55 52 30|11 16 36 45 42 31',
'E':'00 07 57 56 16 14 44 43 13 11 51 50',
'F':'00 07 57 56 16 14 44 43 13 10',
'G':'10 01 06 17 47 56 55 45 36 26 15 12 21 41 43 33 34 54 50',
'J':'01 02 12 21 31 42 46 26 27 57 51 40 10',
'L':'00 07 17 11 51 50',
'M':'00 07 17 25 47 57 50 40 45 23 15 10',
'N':'00 07 17 42 47 57 50 40 15 10',
'O':'10 01 06 17 47 56 51 40|21 12 15 26 36 45 42 31',
'P':'00 07 47 56 54 43 13 10|14 16 36 45 34',
'R':'00 07 47 56 54 43 33 50 40 23 13 10|14 16 36 45 34',
'S':'00 01 31 42 33 13 04 06 17 57 56 26 15 24 44 53 51 40',
'T':'06 07 57 56 36 30 20 26',
'U':'01 07 17 12 21 31 42 47 57 51 40 10',
'V':'07 17 30 20 47 57 30 20',
'Y':'07 17 25 47 57 33 30 20 23',
'1':'05 36 37 47 41 51 50 10 11 31 35 04',
'2':'00 02 13 34 45 36 26 15 05 06 17 47 56 54 43 22 11 51 50',
'3':'00 01 31 42 33 23 24 34 45 36 06 07 47 56 54 44 53 51 40',
'4':'20 21 31 32 02 04 37 47 43 53 52 42 41 51 50|13 33 35',
'5':'00 01 31 42 33 03 07 57 56 16 14 44 53 51 40',
'6':'01 05 27 57 56 36 14 44 53 51 40 10|11 13 33 42 31',
'7':'06 07 57 55 20 10 46',
'8':'01 06 17 47 56 51 40 10|14 16 46 44|11 13 43 41',
'9':'00 01 21 43 13 04 06 17 47 56 52 30|14 16 46 44'}
letters['A']='00 17 47 50 40 32 12 10|23 26 36 33';letters['V']='07 17 23 33 47 57 30 20';letters['0']=letters['O']
def writing(text,r,a,size):
 k=size/7;step=6.6*k;out=[]
 for j,l in enumerate(text):
  u=a-(j-(len(text)-1)*.5)*step/r
  out.append([move([((int(q[0])-2.5)*k,r+(int(q[1])-3.5)*k) for q in g.split()],u-pi/2) for g in letters[l].split('|')])
 return out
plate=4;layer=3;col('02 | Ecliptic • 24 terms')
# Terms increase counterclockwise as the carrier advances. January starts at 285 degrees.
large=[];fine=[];red=[]
for i,name in enumerate('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()):
 a=pi+i*pi/6+pi/24;large+=writing(name,81.3,a,6.2)
 large.append([star(*polar(81.3,a+pi/12),2.75)])
for j in range(24):
 a=pi+j*pi/12;val=(285+15*j)%360
 labels=writing('%03d'%val,71.65,a,3.92)
 labels.append([circ(.79,*polar(73.15,a-.09),n=16),circ(.305,*polar(73.15,a-.09),n=12)])
 (red if val%90==0 else fine).extend(labels)
 fine.append([move(rect(0,71.45,.5,5.32),a+pi/24-pi/2)])
for j in range(144):
 h=1.45 if j==0 else 3.1 if not j%6 else 1.95 if not j%3 else 1.08
 fine.append([move(rect(0,85.6+h/2,.78 if not j%6 else .51,h),tau*j/144-pi/2)])
for r in [66.7,75.5,85.1,94.12]:fine.append([circ(r+.29,n=240),circ(r-.29,n=240)])
for j in range(60):
 if j%12:fine.append([circ(.97 if j%3==0 else .49,*polar(91.44,tau*j/60),n=20)])
slab('12_Ecliptic',circ(95,n=300),[circ(66,n=250)]+[circ(1.75,*q,n=36) for q in holes5],23,5,'Old',bev=.062,rel=[(large,.72,'Pale'),(fine,.6,'Auric'),(red,.6,'Vermilion')],top='Ink')
