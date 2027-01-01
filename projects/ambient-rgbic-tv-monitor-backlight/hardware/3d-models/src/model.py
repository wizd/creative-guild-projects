"""BiasSync TV | mechanical kit 82 | mm. MIT, Creative Guild Contributors."""
import cadquery as cq
from math import sin, cos, radians
PARAMS=dict(width=84., depth=54., height=24., radius=7., wall=2.4, lid=3.,
    dock_w=116.,dock_d=36.,dock_t=6.4,slide_gap=.25,ear_w=17.,ear_y=36.,blind_web=1.6,
    pcb_w=74.,pcb_d=44.,pitch_x=66.,pitch_y=36.,
    rail_length=60.,angle=45.,strip_width=12.,edge_gap=.3,rail_edge=2.,rail_floor=2.4,
    elbow_leg=43.,clamp_w=16.8,elbow_h=10.4,jaw=2.2,
    foot_w=58.,foot_d=47.,foot_t=8.,collar_w=32.,collar_d=22.,foot_h=26.,
    frame_x=134.,frame_y=111.,rail_spacing=34.,foot_x=34.,foot_y=-57.,
    floor=5.8,pcb_z=8.4,pcb_t=1.6,post_d=7.4,pilot=2.,pilot_z=3.0,clear_d=3.,sink=5.6,
    usb_x=-12.,usb_z=11.8,usb_w=15.,usb_h=7.6,usb_r=3.,dc_x=12.,dc_z=14.,dc_d=10.6,
    lead_offset=8.,mouth=10.,flare=3.6,cheek=1.6,local_wall=4.4,seat_floor=12.,
    wire_w=7.,wire_h=2.2,fit=.25,optic_x=23.,optic_y=0.,optic_w=7.,optic_l=19.,flange=1.6,
    vent_x=-8.,vent_n=9,vent_step=4.45,vent_w=2.3,vent_long=27.,vent_drop=3.7,tilt=-22.,
    vesa_min=75.,vesa_max=100.,slot=4.8,head_d=9.8,head_depth=3.4,
    guide_x=21.,guide_slope=.9,guide_h=3.4,guide_w=6.,guide_len=34.,side_play=.4,travel_play=.3,
    stop_y=30.75,stop_pilot=2.4,lip=2.5,clamp_h=6.2,hook=1.3,corner_floor=2.2,
    tooth_offset=3.,tooth_len=9.,tube_r=1.,tube_w=20.,tube_d=10.,tube_gap=.3,socket_floor=6.,wire_exit=8.,exit_z=3.2,exit_h=7.,grub_z=16.,foot_round=3.,rim=10.,seam=.5,edge_round=1.2,bevel=.65,heel=1.6,ring_depth=.65,ring_w=1.8)

def pad(x,y,a,b,z,h,r=0):
    s=cq.Workplane('XY').box(a,b,h,centered=(True,True,False))
    if r:s=s.edges('|Z').fillet(r)
    return s.translate((x,y,z))

def mount(s,x,y,a):
    return s.rotate((0,0,0),(0,0,1),a).translate((x,y,0))

def parts(p,case,cover,dock,rail,corner,foot):
    out={}
    def add(k,s,c,rot=0,flip=False):
        out[k]=dict(shape=s,color=c,print_rotate=[180 if flip else 0,0,-rot])
    add('shell',case,'#31435D');add('cover',cover,'#A4B8CF',flip=True);add('dock',dock,'#55708B')
    x,y,t=p['frame_x'],p['frame_y'],p['rail_spacing']
    for i,(dx,dy,a) in enumerate([(-x,-y,0),(x,-y,90),(x,y,180),(-x,y,270)]):
        add(f'corner_{i+1}',mount(corner,dx,dy,a),'#50D6CE',a)
    for i,(dx,dy,a) in enumerate([(0,y,0), (x,0,-90),(0,-y,180),(-x,0,90)]):
        for j,k in enumerate((-t,t)):
            s=mount(rail.translate((k,0,0)),dx,dy,a)
            add(f'rail_{2*i+j+1}',s,'#CBD7E5',a)
    for i,k in enumerate((-p['foot_x'],p['foot_x'])):
        add(f'foot_{i+1}',foot.translate((k,p['foot_y'],0)),'#566E89')
    return out


def cyl(x,y,z,d,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(h)

def controller(p):
    w,d,h,r,l,t=p['width'],p['depth'],p['height'],p['radius'],p['lid'],p['wall']
    fl=p['floor'];b=h-l;g=p['fit'];board=p['pcb_z'];top=board+p['pcb_t']
    shell=pad(0,0,w,d,0,b,r).edges('<Z').chamfer(p['bevel']).edges('>Z').chamfer(p['seam']).cut(pad(0,0,w-2*t,d-2*t,fl,b,r-t))
    cover=pad(0,0,w,d,b,l,r).edges('>Z').chamfer(.85,.72).edges('<Z').chamfer(p['seam'])
    for x in (-p['pitch_x']/2,p['pitch_x']/2):
        for y in (-p['pitch_y']/2,p['pitch_y']/2):
            shell=shell.union(cyl(x,y,fl-.5,p['post_d'],board-fl+.5)).cut(cyl(x,y,p['pilot_z'],p['pilot'],board))
            cover=cover.union(cyl(x,y,top,p['post_d'],b-top+.5)).cut(cyl(x,y,top-.5,p['clear_d'],h))
            k=(p['sink']-p['clear_d'])/2
            cover=cover.cut(cq.Solid.makeCone(p['clear_d']/2,p['sink']/2+.5,k+.5,(x,y,h-k)))
    usb=pad(0,0,p['usb_w'],p['usb_h'],-t,t*3,p['usb_r']).rotate((0,0,0),(1,0,0),90).translate((p['usb_x'],-d/2+t/2,p['usb_z']))
    dc=cq.Workplane('XZ',origin=(p['dc_x'],-d/2+t/2,p['dc_z'])).circle(p['dc_d']/2).extrude(t,both=True)
    shell=shell.cut(usb).cut(dc)
    # Two removable H keys capture ribbon tails against the slot sills.
    a=p['mouth'];z=p['seat_floor'];L=p['local_wall'];x=w/2-(L+p['cheek']+g)/2;key_h=b-z-g
    mid=L-p['cheek']+g
    shelf=a+p['flare']+2*g+2*p['heel']
    shell=shell.union(pad(w/2-(L+t-1)/2,0,L-t+1,2*p['lead_offset']+shelf,fl-.5,b-fl+.5,1.2))
    key=pad(0,0,mid,a-2*g,0,key_h)
    for sign in (-1,1):
        key=key.union(pad(sign*(mid/2+p['cheek']/2),0,p['cheek'],a+p['flare'],0,key_h))
    key=key.edges('|Z').fillet(.28).cut(pad(0,0,t*4,p['wire_w'],-.5,p['wire_h']+.5))
    for y in (-p['lead_offset'],p['lead_offset']):
        shell=shell.cut(pad(x,y,3*t,a,z,h)).cut(pad(w/2,y,2*(p['cheek']+g),a+p['flare']+2*g,z,h))
    u,v=p['optic_x'],p['optic_y'];a,c=p['optic_w'],p['optic_l'];f=p['flange']
    cover=cover.cut(pad(u,v,a,c,b-.5,l+1,a/2-.1))
    eye=pad(u,v,a+2*f,c+2*f,b-f,f,a/2+f-.1).union(pad(u,v,a-2*g,c-2*g,b-.5,l+.5,a/2-g-.1))
    for i in range(p['vent_n']):
        j=i-(p['vent_n']-1)/2
        length=p['vent_long']-abs(j)*p['vent_drop']
        vent=pad(0,0,p['vent_w'],length,b-.5,l+1,p['vent_w']/2-.05)
        cover=cover.cut(mount(vent,p['vent_x']+p['vent_step']*j,0,p['tilt']))
    halo=pad(u,v,a+2*f+2*p['ring_w'],c+2*f+2*p['ring_w'],h-p['ring_depth'],l,a/2+f+p['ring_w']-.1)
    halo=halo.cut(pad(u,v,a+2*f,c+2*f,b,h,a/2+f-.1))
    cover=cover.cut(halo)
    return shell,cover,key.translate((x,0,z)),eye

def slide(p,shell):
    v=p['slide_gap'];base=-p['dock_t']-v;t=p['dock_t'];width=p['dock_w'];d=p['dock_d']
    dock=pad(0,0,width,d,base,t,p['radius']).union(pad(0,p['ear_y']/2,p['ear_w'],p['ear_y'],base,t,p['radius']))
    dock=dock.edges('|Z').fillet(p['edge_round']).edges('>Z').chamfer(p['bevel']).edges('<Z').chamfer(.4)
    dock=dock.cut(cyl(0,p['stop_y'],base+p['blind_web'],p['stop_pilot'],t))
    for sign in (-1,1):
        for pitch in (p['vesa_min'],p['vesa_max']):
            dock=dock.cut(cyl(sign*pitch/2,0,base-.5,p['slot'],t+1)).cut(cyl(sign*pitch/2,0,-v-p['head_depth'],p['head_d'],t))
        x=sign*p['guide_x'];a=p['guide_w']/2;z=p['guide_h'];b=p['guide_len']/2;ratio=p['guide_slope']
        rail=cq.Workplane('XZ',origin=(x,b,0)).polyline([(-a,-v-.5),(a,-v-.5),(a,-v),(a+z*ratio,z-v),(-a-z*ratio,z-v),(-a,-v)]).close().extrude(2*b)
        dock=dock.union(rail)
        e=a+v*ratio+p['side_play'];end=b+p['travel_play']
        groove=cq.Workplane('XZ',origin=(x,end,0)).polyline([(-e+.5,-.5),(e-.5,-.5),(e+z*ratio,z),(-e-z*ratio,z)]).close().extrude(end+p['depth']/2+1)
        shell=shell.cut(groove)
    return shell,dock

def channel(p):
    # s runs down the slope, n is positive towards the wall and bezel edge.
    edge=p['rail_edge'];span=p['strip_width']+2*p['edge_gap'];half=span/2+edge
    angle=radians(p['angle']);c=cos(angle);s=sin(angle);lip=p['lip'];h=p['rail_floor']+half*s
    def yz(u,n):return (u*c+n*s,h-u*s+n*c)
    left=yz(-span/2,lip);right=yz(span/2,lip)
    lo=-half*c;hi=right[0]+edge
    profile=[(lo,0),(hi,0),(hi,right[1]),right,yz(span/2,0),yz(-span/2,0),left,(lo,left[1])]
    return cq.Workplane('YZ').polyline(profile).close().extrude(p['rail_length']/2,both=True).edges('|Z').fillet(p['edge_round']).edges('<Z').chamfer(.35)

def elbow(p):
    a=p['elbow_leg'];b=p['clamp_w']/2;w=p['jaw'];e=b+w;h=p['elbow_h'];z=p['corner_floor'];u=p['hook'];k=p['clamp_h']+z
    root=pad((a-2*e)/2,0,a,2*e,0,z).union(pad(0,(a-2*e)/2,2*e,a,0,z))
    root=root.union(pad(-b-w/2,(a-2*e)/2,w,a,0,h)).union(pad((a-2*e)/2,-b-w/2,a,w,0,h))
    root=root.union(pad((a-e+b)/2,b+w/2,a-e-b,w,0,h)).union(pad(b+w/2,(a-e+b)/2,w,a-e-b,0,h))
    root=root.edges('|Z').fillet(.85).edges('<Z').chamfer(.35).edges('>Z').chamfer(.35)
    start=a-e-p['tooth_offset']-p['tooth_len']
    for sign in (-1,1):
        prof=[(sign*q,zz) for q,zz in [(b+w/2,k),(b-u,k),(b-u,h-.6),(b,h),(b+w/2,h)]]
        hook=cq.Workplane('YZ',origin=(start,0,0)).polyline(prof).close().extrude(p['tooth_len'])
        root=root.union(hook).union(mount(hook,0,0,90))
    return root

def pedestal(p):
    a,b=p['foot_w'],p['foot_d'];t=p['foot_t'];z=p['foot_h'];g=p['tube_gap']
    foot=pad(0,0,a,b,0,t,b/2-.5).edges('>Z').fillet(p['foot_round']).edges('<Z').chamfer(p['bevel'])
    foot=foot.union(pad(0,0,p['collar_w'],p['collar_d'],0,z,p['radius']).edges('>Z').fillet(p['edge_round']))
    ring=pad(0,0,a-p['rim'],b-p['rim'],t-p['ring_depth'],t,(b-p['rim'])/2-.5)
    inner=p['rim']+2*p['ring_w']
    foot=foot.cut(ring.cut(pad(0,0,a-inner,b-inner,0,t*2,(b-inner)/2-.5)))
    foot=foot.cut(pad(0,0,p['tube_w']+2*g,p['tube_d']+2*g,p['socket_floor'],z,p['tube_r']))
    foot=foot.cut(pad(0,b/2,p['wire_exit'],b,p['exit_z'],p['exit_h']))
    return foot.cut(cq.Workplane('YZ',origin=(0,0,p['grub_z'])).circle(p['stop_pilot']/2).extrude(a))

def build(p):
    assert 0 < p['angle'] < 90 and p['floor']-p['guide_h'] >= 1.2
    assert p['width']/2-p['local_wall'] > p['pcb_w']/2
    assert p['pcb_w']<=p['width']-2*p['wall'] and p['pcb_d']<=p['depth']-2*p['wall']
    assert p['pcb_w']>=p['pitch_x']+p['post_d'] and p['pcb_d']>=p['pitch_y']+p['post_d']
    shell,cover,lead,eye=controller(p)
    shell,dock=slide(p,shell)
    out=parts(p,shell,cover,dock,channel(p),elbow(p),pedestal(p))
    out['optic']=dict(shape=eye,color='#25E1CB')
    for name,sign in [('lead_A',-1),('lead_B',1)]:
        out[name]=dict(shape=lead.translate((0,sign*p['lead_offset'],0)),color='#1B243A',print_rotate=[180,0,0])
    return out
