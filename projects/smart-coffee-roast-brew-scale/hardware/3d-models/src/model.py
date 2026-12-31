"""BrewFlow / Creative Guild #63. MIT. All dimensions in mm, Z up, front -Y."""
import math
import cadquery as cq

PARAMS = dict(width=132., depth=132., height=21., apron=24., overhang=3., corner=13., base_R=8.,
    front_rise=22.3, flat=.7, lens_center=11.32, angle=25., deck=15.6, floor=2.4, wall=2., gutter_z=12.25,
    lens_w=110., lens_h=22., lens_R=4., lens_t=1.2, inset=.85, tape=.2, lens_play=.22,
    engraving=.16, icon_stroke=.7, dial=7.8, edge=.7, lip_edge=.4, rib_edge=.32, rim_edge=.4,
    web=1.35, base_chamfer=.6, tool_border=9.,tool_floor=4.,tool_pin=4.2,vent=2.4,
    oled_w=26.7, oled_h=19.26, oled_t=1.55, oled_play=.28, pad_x=40., pad_d=14.,
    flex_w=19., flex_h=3.2, flex_z=3., lead_w=4.,
    rail=2., skirt=1.8, drop_z=13.5, skin=1.2, relief=.5, al=1.8,
    ridge_count=19, pitch=4.72, swell=2.85, run=56., crest=2.25, rim=1.8,
    beam_L=80., beam_W=12.7, beam_H=12.7, beam_y=7.5, foot_gap=1.2, end=5., pair=10.,
    seat_w=11., seat_l=19., hole=4.4, csk=8.6, seat_R=2.4,
    pcb_w=70., pcb_d=45., pcb_right=55.7, pcb_front=15.1, pcb_z=5., pcb_t=1.6, pcb_pitch_edge=3.5,
    post_d=6., pilot=1.6, blind=1.2, pack_w=48., pack_d=30., pack_h=6., pack_x=-6., pack_y=-18.,
    pack_play=1., fence=1.5, fence_h=4.3, clip=8., port_y=36., port_h=3.3, port_w=9.,
    port_face=1.35, usb_w=10.4, usb_h=4.6, usb_r=1.95, recess_w=17., recess_h=8.2, recess_r=3.2,
    rebate=.65, plug_gap=.22, plug_depth=1.15, plug_raise=.95, tab_r=1.55)

def slab(w,d,z,Z,x=0,y=0,r=0):
    s=cq.Workplane('XY').box(w,d,Z-z,centered=(True,True,False))
    if r: s=s.edges('|Z').fillet(r)
    return s.translate((x,y,z))

def disc(d,z,Z,x=0,y=0):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(Z-z)

def dims(p):
    w,d,h=p['width'],p['depth'],p['height']
    a=p['apron']; k=p['overhang']; l=p['rail']; t=p['skirt']
    top=h-p['relief']-p['skin']
    F=-d/2; C=F+p['lens_center']; A=p['angle']; H=p['deck']-(p['front_rise']-p['lens_center'])*math.tan(math.radians(A))
    return w,d,h,a,k,l,t,top,F,C,A,H

def panel(p,shape):
    *_,C,A,H=dims(p)
    return shape.rotate((0,0,0),(1,0,0),A).translate((0,C,H))

def port(p,shape):
    # Local X is global -Z, Y stays Y. The outside wall is the depth datum.
    return shape.rotate((0,0,0),(0,1,0),90).translate((p['width']/2-p['overhang'],p['port_y'],p['pcb_z']+p['pcb_t']+p['port_h']/2))

def pattern(p):
    x=p['beam_L']/2-p['end']; return (x-p['pair'],x)

def posts(p):
    e=p['pcb_pitch_edge']; x=p['pcb_right']; y=p['pcb_front']
    return [(u,v) for u in (x-p['pcb_w']+e,x-e) for v in (y+e,y+p['pcb_d']-e)]

def anchor(p,body,upper):
    w,d,h,a,k,l,t,top,*_=dims(p)
    z=p['floor']+p['foot_gap']; y=p['beam_y']; m,b=pattern(p); sign=1 if upper else -1
    lo,hi=(z+p['beam_H'],top-p['al']) if upper else (p['floor'],z)
    assert hi-lo>=1., 'Insufficient bearing land. Recheck the vertical stack.'
    body=body.union(slab(p['seat_l'],p['seat_w'],lo,hi,sign*(m+b)/2,y,p['seat_R']))
    rc=p['csk']/2; ri=p['hole']/2
    for x in (sign*m,sign*b):
        cone=cq.Solid.makeCone(rc,ri,rc-ri,(x,y,top if upper else 0),(0,0,-sign))
        body=body.cut(disc(p['hole'],-1,h,x,y)).cut(cone)
    return body

def marks(p):
    """Front graphics, local plane. Left stopwatch, right balance/zero."""
    x=p['pad_x']; u=p['icon_stroke']; r=p['dial']/2; z=p['lens_t']-p['inset']-p['engraving']
    def line(a,b):
        (X,Y),(U,V)=a,b
        return cq.Workplane('XY',origin=((X+U)/2,(Y+V)/2,z)).slot2D(math.hypot(X-U,Y-V)+u,u,math.degrees(math.atan2(V-Y,U-X))).extrude(1)
    dial=disc(2*r,z,z+1,-x,-u).cut(disc(2*(r-u),z-1,z+2,-x,-u))
    dial=dial.union(line((-x,-u),(-x+.35*r,.25*r))).union(line((-x-u,r+u),(-x+u,r+u)))
    dial=dial.union(line((-x+.82*r,.66*r),(-x+r,.85*r)))
    for s in (-1,1):
        dial=dial.union(line((x+s*r,-u),(x+s*r,u*2))).union(line((x+s*r,-u),(x+s*(r-u),-u*2)))
    return (dial.union(line((x-r+u,-u*2),(x+r-u,-u*2))).union(line((x-r*.6,-u*4),(x+r*.6,-u*4)))
            .union(line((x,r),(x,.45*r))).union(line((x-u*1.6,r),(x+u*1.6,r))))

def console(p,base):
    w,d,h,a,k,l,t,top,F,C,A,H=dims(p)
    g=p['lens_play']; i=p['inset']; L=p['lens_w']; B=p['lens_h']; r=p['lens_R']
    lens=panel(p,slab(L,B,-i,p['lens_t']-i,r=r).edges('>Z').fillet(.3).cut(marks(p)))
    base=base.cut(panel(p,slab(L+2*g,B+2*g,-i-p['tape'],h,r=r+g)))
    # Drop the display through the sloped opening. Horizontal, rear-exiting wire passages.
    q=p['oled_play']; y=F+a+k+p['wall']; z=p['flex_z']
    limit=slab(w,d,p['floor'],h).intersect(slab(w,d,0,h,0,F+p['front_rise']+p['flat']-p['web']-d/2))
    for x in (-p['pad_x'],0,p['pad_x']):
        cut=disc(p['pad_d'], -h,h,x) if x else slab(p['oled_w']+2*q,p['oled_h']+2*q,-h,h,r=.45)
        base=base.cut(panel(p,cut).intersect(limit))
        base=base.cut(slab(p['lead_w'] if x else p['flex_w'],y-C+2,z,z+p['flex_h'],x,(C+y)/2))
    return base,lens

def bay(p,base):
    B=p['floor']; x=p['pack_x']; y=p['pack_y']; s=p['fence']; n=p['clip']; g=p['pack_play']
    dx=p['pack_w']/2+g; dy=p['pack_d']/2+g; z=B+p['fence_h']
    for u in (-1,1):
        for v in (-1,1):
            base=base.union(slab(n+s,s,B,z,x+u*(dx+(s-n)/2),y+v*(dy+s/2)))
            base=base.union(slab(s,n+s,B,z,x+u*(dx+s/2),y+v*(dy+(s-n)/2)))
    for x,y in posts(p):
        base=base.union(disc(p['post_d'],B,p['pcb_z'],x,y)).cut(disc(p['pilot'],p['blind'],p['pcb_z']+1,x,y))
    return base

def socket(p,base):
    W=p['usb_w']; H=p['usb_h']; r=p['usb_r']; g=p['plug_gap']; t=p['rebate']; d=p['wall']
    B=p['recess_h']; L=p['recess_w']; R=p['recess_r']
    hole=slab(H,W,-d-1,1,r=r); rabbet=slab(B,L,-t,1,r=R)
    nail=disc(2*p['tab_r'],-t,1,0,-L/2)
    face=slab(B-2*g,L-2*g,-t,p['plug_raise'],r=R-g).edges('>Z').fillet(.45)
    stem=slab(H,W,-p['plug_depth'],-t,r=r)
    return base.cut(port(p,hole.union(rabbet).union(nail))),port(p,face.union(stem))

def ripple_band(p,y,z,h):
    # Four circular sections with horizontal tangents at the two semicircular ends.
    b=p['crest']/2; X=p['run']; A=p['swell']; m=X/3
    R=(m*m+A*A)/(2*A); sag=R-math.sqrt(R*R-m*m/4)
    s=cq.Workplane('XY',origin=(0,y,z)).moveTo(-X,-b-A)
    for v,sg in [(-b,1),(b,-1)]:
        s=s.threePointArc((-sg*2.5*m,v-sg*(A-sag)),(-sg*2*m,v)).threePointArc((-sg*m,v+sg*A),(0,v))
        s=s.threePointArc((sg*m,v-sg*A),(sg*2*m,v)).threePointArc((sg*2.5*m,v+sg*(A-sag)),(sg*X,v+sg*A))
        s=s.threePointArc((sg*(X+b),sg*A),(sg*X,sg*A-v))
    return s.close().extrude(h-z).edges('>Z').fillet(p['rib_edge'])

def sleeve(p):
    w,d,h,a,k,l,t,top,*_=dims(p); R=p['corner']; r=p['rim']; Z=h-p['relief']
    cap=slab(w,d-a,p['drop_z'],h,0,a/2,R).cut(slab(w-2*t,d-a-2*t,0,top,0,a/2,R-t))
    cap=cap.cut(slab(w-2*r,d-a-2*r,Z,h+1,0,a/2,R-r)).edges('>Z').fillet(p['rim_edge']).edges('<Z').fillet(p['lip_edge'])
    n=p['ridge_count']; unit=ripple_band(p,a/2,Z,h).val()
    ribs=[unit.translate((0,(j-(n-1)/2)*p['pitch'],0)) for j in range(n)]
    return cap.union(cq.Compound.makeCompound(ribs))

def build(p):
    w,d,h,a,k,l,t,top,F,C,A,H=dims(p)
    R=p['corner']; f=p['front_rise']; D=p['deck']; u=p['wall']; b=p['floor']; G=p['gutter_z']
    assert k>l>=t and p['drop_z']>G and p['pitch']>p['crest']
    assert w/2-k-u>=p['pcb_right'] and top-p['al']>D
    base=slab(w-2*k,d-k,0,D,0,-k/2,p['base_R']).edges('<Z').chamfer(p['base_chamfer'])
    ramp=cq.Workplane('YZ').polyline([(F-1,D-(f+1)*math.tan(math.radians(A))),(F+f,D),(F+f,h),(F-1,h)]).close().extrude(w,both=True)
    cut_y=f+p['flat']
    base=base.cut(ramp).cut(slab(w,d-cut_y+1,G,h,0,(cut_y+1)/2))
    base=base.union(slab(w-2*k,d-a-2*k,G,D,0,a/2,R-k).edges('>Z').fillet(p['edge']))
    base=base.cut(slab(w-2*(k+u),d-a-2*(k+u),b,h,0,a/2,R-k-u))
    base,lens=console(p,base)
    base=bay(p,anchor(p,base,False)); base,plug=socket(p,base)
    bridge=anchor(p,slab(w-2*l,d-a-2*l,top-p['al'],top,0,a/2,R-l),True)
    return {'chassis':dict(shape=base,color='#998677'), 'bridge':dict(shape=bridge,color='#575458',print_rotate=[180,0,0]),
            'ripple':dict(shape=sleeve(p),color='#393836',print_rotate=[180,0,0]),
            'lens':dict(shape=lens,color='#171a1c',print_rotate=[-A,0,0]),
            'stopper':dict(shape=plug,color='#443e39',print_rotate=[0,90,0])}
