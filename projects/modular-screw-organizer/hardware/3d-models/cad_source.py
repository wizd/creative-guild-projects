# SPDX-License-Identifier: MIT
"""Guild 7050 modular hardware bins. Millimetres, +Z up, front at -Y.

Edit PARAMS or call build(dict(PARAMS, lid_type='flip')). The parts are
returned assembled. 'print_rotate' describes the separate print orientations.
Run this file with Python and CadQuery for STL and STEP, or with cad run
for a complete set including a 3MF plate, GLB, checks and renders.
"""
import math
import cadquery as cq

PARAMS = dict(
    module_width=70., module_depth=50., module_height=40.,
    divider_count=1, dovetail_clearance=.25, label_slot_height=12.,
    lid_type='drawer',  # drawer | flip | none
    rail=8.4, wall=1.6, floor=1.8, plate=2.2, divider=1.4,
    slide=.4, reveal=5.6, seat=1.6, lid_gap=.3, headroom=.6,
    shoulder=4.4, post=4.6, end_post=15.5, web=1.6,
    edge=.9, easing=.4, recess=3.2, etch=.6, emblem=4.2, vent_margin=6.,
    key_neck=2.6, key_head=4.6, key_depth=2.4, key_land=.55, key_length=12., key_sink=.4,
    lug_width=4.4, lug_height=1.6, lug_length=5.6, lug_inset=11.,
    stack_gap=.32, lug_offset=3.9, lug_slope=.88,
    paper_width=36., paper_gap=.7, bezel=1.4, overlap=2.4,
    grip_depth=5.2, grip_flare=2.4, label_base=14.,
    pivot_back=6.3, pivot_down=3.3, bore=2.65, knuckle_width=7.,
    knuckle_half=2.7, knuckle_depth=6.6, open_lip=.6,
    frame_colour='#204657', insert_colour='#F3B354',
    lid_colour='#50A49C', key_colour='#F06E40')


def box(x0,x1,y0,y1,z0,z1):
    return cq.Workplane('XY').box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))


def softblock(x0,x1,y0,y1,z0,z1,r):
    return box(x0,x1,y0,y1,z0,z1).edges('|Z').fillet(r)


def shell(a,b,h,p):
    return softblock(-a,a,-b,b,0,h,p['edge']).edges('<Z').chamfer(p['easing'])


def prism(points,z0,z1):
    return cq.Workplane('XY',origin=(0,0,z0)).polyline(points).close().extrude(z1-z0)


def sideways(points,y0,y1):
    return cq.Workplane('XZ',origin=(0,y1,0)).polyline(points).close().extrude(y1-y0)


def dims(p):
    a,b,h = p['module_width']/2,p['module_depth']/2,p['module_height']
    if p['lid_type'] not in ('drawer','flip','none'):
        raise ValueError('lid_type: drawer / flip / none')
    if type(p['divider_count']) is not int or not 0 <= p['divider_count'] <= 3:
        raise ValueError('divider_count must be an integer from 0 to 3')
    if min(2*a-64,2*b-46,h-34)<0 or not .15 <= p['dovetail_clearance'] <= .38:
        raise ValueError('Minimum 64 x 46 x 34. Use 0.15 to 0.38 mm dovetail clearance.')
    if not 7 <= p['label_slot_height'] <= h-p['label_base']-9:
        raise ValueError('Check label height against label_base and module_height.')
    if p['paper_width']/2+p['bezel']*1.5 > a-p['rail']-p['slide']-1:
        raise ValueError('Reduce paper_width or widen module.')
    return a,b,h,a-p['rail'],p['wall'],p['floor']


def dovetail(p, female=False):
    # A male half on each side of x=0. Offset measured normal to each flank.
    _,_,h,_,_,_ = dims(p)
    n,d = p['key_neck']/2,p['key_depth']
    slope = (p['key_head']/2-n)/(d-p['key_land'])
    g = p['dovetail_clearance'] if female else 0
    root = n+g*math.hypot(1,slope)
    tip = p['key_head']/2+g
    turn = (tip-root)/slope
    end = d+g
    pts = [(-end,-tip),(-turn,-tip),(0,-root),(turn,-tip),(end,-tip),
           (end,tip),(turn,tip),(0,root),(-turn,tip),(-end,tip)]
    return prism(pts,h-p['key_sink']-p['key_length'],h+1 if female else h-p['key_sink'])


def socket_list(p):
    a,b,_,_,_,_ = dims(p)
    for sign in (-1,1):
        yield sign*a,0,0
        for end in (-1,1):
            yield sign*(a-p['rail']/2),end*b,90


def located(key,x,y,angle):
    return key.rotate((0,0,0),(0,0,1),angle).translate((x,y,0))


def interfaces(body,p):
    a,b,h,c,t,f = dims(p)
    slot = dovetail(p,True)
    for xyz in socket_list(p):
        body = body.cut(located(slot,*xyz))
    # Vertical reliefs leave continuous walls inside; stanchions support the stack.
    core = c+p['web']+(p['seat'] if p['lid_type']=='drawer' else 0)
    gap = p['stack_gap']
    r,l,k,m = p['lug_width']/2,p['lug_length']/2,p['lug_height'],p['lug_slope']
    for sign in (-1,1):
        cx = sign*(a-p['lug_offset'])
        for end in (-1,1):
            ya,yb = sorted((end*p['post'],end*(b-p['end_post'])))
            xa,xb = sorted((sign*core,sign*(a+1)))
            body = body.cut(box(xa,xb,ya,yb,f,h+1))
            cy = end*(b-p['lug_inset'])
            crown = r-k*m
            tab = sideways([(cx-r,h),(cx+r,h),(cx+crown,h+k),(cx-crown,h+k)],cy-l,cy+l)
            # A peaked female roof avoids a horizontal bridge inside the footprint.
            u = r+gap
            recess = sideways([(cx-u,-1),(cx+u,-1),(cx+u,0),(cx,u/m),(cx-u,0)],
                              cy-l-gap,cy+l+gap)
            body = body.union(tab).cut(recess)
    return body


def partitions(body,p,x,y0,y1,base,top):
    n,d = p['divider_count'],p['divider']/2
    if n:
        body = body.union(box(-d,d,y0,y1,base,top))
    if n>=2:
        mid = (y0+y1)/2
        body = body.union(box(-x,x if n==3 else 0,mid-d,mid+d,base,top))
    return body


def pull(p,y):
    # Flared pull with two retaining lips, a bottom stop and an open paper path.
    w,g,e = p['paper_width']/2,p['paper_gap'],p['bezel']
    front = y-p['grip_depth']
    outer,inner = w+e*1.5,w+e*1.5-p['grip_flare']
    base = p['label_base']
    top = base+p['label_slot_height']
    back = front+g+e
    blank = prism([(-outer,front),(outer,front),(outer,back),(inner,y),(-inner,y),(-outer,back)],
                  base-e-p['grip_depth']*1.08,top).edges('|Z and <Y').fillet(p['edge'])
    ramp = cq.Workplane('YZ').polyline([(front,base-e),(y,base-e-p['grip_depth']*1.08),
                                        (y,top),(front,top)]).close().extrude(outer+1,both=True)
    window = w-p['overlap']
    return (blank.intersect(ramp).cut(box(-w,w,front+e,back,base,top+1))
            .cut(box(-window,window,front-1,front+e+.1,base+e,top+1)))


def pivot_hole(p,inverted=False):
    a,b,h,_,_,_ = dims(p)
    y,z,r = b-p['pivot_back'],h-p['pivot_down'],p['bore']/2
    # Tangential roof above a circular bore. The cover prints upside down.
    k = r/math.sqrt(2)
    s = -1 if inverted else 1
    return (cq.Workplane('YZ',origin=(-a-1,y,z)).moveTo(-k,s*k)
            .threePointArc((0,-s*r),(k,s*k)).lineTo(0,s*2*k).close().extrude(2*a+2))


def flip_cover(p):
    _,b,h,c,_,_ = dims(p)
    x,y,d = c-p['slide'],b-p['pivot_back'],p['knuckle_half']
    lid = box(-x,x,-b+p['open_lip'],y+d,h-p['plate'],h).edges('|Z and <Y').fillet(p['recess'])
    for sign in (-1,1):
        x0,x1 = sorted((sign*x,sign*(x-p['knuckle_width'])))
        lid = lid.union(box(x0,x1,y-d,y+d,h-p['knuckle_depth'],h))
    return lid.cut(pivot_hole(p,True))


def drawer_parts(p):
    a,b,h,c,t,f = dims(p)
    s,r,u = p['slide'],p['seat'],p['lid_gap']
    j,m = h-p['plate'],b-p['shoulder']
    casing = shell(a,b,h,p).cut(box(-c,c,-b-1,b-t,f,h+1))
    # Open centre, leaving continuous runners under both sides of the tray.
    ex,ey = c-p['vent_margin'],b-p['vent_margin']
    casing = casing.cut(softblock(-ex,ex,-ey,ey,-1,f+1,p['recess']))
    casing = casing.cut(box(-c-r,c+r,-m,m,j,h+1))
    cover = box(-c+u,c-u,-b+u,b-t-u,j,h).union(box(-c-r+u,c+r-u,-m+u,m-u,j,h))
    cover = cover.edges('|Z and <Y').fillet(p['recess'])
    # Shallow hex socket and twin lines on the removable deck.
    radius = p['emblem']
    cut = cq.Workplane('XY',origin=(0,0,h-p['etch']))
    stamp = cut.polygon(6,2*radius).polygon(6,radius).extrude(p['etch']+1)
    cover = cover.cut(stamp)
    for sign in (-1,1):
        length = c-radius-2*p['recess']
        mark = cut.center(sign*(radius+p['recess']+length/2),0).slot2D(length,p['divider']).extrude(p['etch']+1)
        cover = cover.cut(mark)
    q = c-s
    y,v,l = -b+p['reveal'],b-t,j-p['headroom']
    tray = softblock(-q,q,y,v,f,l,p['edge']+t).edges('<Z').chamfer(p['easing'])
    tray = tray.cut(softblock(-q+t,q-t,y+t,v-t,f+t,l+1,p['edge']))
    tray = partitions(tray,p,q-t,y+t,v-t,f+t,l).union(pull(p,y))
    return {'frame':dict(shape=interfaces(casing,p),color=p['frame_colour']),
            'drawer':dict(shape=tray,color=p['insert_colour']),
            'deck':dict(shape=cover,color=p['lid_colour'])}


def bin_parts(p):
    a,b,h,c,t,f = dims(p)
    y = -b+p['reveal']
    flip = p['lid_type']=='flip'
    body = shell(a,b,h,p).cut(box(-c,c,y+t,b-t,f,h+1))
    body = body.cut(box(-c,c,-b-1,y,f,h+1))
    if flip:
        body = body.cut(box(-c,c,-b-1,b-t,h-p['plate'],h+1)).cut(pivot_hole(p))
    top = h-p['plate']-p['headroom'] if flip else h
    body = partitions(body,p,c,y+t,b-t,f,top).union(pull(p,y))
    if flip and p['divider_count']:
        # The centre divider clears the full swept radius of the rear edge.
        cut_y = b-p['pivot_back']-p['knuckle_half']-p['headroom']
        body = body.cut(box(-t,t,cut_y,b-t,h-p['knuckle_depth']-p['headroom'],h+1))
    result = {'bin':dict(shape=interfaces(body,p),color=p['frame_colour'])}
    if flip:
        result['lid'] = dict(shape=flip_cover(p),color=p['insert_colour'],print_rotate=[180,0,0])
    return result


def build(p):
    parts = drawer_parts(p) if p['lid_type']=='drawer' else bin_parts(p)
    # Allocate one right-hand and two rear keys per cell. Keep boundary spares.
    key = dovetail(p)
    for x,y,angle in socket_list(p):
        if y<0 or (not y and x<0):
            continue
        name = 'key_side' if not y else ('key_left' if x<0 else 'key_right')
        parts[name] = dict(shape=located(key,x,y,angle),color=p['key_colour'],
                           print_rotate=[90,0,0] if angle else [0,90,90])
    return parts


def export(out,p):
    from pathlib import Path
    dest = Path(out)
    dest.mkdir(exist_ok=True,parents=True)
    for name,part in build(p).items():
        obj = part['shape']
        cq.exporters.export(obj,str(dest/(name+'.step')))
        for axis,deg in zip(((1,0,0),(0,1,0),(0,0,1)),part.get('print_rotate',())):
            if deg:
                obj = obj.rotate((0,0,0),axis,deg)
        bounds = obj.val().BoundingBox()
        obj = obj.translate((-bounds.center.x,-bounds.center.y,-bounds.zmin))
        cq.exporters.export(obj,str(dest/(name+'.stl')),tolerance=.03,angularTolerance=.1)


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',default='parts')
    for key in ('lid_type','divider_count','module_width','module_depth','module_height',
                'dovetail_clearance','label_slot_height'):
        parser.add_argument('--'+key,type=type(PARAMS[key]),default=PARAMS[key])
    args = vars(parser.parse_args())
    export(args.pop('out'),dict(PARAMS,**args))
