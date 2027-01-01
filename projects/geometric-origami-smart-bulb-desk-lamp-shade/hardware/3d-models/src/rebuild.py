"""Rebuild into a fresh directory. No network access, no installation. MIT."""
from pathlib import Path
import argparse
import subprocess
import sys

src = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('destination', type=Path)
parser.add_argument('--cli', action='store_true', help='also run the optional papercraft CLI reference pipeline')
parser.add_argument('--patterns-only', action='store_true', help='omit Cycles views and illustrated sheets')
args = parser.parse_args()
dest = args.destination.resolve()
dest.mkdir(parents=True, exist_ok=False)

def run(*cmd):
    subprocess.run([str(x) for x in cmd], cwd=dest, check=True)

def blender(mode):
    run('blender', '-b', '--factory-startup', '--python-exit-code', '1', '-P', src / 'studio.py', '--', mode)

def script(name, *extra):
    run(sys.executable, '-I', '-B', src / name, *extra)

blender('raw')
if args.cli:
    run('papercraft', 'prep', '--in', 'build/01_raw.glb', '--out', 'build/02_lowpoly.glb', '--target-faces', '144')
    run('papercraft', 'unfold', 'build/02_lowpoly.glb', '--out', 'build/reference', '--title', 'OrigamiGlow Lamp', '--height-mm', '235', '--difficulty', 'hard', '--paper', 'A4')
script('nets.py')
blender('glb')
script('printkit.py', *([] if args.cli else ['--direct']))
if not args.patterns_only:
    blender('render')
    script('illustrate.py')
    if args.cli:
        run('papercraft', 'check', 'papercraft_manifest.json')
print('Generated in', dest)
