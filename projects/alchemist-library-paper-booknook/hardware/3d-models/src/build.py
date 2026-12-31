"""Build into an empty local directory. No network or external assets needed."""
from pathlib import Path
import subprocess, argparse, shutil, sys

ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('directory',type=Path,help='New or empty build directory')
parser.add_argument('--cli',action='store_true',help='Run optional papercraft reference unfolding in addition to the dedicated paper theatre pipeline')
parser.add_argument('--blender',default='blender')
parser.add_argument('--no-render',action='store_true',help='Rebuild mesh and print kit only, omit studio photographs and visual plates')
args=parser.parse_args();base=args.directory.resolve()
if base==ROOT or ROOT in base.parents or (base.exists() and any(base.iterdir())):parser.error('Choose an empty directory outside src')
work=base/'work';out=base/'output';work.mkdir(parents=True);out.mkdir()

def run(*args):
    print('>',*args,flush=True);subprocess.run(args,cwd=base,check=True)
def python(script,*a):run(sys.executable,'-B',ROOT/script,*a)
def blender(script,mode):run(args.blender,'-b','--factory-startup','--python-exit-code','1','-P',ROOT/script,'--',mode)
python('parts.py');blender('model.py','raw')
if args.cli:
    run('papercraft','prep','--in','work/01_raw.glb','--out','work/02_lowpoly.glb','--target-faces','360')
    run('papercraft','unfold','work/02_lowpoly.glb','--out','work/cli','--title',"Alchemist's Library",'--height-mm','195','--difficulty','hard','--paper','A4')
else:
    # The reference is already triangulated and below the 360-face ceiling.
    shutil.copy(work/'01_raw.glb',work/'02_lowpoly.glb')
python('art.py')
if args.no_render:blender('model.py','display')
else:blender('studio.py','production');python('plates.py')
python('printkit.py')
if args.cli and not args.no_render:run('papercraft','check','output/papercraft_manifest.json')
for name in ['BOM.csv','LICENSE','REPORT.md','README.md']:
    if (ROOT.parent/name).is_file():shutil.copy(ROOT.parent/name,out/name)
shutil.copytree(ROOT,out/'src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
