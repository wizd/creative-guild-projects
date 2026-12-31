#!/usr/bin/env bash
# Regenerate schematic, board and fabrication files. Needs KiCad 7 (kicad-cli + pcbnew python),
# KiCad >= 8 as "$KICAD9" for ERC/DRC, Java 25+ and freerouting.jar. See hardware/README.md.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${KICAD7:=}" "${KICAD9:=}" "${JAVA:=java}" "${FREEROUTING:=}"
: "${KICAD_SHARE:=/usr/share/kicad}" "${PYTHON:=/usr/bin/python3}"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp envmon.kicad_pro "$tmp/pro"   # pcbnew rewrites the project file on save

$PYTHON tools/gen_schematic.py "$KICAD_SHARE/symbols"
$KICAD7 kicad-cli sch export netlist envmon.kicad_sch -o "$tmp/envmon.net"
$KICAD7 $PYTHON tools/gen_pcb.py place "$tmp/envmon.net" "$KICAD_SHARE/footprints" "$PWD/envmon.kicad_pcb"
cp "$tmp/pro" envmon.kicad_pro
if [ "${REROUTE:-0}" = 1 ]; then   # otherwise reuse the committed routing result
  : "${FREEROUTING:?path to freerouting.jar}"
  $KICAD7 $PYTHON tools/gen_pcb.py dsn "$PWD/envmon.kicad_pcb" "$tmp/envmon.dsn"
  $JAVA -Djava.awt.headless=true -jar "$FREEROUTING" --gui.enabled=false -de "$tmp/envmon.dsn" -do tools/envmon.ses -mp "${PASSES:-30}" -mt 1
fi
$KICAD7 $PYTHON tools/gen_pcb.py finish "$PWD/envmon.kicad_pcb" tools/envmon.ses
cp "$tmp/pro" envmon.kicad_pro
$KICAD9 kicad-cli sch erc envmon.kicad_sch -o "$tmp/erc.rpt" --severity-error --exit-code-violations
$KICAD9 kicad-cli pcb drc envmon.kicad_pcb -o "$tmp/drc.rpt" --schematic-parity --severity-error --exit-code-violations

rm -rf fab; mkdir -p fab "$tmp/gerber"
$KICAD7 kicad-cli pcb export gerbers envmon.kicad_pcb -o "$tmp/gerber/" --subtract-soldermask --use-drill-file-origin \
  -l F.Cu,B.Cu,F.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts
$KICAD7 kicad-cli pcb export drill envmon.kicad_pcb -o "$tmp/gerber/" --drill-origin plot --excellon-separate-th
(cd "$tmp/gerber" && find . -type f ! -name '*.gbrjob' | sort | zip -qX9 "$OLDPWD/fab/envmon_gerber.zip" -@)
$KICAD7 $PYTHON tools/gen_fab.py envmon.kicad_pcb fab
cp "$tmp/pro" envmon.kicad_pro
$KICAD7 kicad-cli sch export pdf envmon.kicad_sch -o fab/envmon_schematic.pdf
