# SPDX-License-Identifier: MIT
"""A pair of test blocks using the production slot and key profiles."""
import model as binmodel

PARAMS = dict(binmodel.PARAMS, test_width=8., test_depth=14., test_height=15.)


def build(p):
    x,y,z = p['test_width'],p['test_depth']/2,p['test_height']
    dz = z-p['module_height']
    slot = binmodel.dovetail(p,True).translate((0,0,dz))
    key = binmodel.dovetail(p).translate((0,0,dz))
    block = binmodel.softblock(0,x,-y,y,0,z,p['edge']).cut(slot)
    return {'coupon_A':dict(shape=block,color=p['frame_colour']),
            'coupon_B':dict(shape=block.mirror('YZ'),color=p['lid_colour']),
            'key':dict(shape=key,color=p['key_colour'],print_rotate=[0,90,90])}
