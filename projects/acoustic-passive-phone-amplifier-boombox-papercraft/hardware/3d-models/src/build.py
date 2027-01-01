"""Run from an empty build folder with python3 -I /path/to/src/build.py."""
import sys, subprocess, shutil
from pathlib import Path
src=Path(__file__).resolve().parent
work=Path('work');out=Path('output')
if work.exists() or out.exists():raise SystemExit('Use a clean directory without work/ or output/.')
if not shutil.which('blender'):raise SystemExit('Blender 5.3 must be on PATH.')
work.mkdir();out.mkdir()
def python(file):subprocess.run([sys.executable,'-I',str(src/file)],check=True)
def blender(*modes):subprocess.run(['blender','-b','-t','6','--factory-startup','--python-exit-code','1','-P',str(src/'studio.py'),'--',*modes],check=True)
python('sheets.py');blender('raw')
if '--cli' in sys.argv:
 subprocess.run(['papercraft','prep','--in','work/01_raw.glb','--out','work/02_lowpoly.glb','--target-faces','160'],check=True)
 subprocess.run(['papercraft','unfold','work/02_lowpoly.glb','--out','work/automatic','--title','BoomHorn Retro','--height-mm','150','--difficulty','hard','--paper','A4'],check=True)
for f in work.glob('papercraft_a4_*.pdf'):shutil.copyfile(f,out/f.name)
shutil.copyfile(work/'spec.json',out/'papercraft_manifest.json');shutil.copyfile(work/'01_raw.glb',out/'model.glb')
blender('gallery','steps');blender('fit');python('plates.py');python('verify.py')
if '--cli' in sys.argv:subprocess.run(['papercraft','check','output/papercraft_manifest.json'],check=True)
for f in ['README.md','REPORT.md','LICENSE','BOM.csv']:
 if (src.parent/f).is_file():shutil.copyfile(src.parent/f,out/f)
shutil.copytree(src,out/'src',ignore=shutil.ignore_patterns('*.pyc','__pycache__'))
