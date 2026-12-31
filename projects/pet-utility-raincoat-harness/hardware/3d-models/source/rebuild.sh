#!/bin/bash
# Run from the release root. Use a fresh target, e.g. bash source/rebuild.sh /tmp/rainpaws-new
set -eu
src=$(realpath "$(dirname "$0")")
mkdir "${1:?Specify a new build directory}"
root=$(realpath "$1")
work="$root/work"
mkdir -p "$root/renders" "$root/validation" "$work"
py=${PYTHON:-python3}
"$py" -I "$src/draft.py" --out "$root/patterns"
for s in S M; do
    width=1920
    if [ "$s" = S ]; then width=1440; fi
    blender -b --factory-startup --python-exit-code 1 -P "$src/studio.py" -- prep "$s" "$work" "$root"
    blender -b "$work/$s/fit.blend" --python-exit-code 1 -P "$src/solve.py" -- "$work/$s/drape/draped.glb"
    blender -b --factory-startup --python-exit-code 1 -P "$src/studio.py" -- finish "$s" "$work" "$root" "$width"
    mkdir -p "$root/validation/$s/drape"
    cp "$work/$s/fit.json" "$root/validation/$s/"
    cp "$work/$s/drape/draped.glb" "$root/validation/$s/drape/"
done
if command -v plush >/dev/null; then bash "$src/check.sh" "$root" "$work"; fi
"$py" -I "$src/sheets.py" "$root" "$work"
"$py" -I "$src/verify.py" "$root"
