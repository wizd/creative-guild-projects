"""MailGuard | Creative Guild Contributors 2026 | MIT | mm, Z up, -Y front.
Run cad run src/model.py --out build. All dimensions are nominal finished sizes.
"""
import cadquery as cq

PARAMS = dict(
    box_w=72., box_d=48., box_h=24., box_r=6.5, cap_t=2.6, wall=4.5, floor=4.4,
    lip=1.2, drop=1.6, slip=.25, groove_offset=3.0, groove_w=1.55, groove_depth=.95,
    magnet_dx=44., magnet_dy=24., magnet_d=10.4, magnet_depth=3.2,
    field_pcb=[60.,38.,1.], field_inset=2.4, field_boss=5.2, pilot=1.6, clear=2.4,
    head_d=4.8, head_depth=1.3, pilot_depth=9., aa_pitch=15.8, aa_axis=12.,
    cell_channel=15.1, saddle_x=16., saddle_w=5., saddle_h=9.6, saddle_span=33.2,
    stop_x=27., stop_t=1.6, stop_w=10., stop_z=17.,
    glass_w=23.,glass_h=11.,glass_r=4.8, glass_t=1.5,glass_z=12.,glass_seat=1.8,
    port_w=16.,port_h=6.,port_r=2.8,
    dock_w=64.,dock_d=64.,dock_h=38.,shoulder=14.,plinth=5.2,foot_r=2.,shell=2.4,
    front_set=2., front_gap=.2, door_inset=.45, door_bottom=5.6, dock_pcb=[48.,48.,1.6],
    dock_inset=3., pcb_lift=2.3, post_d=5.6, board_bore=5., lock_x=27.5, lock_y=25.8,
    lock_d=6.4,lock_z=15.4, base_head_depth=2.1, usb_w=15., usb_h=8., usb_z=10.8, usb_r=2.2,
    slot_z=26.2,slot_w=37.,slot_h=4.6,slot_r=2.2, diffuser_t=2.2,
    key_x=-7.,key_y=1., key_d=10.,key_recess=14., key_depth=.8,key_sink=.2,
    key_post=5.4,key_end=16.1,key_stop=10., key_stop_t=1.8,key_guide=9.,key_guide_d=14.6,
    key_clear=.3,key_flange_gap=.25,key_top_t=2.6,
    separation=86.,pivot_y=-11.,pivot_z=21.,blade_top=38.,flag_stem=4.6,blade_w=18.,
    blade_h=13.,flag_t=3.,hub_d=12.,flag_gap=2.,shaft_d=8.8,horn_center=2.5,
    horn_fastener=1.7,horn_pitch=[8.,12.],pine='#18535A',ivory='#F6E8CC',red='#ED3D30',
    honey='#FFB036',ink='#162C38',
    rim_radius=1., trim_depth=.55, trim_width=1.55, trim_stations=[-25.,26.5],
    mark_depth=.52, mark_w=25., mark_h=15., mark_r=2.5, line=1.7,
    stamp_z=15., stamp_scale=.64, wing_lengths=[9.,6.], wing_space=3., wing_gap=3.,
    door_border=3., border_line=1., border_depth=.45, blade_round=1.3,
    rail_length=17., rail_reach=6., rail_t=1.8, servo_offset=5.,servo_slot=9.8)


def slab(w,d,z0,z1,r=0,x=0,y=0):
    s=cq.Workplane('XY').box(w,d,z1-z0,centered=(True,True,False))
    if r: s=s.edges('|Z').fillet(r)
    return s.translate((x,y,z0))


def disc(x,y,z0,z1,d):
    return cq.Workplane('XY',origin=(x,y,z0)).circle(d/2).extrude(z1-z0)


def along_x(x0,x1,y,z,d):
    return cq.Workplane('YZ',origin=(x0,y,z)).circle(d/2).extrude(x1-x0)


def panel(w,h,y0,y1,z,r):
    return slab(w,y1-y0,z-h/2,z+h/2,y=(y0+y1)/2).edges('|Y').fillet(r)


def arch(w,y0,y1,bottom,top,r):
    return slab(w,y1-y0,bottom,top,y=(y0+y1)/2).edges('|Y and >Z').fillet(r)


def part(s,x,c,rot=(0,0,0)):
    return dict(shape=s.translate((x,0,0)),color=c,print_rotate=list(rot))


def corners(x,y):
    return [(i*x,j*y) for i in (-1,1) for j in (-1,1)]


def mounts(p,unit):
    a,b,t=p[unit+'_pcb']
    v=p[unit+'_inset']
    return corners(a/2-v,b/2-v)


def postmark(p,z,scale=1.):
    """Recessed airmail symbol. Fill recessed lines with contrasting paint if desired."""
    w=p['mark_w']*scale; h=p['mark_h']*scale; r=p['mark_r']*scale
    lw=p['line']*scale; a=z-p['mark_depth']; b=z+1
    mark=slab(w,h,a,b,r).cut(slab(w-2*lw,h-2*lw,a-1,b+1,r-lw))
    dx=w/2-lw*.75; dy=h/2-lw*.8
    v=[(-dx,dy),(0,-lw),(dx,dy),(dx,dy-lw*1.2),(0,-lw*2.2),(-dx,dy-lw*1.2)]
    mark=mark.union(cq.Workplane('XY',origin=(0,0,a)).polyline(v).close().extrude(b-a))
    for sign in (-1,1):
        for index,length in enumerate(p['wing_lengths']):
            span=length*scale; x=sign*(w/2+p['wing_gap']*scale+span/2)
            mark=mark.union(slab(span,lw,a,b,lw*.45,x,(.5-index)*p['wing_space']*scale))
    return mark


def outdoor(p):
    w,d,h,r=p['box_w'],p['box_d'],p['box_h'],p['box_r']
    z=h-p['cap_t']; bottom=p['floor']; seat=z-p['field_pcb'][2]
    def inset(k,a,b): return slab(w-2*k,d-2*k,a,b,r-k)
    def ring(i,j,a,b): return inset(i,a,b).cut(inset(j,a-1,b+1))
    # Downturned cap and stepped upstand. The gasket sits inside the step.
    a=inset(0,0,z-p['drop']-p['slip']).edges("<Z").chamfer(.5).union(inset(p['lip']+p['slip'],bottom,z))
    a=a.cut(inset(p['wall'],bottom,z+1))
    b=inset(0,z,h).edges('>Z').chamfer(.55).union(ring(0,p['lip'],z-p['drop'],z+.2))
    for x,y in corners(p['magnet_dx']/2,p['magnet_dy']/2):
        a=a.cut(disc(x,y,-1,p['magnet_depth'],p['magnet_d']))
    for x,y in mounts(p,'field'):
        a=a.union(disc(x,y,bottom-.2,seat,p['field_boss'])).cut(disc(x,y,seat-p['pilot_depth'],seat+1,p['pilot']))
        b=b.cut(disc(x,y,z-1,h+1,p['clear'])).cut(disc(x,y,h-p['head_depth'],h+1,p['head_d']))
    g=p['groove_offset']; v=p['groove_w']/2
    b=b.cut(ring(g-v,g+v,z-.1,z+p['groove_depth']))
    # Integral saddles, with open tops for vertical insertion of both cells.
    for x in (-p['saddle_x'],p['saddle_x']):
        rib=slab(p['saddle_w'],p['saddle_span'],bottom-.2,p['saddle_h'],x=x)
        for side in (-1,1):
            rib=rib.cut(along_x(-w,w,side*p['aa_pitch']/2,p['aa_axis'],p['cell_channel']))
        a=a.union(rib)
    for x,y in corners(p['stop_x']+p['stop_t']/2,p['aa_pitch']/2):
        a=a.union(slab(p['stop_t'],p['stop_w'],bottom-.2,p['stop_z'],x=x,y=y))
    front=-d/2; vz=p['glass_z']; q=p['slip']
    a=a.cut(panel(p['glass_w']+2*q,p['glass_h']+2*q,front-1,front+p['glass_seat'],vz,p['glass_r']+q))
    a=a.cut(panel(p['port_w'],p['port_h'],front-1,front+p['wall']+1,vz,p['port_r']))
    glass=panel(p['glass_w'],p['glass_h'],front,front+p['glass_t'],vz,p['glass_r'])
    b=b.cut(postmark(p,h))
    return a,b,glass


def flag(p):
    y,z=p['pivot_y'],p['pivot_z']
    h,w,t=p['blade_top'],p['blade_w'],p['flag_t']
    x=p['dock_w']/2+p['flag_gap']
    o=cq.Workplane('YZ',origin=(x,y,z)); stem=p['flag_stem']/2
    profile=[(-stem,0),(stem,0),(stem,h-p['blade_h']),(w,h-p['blade_h']),(w,h),(-stem,h)]
    s=o.polyline(profile).close().extrude(t).union(o.circle(p['hub_d']/2).extrude(t))
    s=s.edges('|X').fillet(p['blade_round'])
    s=s.edges('>X').chamfer(.35)
    s=s.cut(along_x(x-1,x+t+1,y,z,p['horn_center']))
    for dy in p['horn_pitch']: s=s.cut(along_x(x-1,x+t+1,y,z+dy,p['horn_fastener']))
    return s


def dock(p):
    w,d,h=p['dock_w'],p['dock_d'],p['dock_h']
    f,r,t=p['plinth'],p['shoulder'],p['shell']; front=-d/2; rear=d/2
    face=front+p['front_set']; k=p['door_inset']; gap=p['front_gap']
    base=slab(w,d,0,f,p['foot_r']).edges('<Z').chamfer(.7).edges('>Z').fillet(.6)
    hood=arch(w,face,rear,f,h,r).edges('|Z').fillet(p['rim_radius']).cut(arch(w-2*t,face-1,rear-t,f-1,h-t,r-t))
    for yc in p['trim_stations']:
        depth=p['trim_depth']; half=p['trim_width']/2
        band=slab(w+2,half*2,f-1,h+1,y=yc).cut(arch(w-2*depth,yc-half-1,yc+half+1,f-2,h-depth,r-depth))
        hood=hood.cut(band)
    door=arch(w-2*k,front,face-gap,p['door_bottom'],h-k,r-k).faces('<Y').edges().chamfer(.45)
    def border(i,a,b):
        return arch(w-2*i,a,b,f+i,h-i,r-i)
    off=p['door_border']
    door=door.cut(border(off,front-1,front+p['border_depth']).cut(border(off+p['border_line'],front-2,face)))
    door=door.cut(postmark(p,0,p['stamp_scale']).rotate((0,0,0),(1,0,0),90).translate((0,front,p['stamp_z'])))
    for x,y in corners(p['lock_x'],p['lock_y']):
        hood=hood.union(disc(x,y,f,p['lock_z'],p['lock_d'])).cut(disc(x,y,f-1,f+p['pilot_depth'],p['pilot']))
        base=base.cut(disc(x,y,-1,f+1,p['clear'])).cut(disc(x,y,-1,p['base_head_depth'],p['head_d']))
    for x,y in mounts(p,'dock'):
        base=base.union(disc(x,y,f-.2,f+p['pcb_lift'],p['post_d'])).cut(disc(x,y,f+p['pcb_lift']-p['board_bore'],f+p['pcb_lift']+1,p['pilot']))
    hood=hood.cut(panel(p['usb_w'],p['usb_h'],rear-t-1,rear+1,p['usb_z'],p['usb_r']))
    hood=hood.cut(along_x(w/2-t-1,w/2+1,p['pivot_y'],p['pivot_z'],p['shaft_d']))
    for j in (-1,1):
        L=p['rail_length']; u=p['rail_reach']; thick=p['rail_t']
        yc=p['pivot_y']-p['servo_offset']+L/2; zc=p['pivot_z']+j*(p['servo_slot']+thick)/2
        hood=hood.union(slab(u+1,L,zc-thick/2,zc+thick/2,x=w/2-t-(u-1)/2,y=yc))
    q=p['slip']
    door=door.cut(panel(p['slot_w']+2*q,p['slot_h']+2*q,front-1,face+1,p['slot_z'],p['slot_r']+q))
    lens=panel(p['slot_w'],p['slot_h'],front,front+p['diffuser_t'],p['slot_z'],p['slot_r'])
    x,y=p['key_x'],p['key_y']; stop=h-t-p['key_guide']; head=h-p['key_sink']
    def boss(a,b,d): return disc(x,y,a,b,d)
    hood=hood.union(boss(stop,h-t+.2,p['key_guide_d']))
    hood=hood.cut(boss(stop-1,h+1,p['key_post']+2*p['key_clear']))
    hood=hood.cut(boss(h-p['key_depth'],h+1,p['key_recess']))
    hood=hood.cut(boss(h-p['key_top_t']-p['key_sink']-1,h+1,p['key_d']+2*p['key_clear']))
    # Button installed from outside; separate split-free collar is bonded inside.
    key=boss(p['key_end'],head-.2,p['key_post']).union(boss(head-p['key_top_t'],head,p['key_d']))
    key=key.edges('>Z').fillet(.65)
    zz=stop-p['key_flange_gap']
    collar=boss(zz-p['key_stop_t'],zz,p['key_stop']).cut(boss(zz-p['key_stop_t']-1,zz+1,p['key_post']+.4))
    return base,hood,door,lens,key,collar


def build(p):
    x=p['separation']/2
    a,b,glass=outdoor(p)
    base,hood,door,lens,key,collar=dock(p)
    return dict(field_tray=part(a,-x,p['pine']),field_cap=part(b,-x,p['ivory'],(180,0,0)),
                window_pattern=part(glass,-x,p['ink'],(-90,0,0)),dock_base=part(base,x,p['pine']),
                dock_hood=part(hood,x,p['ivory'],(-90,0,0)),mail_door=part(door,x,p['pine'],(-90,0,0)),
                slot_diffuser=part(lens,x,p['honey'],(-90,0,0)),reset_key=part(key,x,p['honey'],(180,0,0)),
                key_keeper=part(collar,x,p['pine']),signal_flag=part(flag(p),x,p['red'],(0,-90,0)))
