"""ArcanaBox | Creative Guild #48, MIT. Units mm. Right = +X, back = +Y."""
import cadquery as cq
from math import sin,cos,radians,sqrt

PARAMS = dict(size=95., well=58., depth=48., clearance=.28, floor=4.,
              deck=82., split=74., shelf=63., mask=-40., stop=3.5,
              rail=38.1, camR=36., dialR=32., dialH=4., rim=4.6,
              shaft=10., tongue=2.3, edge=.85, skin=3.2)
INK='#182F45'; JADE='#157778'; GOLD='#E9AB52'; MINT='#60D1B5'; RED='#DE6542'

def box(x,X,y,Y,z,Z):
    return cq.Solid.makeBox(X-x,Y-y,Z-z,(x,y,z))

def disk(r,z,Z,x=0,y=0):
    return cq.Solid.makeCylinder(r,Z-z,(x,y,z))

def part(shape,col,rot=(0,0,0)):
    return dict(shape=shape.clean(),color=col,print_rotate=list(rot))


PARAMS.update(footTravel=16., footL=-6., footR=24., footZ=13.5, footBack=-30.8,
              footGrip=13., gripWidth=9., bladeHalf=4., bladeBack=-31.4,
              dogleg=5., dropA=1., incline=4.5, dropB=1.5, rampRun=9., rampRise=7.5, trackHalf=2.4, buttons=[33.,58.],
              tooth=2., toothFront=-35., toothBack=-32., bite=3.,
              keyR=31., keyPin=1.45,keyHalf=4., keyZ=76., finW=3.4, finZ=70.7,
              flat=6.5, hubGap=.12, railZ=86.65, railReach=3.,
              throw=8., tail=-43., pad=4., port=36., spine=43.5, spineBack=46.,
              arm=34.5, armInner=30.6, armZ=70.4, armStart=-2., joinY=28.,
              anchor=-34., beamStart=-28., beamT=1.35, beamH=5.6,
              boltX=-26., boltW=5.5,boltY=30.6, boltBack=36.6, shift=6.5,
              toothH=2.7, forkLip=.5, noseY=32., noseW=3.,noseH=2.8,
              openTravel=73.5, endX=38., endLen=5., endDepth=1.72, toolDrop=11.8, nail=2.4, rootPlay=1.0)

def union(*pieces):return pieces[0].fuse(*pieces[1:]).clean()
def cut(body,*tools):return body.cut(*tools).clean()

def xz(pts,y,Y):return cq.Workplane('XZ',origin=(0,Y,0)).polyline(pts).close().extrude(Y-y).val()
def track(r,l,h,k,y,Y):return xz([(-r,h+r),(r,h+r),(l+r,h-k+r),(l+r,h-k-r),(l-r,h-k-r),(-r,h-r)],y,Y)

def mechanism(p):
    h=p['size']/2; a=p['well']/2; g=p['clearance']; f=p['mask']; d=p['deck']
    b=d-p['depth']; u=b-p['floor']; v=p['shelf']; t=p['split']; s=p['skin']
    z=2*h; l=p['rail']; j=z-p['dialH']; r=p['camR']; w=p['dialR']; c=d+g+p['rim']
    def rim(lo,hi):return box(-h,h,f,h,lo,hi).cut(box(-a,a,-a,a,b,hi+1))
    # The front service bay is accessible until the mask goes on.
    L=p['footL']; R=p['footR']; A=p['footTravel']; F=p['footZ']; B=p['footBack']
    W=p['bladeHalf']; D=p['dogleg']; V=p['bladeBack']; m=p['trackHalf']
    da=p['dropA']; db=p['dropB']; gb=p['footGrip']; ge=gb+p['gripWidth']
    bay=box(-W-g,W+D+g,f-1,V+g,F-da-db-p["incline"]-g,d+1)
    base=union(box(-h,h,f,h,0,u).cut(box(-h+s,h-s,B+s,h-s,s,u+1)),box(-h,h,f,B+s,0,u))
    base=cut(base,bay,box(L-g,R+A+g,f-1,B+g,s,F),box(gb-g,ge+A+g,f-1,B-s/2+g,-1,s+1))
    foot=union(box(L,R,f+g,B,s+g,F-g),box(gb,ge,f+s,B-s/2,0,s+g))
    slope=p['rampRise'];run=p['rampRun']; knee=p['incline']
    foot=cut(foot,xz([(L-1,F+1),(L-1,F-g-slope-slope/run),(L+run,F-g),(L+run,F+1)],f,B+1))
    cup=cut(rim(u,v),bay); frame=cut(rim(v,t),bay); deck=cut(rim(t,d),bay)
    mask=box(-h,h,-h,f,0,d); blk=p['tooth']; zb=d+p['bite']; yf=p['toothFront']; yb=p['toothBack']
    blade=union(box(-W,W,f+g,V,F,d-g),box(-blk,blk,yf,yb,d-g,zb))
    for center in p['buttons']:
        blade=union(blade,box(-m,m,-h,f+g,center-m,center+m))
        mask=cut(mask,box(-m-g,m+g,-h-1,f+1,center-da-m-g,center+m+g),
                 track(m+g,D,center-da,knee,-h-1,f+1),
                 box(D-m-g,D+m+g,-h-1,f+1,center-da-knee-db-m-g,center-da-knee+m+g))
    # Captive rotor. The D flat keys the shaft to a slotted, underside quadrant.
    ax=p['shaft']; fl=p['flat']; fit=p['hubGap']; pr=p['keyR']; pin=p['keyPin']; q=pin+g
    def arbor(gap,lo,hi):return cut(disk(ax+gap,lo,hi),box(fl+gap,r,-r,r,lo-1,hi+1))
    dial=union(disk(w,j,z),arbor(0,d+g,j))
    path=cut(disk(pr+q,d-1,zb+g),disk(pr-q,d-2,zb+g+1)).intersect(box(0,r,0,r,d-2,c))
    cam=cut(disk(r,d+g,c),arbor(fit,d-1,c+1),path,disk(q,d-1,zb+g,pr,0),
            disk(q,d-1,zb+g,0,pr),box(-q,q,pr,r+1,d-1,zb+g),
            box(-blk-g,blk+D+g,-r-1,yb+g,d-1,zb+g))
    # Key is also the anti-shift dog on the long arm of the fork.
    kh=p['keyHalf']; kz=p['keyZ']; ai=p['armInner']; ar=p['arm']; fx=ar+g; fe=fx+p['finW']; fz=p['finZ']
    key=union(box(a+g,h,-kh,kh,kz,d-g),disk(pin,d-g,zb,pr,0),box(fx,fe,-kh,kh,fz,kz))
    deck=cut(deck,box(a,h+1,-kh-g,kh+g,kz-g,d+1),box(ar,h+1,-kh-g,kh+g,t-1,kz),
             box(h-p['nail']-1,h+1,-kh*2,kh*2,t-1,d+1))
    frame=cut(frame,box(ar,h+1,-kh-g,kh+g,fz-g,t+1))
    # Long XY flexure. Root remains in its close-fitting square socket.
    H=p['throw']; X=p['tail']; P=p['port']; Y=p['spine']; E=p['spineBack']; J=p['joinY']
    az=p['armZ']; ay=p['armStart']; bs=p['beamStart']; an=p['anchor']; bt=p['beamT']; bh=p['beamH']
    x=p['boltX']; e=x+p['boltW']; y=p['boltY']; n=p['boltBack']; S=p['shift']; th=p['toothH']; lip=p['forkLip']
    ny=p['noseY']; ne=ny+p['noseW']; nz=d+p['noseH']; pad=p['pad'];lo=v+g; hi=t-g
    fork=union(box(X,ar,Y,E,lo,hi),box(X,X+pad,P-kh,E,lo,hi),
               box(ai,ar,J,Y,lo,hi),box(ai,ar,ay,J,az,hi),
               box(ai,ar,an,bs,lo,hi),box(ar-bt,ar,bs,J,lo,lo+bh),
               box(x-lip,e+lip,n+g,Y,lo,lo+th),box(x-lip,e+lip,n+g,Y,hi-th,hi))
    # Finger purchase under the two cheeks of the removable key.
    grip=p['nail']; key=cut(key,*[box(h-grip,h-grip/2,yy-grip/2,yy+grip/2,kz-1,d) for yy in (-kh,kh)])
    gravity=union(box(x,e,y,n,lo,d-g),box(x,e,ny,ne,d-g,nz))
    guide=box(x-g,e+g,y-g,n+S+g,v-1,d+1)
    frame=cut(frame,guide,box(X-g,ar+H+g,Y-g,E+g,v-1,t+1),box(X-g,X+pad+H+g,P-kh-g,E+g,v-1,t+1),
              box(x-lip-g,e+lip+H+g,n,Y+g,v-1,t+1),box(ai-g,ar+H+g,ay-g,Y+g,v-1,t+1),
              box(ai-g,ar+g,an-g,bs+g+p['rootPlay'],v-1,t+1),box(ar-bt-g,ar+H+g,bs,ay,v-1,lo+bh+g))
    # Socket and beam relief open from below. Install fork before mating the cup.
    dz=p['toolDrop']; port=box(-h-1,X+H+g,P-kh-g,P+kh+g,fz-dz-g,d-dz)
    slot=box(-h-1,X+H+g,P-pin-g,P+pin+g,kz-dz,zb-dz+g)
    frame=cut(frame,port,slot);cup=cut(cup,port);deck=cut(deck,guide)
    # A left stop and two opposed grooves capture the carriage.
    lk=-h+p['stop']; tz=p['railZ']; te=tz+p['tongue']; reach=l+p['railReach']
    lid=union(box(lk+g,h,-l+g,l-g,d+g,j-g),box(lk+g,h,-reach,reach,tz,te))
    lid=cut(lid,disk(r+g,d-1,c+g),disk(ax+g,d-1,j+1),box(pr,h+1,-q,q,d-1,zb+g),box(x-g,e+g,ny-g,h,d-1,nz+g))
    north=cut(box(-h,h,l,h,d,j),box(lk,h+1,l-1,reach+g,tz-g,te+g),box(x-g,e+g,ny-g,ne+S+g,d-1,nz+g))
    south=cut(box(-h,h,-h,-l,d,j),box(lk,h+1,-reach-g,-l+1,tz-g,te+g))
    # The front rail carries a fixed tooth. The cover must be dropped in before
    # the rails are fitted. At full extension 17+ mm of tongue still runs in track.
    ex=p['endX']; ew=p['endLen']; lip=p['endDepth']
    south=union(south,box(ex,ex+ew,-reach-g,-reach+lip,tz-g,te+g))
    lid=cut(lid,box(ex-p['openTravel']-g,ex+ew+g,-reach-1,-reach+lip+g,tz-1,te+1))
    stop=box(-h,lk,-l,l,d,j)
    return dict(plinth=part(base,INK),cup=part(cup,JADE),frame=part(frame,INK,[180,0,0]),deck=part(deck,JADE),
                mask=part(mask,INK,[-90,0,0]),north=part(north,INK,[-90,0,0]),south=part(south,INK,[90,0,0]),stop=part(stop,INK),
                lid=part(lid,JADE,[180,0,0]),dial=part(dial,GOLD,[180,0,0]),cam=part(cam,RED,[180,0,0]),
                foot=part(foot,JADE,[180,0,0]),blade=part(blade,GOLD,[-90,0,0]),key=part(key,GOLD,[-90,0,0]),
                fork=part(fork,MINT),gravity=part(gravity,RED,[0,90,0]))


# Star vault. All pattern sketches below use local design-grid coordinates,
# scaled to the dial, mask or cup before they become physical dimensions.
PARAMS.update(faceT=1.6, faceRatio=.91, scallops=32, scallopR=1.7, relief=1.55,
              engraving=.8, gemH=24., band=1.7, bezel=.65, corner=2.2)
def xy(points,z,Z):return cq.Workplane('XY',origin=(0,0,z)).polyline(points).close().extrude(Z-z).val()
def polar(r,deg):return (r*cos(radians(deg)),r*sin(radians(deg)))
def star(r,s,n=4,offset=0): return [polar(s if i%2 else r,offset+180*i/n) for i in range(2*n)]
def turn(sh,deg):return sh.rotate((0,0,0),(0,0,1),deg)
def bevel(sh,sel,amt):return cq.Workplane(obj=sh).edges(sel).chamfer(amt).val()
def octagon(x,y,k):return [(x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k),(-x+k,-y),(x-k,-y),(x,-y+k),(x,y-k)]
def emblem(p):
    z=p['size'];h=z/2;w=p['dialR']; t=p['faceT']; rr=w*p['faceRatio']; sc=rr/29
    a=z-t-1; b=z+1
    def die(pts):return xy([(x*sc,y*sc) for x,y in pts],a,b)
    def dot(r,x,y):return disk(r*sc,a,b,x*sc,y*sc)
    rose=bevel(disk(rr,z-t,z),'>Z',p['bezel']/2)
    marks=[die([polar([14.5,4.4,10,4.4][i%4],22.5*i) for i in range(16)])]
    for i in range(8):
        ang=45*i
        marks.append(turn(dot(1.05,12,5),ang))
        marks.append(turn(die([polar(rad,deg) for rad,ran in [(15.9,range(3,43,3)),(17.1,range(42,2,-3))] for deg in ran]),ang))
    # Eight silhouettes; east star travels to the triangular south index.
    icons=[die([(x+21.3,y) for x,y in star(3.6,1.4)]),
           cut(dot(3.2,21.4,0),dot(3,22.9,1.25)),
           die([(18.5,-3.4),(24.5,0),(18.5,3.4)]),
           die([(18.6,-1.1),(20.4,-1.1),(20.4,-3),(22.5,-3),(22.5,-1.1),(24.3,-1.1),(24.3,1.1),(22.5,1.1),(22.5,3),(20.4,3),(20.4,1.1),(18.6,1.1)]),
           die([(18.3,0),(21.5,-2.5),(24.7,0),(21.5,2.5)]),
           die([(x+21.4,y) for x,y in star(3.4,1.65,5)]),dot(2.5,21.4,0),
           die([(24.5,-3.3),(24.5,3.3),(21.5,1.1),(18.5,3.3),(18.5,-3.3),(21.5,-1.1)])]
    marks.extend(turn(ic,45*i) for i,ic in enumerate(icons))
    for i in range(32):
        marks.append(turn(die([(25.4 if i%4==0 else 26,-.55),(27.6,-.55),(27.6,.55),(25.4 if i%4==0 else 26,.55)]),i*360/32))
    return cut(rose,*marks)

def facade(p):
    h=p['size']/2;z=p['deck']/2;T=p['relief'];B=p['band'];sc=min(h/47.5,z/41)
    def line(points):return xz([(sc*x,z+sc*y) for x,y in points],-h,-h+T)
    def border(x,y,k,b):return cut(line(octagon(x,y,k)),line(octagon(x-b,y-b,k-b/2)))
    shapes=[border(40,34,10,B),border(17,27,12,B)]
    for a in [-1,1]:
        def mirror(points):return line([(x*a,y) for x,y in points])
        shapes += [mirror([(15.6,0),(27,12),(39,0),(27,-12)]).cut(mirror([(18,0),(27,9.5),(36.6,0),(27,-9.5)])),
                   mirror([(16,1),(22.5,1),(27,5.8),(31.5,1),(39,1),(39,-1),(31.5,-1),(27,-5.8),(22.5,-1),(16,-1)])]
        for b in [-1,1]:
            shapes.append(line([(a*x,b*y) for x,y in [(2,33),(2,26),(4,26),(4,33)]]))
            shapes.append(line([(a*x,b*y) for x,y in [(10,33),(10,29),(24,15),(32,15),(39,8),(39,10.6),(32.6,16.8),(24.7,16.8),(11.8,29.7),(11.8,33)]]))
    return union(*shapes)

def build(p):
    m=mechanism(p);h=p['size']/2; z=h*2;u=p['deck']-p['depth']-p['floor']; v=p['shelf']; ang=p['edge']; t=p['faceT']; f=p['mask']; w=p['dialR']; j=z-p['dialH']; e=p['engraving']; k=p['corner']; g=p['clearance']
    def alter(key,sh):m[key]['shape']=sh.clean()
    def get(key):return m[key]['shape']
    # Recessed front field with a separately printed brass tracery insert.
    mid=p['deck']/2;depth=p['relief']; center=-h+depth
    mask=bevel(get('mask'),'|Z and <Y',k)
    field=xz([(x,y+mid) for x,y in octagon(h-5*ang,mid-4*ang,k*2)],-h-1,center)
    mask=cut(mask,field)
    mask=cut(mask,xz([(x,mid+y) for x,y in star(mid/7,mid/20)],center-1,center+e))
    alter('mask',mask);m['tracery']=part(facade(p),GOLD,[90,0,0]);m['rose']=part(emblem(p),INK)
    # Vertical scallops serve as a finger grip around the brass dial.
    dial=bevel(cut(get('dial'),disk(w+1,z-t,z+1)),'>Z',ang/2)
    sr=p['scallopR']; scallop=disk(sr,j-1,z+1,w+sr/2,0)
    alter('dial',cut(dial,*[turn(scallop,360*i/p['scallops']) for i in range(p['scallops'])]))
    # The fixed pointer, rail hash marks, and stepped corners all stay below the gliding track.
    south=get('south'); north=get('north'); l=p['rail']; B=p['band']
    for key in ('south','north'):
        sign=-1 if key=='south' else 1
        sh=bevel(get(key),('|Z and <Y' if sign<0 else '|Z and >Y'),k)
        sh=bevel(sh,'>Z',ang)
        drills=[]
        for hand in (-1,1):
            drills.append(xy([(hand*x,sign*y) for x,y in [(7,l+4),(h-7,l+4),(h-9,l+5.5),(9,l+5.5)]],j-e,j+1))
        drills.append(xy([(0,sign*(l+2.2)),(-4,sign*(h-2)),(4,sign*(h-2))],j-e,j+1))
        alter(key,cut(sh,*drills))
    for key in ('plinth','cup','frame','deck'):
        sh=bevel(get(key),'|Z and >Y',k)
        if key in ('cup','plinth'):
            top=u if key=='plinth' else v; bottom=0 if key=='plinth' else u
            cy=(bottom+top)/2
            def side(points,dep):return cq.Workplane('YZ',origin=(h-dep,0,cy)).polyline(points).close().extrude(dep+1).val()
            def rect(x,y,k,dep):return side(octagon(x,y,k),dep)
            rad=(top-bottom)/2; tools=[rect(h-12,rad-3.6,5,e).cut(rect(h-14,rad-5.2,4,e+1))]
            if key=='cup':
                tools.append(side(star(p['gemH']/2-2.4,3.4,4),e*2))
                for hand in (-1,1):
                    tools.append(side([(hand*x,y) for x,y in [(5,4),(12,1),(27,1),(30,0),(27,-1),(12,-1),(5,-4),(9,0)]],e*2))
                    tools.append(side([(hand*x,y) for x,y in [(10,7),(26,7),(28,5.5),(12,5.5)]],e))
                    tools.append(side([(hand*x,-y) for x,y in [(10,7),(26,7),(28,5.5),(12,5.5)]],e))
            else:
                for i in range(-3,4):tools.append(side([(x+8*i,y) for x,y in [(0,6.5),(-2,0),(0,-6.5),(2,0)]],e))
            sh=cut(sh,*tools,*[turn(shp,180) for shp in tools],*[turn(shp,90) for shp in tools])
        alter(key,sh)
    # Four recessed stepped spandrels around the dial.
    lid=bevel(get('lid'),'>Z',ang); cutters=[]
    for i in (-1,1):
        for k in (-1,1):
            def motif(points):return xy([(i*x*h/47.5,k*y*l/38.1) for x,y in points],j-g-e,j+1)
            cutters.extend([motif([(16,34),(40,34),(40,9),(38,11),(38,32),(18,32)]),
                            motif([(23,29),(29,23),(34,14),(34,29)]),
                            motif([(35,0),(38,-3),(41,0),(38,3)])] if k>0 else [motif([(16,34),(40,34),(40,9),(38,11),(38,32),(18,32)]),motif([(23,29),(29,23),(34,14),(34,29)])])
    alter('lid',cut(lid,*cutters))
    m['foot']['print_rotate']=[90,0,0]
    return m
