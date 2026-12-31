from math import pi,cos,sin
# Face coordinates in mm from the lower left of the front stitching rectangle.
def rect(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def move(p,x,y):return [(a+x,b+y) for a,b in p]
def flip(p,w=144):return [(w-x,y) for x,y in p[::-1]]
bib=[(44,10),(100,10),(100,18),(108,18),(108,48),(100,48),(100,58),(116,58),(116,66),(124,66),(124,80),(112,80),(112,86),(84,86),(84,92),(60,92),(60,86),(32,86),(32,80),(20,80),(20,66),(28,66),(28,58),(44,58),(44,48),(36,48),(36,18),(44,18)]
eye=[(4,0),(20,0),(20,4),(24,4),(24,24),(20,24),(20,28),(4,28),(4,24),(0,24),(0,4),(4,4)]
art=[('B','cream',bib)]
for c in (42,102):
 art += [('E','ink',move(eye,c-12,90)),('H','white',rect(c-8,106,8,8)),('H','white',rect(c+3,95,4,4))]
art += [('N','rose',[(64,86),(80,86),(80,81),(76,81),(76,78),(68,78),(68,81),(64,81)])]
art.extend([('M','ink',rect(70.5,71,3,8)),('M','ink',[(58,76),(61,76),(61,72),(83,72),(83,76),(86,76),(86,69),(58,69)])])
for p in [rect(9,72,23,3),[(10,61),(20,61),(20,64),(32,64),(32,67),(17,67),(17,64),(10,64)]]:
 art.extend([('W','ink',p),('W','ink',flip(p))])
for x in (36,96):art.append(('C','rose',rect(x,76,12,5)))
for x,y in [(55,132),(68,125),(81,132)]:art.append(('T','rust',rect(x,y,8,141-y)))
inner=[(5,5),(24,5),(24,10),(19,10),(19,15),(14,15),(14,20),(5,20)]
R=59; theta=pi*.4
def arc(t,r):return (R-r*cos(t),26+r*sin(t))
xc,yc=arc(theta,R)
tail=[(-16,0),(16,0)]+[arc(theta*i/36,R-16) for i in range(37)]+[(xc+16*cos(pi*i/64-theta),yc+16*sin(pi*i/64-theta)) for i in range(1,65)]+[arc(theta*i/36,R+16) for i in reversed(range(36))]
# body panel mounting lines, endpoints in paper face view
mounts={1:[('A1',[(9,148),(49,148)]),('A2',[(95,148),(135,148)])],5:[('A1',[(9,0),(49,0)]),('A2',[(95,0),(135,0)])],2:[('D',[(80,24),(112,24)])],3:[('B1',[(36,64),(68,64)])],4:[('B2',[(20,64),(52,64)])],6:[('C1',[(16,55),(60,55)]),('C2',[(84,55),(128,55)])]}
