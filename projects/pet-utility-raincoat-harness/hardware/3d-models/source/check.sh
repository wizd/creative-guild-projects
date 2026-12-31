#!/bin/bash
set -eu
out=$(realpath "${1:-.}")
work=$(realpath "${2:-work}")
mkdir -p "$out/validation" "$out/renders" "$work"
for s in S M SM; do
  folder="$out/patterns/$s"; qa="$work/$s"; max=18
  if [ "$s" = SM ]; then folder="$out/patterns"; qa="$work"; max=36; fi
  mkdir -p "$qa"
  (cd "$folder"; plush check pattern_manifest.json --max-pieces-warn "$max" --out "$out/validation/$s.json" > "$qa/qa.log"; plush render pattern_manifest.json --out-qa "$qa/qa_sheet.png" --out-guide "$qa/assembly_guide.png")
  grep -E 'error_count|warning_count|delta_mm|splines' "$qa/qa.log"
done
cp "$out/validation/SM.json" "$out/check_report.json"
