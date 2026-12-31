"""Rebuild the 1:1 print set from a copy of the neutral parametric block, in a scratch directory."""
import argparse,sys,subprocess,json,shutil
from pathlib import Path
src=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--revise',type=Path,default=src/'revise.json');ap.add_argument('--plush',action='store_true',help='Run the installed pattern, check and render commands as well.');args=ap.parse_args()
if Path('output').exists() or Path('work').exists():sys.exit('Use a new empty build directory to keep the previous set safe.')
work=Path('work');work.mkdir();Path('output').mkdir();r=json.loads(args.revise.read_text());(work/'revise.json').write_text(json.dumps(r));shutil.copy2(src/'patterns_raw.json',work/'patterns_raw.json');base=work/'base';base.mkdir()
if args.plush:
    subprocess.run(['plush','pattern','work/patterns_raw.json','--out','work/base','--fabric','crystal_velvet_1_5mm','--seam-allowance','7','--revise','work/revise.json'],check=True)
else:
    # Open-source route uses the issued 7 mm seam lines without repeating the calibrated fabric offsets.
    if r!=json.loads((src/'revise.json').read_text()):sys.exit('Use --plush with a new revision, or edit the reference manifest and regenerate both offsets and seam metrics.')
    shutil.copy2(src.parent/'patterns/pattern_manifest.json',base/'pattern_manifest.json')
subprocess.run([sys.executable,str(src/'finish.py')],check=True)
if args.plush:
    dest=Path('output/patterns');subprocess.run(['plush','check','pattern_manifest.json','--out','../../work/check_report.json'],cwd=dest,check=True);subprocess.run(['plush','render','pattern_manifest.json','--out-qa','../../work/qa_sheet.png','--out-guide','../../work/assembly_guide.png'],cwd=dest,check=True)
