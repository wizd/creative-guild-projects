#!/bin/sh
# Build into a fresh directory, so the released kit is never overwritten.
set -eu
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
py=${PYTHON:-python3}
blender=${BLENDER:-blender}
root=${1:-origamiscope-build}
mkdir -- "$root"
cd -- "$root"
mkdir work output
run_blender() {
    "$blender" -b -t 6 --factory-startup --python-exit-code 1 -P "$src/$1" -- "$2"
}
"$py" -I "$src/design.py"
run_blender scene.py raw
if [ "${BASELINE:-0}" = 1 ]; then
    papercraft prep --in work/01_raw.glb --out work/02_lowpoly.glb --target-faces 180
    papercraft unfold work/02_lowpoly.glb --out work/baseline --title 'OrigamiScope | Deployable Hex-Mirror Space Telescope' --height-mm 135 --difficulty hard --paper A4
fi
"$py" -I "$src/sheets.py"
run_blender scene.py guide
run_blender scene.py color
"$py" -I "$src/motion.py"
"$py" -I "$src/plates.py"
run_blender verify_motion.py test
"$py" -I "$src/verify.py"
if command -v papercraft >/dev/null 2>&1; then
    papercraft check output/papercraft_manifest.json
fi
printf '%s\n' "Media and manifest built in $(pwd)/output"
