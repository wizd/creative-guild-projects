"""Rebuild the released cutting files in a NEW directory from the archived SLIM correspondence."""
import argparse,os,shutil,subprocess,sys,json
from pathlib import Path
arg=argparse.ArgumentParser();arg.add_argument('directory',type=Path);arg.add_argument('--revise',type=Path);args=arg.parse_args()
root=Path(__file__).resolve().parent;dest=args.directory.resolve();dest.mkdir(parents=True,exist_ok=False);shutil.copytree(root/'base',dest/'work');os.environ['OPENBLAS_NUM_THREADS']='1'
for script in ('balance','draft','finish'):
    cmd=[sys.executable,'-I',str(root/(script+'.py'))]
    if args.revise and script=='balance':
        change=json.loads(args.revise.read_text());assert set(change)=={'global'} and set(change['global'])<={'warp_scale','weft_scale'}
        cmd.append(str(args.revise.resolve()))
    subprocess.run(cmd,cwd=dest,check=True)
print('Generated',dest/'output/patterns')
