"""AirProbe / mechanical sample 62. MIT, 2026 Creative Guild Contributors.
Cartesian mm: front -Y; bottom Z=0. build() produces printable pieces only.
"""
import cadquery as cq

PARAMS = dict(length=76., width=42., height=17., corner=5., seam=5.65,
              floor=1.6, roof=1.8, wall=2., bevel=.32, edge=1.1,
              board_x=68., board_y=35., pcb_z=4.35, pcb_t=1.6, pcb_hole=3.0,
              mount_x=60., mount_y=27., pad=6.4, post=6.2, pin=2.5,
              post_gap=.15, pilot=2., pilot_depth=7.4, screw_clear=2.9, sink=5.5,
              magnet_x=18., magnet_y=2., magnet_d=10., magnet_t=2., magnet_skin=1.2,
              magnet_play=.2, ring_wall=1.45, ring_extra=.25,
              snap_y=-11., arm_w=5.4, arm_t=2., arm_gap=.35, arm_root=2.1,
              flex_slot=.45, latch_clear=.25, hook=.6, catch_z=10.9,
              ramp=2.4, latch_land=.55, latch_play=.25,
              jack_x=-10., jack_w=20.32, jack_h=8.9, jack_gap=.35, pitch=2.54,
              usb_y=0., usb_axis=1.7, usb_w=12.4, usb_h=5.8, usb_r=2.35,
              button_x=21., button_y=-6.7, button_d=9.6, button_clear=.25,
              switch_h=7., flange=12.4, play=.15,
              led_x=5.6, led_pitch=9.4, led_y=11., led_h=.85, light_gap=.4,
              rod=3.2, rod_clear=.2, collar=5.8, collar_h=1.35, lens_recess=.08,
              plug_depth=8.6, plug_w=20.4, plug_gap=1.7, shoulder=1.35,
              clamp_h=6.2, clamp_t=1.65, clamp_gap=.22, tooth=.43, barb=.9,
              cable_t=1., rib=.16, rib_w=12., rib_h=1.6,
              shroud_depth=8.8, back_t=1.45, throat_w=17.6, throat_h=6.5,
              keyway=4.6, hole_size=1.14, grip_depth=.5, grip_x=11.,
              grip_pitch=2.8, grips=7, grip_w=1.3, grip_h=6.,
              legend_depth=.16, mark=1, panel_x=-12.4, panel_y=-8.6,
              panel_w=41.6, panel_h=17., cell=7.85, title_x=-13.55, title_y=11.9,
              title_font=4.85, cell_font=2.26, alias_font=1.65, label_font=1.85,
              line_font=1.92, brand_x=-29.6, wave_scale=1., ring_width=.43,
              led_ring=4.95, key_ring=12.8, band_y=2.85, seam_line=.26)
INK='#263447'
WHITE='#E1E7E9'
AMBER='#FF6524'

def block(x,y,a,b,z,t,r=0):
    w=cq.Workplane('XY',origin=(x,y,z)).box(a,b,t-z,centered=(True,True,False))
    return w.edges('|Z').fillet(r) if r else w

def disc(x,y,d,z,t):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(t-z)

def skins(p):
    a,b,h,r,m,w=[p[k] for k in ('length','width','height','corner','seam','wall')]
    outer=lambda z,t:block(0,0,a,b,z,t,r)
    inner=lambda z,t:block(0,0,a-2*w,b-2*w,z,t,r-w)
    base=outer(0,m).edges('<Z').chamfer(.7,.42).edges('>Z').chamfer(p['bevel']).cut(inner(p['floor'],m+1))
    lid=outer(m,h).edges('>Z').fillet(p['edge']).edges('<Z').chamfer(p['bevel']).cut(inner(m-1,h-p['roof']))
    return base,lid

def bosses(p,base,lid):
    z=p['pcb_z']; t=z+p['pcb_t']; h=p['height']-p['roof']; f=p['floor']
    for s in (-1,1):
        x=s*p['mount_x']/2
        for sign in (-1,1):
            y=sign*p['mount_y']/2
            base=base.union(disc(x,y,p['pad'],f-.2,z))
            land=t+(p['post_gap'] if sign<0 else 0)
            lid=lid.union(disc(x,y,p['post'],land,h+.2))
            if sign>0:
                d,D=p['screw_clear'],p['sink']
                cone=cq.Solid.makeCone(D/2+.1,d/2,(D-d)/2+.1,(x,y,-.1))
                base=base.cut(disc(x,y,d,-1,z+.2)).cut(cone)
                lid=lid.cut(disc(x,y,p['pilot'],t-.1,land+p['pilot_depth']))
            else:
                base=base.union(disc(x,y,p['pin'],z-.1,t-.1).edges('>Z').chamfer(.35))
        x,y=s*p['magnet_x'],p['magnet_y']; d=p['magnet_d']+2*p['magnet_play']
        u=p['magnet_skin']+p['magnet_t']+p['ring_extra']
        base=base.union(disc(x,y,d+2*p['ring_wall'],f-.1,u)).cut(disc(x,y,d,p['magnet_skin'],u+.2))
    return base,lid

def latches(p,base,lid):
    # Cantilevers sit in isolated pockets in the short walls. Reflect in YZ.
    x=p['board_x']/2+p['arm_gap']; a=x+p['arm_t']; b=a+p['latch_clear']
    c=b+p['hook']; w=p['arm_w']; y=p['snap_y']; z=p['catch_z']; l=z+p['latch_land']; e=l+p['ramp']
    end=p['length']/2; g=p['flex_slot']; f=p['floor']; root=p['arm_root']
    foot=block((x+end)/2,y,end-x,w+2*g,f-.1,root)
    gap=block((x+b)/2,y,b-x,w+2*g,root,p['seam']+.1)
    tab=(cq.Workplane('XZ',origin=(0,y+w/2,0)).polyline([(x,root-.1),(a,root-.1),(a,z),(c,z),(c,l),(a,e),(x,e)]).close().extrude(w))
    recess=block((x+b)/2,y,b-x,w+2*g,p['seam']-.2,e+.4)
    window=block(end,y,2*(end-x),w+2*g,z-p['latch_play'],e+.4)
    for mirror in (False,True):
        side=lambda obj:obj.mirror('YZ') if mirror else obj
        base=base.union(side(foot)).cut(side(gap)).union(side(tab))
        lid=lid.cut(side(recess)).cut(side(window))
    return base,lid

def ports(p,base,lid):
    t=p['pcb_z']+p['pcb_t']; w=p['wall']; x=p['length']/2; y=-p['width']/2
    slot=block(p['jack_x'],y,p['jack_w']+2*p['jack_gap'],w*3,p['seam']-.2,t+p['jack_h']+p['jack_gap']+.01)
    usb=block(x,p['usb_y'],w*3,p['usb_w'],t+p['usb_axis']-p['usb_h']/2,t+p['usb_axis']+p['usb_h']/2).edges('|X').fillet(p['usb_r'])
    return base.cut(usb),lid.cut(usb).cut(slot)

def controls(p,lid):
    h=p['height']; u=h-p['roof']; t=p['pcb_z']+p['pcb_t']
    x=p['button_x']; y=p['button_y']; d=p['button_d']
    lid=lid.cut(disc(x,y,d+2*p['button_clear'],u-.1,h+.1))
    button=disc(x,y,p['flange'],t+p['switch_h']+p['play'],u).edges('<Z').chamfer(.28)
    button=button.union(disc(x,y,d,u-.1,h).edges('>Z').fillet(.55))
    extra=dict(key=dict(shape=button,color=AMBER))
    for i,(name,color) in enumerate(zip(('power','wifi','trigger'),('#58DFC0','#53B6FE','#FFAC3C'))):
        x=p['led_x']+i*p['led_pitch']; y=p['led_y']; d=p['rod']
        lid=lid.cut(disc(x,y,d+2*p['rod_clear'],u-.1,h+.1))
        pipe=disc(x,y,d,t+p['led_h']+p['light_gap'],h-p['lens_recess']).edges('>Z').fillet(.3)
        rise=(p['collar']-d)*.6; shoulder=u-p['collar_h']
        pipe=pipe.union(cq.Solid.makeCone(d/2,p['collar']/2,rise,(x,y,shoulder-rise)))
        pipe=pipe.union(disc(x,y,p['collar'],shoulder,u))
        extra[name]=dict(shape=pipe,color=color)
    return lid,extra

def relief(p):
    # The detachable bar snaps over the two end shoulders of a folded IDC plug.
    x=p['jack_x']; z=p['pcb_z']+p['pcb_t']+p['jack_h']/2
    face=-p['width']/2-p['plug_gap']; rear=face-p['plug_depth']
    seat=rear-p['cable_t']; end=face-p['shoulder']
    t=p['clamp_t']; w=p['plug_w']/2+p['clamp_gap']; depth=p['clamp_h']
    shape=block(x,seat-t/2,2*(w+t),t,z-depth/2,z+depth/2).edges('|Z and <Y').fillet(.75)
    for s in (-1,1):
        a=x+s*w; b=a+s*t; c=a-s*(p['tooth']+p['clamp_gap']); y=end  # seated hooks, no axial slack
        points=[(a,seat-.1),(b,seat-.1),(b,y+p['barb']+1),(a,y+p['barb']+1),(c,y+p['barb']),(c,y),(a,y)]
        arm=cq.Workplane('XY',origin=(0,0,z-depth/2)).polyline(points).close().extrude(depth)
        shape=shape.union(arm)
    return shape.union(block(x,seat,p['rib_w'],2*p['rib'],z-p['rib_h']/2,z+p['rib_h']/2,p['rib']*.7))

def pin_grid(p):
    z=p['pcb_z']+p['pcb_t']+p['jack_h']/2
    for col in range(5):
        for row in range(2):
            yield 2*col+row+1,p['jack_x']+(col-2)*p['pitch'],z+(.5-row)*p['pitch']

def shroud(p):
    z=p['pcb_z']+p['pcb_t']; x=p['jack_x']; y=-p['width']/2; d=p['shroud_depth']
    h=p['jack_h']; zc=z+h/2; a=p['throat_h']/2; f=y+d-p['back_t']
    piece=block(x,y+d/2,p['jack_w'],d,z,z+h).edges('|Y').fillet(.48).edges('<Y').chamfer(.23)
    piece=piece.cut(block(x,(y+f-.2)/2,p['throat_w'],f-y+.2,zc-a,zc+a))
    piece=piece.cut(block(x,(y+f-.2)/2,p['keyway'],f-y+.2,zc, z+h+.2))
    for i,px,pz in pin_grid(p):
        q=p['hole_size']; piece=piece.cut(block(px,f,q,3*p['back_t'],pz-q/2,pz+q/2))
    return piece

def glyph(s,x,y,size,z,depth):
    obj=(cq.Workplane('XY').text(s,size,depth,font='DejaVu Sans',kind='bold',combine=False).val())
    bb=obj.BoundingBox()
    return obj.translate((x-(bb.xmin+bb.xmax)/2,y-(bb.ymin+bb.ymax)/2,z))

def graphics(p):
    # Manufacturing artwork doubles as cutters. Return (ink, solid) in assembly coordinates.
    depth=p['legend_depth']; z=p['height']-depth; dz=depth+.04
    dark,hot,ice,gold='ink','orange','paper','gold'
    def text(s,x,y,size,c=dark):return c,glyph(s,x,y,size,z,dz)
    def bar(x,y,w,h,c=dark):return c,block(x,y,w,h,z,z+dz).val()
    def ring(x,y,d,c=dark):return c,cq.Workplane('XY',origin=(x,y,z)).circle(d/2).circle(d/2-p['ring_width']).extrude(dz).val()
    def poly(points,c):return c,cq.Workplane('XY',origin=(0,0,z)).polyline(points).close().extrude(dz).val()
    k=p['wave_scale']; x=p['brand_x']; y=p['title_y']
    points=[(-3.3,-.35),(-1.85,-.35),(-1.85,2.65),(.6,2.65),(.6,-1.6),(1.6,-1.6),(1.6,.45),(3.3,.45),(3.3,-.55),(2.6,-.55),(2.6,-2.6),(-.4,-2.6),(-.4,1.65),(-.85,1.65),(-.85,-1.35),(-3.3,-1.35)]
    yield poly([(x+u*k,y+v*k) for u,v in points],hot)
    yield text('AirProbe',p['title_x'],y,p['title_font'])
    yield text('JTAG   /   SWD   +   LOGIC   08',-18.8,6.45,p['line_font'])
    yield bar(0,p['band_y'],p['length']-10,p['seam_line'])
    for i,s in enumerate(('PWR','WiFi','TRIG')):
        x=p['led_x']+i*p['led_pitch']; y=p['led_y']
        yield text(s,x,y-4.8,p['label_font'])
        yield ring(x,y,p['led_ring'])
    x=p['button_x']; y=p['button_y']
    yield ring(x,y,p['key_ring'])
    yield text('TRIG  /  PAIR',x,y-9,p['label_font'])
    x=p['panel_x']; y=p['panel_y']; cell=p['cell']
    yield bar(x,y,p['panel_w']-3,p['seam_line'],ice)
    for i in range(5):
        tx=x+(i-2)*cell
        for j,sign in enumerate((1,-1)):
            no=2*i+j
            label='CH'+str(no) if no<8 else 'GND'
            alias=('SWDIO','SWCLK','TX','RX','TDI','TDO','nRST','AUX','09','10')[no]
            yield text(label,tx,y+sign*3.95+1.32,p['cell_font'],ice)
            yield text(alias,tx,y+sign*3.95-1.36,p['alias_font'],gold)
    a=x-p['panel_w']/2+1.1; b=y+5.35
    yield poly([(a,b+.7),(a+1.,b),(a,b-.7)],gold)

def finishing(p,lid):
    y=-p['width']/2; z=(p['seam']+p['height'])/2
    for i in range(p['grips']):
        x=p['grip_x']+i*p['grip_pitch']; h=p['grip_h']/2
        slot=block(x,y,p['grip_w'],2*p['grip_depth'],z-h,z+h).edges('|Y').fillet(p['grip_w']*.48)
        lid=lid.cut(slot)
    if p['mark']:
        cuts=[s for c,s in graphics(p)]
        lid=lid.cut(cq.Compound.makeCompound(cuts),clean=False)
    return lid

def build(p):
    base,lid=skins(p)
    base,lid=bosses(p,base,lid)
    base,lid=latches(p,base,lid)
    base,lid=ports(p,base,lid)
    lid,extras=controls(p,lid)
    lid=finishing(p,lid)
    return dict(tray=dict(shape=base,color=INK),cover=dict(shape=lid,color=WHITE,print_rotate=[180,0,0]),
                **extras, hood=dict(shape=shroud(p),color=INK,print_rotate=[-90,0,0]),
                cable_clip=dict(shape=relief(p),color=INK))
