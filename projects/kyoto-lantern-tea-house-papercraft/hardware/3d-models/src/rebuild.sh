#!/bin/sh
# Run from a clean project root that contains output/src/.
set -eu
PY=${PYTHON:-python3}
mkdir -p work output
"$PY" -I output/src/make.py
blender -b --factory-startup --python-exit-code 1 -P output/src/studio.py -- raw > work/raw.log 2>&1
if command -v papercraft >/dev/null 2>&1; then
    papercraft prep --in work/01_raw.glb --out work/02_lowpoly.glb --target-faces 160 > work/prep.log 2>&1
    papercraft unfold work/02_lowpoly.glb --out work/auto --title 'MachiyaGlow | Kyoto Lantern Tea House' --height-mm 165 --difficulty hard --paper A4 > work/unfold.log 2>&1
    papercraft check work/auto/papercraft_manifest.json
else
    printf '%s\n' 'Papercraft CLI unavailable. Skipping the separate decimation and reference unfold.'
fi
blender -b --factory-startup --python-exit-code 1 -P output/src/studio.py -- build > work/build.log 2>&1
"$PY" -I output/src/finish.py
if command -v papercraft >/dev/null 2>&1; then
    papercraft check output/papercraft_manifest.json
fi
