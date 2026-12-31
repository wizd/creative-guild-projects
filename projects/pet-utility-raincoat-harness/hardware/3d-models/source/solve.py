"""Portable Blender-only reproduction of the dorsal fit experiment. Open fit.blend first."""
import bpy,sys
from pathlib import Path
path=Path(sys.argv[sys.argv.index('--')+1]).resolve();path.parent.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene
back=s.objects['GarmentEaseShell'];shell=s.objects['MannequinBody']
shell.modifiers.new('Contact surface','COLLISION');shell.collision.thickness_outer=.002;shell.collision.cloth_friction=12
mod=back.modifiers.new('Free drape','CLOTH');cfg=mod.settings
for name,value in dict(mass=.22,quality=6,bending_stiffness=.8,shear_stiffness=15,tension_stiffness=22,compression_stiffness=18,use_pressure=False).items():setattr(cfg,name,value)
cfg.effector_weights.gravity=1;mod.collision_settings.distance_min=.002;mod.collision_settings.use_collision=True
s.frame_start=1;s.frame_end=10
for t in range(1,11):s.frame_set(t)
result=bpy.data.meshes.new_from_object(back.evaluated_get(bpy.context.evaluated_depsgraph_get()))
back.modifiers.remove(mod);back.data=result
bpy.ops.object.select_all(action='DESELECT');shell.select_set(True);back.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True)
