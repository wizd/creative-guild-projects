import sys,pathlib,bpy
src=pathlib.Path(__file__).resolve().parent
exec((src/'views.py').read_text())
kind=sys.argv[sys.argv.index('--')+1];setup(kind)
preview='preview' in sys.argv
if preview:sc.cycles.samples=5;sc.cycles.adaptive_min_samples=2;sc.render.resolution_percentage=40
elif kind!='hero':sc.render.resolution_x=1600;sc.render.resolution_y=1200;sc.cycles.samples=96;sc.cycles.adaptive_threshold=.036
sc.render.filepath=str((pathlib.Path('work' if preview else 'output/renders')/(kind+'.png')).resolve());bpy.ops.render.render(write_still=True)
