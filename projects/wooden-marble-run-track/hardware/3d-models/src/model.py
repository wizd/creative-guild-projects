"""Twin Circuit • Maker Guild, MIT. Dimensions are in mm. Z is up."""
import math as math
import cadquery as cq
PARAMS = dict(board=3.,ball=16.,lane=20.,rail=15.,layers=5,rad=46.,x0=65.,y0=74.,long=270.,short=167.,top=332.,dz_long=38.,dz_short=25.,seam=.58,step=.16,
    tower=14.,skin=1.6,tall=150.,mid=100.,low=50.,play=.25,sole=2.,foot=42.,boot=13.,pin=24.,shelf=30.,pad=5.,sleeve=7.,notch=7.6,launch=34.,stem=13.,gate=16.,wall=2.2,
    shoe=10.,wing=6.,base=2.4,rock_left=56.,rock_right=46.,axis_x=122.,axis_z=64.3,ax_drop=9.5,axle=3.,ax_play=.45,arm=39.,cheek=4.,stand=92.,post_w=18.,jaw=14.,boss=7.,angle_min=3.,angle_max=6.,
    bowl_x=198.,bowl_r=28.,throat=24.,ring_step=5.,lip_n=7,mouth=24.,tray_h=54.,tray_l=88.,tray_w=49.,tray_shift=16.,tray_wall=1.6,tray_rad=7.,fillet=.8,stop_width=14.,tab_setback=1.,finish=True,sheet_x=420.,sheet_y=297.,arc_pitch=5.62,nest_gap=1.0,segments=48)
TEAL='#147574'; DARK='#174452'; ORANGE='#DD582C'; YELLOW='#EFA435'

def route(p):
    x,y,L,S,R=p['x0'],p['y0'],p['long'],p['short'],p['rad']
    return [(x,y-R,L,0),(x+L+R,y,S,90),(x+L,y+S+R,L,180),(x-R,y+S,S,270)]

def heights(p):
    h=[p['top']]
    for i in range(8): h.append(h[-1]-p['dz_short' if i%2 else 'dz_long'])
    return h

def box(x,y,h,X=0,Y=0,Z=0):
    return cq.Workplane('XY').box(x,y,h,centered=(True,True,False)).translate((X,Y,Z))

def instances(p):
    out=[]
    def add(n,x,y,z,rot=0):out.append((n,x,y,z,rot))
    t=p['board'];r=p['rad'];H=heights(p);side=route(p);e=p['sole'];a=p['tall'];b=p['mid'];c=p['low'];
    for i,(x,y,l,th) in enumerate(side):
        u,v=math.cos(math.radians(th)),math.sin(math.radians(th));X,Y=x-r*v,y+r*u
        add('Foot',X,Y,0)
        for name,z in [('Post150',e),('Post100',e+a),('Post050',e+a+b)]:add(name,X,Y,z)
        for z in [e+a,e+a+b]:add('Splice',X,Y,z-p['pin']/2)
        if not i:
            add('Crown',X,Y,e+a+b+c-p['pin']/2)
            add('Gate',x-p['launch']/2,y,H[0]);
        for j in [i,i+4]:
            add('Perch',X,Y,H[j or 8]-t-p['sleeve'],th-180)
            tag='S' if i%2 else 'L'
            add('Start_'+tag,x,y,H[j],th)
            add('End_'+tag,x+l*u,y+l*v,H[j+1],th+180)
    y=p['y0']-r
    add('Pivot',p['axis_x'],y,0);add('Tray',p['bowl_x']+p['tray_shift'],y,0)
    return out

def pitch(p,tag):
    key='long' if tag=='L' else 'short'
    return math.atan2(p['dz_'+key]-2*p['step'],p[key]-2*p['seam'])

def round_edge(p,body,r=None):
    if p['finish']:return body.edges('|Z').fillet(r or p['fillet'])
    return body

def shoe(p,tag,sign):
    # x runs from the station toward the ramp, z=0 is the station surface.
    T=p['board'];w=p['lane']+2*T;g=p['play'];k=p['shoe'];a=pitch(p,tag)
    slope=sign*math.tan(a);tab=p['wall'];offset=p['tab_setback'];base=p['base']
    def top(x):return slope*(x-p['seam'])+sign*p['step']-T/math.cos(a)
    floor=min(-T,top(k))-base
    # Clear the bevel at the deck ends. Central pad is narrower than the lane bed.
    start=p['seam']+T*math.sin(a)
    path=[(-k,floor),(k,floor),(k,top(k)),(start,top(start)),(start,-T-max(0,-top(start)-T)-g),(0,-T-max(0,-top(start)-T)-g),(0,-T),(-k,-T)]
    # Keep pad clear of the curved silhouette. Full width under the tabs.
    body=cq.Workplane('XZ').polyline(path).close().extrude((w+2*g)/2,both=True)
    for side in [-1,1]:
        length=k-offset*(1 if tag=='L' else 3)
        # A narrow web joins the gripping fins below the deck.
        lug=box(length,tab,p['wing']-T-floor,k-length/2,side*(w/2+g+tab/2),floor)
        body=body.union(round_edge(p,lug)).union(box(length,tab+g,base,k-length/2,side*(w/2+tab/2),floor))
    return body

def solids(p):
    d=p['tower'];t=p['board'];w=p['lane']+2*t;f=p['foot'];s=p['shelf'];o=p['pad'];g=p['tray_l'];b=p['tray_w'];e=p['sole'];a=p['tall']+p['mid']+p['low'];j=p['pin'];h=p['top']-t-e-a;z=p['axis_z'];m=p['launch'];q=p['cheek'];v=p['jaw']+q;A={}
    inner=d-2*p['skin'];plug=inner-2*p['play'];socket=d+2*p['play'];wall=p['wall'];boot=p['boot'];fl=p['fillet'];base=p['base']
    def bore(solid,width,height):return solid.cut(box(width,width,height+2,Z=-1))
    for name,key in [('Post150','tall'),('Post100','mid'),('Post050','low')]:
        A[name]=bore(round_edge(p,box(d,d,p[key])),inner,p[key]),TEAL
    A['Splice']=bore(round_edge(p,box(plug,plug,j)),plug-2*wall,j),YELLOW
    ring=bore(round_edge(p,box(socket+2*wall,socket+2*wall,boot)),socket,boot)
    A['Foot']=round_edge(p,box(f,f,e),wall*2).union(ring.translate((0,0,e))),DARK
    # Print crown upside down on the broad cap, hollow through the insert.
    cap=round_edge(p,box(2*p['stem'],2*p['stem'],base,Z=j/2+h-base),wall)
    riser=round_edge(p,box(d,d,h,Z=j/2)).union(round_edge(p,box(plug,plug,j/2)))
    A['Crown']=riser.cut(box(plug-2*wall,plug-2*wall,h+j/2,Z=-base)).union(cap),ORANGE
    gate=round_edge(p,box(m,w,p['gate']),wall).cut(box(m,p['lane'],p['gate']+2,t,0,-1))
    A['Gate']=gate,ORANGE
    perch=round_edge(p,box(s,s,p['sleeve'],o,o),wall)
    perch=bore(perch,socket,p['sleeve'])
    pocket=s/2+o-socket/2-2*wall
    pos=(socket/2+s/2+o)/2
    for X,Y in [(pos,0),(0,pos),(pos,pos)]:
        cut=box(pocket,pocket,p['sleeve']+2,X,Y,-1)
        perch=perch.cut(round_edge(p,cut,wall))
    A['Perch']=perch,YELLOW
    for tag in ['L','S']:
        for end,sign in [('Start',-1),('End',1)]:A[end+'_'+tag]=(shoe(p,tag,sign),ORANGE if sign<0 else YELLOW)
    bed=round_edge(p,box(p['stand'],2*v,base),wall)
    for sign,angle in [(-1,p['angle_min']),(1,p['angle_max'])]:
        bed=bed.union(round_edge(p,box(p['post_w'],q,z+p['boss'],0,sign*(v-q/2)),fl))
        ang=math.radians(angle);x=p['arm']*sign
        cap=z+(p['ax_drop']-t)/math.cos(ang)-x*math.tan(ang)
        bed=bed.union(box(q,p['stop_width'],cap,x-q/2))
    hole=cq.Workplane('XZ').center(0,z).circle(p['axle']/2+p['ax_play']).extrude(v+1,both=True)
    A['Pivot']=bed.cut(hole),TEAL
    tw=p['tray_wall'];ht=p['tray_h'];rad=p['tray_rad']
    tub=round_edge(p,box(g,b,ht),rad).cut(round_edge(p,box(g-2*tw,b-2*tw,ht,Z=tw),rad-tw))
    A['Tray']=tub,TEAL
    return A

def build(p):
    a=solids(p);out={}
    for n,x,y,z,r in instances(p):
        if n not in a or n in out: continue
        item,color=a[n]; shape=item.rotate((0,0,0),(0,0,1),r).translate((x,y,z))
        out[n]=dict(shape=shape,color=color,print_rotate=[180 if n=='Crown' else 0,0,-r])
    return out
