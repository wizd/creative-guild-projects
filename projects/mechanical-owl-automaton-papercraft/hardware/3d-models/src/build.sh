#!/bin/sh
# Start in an empty build directory and pass the absolute path to this script.
set -eu
SRC=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
PY=${PYTHON:-python3}
BL=${BLENDER:-blender}
mkdir -p work output
for doc in BOM.csv LICENSE README.md REPORT.md; do
    if [ -f "$SRC/../$doc" ] && [ ! -e "output/$doc" ]; then cp "$SRC/../$doc" "output/$doc"; fi
done
"$PY" -I "$SRC/printkit.py" art
"$BL" -b -t 6 --factory-startup --python-exit-code 1 -P "$SRC/studio.py" -- raw
if command -v papercraft >/dev/null 2>&1; then
    papercraft prep --in work/01_raw.glb --out work/02_lowpoly.glb --target-faces 708
    papercraft unfold work/02_lowpoly.glb --out work/reference --title 'Clockwork Owl' --height-mm 220 --difficulty hard --paper A4 > work/unfold.log
fi
"$BL" -b -t 6 --factory-startup --python-exit-code 1 -P "$SRC/studio.py" -- render
"$PY" -I "$SRC/sheets.py"
"$PY" -I "$SRC/gallery.py"
"$PY" -I "$SRC/verify.py"
if command -v papercraft >/dev/null 2>&1; then papercraft check output/papercraft_manifest.json; fi
