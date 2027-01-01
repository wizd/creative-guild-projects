"""Optional Blender and Opus Plush reference verification. Run from release root."""
import json,sys,subprocess as sp,shutil
from pathlib import Path
src=Path(__file__).resolve().parent
cfg=Path(sys.argv[1]) if len(sys.argv)>1 else src/'sizes.json'
sizes=json.loads(cfg.read_text())
for k in sizes:Path('work',k).mkdir(parents=True,exist_ok=True)
def run(*cmd):sp.run(list(map(str,cmd)),check=True)
run('blender','-b','-t',5,'--python-exit-code',1,'-P',src/'shell.py','--',cfg)
for k,(w,d,h,r) in sizes.items():
    a=Path('work',k);out=Path('qa',k);out.mkdir(parents=True,exist_ok=True)
    run('plush','remesh',(a/'base.blend').resolve(),'--skip-remesh','--height',h+28,'--out',a/'01.blend')
    run('plush','unwrap',a/'01.blend','--method','ANGLE_BASED','--out',a/'abf.json','--save-blend',a/'abf.blend')
    data=json.loads((a/'abf.json').read_text());assert len(data['islands'])==6 and max(i['delta_mm'] for i in data['seam_pairs'])<=0.5
    shutil.copy(a/'abf.json',out/'abf.json');shutil.copy(a/'abf.blend',out/'seams.blend')
    # The 8 mm chain is hardware, excluded from the cloth-only reference block.
    data['islands']=[i for i in data['islands'] if i['id']!='P04']
    data['seam_pairs']=[i for i in data['seam_pairs'] if 'P04' not in (i['piece_a'],i['piece_b'])]
    (a/'cloth.json').write_text(json.dumps(data))
    run('plush','pattern',a/'cloth.json','--out',a/'baseline','--fabric','cotton_canvas_280g','--seam-allowance',7)
    run('plush','check',a/'baseline/pattern_manifest.json','--out',a/'baseline_check.json')
    run('plush','render',a/'baseline/pattern_manifest.json','--out-qa',a/'base_qa.png','--out-guide',a/'base_guide.png')
    run('plush','sim',a/'abf.blend','--out-dir',out,'--pressure',0.006,'--frames',18,'--render',out/'inflated.png')
    sim=json.loads((out/'sim_report.json').read_text());assert max(abs(sim[f'delta_{i}_pct']) for i in 'wdh')<8
