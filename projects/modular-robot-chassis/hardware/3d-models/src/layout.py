# SPDX-License-Identifier: MIT
"""Repack exported print meshes. Run with the build directory as the argument."""
from pathlib import Path
import sys, itertools
import numpy as np
import trimesh as tm

def layout(root):
    root=Path(root)
    (root/'plates').mkdir(exist_ok=True)
    solids={path.stem:tm.load_mesh(path) for path in (root/'parts').glob('*.stl')}
    def emit(fn,items,limit):
        scene=tm.Scene()
        for key,(x,y) in items.items():
            m=solids[key].copy()
            m.apply_translation(np.array([x,y,0])-np.r_[m.bounds.mean(axis=0)[:2],m.bounds[0,2]])
            assert m.is_volume and m.bounds.min()>-1e-5 and (m.bounds[1]<=limit).all(),key
            m.units='mm'
            scene.add_geometry(m,geom_name=key,node_name=key)
        for a,b in itertools.combinations(scene.geometry.values(),2):
            assert np.max(np.maximum(a.bounds[0]-b.bounds[1],b.bounds[0]-a.bounds[1]))>4.9
        scene.export(str(root/fn))
        back=tm.load_scene(root/fn)
        assert len(back.geometry)==len(items) and np.allclose(scene.bounds,back.bounds,atol=.001)
        assert all(g.is_volume for g in back.geometry.values())
        print(fn,len(items),back.extents.round(2))
    a=dict(deck_lower=(128,102),motor_L=(46,211),motor_R=(80,211),caster_block=(120,211),hub_L=(163,211),hub_R=(201,211),line_L=(228,199),line_R=(228,223))
    b=dict(deck_upper=(128,102),sonar=(84,211),ir_L=(142,211),ir_R=(183,211))
    assert set(a).isdisjoint(b) and set(a)|set(b)==set(solids)
    emit('plates/A_drive.3mf',a,256)
    emit('plates/B_sensors.3mf',b,256)
    combined=dict(deck_lower=(82,82),deck_upper=(239,82),motor_L=(22,188),motor_R=(54,188),caster_block=(92,188),hub_L=(130,188),hub_R=(164,188),sonar=(210,188),ir_L=(256,188),ir_R=(290,188),line_L=(120,222),line_R=(146,222))
    emit('parts.3mf',combined,320)
    for key in sorted(solids): emit('parts/'+key+'.3mf',{key:(128,128)},256)

if __name__=='__main__': layout(sys.argv[1])
